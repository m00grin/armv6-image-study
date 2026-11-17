#!/usr/bin/env python3
"""T12 amendment 1.12.1: complete the sources, check every link, record drift.

    python3 -E -s lab/tools/claims-sources.py --texts cache/claims/texts --out lab/claims

Run once, before any coding, after claims-prep.py. For every repository on the
sheet:
1. GHCR images without a GitHub source label: read the public package page,
   https://github.com/{users|orgs}/<owner>/packages/container/package/<name>.
   When GitHub has linked the package to a repository, it serves the page under
   that repository's path (/<owner>/<repo>/pkgs/container/<name>); that
   repository becomes the source (`github_via: package-page`). The README is then
   fetched exactly as claims-prep.py does.
2. Link check: each Docker Hub description URL (API) and each README URL pinned
   to its commit (github.com/<repo>/blob/<commit>/<path>) is requested; the HTTP
   status is recorded.
3. Drift: each tag of the repository in the T7 list is resolved now (HEAD; free on
   Docker Hub) and compared with its frozen index digest; when it changed, the
   current index is read to see whether it still lists linux/arm/v6.
Writes sheet.csv (adds github_via), fetch.jsonl (adds the new READMEs),
links.jsonl, drift.jsonl, and appends to config.json. Texts as in claims-prep.py.
"""

import argparse
import csv
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from armv6scan.registry import Registry  # noqa: E402

UA = {"User-Agent": "armv6-image-study"}


def utc():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def http(url, method="GET"):
    try:
        req = urllib.request.Request(url, headers=UA, method=method)
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, r.geturl(), (r.read() if method == "GET" else b"")
    except urllib.error.HTTPError as e:
        return e.code, url, b""
    except Exception as e:  # noqa: BLE001  (recorded as a failed check)
        return None, url, str(e).encode()


def gh(args):
    for i in range(5):
        r = subprocess.run(["gh", "api"] + args, capture_output=True, text=True, timeout=120)
        time.sleep(0.2)
        if r.returncode == 0:
            return r.stdout
        if "404" in r.stderr or "Not Found" in r.stderr:
            return None
        time.sleep(30 * (i + 1))
    return None


def package_repo(owner, name):
    for kind in ("orgs", "users"):
        code, final, body = http(f"https://github.com/{kind}/{owner}/packages/container/package/{name}")
        time.sleep(0.5)
        if code == 200:
            m = re.match(r"https://github\.com/([^/]+)/([^/]+)/pkgs/container/", final)
            if m:
                return f"{m.group(1)}/{m.group(2)}", final
            m = re.search(rb"source_repo=([A-Za-z0-9_.-]+)%2F([A-Za-z0-9_.-]+)", body)
            if m:
                return f"{m.group(1).decode()}/{m.group(2).decode()}", final
            return None, final
    return None, None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--texts", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    sheet = list(csv.DictReader(open(os.path.join(a.out, "sheet.csv"))))
    fetch = [json.loads(l) for l in open(os.path.join(a.out, "fetch.jsonl"))]
    have = {(f["id"], f["source"]) for f in fetch}
    added = 0
    for row in sheet:
        row.setdefault("github_via", "label" if row["github"] else "")
        reg, _, rest = row["repository"].partition("/")
        if reg == "ghcr.io" and not row["github"]:
            owner, _, name = rest.partition("/")
            repo, page = package_repo(owner, name)
            if repo:
                meta = gh([f"repos/{repo}"])
                if meta:
                    repo = json.loads(meta).get("full_name") or repo
                    row["github"], row["github_via"] = f"https://github.com/{repo}", "package-page"
                    rmeta = gh([f"repos/{repo}/readme"])
                    rec = {"id": row["id"], "source": "readme", "via": "package-page", "package_page": page,
                           "fetched_utc": utc()}
                    if rmeta:
                        m = json.loads(rmeta)
                        head = (gh([f"repos/{repo}/commits/HEAD", "--jq", ".sha"]) or "").strip() or None
                        raw = gh([f"repos/{repo}/readme", "-H", "Accept: application/vnd.github.raw"]) or ""
                        b = raw.encode()
                        open(os.path.join(a.texts, f"{row['id']}-readme.md"), "wb").write(b)
                        rec.update(url=m.get("html_url"), path=m.get("path"), blob=m.get("sha"), commit=head,
                                   bytes=len(b), sha256=hashlib.sha256(b).hexdigest())
                    else:
                        rec.update(url=f"https://github.com/{repo}", status="none")
                    if (row["id"], "readme") not in have:
                        fetch.append(rec)
                        added += 1
            print(f"{row['id']} {row['repository']}: package page -> {repo}", flush=True)
    # 2. links
    links = []
    for f in fetch:
        if f.get("status") == "none":
            continue
        if f["source"] == "hub":
            url = f["url"]
        elif f.get("commit") and f.get("path"):
            repo = re.sub(r"^https://github\.com/", "", f["url"]).split("/blob/")[0]
            url = f"https://github.com/{repo}/blob/{f['commit']}/{f['path']}"
        else:
            url = f.get("url")
        code, _, _ = http(url, "GET" if f["source"] == "hub" else "HEAD")
        time.sleep(0.5 if f["source"] == "readme" else 1.0)
        links.append({"id": f["id"], "source": f["source"], "url": url, "status": code, "checked_utc": utc()})
    # 3. drift
    t7 = list(csv.DictReader(open(os.path.join(ROOT, "lab", "sweep", "t7-images.csv"))))
    sample = {r["ref"] + "@" + r["index_digest"]: r for r in csv.DictReader(open(os.path.join(ROOT, "data", "tier1-sample.csv")))}
    by_repo = {}
    for r in t7:
        if not r["role"].startswith("calibration"):
            by_repo.setdefault((r["registry"] + "/" + r["repository"]).replace("registry-1.docker.io/", "docker.io/"), []).append(r)
    drift = []
    for row in sheet:
        for r in by_repo.get(row["repository"], []):
            s = sample.get(r["ref"], {})
            tag = s.get("tag")
            frozen = r["ref"].split("@")[-1]
            rec = {"id": row["id"], "ref": r["ref"], "tag": tag, "frozen_index": frozen, "checked_utc": utc()}
            try:
                reg = Registry(r["registry"], r["repository"], min_remaining=20)
                now = reg.head_manifest(tag)[0] if tag else None
                rec["current_index"] = now
                rec["same"] = now == frozen
                if now and now != frozen:
                    res = reg.get_manifest(tag)
                    m = res[0] if isinstance(res, tuple) else res
                    m = json.loads(m) if isinstance(m, (bytes, str)) else m
                    plats = [f"{x['platform']['os']}/{x['platform']['architecture']}" + (f"/{x['platform']['variant']}" if x["platform"].get("variant") else "")
                             for x in m.get("manifests", []) if x.get("platform")]
                    rec["current_platforms"] = plats
                    rec["still_armv6"] = "linux/arm/v6" in plats
            except Exception as e:  # noqa: BLE001
                rec["error"] = f"{type(e).__name__}: {str(e)[:200]}"
            drift.append(rec)
            time.sleep(0.2)
    with open(os.path.join(a.out, "sheet.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["id", "repository", "docker_hub", "github", "github_via"])
        w.writeheader()
        w.writerows(sheet)
    for name, rows in (("fetch.jsonl", fetch), ("links.jsonl", links), ("drift.jsonl", drift)):
        with open(os.path.join(a.out, name), "w") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")
    cfgp = os.path.join(a.out, "config.json")
    cfg = json.load(open(cfgp))
    cfg["amendment_1_12_1"] = {"finished_utc": utc(), "readmes_added": added,
                               "links_checked": len(links), "links_not_ok": sum(1 for l in links if l["status"] not in (200,)),
                               "tags_checked": len(drift), "tags_changed": sum(1 for d in drift if d.get("same") is False),
                               "tags_errors": sum(1 for d in drift if d.get("error"))}
    json.dump(cfg, open(cfgp, "w"), indent=1)
    print(json.dumps(cfg["amendment_1_12_1"], indent=1))


if __name__ == "__main__":
    main()
