#!/usr/bin/env python3
"""T12 (protocol 1.12): sample, coding sheet, and source texts for claim-level coding.

    python3 -E -s lab/tools/claims-prep.py --texts cache/claims/texts --key cache/claims/key.json --out lab/claims

Groups as in T8's analysis (any tag with SIGILL in all P2 runs and none on P1 ->
crashes; else any flagged tag -> flagged, no crash; else clean control).
Sample: all crashing, a random 117 of flagged-no-crash, all clean (seed 20261119).
Sheet: the sample shuffled with the same generator, ids R001..; coder B's 40 drawn
next from the sheet with the same generator, before any coding.
Texts (protocol 1.12 section 3): Docker Hub description (description and
full_description) and the GitHub README at the default branch's head, fetched once
into --texts as <id>-hub.md and <id>-readme.md (not committed). Records: sheet.csv
(id, repository, source links; no group), coder-b-ids.txt, fetch.jsonl (url, time,
size, SHA-256, README commit), and config.json with the SHA-256 of the key file.
The key (id -> group) is written outside the repository and committed only after
both coders finish.
"""

import argparse
import collections
import csv
import datetime as dt
import hashlib
import json
import os
import random
import subprocess
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SEED = 20261119


def utc():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def groups():
    recs = [json.loads(l) for l in open(os.path.join(ROOT, "lab", "intent", "t8-collected.jsonl"))]
    by = collections.defaultdict(lambda: {"P1": [], "P2": []})
    for ln in open(os.path.join(ROOT, "lab", "runs", "2026-11-17-sweep-1", "runs.jsonl")):
        r = json.loads(ln)
        by[r["ref"]][r["platform"]].append(r["outcome"])

    def crash(ref):
        v = by.get(ref)
        return bool(v and v["P2"] and all(o == "crash-sigill" for o in v["P2"]) and "crash-sigill" not in v["P1"])

    out = {}
    for r in recs:
        tags = [t for t in r["tags"] if not t["role"].startswith("calibration")]
        if not tags:
            continue
        g = ("crashes" if any(crash(t["ref"]) for t in tags) else
             "flagged, no crash" if any(t["role"] == "flagged" for t in tags) else "clean control")
        gh = (r.get("github_meta") or {}).get("full_name") or r.get("github")
        out[(r["registry"], r["repository"])] = {"group": g, "github": gh}
    return out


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


def hub(repo):
    url = f"https://hub.docker.com/v2/repositories/{repo}/"
    for i in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "armv6-image-study"})
            with urllib.request.urlopen(req, timeout=60) as resp:
                d = json.load(resp)
            time.sleep(1.0)
            return url, ((d.get("description") or "") + "\n\n" + (d.get("full_description") or "")).strip()
        except urllib.error.HTTPError as e:
            time.sleep(1.0)
            if e.code == 404:
                return url, None
            time.sleep(30 * (i + 1))
    return url, None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--texts", required=True)
    ap.add_argument("--key", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    for d in (a.texts, a.out, os.path.dirname(a.key)):
        os.makedirs(d, exist_ok=True)
    G = groups()
    pools = collections.defaultdict(list)
    for k, v in sorted(G.items()):
        pools[v["group"]].append(k)
    rnd = random.Random(SEED)
    sample = pools["crashes"] + rnd.sample(pools["flagged, no crash"], 117) + pools["clean control"]
    sheet = sorted(sample)
    rnd.shuffle(sheet)
    ids = {k: f"R{i:03d}" for i, k in enumerate(sheet, 1)}
    coder_b = sorted(ids[k] for k in rnd.sample(sheet, 40))
    key = {ids[k]: {"registry": k[0], "repository": k[1], "group": G[k]["group"]} for k in sheet}
    kb = json.dumps(key, indent=1, sort_keys=True).encode()
    open(a.key, "wb").write(kb)
    rows, fetch = [], []
    for k in sheet:
        i, (registry, repo) = ids[k], k
        g = G[k]["github"]
        row = {"id": i, "repository": (registry + "/" + repo).replace("registry-1.docker.io/", "docker.io/"),
               "docker_hub": f"https://hub.docker.com/r/{repo}" if registry == "registry-1.docker.io" else "",
               "github": f"https://github.com/{g}" if g else ""}
        rows.append(row)
        if registry == "registry-1.docker.io":
            url, text = hub(repo)
            rec = {"id": i, "source": "hub", "url": url, "fetched_utc": utc()}
            if text:
                b = text.encode()
                open(os.path.join(a.texts, f"{i}-hub.md"), "wb").write(b)
                rec.update(bytes=len(b), sha256=hashlib.sha256(b).hexdigest())
            else:
                rec["status"] = "none"
            fetch.append(rec)
        if g:
            meta = gh([f"repos/{g}/readme"])
            rec = {"id": i, "source": "readme", "fetched_utc": utc()}
            if meta:
                m = json.loads(meta)
                head = gh([f"repos/{g}/commits/HEAD", "--jq", ".sha"])
                raw = gh([f"repos/{g}/readme", "-H", "Accept: application/vnd.github.raw"])
                b = (raw or "").encode()
                open(os.path.join(a.texts, f"{i}-readme.md"), "wb").write(b)
                rec.update(url=m.get("html_url"), path=m.get("path"), blob=m.get("sha"),
                           commit=(head or "").strip() or None, bytes=len(b), sha256=hashlib.sha256(b).hexdigest())
            else:
                rec.update(url=f"https://github.com/{g}", status="none")
            fetch.append(rec)
        print(f"{i} {row['repository'][:60]}", flush=True)
    with open(os.path.join(a.out, "sheet.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["id", "repository", "docker_hub", "github"])
        w.writeheader()
        w.writerows(rows)
    open(os.path.join(a.out, "coder-b-ids.txt"), "w").write("\n".join(coder_b) + "\n")
    with open(os.path.join(a.out, "fetch.jsonl"), "w") as f:
        for r in fetch:
            f.write(json.dumps(r) + "\n")
    cfg = {"test": "T12", "protocol_version": "1.12", "seed": SEED, "sample": len(sheet),
           "per_group": {g: sum(1 for k in sheet if G[k]["group"] == g) for g in sorted(pools)},
           "coder_b": len(coder_b), "key_sha256": hashlib.sha256(kb).hexdigest(),
           "key_note": "id -> group; kept outside the repository until both coders finish",
           "finished_utc": utc()}
    json.dump(cfg, open(os.path.join(a.out, "config.json"), "w"), indent=1)
    print(json.dumps(cfg, indent=1))


if __name__ == "__main__":
    main()
