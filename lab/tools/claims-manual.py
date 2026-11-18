#!/usr/bin/env python3
"""T12 amendment 1.12.2, rule 5: logged wider source search for repositories still without one.

    python3 -E -s lab/tools/claims-manual.py --texts cache/claims/texts --out lab/claims

For every sheet repository whose revision-2 verification (verify.jsonl) found no
source, more candidates are gathered, then verified exactly as in revision 2
(claims-verify.py: a CI or build file builds, tags, or pushes the exact image
name, or the README names the exact image and the repository has a Dockerfile):

a. code-search candidates from the 1.12.2 search (sources2.jsonl) that were not
   verified in revision 2 and whose matching files include a CI or build file or
   a README (verification can only accept those);
b. every repository of the GitHub user or organization named like the Docker Hub
   namespace whose name contains the image name;
c. the 5 most-starred GitHub repositories found by a repository search for the
   image name (`<name> in:name`).

Every candidate, file read, and matching line goes to manual.jsonl. Nothing is
written to sheet.csv: each proposed source is read by hand first (the evidence
line), and accepted or rejected with a reason, in the notebook. Ranking as in
revision 2 (publishes, owner = namespace, name match, linked, stars).
"""

import argparse
import csv
import importlib.util
import json
import os
import re
import time

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("cv", os.path.join(HERE, "claims-verify.py"))
cv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cv)

HIT = re.compile(cv.BUILD.pattern + r"|^readme(\.[a-z]+)?$", re.I)
_last = [0.0]


def search_repos(q):
    wait = 2.5 - (time.time() - _last[0])
    if wait > 0:
        time.sleep(wait)
    _last[0] = time.time()
    out = cv.gh(["-X", "GET", "search/repositories", "-f", f"q={q}", "-f", "sort=stars", "-f", "per_page=5"])
    return [it["full_name"] for it in json.loads(out).get("items", [])] if out else []


def owner_repos(owner, name):
    out = cv.gh([f"users/{owner}/repos?per_page=100&type=owner", "--paginate", "--jq", ".[].full_name"])
    if not out:
        return []
    key = re.sub(r"[^a-z0-9]", "", name.lower())
    return [r for r in out.split() if key and key in re.sub(r"[^a-z0-9]", "", r.split("/")[1].lower())]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--texts", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    s2 = {json.loads(l)["id"]: json.loads(l) for l in open(os.path.join(a.out, "sources2.jsonl"))}
    ver = {json.loads(l)["id"]: json.loads(l) for l in open(os.path.join(a.out, "verify.jsonl"))}
    sheet = {r["id"]: r for r in csv.DictReader(open(os.path.join(a.out, "sheet.csv")))}
    log = open(os.path.join(a.out, "manual.jsonl"), "w")
    metas = {}
    for sid, v in ver.items():
        if v.get("decision"):
            continue
        image = v["image"]
        ns, _, name = image.partition("/")
        done = {c["repo"].lower() for c in v.get("candidates", [])}
        hub = os.path.join(a.texts, f"{sid}-hub.md")
        hub_text = open(hub, errors="replace").read() if os.path.exists(hub) else ""
        linked = [f"{o}/{re.sub(r'.git$', '', r.rstrip('.'))}".lower() for o, r in cv.LINK.findall(hub_text)
                  if o.lower() not in cv.NOT_OWNERS]
        other_links = sorted(set(re.findall(r"https?://(?:gitlab\.com|bitbucket\.org|codeberg\.org|git\.[^\s)\"'>]+)/[^\s)\"'>]+", hub_text)))
        src = {}
        for c in s2.get(sid, {}).get("candidates", []):
            if any(HIT.search(p) for p in c.get("build_paths", []) + c.get("other_paths", [])):
                src.setdefault(c["repo"].lower(), "a: code search")
        for r in owner_repos(ns, name):
            src.setdefault(r.lower(), "b: namespace owner")
        for r in search_repos(f"{name} in:name"):
            src.setdefault(r.lower(), "c: repository search")
        rec = {"id": sid, "image": image, "repository": sheet[sid]["repository"], "non_github_links": other_links,
               "candidates": []}
        for c, why in src.items():
            if c in done:
                continue
            meta = cv.repo_meta(c, metas)
            if not meta or meta["full_name"].lower() in done:
                continue
            done.add(meta["full_name"].lower())
            r = cv.verify(meta["full_name"], image, ns, linked, meta)
            r["found_by"] = why
            rec["candidates"].append(r)
        ok = [r for r in rec["candidates"] if r["verified"]]
        forms = {name.lower(), f"docker-{name}".lower(), f"{name}-docker".lower(), f"docker_{name}".lower()}
        ok.sort(key=lambda r: (r["verified"] != "publishes", not r["owner_match"],
                               r["repo"].split("/")[1].lower() not in forms, not r["linked"], -(r["stars"] or 0)))
        rec["proposed"] = ok[0]["repo"] if ok else None
        rec["proposed_kind"] = ok[0]["verified"] if ok else None
        rec["evidence"] = (ok[0]["publish_lines"][:3] or ["README names the image; repository has a Dockerfile"]) if ok else []
        rec["checked_utc"] = cv.utc()
        log.write(json.dumps(rec) + "\n")
        log.flush()
        print(f"{sid} {image}: {len(rec['candidates'])} new candidates; proposed {rec['proposed']} ({rec['proposed_kind']})",
              flush=True)
    print("done", cv.utc(), flush=True)


if __name__ == "__main__":
    main()
