#!/usr/bin/env python3
"""T12 amendment 1.12.2, revision 2: verify a source repository for every image without a label.

    python3 -E -s lab/tools/claims-verify.py --texts cache/claims/texts --out lab/claims \\
        --before cache/claims/sheet-before-1.12.2.csv

For each sheet repository that had no GitHub source before amendment 1.12.2:
- official images (library/<name>, per-architecture namespaces such as
  arm32v6/<name>): the GitRepo in library/<name> of docker-library/official-images;
- otherwise candidates: the rule-based pick (sources2.jsonl), every repository
  linked from the Docker Hub description, and <ns>/<name>, <ns>/docker-<name>,
  <ns>/<name>-docker, <ns>/docker_<name> where they exist;
- each candidate's build files (.github/workflows/*, Makefile, docker-bake.hcl,
  .drone.yml, .gitlab-ci.yml, .travis.yml, hooks/*, *.sh up to 2 levels deep;
  at most 40 files) are read from raw.githubusercontent.com at the default
  branch. "publishes": a line names the exact image and builds, tags, or pushes
  it, and does not pull, run, or FROM it. Else "documents": the README names the
  exact image and the repository has a Dockerfile.
- ranking: publishes, then owner = namespace, then linked from Docker Hub, then
  stars. None verified: no linked source.
Every candidate, file read, and matching line goes to verify.jsonl. Accepted
sources get their README fetched (pinned to the head commit) for the coders;
sheet.csv and fetch.jsonl are rewritten for these repositories.
"""

import argparse
import csv
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import time
import urllib.error
import urllib.request

OFFICIAL_ARCH = {"library", "arm32v6", "arm32v7", "arm32v5", "arm64v8", "amd64", "i386", "ppc64le", "s390x", "riscv64"}
BUILD = re.compile(r"(^|/)(Makefile|docker-bake\.hcl|\.drone\.yml|\.gitlab-ci\.yml|\.travis\.yml)$"
                   r"|^\.github/workflows/[^/]+\.ya?ml$|(^|/)hooks/[^/]+$|^([^/]+/)?[^/]+\.sh$", re.I)
PUBLISH = re.compile(r"(?i:push|build|-t\s|--tag|tags:|images:|repository:|publish|bake)|\bIMAGE[A-Z_]*\s*[:?]?=|\bIMAGE[A-Z_]*:")
CONSUME = re.compile(r"\bpull\b|docker\s+run|^\s*FROM\s|\bimage:|\bgrep\b", re.I)
LINK = re.compile(r"github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)")
NOT_OWNERS = {"orgs", "users", "sponsors", "features", "marketplace", "topics", "settings", "apps", "about"}


def utc():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def gh(args):
    for i in range(5):
        r = subprocess.run(["gh", "api"] + args, capture_output=True, text=True, timeout=120)
        time.sleep(0.15)
        if r.returncode == 0:
            return r.stdout
        if any(c in r.stderr for c in ("404", "Not Found", "409", "422")):
            return None
        time.sleep(20 * (i + 1))
    return None


def raw(repo, branch, path):
    url = f"https://raw.githubusercontent.com/{repo}/{branch}/{urllib.request.quote(path)}"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "armv6-image-study"}), timeout=60) as r:
            return r.read(400000).decode("utf-8", "replace")
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError):
        return None


def repo_meta(repo, cache):
    if repo.lower() not in cache:
        m = gh([f"repos/{repo}"])
        cache[repo.lower()] = json.loads(m) if m else None
    return cache[repo.lower()]


def name_pattern(image):
    return re.compile(r"(?:(?<![\w./-])|hub\.docker\.com/r/)(?:docker\.io/|index\.docker\.io/)?" + re.escape(image) + r"(?![\w/-])", re.I)


def verify(repo, image, ns, linked, meta):
    full, branch = meta["full_name"], meta.get("default_branch") or "main"
    rec = {"repo": full, "stars": meta.get("stargazers_count", 0), "linked": full.lower() in linked,
           "owner_match": full.split("/")[0].lower() == ns.lower(), "files_read": 0, "publish_lines": [],
           "readme_names_image": False, "has_dockerfile": False}
    tree = gh([f"repos/{full}/git/trees/{branch}?recursive=1"])
    paths = [t["path"] for t in json.loads(tree).get("tree", []) if t.get("type") == "blob"] if tree else []
    rec["has_dockerfile"] = any(re.search(r"(^|/)Dockerfile[^/]*$|\.Dockerfile$", p) for p in paths)
    pat = name_pattern(image)
    for p in [p for p in paths if BUILD.search(p)][:40]:
        text = raw(full, branch, p)
        rec["files_read"] += 1
        if not text:
            continue
        for n, ln in enumerate(text.splitlines(), 1):
            if pat.search(ln) and PUBLISH.search(ln) and not CONSUME.search(ln):
                rec["publish_lines"].append(f"{p}:{n}: {ln.strip()[:160]}")
        if len(rec["publish_lines"]) >= 5:
            break
    readme = gh([f"repos/{full}/readme", "-H", "Accept: application/vnd.github.raw"]) or ""
    rec["readme_names_image"] = bool(pat.search(readme))
    rec["verified"] = "publishes" if rec["publish_lines"] else (
        "documents" if rec["readme_names_image"] and rec["has_dockerfile"] else None)
    return rec


def fetch_readme(repo, texts, sid):
    rmeta = gh([f"repos/{repo}/readme"])
    rec = {"id": sid, "source": "readme", "fetched_utc": utc()}
    if not rmeta:
        rec.update(url=f"https://github.com/{repo}", status="none")
        return rec
    m = json.loads(rmeta)
    head = (gh([f"repos/{repo}/commits/HEAD", "--jq", ".sha"]) or "").strip() or None
    text = gh([f"repos/{repo}/readme", "-H", "Accept: application/vnd.github.raw"]) or ""
    b = text.encode()
    open(os.path.join(texts, f"{sid}-readme.md"), "wb").write(b)
    rec.update(url=m.get("html_url"), path=m.get("path"), blob=m.get("sha"), commit=head, bytes=len(b),
               sha256=hashlib.sha256(b).hexdigest())
    return rec


def official_repo(name):
    t = gh(["repos/docker-library/official-images/contents/library/" + name, "-H", "Accept: application/vnd.github.raw"])
    if not t:
        return None, None
    repos = []
    for m in re.finditer(r"GitRepo:\s*(\S+)", t):
        g = re.match(r"https?://github\.com/([^/\s]+)/([^/\s]+?)(?:\.git)?/?$", m.group(1))
        if g and f"{g.group(1)}/{g.group(2)}" not in repos:
            repos.append(f"{g.group(1)}/{g.group(2)}")
    return (repos[0] if repos else None), repos


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--texts", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--before", required=True)
    a = ap.parse_args()
    before = {r["id"]: r for r in csv.DictReader(open(a.before))}
    sheet = list(csv.DictReader(open(os.path.join(a.out, "sheet.csv"))))
    fetch = [json.loads(l) for l in open(os.path.join(a.out, "fetch.jsonl"))]
    auto = {json.loads(l)["id"]: json.loads(l) for l in open(os.path.join(a.out, "sources2.jsonl"))}
    log = open(os.path.join(a.out, "verify.jsonl"), "w")
    metas = {}
    for row in sheet:
        if before[row["id"]]["github"]:
            continue
        image = row["repository"].partition("/")[2]
        ns, _, name = image.partition("/")
        rec = {"id": row["id"], "image": image, "checked_utc": utc()}
        decision = None
        if ns in OFFICIAL_ARCH:
            repo, allr = official_repo(name)
            rec.update(official_gitrepos=allr)
            if repo and repo_meta(repo, metas):
                decision = (repo_meta(repo, metas)["full_name"], "official-gitrepo",
                            f"GitRepo in docker-library/official-images library/{name}")
        if not decision:
            hub = os.path.join(a.texts, f"{row['id']}-hub.md")
            hub_text = open(hub, errors="replace").read() if os.path.exists(hub) else ""
            linked = []
            for o, r in LINK.findall(hub_text):
                r = re.sub(r"\.git$", "", r.rstrip("."))
                if o.lower() not in NOT_OWNERS and f"{o}/{r}".lower() not in linked:
                    linked.append(f"{o}/{r}".lower())
            cands = list(linked)
            if auto.get(row["id"], {}).get("decision"):
                cands.append(auto[row["id"]]["decision"].lower())
            for form in (name, f"docker-{name}", f"{name}-docker", f"docker_{name}"):
                cands.append(f"{ns}/{form}".lower())
            seen, results = set(), []
            for c in cands:
                meta = repo_meta(c, metas)
                if not meta or meta["full_name"].lower() in seen:
                    continue
                seen.add(meta["full_name"].lower())
                results.append(verify(meta["full_name"], image, ns, linked, meta))
            rec["candidates"] = results
            ok = [r for r in results if r["verified"]]
            forms = {name.lower(), f"docker-{name}".lower(), f"{name}-docker".lower(), f"docker_{name}".lower()}
            ok.sort(key=lambda r: (r["verified"] != "publishes", not r["owner_match"],
                                   r["repo"].split("/")[1].lower() not in forms, not r["linked"], -(r["stars"] or 0)))
            if ok:
                b = ok[0]
                ev = b["publish_lines"][0] if b["publish_lines"] else "README names the image; repository has a Dockerfile"
                decision = (b["repo"], b["verified"], ev)
        if decision:
            repo, rule, ev = decision
            rec.update(decision=repo, rule=rule, evidence=ev)
            row["github"], row["github_via"] = f"https://github.com/{repo}", rule
            fr = fetch_readme(repo, a.texts, row["id"])
            fr.update(via=rule, evidence=ev)
            fetch = [f for f in fetch if not (f["id"] == row["id"] and f["source"] == "readme")] + [fr]
        else:
            rec["decision"] = None
            row["github"], row["github_via"] = "", ""
            fetch = [f for f in fetch if not (f["id"] == row["id"] and f["source"] == "readme")]
            p = os.path.join(a.texts, f"{row['id']}-readme.md")
            if os.path.exists(p):
                os.remove(p)
        log.write(json.dumps(rec) + "\n")
        log.flush()
        print(f"{row['id']} {image}: {rec.get('decision')} ({rec.get('rule', 'none')})", flush=True)
    with open(os.path.join(a.out, "sheet.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["id", "repository", "docker_hub", "github", "github_via"])
        w.writeheader()
        w.writerows(sheet)
    with open(os.path.join(a.out, "fetch.jsonl"), "w") as f:
        for r in fetch:
            f.write(json.dumps(r) + "\n")
    print("done", utc(), flush=True)


if __name__ == "__main__":
    main()
