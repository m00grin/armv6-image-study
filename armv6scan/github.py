"""Find images built for linux/arm/v6 through GitHub code search.

GHCR has no search API, so this is the way to reach images published there.
It searches workflow files that mention "linux/arm/v6", looks up each
repository's stars, reads the workflow to find the image names it pushes, and
writes data/candidates-github.csv for the select step.

    python3 -E -s -m armv6scan.github

Uses the author's `gh` login (read-only calls only). Code search allows 10
requests per minute and at most 1,000 results per query, so the search is split
by file size until every slice fits.
"""

import argparse
import base64
import csv
import gzip
import json
import os
import re
import subprocess
import sys
import time

from .registry import log

QUERY = '"linux/arm/v6" path:.github/workflows'
SEARCH_PAUSE = 6.5  # seconds between code search calls (10 per minute)
IMAGE_RE = re.compile(r"\b(ghcr\.io|docker\.io|quay\.io)/([a-z0-9._-]+)/([a-z0-9._-]+)", re.I)
DOCKERHUB_IMAGES_RE = re.compile(r"^\s*(?:-\s*)?(?:images?|image_name|IMAGE_NAME|DOCKER_IMAGE|DOCKERHUB_REPO)\s*[:=]\s*['\"]?"
                                 r"([a-z0-9._-]+/[a-z0-9._-]+)['\"]?\s*$", re.I | re.M)

BARE_NAME_RE = re.compile(r"^\s*(?:-\s*)?([a-z0-9][a-z0-9._-]*/[a-z0-9._-]+)\s*$", re.I | re.M)


def gh(*args):
    out = subprocess.run(["gh", "api", *args], capture_output=True, text=True)
    if out.returncode != 0:
        raise RuntimeError(out.stderr.strip()[:300])
    return json.loads(out.stdout) if out.stdout.strip() else None


class Search:
    def __init__(self, raw):
        self.raw = raw
        self.last = 0.0

    def call(self, q, page):
        wait = self.last + SEARCH_PAUSE - time.time()
        if wait > 0:
            time.sleep(wait)
        for attempt in range(6):
            try:
                self.last = time.time()
                d = gh("-X", "GET", "search/code", "-f", f"q={q}", "-f", "per_page=100", "-f", f"page={page}")
                self.raw.write(json.dumps({"q": q, "page": page, "body": d}) + "\n")
                return d
            except RuntimeError as e:
                if "rate limit" in str(e).lower() or "secondary" in str(e).lower():
                    log(f"  code search rate limited, waiting 60s")
                    time.sleep(60)
                    continue
                raise
        raise RuntimeError("code search kept failing")

    def slice_items(self, lo, hi):
        """All results for files with size in [lo, hi], splitting as needed."""
        q = f"{QUERY} size:{lo}..{hi}"
        first = self.call(q, 1)
        total = first.get("total_count", 0)
        if total > 1000 and hi > lo:
            mid = (lo + hi) // 2
            log(f"  size {lo}..{hi}: {total} results, splitting")
            return self.slice_items(lo, mid) + self.slice_items(mid + 1, hi)
        items = list(first.get("items", []))
        page = 2
        while len(items) < min(total, 1000):
            d = self.call(q, page)
            got = d.get("items", [])
            if not got:
                break
            items += got
            page += 1
        log(f"  size {lo}..{hi}: {total} results, read {len(items)}")
        return items


def images_in(text, repo_full):
    owner, name = repo_full.lower().split("/", 1)
    subs = {
        "${{ github.repository }}": f"{owner}/{name}",
        "${{github.repository}}": f"{owner}/{name}",
        "${{ github.repository_owner }}": owner,
        "${{github.repository_owner}}": owner,
        "${{ github.event.repository.name }}": name,
    }
    for k, v in subs.items():
        text = text.replace(k, v)
    found = set()
    for host, ns, img in IMAGE_RE.findall(text):
        if "$" in ns or "$" in img:
            continue
        found.add(f"{host.lower()}/{ns.lower()}/{img.lower()}")
    for m in DOCKERHUB_IMAGES_RE.findall(text):
        found.add("docker.io/" + m.lower())
    # Block lists such as "images: |" followed by one name per line.
    for m in BARE_NAME_RE.findall(text):
        if m.split("/")[0].lower() not in ("linux", "windows", "darwin"):
            found.add("docker.io/" + m.lower())
    return found


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="data/candidates-github.csv")
    ap.add_argument("--raw", default="data/raw")
    ap.add_argument("--min-stars", type=int, default=50,
                    help="only read workflows of repositories with at least this many stars")
    ap.add_argument("--max-size", type=int, default=200_000, help="largest workflow file size to search")
    a = ap.parse_args(argv)
    os.makedirs(a.raw, exist_ok=True)
    raw = gzip.open(os.path.join(a.raw, "github-responses.jsonl.gz"), "at")

    log("code search")
    items = Search(raw).slice_items(0, a.max_size)
    files = {}
    for it in items:
        files.setdefault(it["repository"]["full_name"], set()).add(it["path"])
    log(f"{len(items)} workflow files in {len(files)} repositories")

    rows = []
    for i, (full, paths) in enumerate(sorted(files.items()), 1):
        try:
            r = gh(f"repos/{full}")
        except RuntimeError as e:
            log(f"  {full}: {e}")
            continue
        raw.write(json.dumps({"repo": full, "body": {k: r.get(k) for k in
                  ("full_name", "stargazers_count", "fork", "archived", "pushed_at")}}) + "\n")
        stars = r.get("stargazers_count", 0)
        if r.get("fork") or r.get("archived") or stars < a.min_stars:
            continue
        images = set()
        for p in sorted(paths):
            try:
                c = gh(f"repos/{full}/contents/{p}")
                text = base64.b64decode(c.get("content", "")).decode("utf-8", "replace")
            except Exception as e:
                log(f"  {full}/{p}: {e}")
                continue
            images |= images_in(text, full)
        # Default guess: the repository's own GHCR image.
        images.add(f"ghcr.io/{full.lower()}")
        for img in sorted(images):
            rows.append({"repo": img, "sources": "github", "github_repo": full, "stars": stars,
                         "pushed_at": r.get("pushed_at")})
        if i % 100 == 0:
            log(f"  repositories looked up: {i}/{len(files)}")

    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, ["repo", "sources", "github_repo", "stars", "pushed_at"])
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: -r["stars"]))
    log(f"wrote {a.out}: {len(rows)} image candidates from {len({r['github_repo'] for r in rows})} repositories")


if __name__ == "__main__":
    sys.exit(main())
