#!/usr/bin/env python3
"""T12 amendment 1.12.2: find the source repository of images without one, by fixed rules.

    python3 -E -s lab/tools/claims-sources2.py --texts cache/claims/texts --out lab/claims

For every sheet repository with no GitHub source (rules in proposals/claims-1.12.md,
amendment 1.12.2):
1. candidates: GitHub repositories linked from its Docker Hub description, plus
   repositories returned by GitHub code search for the exact image name;
2. "builds": the exact image name appears in a CI or build-script file in a tagging
   or pushing context, and the candidate is linked from Docker Hub or owned by the
   namespace (Dockerfiles and compose files do not count);
   ties: linked from Docker Hub, then owner = Docker Hub namespace, then stars;
3. "documents": else the only Docker Hub-linked candidate naming the image in any
   file;
4. "official-arch": arm32v6/<name> and similar -> docker-library/<name>;
5. else left for a logged manual search (written to manual-needed.jsonl).
Code search is rate-limited (10 a minute); the tool paces itself. Accepted sources
get their README fetched exactly as in claims-prep.py, pinned to the head commit.
Writes sources2.jsonl (every candidate, every match, the decision), and updates
sheet.csv and fetch.jsonl.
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
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BUILD = re.compile(r"(^|/)(Makefile|docker-bake\.hcl|\.drone\.yml|\.gitlab-ci\.yml|\.travis\.yml|[^/]+\.sh)$"
                   r"|^\.github/workflows/|(^|/)hooks/", re.I)
TAG_CONTEXT = re.compile(r"(-t\s|--tag|tags:|images:|push|repository:|IMAGE[A-Z_]*\s*[:?]?=|IMAGE[A-Z_]*:)", re.I)
OFFICIAL_ARCH = ("arm32v6", "arm32v7", "arm32v5", "arm64v8", "amd64", "i386", "ppc64le", "s390x", "riscv64")
LINK = re.compile(r"github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)")
NOT_REPO_OWNERS = {"orgs", "users", "sponsors", "features", "marketplace", "topics", "settings", "apps", "about"}


def utc():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


_last_search = [0.0]


def gh(args, search=False):
    for i in range(6):
        if search:
            wait = 6.5 - (time.time() - _last_search[0])
            if wait > 0:
                time.sleep(wait)
            _last_search[0] = time.time()
        r = subprocess.run(["gh", "api"] + args, capture_output=True, text=True, timeout=120)
        time.sleep(0.2)
        if r.returncode == 0:
            return r.stdout
        if "404" in r.stderr or "Not Found" in r.stderr:
            return None
        if "422" in r.stderr:
            return None
        time.sleep(30 * (i + 1))
    return None


def code_search(q):
    """[(repo, path, tagging_context)] where tagging_context says whether a matched
    fragment around the image name looks like tagging or pushing."""
    out = gh(["-X", "GET", "search/code", "-H", "Accept: application/vnd.github.text-match+json",
              "-f", f"q={q}", "-f", "per_page=100"], search=True)
    if not out:
        return []
    res = []
    for it in json.loads(out).get("items", []):
        frags = " ".join(m.get("fragment", "") for m in it.get("text_matches", []))
        res.append((it["repository"]["full_name"], it["path"], bool(TAG_CONTEXT.search(frags))))
    return res


def canonical(repo):
    meta = gh([f"repos/{repo}"])
    if not meta:
        return None, None
    m = json.loads(meta)
    return m.get("full_name"), m.get("stargazers_count", 0)


def fetch_readme(repo, texts, sid):
    rmeta = gh([f"repos/{repo}/readme"])
    rec = {"id": sid, "source": "readme", "fetched_utc": utc()}
    if not rmeta:
        rec.update(url=f"https://github.com/{repo}", status="none")
        return rec
    m = json.loads(rmeta)
    head = (gh([f"repos/{repo}/commits/HEAD", "--jq", ".sha"]) or "").strip() or None
    raw = gh([f"repos/{repo}/readme", "-H", "Accept: application/vnd.github.raw"]) or ""
    b = raw.encode()
    open(os.path.join(texts, f"{sid}-readme.md"), "wb").write(b)
    rec.update(url=m.get("html_url"), path=m.get("path"), blob=m.get("sha"), commit=head, bytes=len(b),
               sha256=hashlib.sha256(b).hexdigest())
    return rec


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--texts", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    sheet = list(csv.DictReader(open(os.path.join(a.out, "sheet.csv"))))
    fetch = [json.loads(l) for l in open(os.path.join(a.out, "fetch.jsonl"))]
    log = open(os.path.join(a.out, "sources2.jsonl"), "w")
    manual = open(os.path.join(a.out, "manual-needed.jsonl"), "w")
    for row in sheet:
        if row["github"]:
            continue
        reg, _, image = row["repository"].partition("/")
        ns, _, name = image.partition("/")
        rec = {"id": row["id"], "image": image, "checked_utc": utc()}
        decided = None
        if ns in OFFICIAL_ARCH:
            repo, stars = canonical(f"docker-library/{name}")
            if repo:
                decided = (repo, "official-arch", f"Docker official-images arch namespace {ns}/ -> docker-library/{name}")
        if not decided:
            hub_text = ""
            p = os.path.join(a.texts, f"{row['id']}-hub.md")
            if os.path.exists(p):
                hub_text = open(p, errors="replace").read()
            linked = []
            for o, r in LINK.findall(hub_text):
                r = re.sub(r"\.git$", "", r.rstrip("."))
                if o.lower() not in NOT_REPO_OWNERS and f"{o}/{r}".lower() not in [x.lower() for x in linked]:
                    linked.append(f"{o}/{r}")
            hits = code_search(f'"{image}"')
            by_repo = {}
            for repo, path, ctx in hits:
                by_repo.setdefault(repo, []).append((path, ctx))
            for repo in linked:
                if repo.lower() not in [x.lower() for x in by_repo]:
                    extra = code_search(f'"{image}" repo:{repo}')
                    if extra:
                        by_repo.setdefault(repo, []).extend((p, c) for _, p, c in extra)
            cands = []
            for repo, paths in by_repo.items():
                full, stars = canonical(repo)
                if not full:
                    continue
                c = {"repo": full, "stars": stars, "linked": full.lower() in [x.lower() for x in linked],
                     "owner_match": full.split("/")[0].lower() == ns.lower()}
                c["build_paths"] = [p for p, ctx in paths if BUILD.search(p) and ctx][:10] if (c["linked"] or c["owner_match"]) else []
                c["other_paths"] = [p for p, ctx in paths if p not in c["build_paths"]][:10]
                cands.append(c)
            rec.update(linked=linked, candidates=cands)
            builders = [c for c in cands if c["build_paths"]]
            if builders:
                builders.sort(key=lambda c: (not c["linked"], not c["owner_match"], -(c["stars"] or 0)))
                b = builders[0]
                decided = (b["repo"], "builds", f"image name in {b['build_paths'][0]}")
            else:
                docs = [c for c in cands if c["linked"]]
                if len(docs) == 1:
                    decided = (docs[0]["repo"], "documents", f"Docker Hub links it; image named in {(docs[0]['other_paths'] or ['?'])[0]}")
        if decided:
            repo, rule, evidence = decided
            rec.update(decision=repo, rule=rule, evidence=evidence)
            row["github"], row["github_via"] = f"https://github.com/{repo}", rule
            fr = fetch_readme(repo, a.texts, row["id"])
            fr.update(via=rule, evidence=evidence)
            fetch = [f for f in fetch if not (f["id"] == row["id"] and f["source"] == "readme")] + [fr]
        else:
            rec["decision"] = None
            manual.write(json.dumps(rec) + "\n")
            manual.flush()
        log.write(json.dumps(rec) + "\n")
        log.flush()
        print(f"{row['id']} {image}: {rec.get('decision')} ({rec.get('rule', 'manual')})", flush=True)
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
