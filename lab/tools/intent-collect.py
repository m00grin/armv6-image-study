#!/usr/bin/env python3
"""T8 (protocol 1.7): collect public metadata on whether arm/v6 support was intended.

    python3 -E -s lab/tools/intent-collect.py --out lab/intent

One record per repository in lab/sweep/t7-images.csv, written WITHOUT any T7
outcome (protocol 1.7 section 4: the join happens only after collection). Resumable:
repositories already in <out>/t8-collected.jsonl are skipped.

- I1 (per tag): platforms in the tag's index, from results/tier1-enriched (no
  network): arm/v7, arm64, both, or neither next to arm/v6.
- Source: the `org.opencontainers.image.source` label in the arm/v6 image config
  (scan cache, no network). Only github.com sources are followed.
- I2: Docker Hub description (hub.docker.com/v2/repositories/<repo>/, at least
  1 s apart) for Docker Hub repositories, and the GitHub README when there is a
  GitHub source. Terms from protocol 1.7, matched case-insensitively as whole
  words; every match is recorded with its context so a count can be redone.
- I3: files under .github/workflows/ and top-level docker-bake.hcl, Makefile,
  .goreleaser.yml, .goreleaser.yaml, searched for `arm/v6`. explicit / indirect /
  not found / no source; for explicit, the platform names near each match.
- I4: one GitHub issue search per repository, `is:issue` and the four protocol
  terms joined with OR (the same set as four searches, in a quarter of the
  search quota); per issue: number, state, dates, and which terms its title and
  body contain.
GitHub calls go through `gh api` (read-only); on 403 or 429 the tool waits and
retries. No token or account detail is written.
"""

import argparse
import base64
import csv
import datetime as dt
import glob
import gzip
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
V6_TERMS = ["pi zero", "zero w", "pi 1", "raspberry pi 1", "model b+", "pi model b", "compute module 1",
            "armv6", "arm/v6", "armel", "arm11", "bcm2835"]
PI_TERMS = ["raspberry", "rpi", "raspbian", "zero 2"]
ISSUE_TERMS = ["illegal instruction", "pi zero", "armv6", "exec format error"]
BUILD_FILES = ["docker-bake.hcl", "Makefile", ".goreleaser.yml", ".goreleaser.yaml"]
PLATFORM_RE = re.compile(r"linux/(?:amd64|386|arm64|arm|ppc64le|s390x|riscv64|mips64le)(?:/v[0-9]+)?")
INDIRECT_RE = re.compile(r"platforms\s*[:=]\s*[\"']?\$\{\{|uses:\s*\S+/\.github/workflows/|\$\{?PLATFORMS", re.I)
GH_PAUSE, HUB_PAUSE, SEARCH_PAUSE = 0.2, 1.0, 2.2


def utc():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def term_re(term):
    return re.compile(r"(?<![\w])" + re.escape(term) + r"(?![\w])", re.I)


TERM_RES = {t: term_re(t) for t in V6_TERMS + PI_TERMS + ISSUE_TERMS}


def matches(text, terms):
    out = []
    for t in terms:
        for m in TERM_RES[t].finditer(text or ""):
            a, b = max(0, m.start() - 40), min(len(text), m.end() + 40)
            out.append({"term": t, "context": " ".join(text[a:b].split())})
    return out


def gh(path, accept=None, tries=6):
    cmd = ["gh", "api", "-X", "GET", path]
    if accept:
        cmd += ["-H", f"Accept: {accept}"]
    for i in range(tries):
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        time.sleep(GH_PAUSE)
        if r.returncode == 0:
            return r.stdout
        err = r.stderr
        if "404" in err or "Not Found" in err:
            return None
        if "403" in err or "429" in err or "rate limit" in err.lower() or "secondary" in err.lower():
            time.sleep(60 * (i + 1))
            continue
        if "409" in err:  # empty repository
            return None
        if "422" in err:  # search refused (e.g. a renamed repository); recorded by the caller
            raise ValueError("HTTP 422: " + err.strip()[-200:])
        time.sleep(5)
    raise RuntimeError(f"gh api {path} failed: {err[-300:]}")


def hub_description(repo):
    url = f"https://hub.docker.com/v2/repositories/{repo}/"
    for i in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "armv6-image-study"})
            with urllib.request.urlopen(req, timeout=60) as resp:
                d = json.load(resp)
            time.sleep(HUB_PAUSE)
            return {"description": d.get("description") or "", "full_description": d.get("full_description") or ""}
        except urllib.error.HTTPError as e:
            time.sleep(HUB_PAUSE)
            if e.code == 404:
                return None
            if e.code == 429:
                time.sleep(60 * (i + 1))
                continue
            raise
    raise RuntimeError(f"Docker Hub description for {repo} failed")


def github_repo(url):
    m = re.match(r"(?:https?://|git@)?(?:www\.)?github\.com[/:]([^/\s]+)/([^/\s#?]+)", url or "", re.I)
    if not m:
        return None
    return f"{m.group(1)}/{re.sub(r'\.git$', '', m.group(2))}"


def source_label(digest):
    try:
        m = json.load(gzip.open(os.path.join(ROOT, "cache", "manifests", digest.replace(":", "_") + ".json.gz")))
        c = json.load(gzip.open(os.path.join(ROOT, "cache", "configs", m["config"]["digest"].replace(":", "_") + ".json.gz")))
    except (OSError, KeyError, ValueError):
        return None
    return ((c.get("config") or {}).get("Labels") or {}).get("org.opencontainers.image.source")


def i1(platforms):
    p = set(platforms or [])
    v7, a64 = "linux/arm/v7" in p, "linux/arm64" in p or "linux/arm64/v8" in p
    return {"platforms": sorted(p), "class": "v7 and arm64" if v7 and a64 else "v7 only" if v7
            else "arm64 only" if a64 else "neither"}


def i3(gr):
    files = []
    listing = gh(f"repos/{gr}/contents/.github/workflows")
    if listing:
        files += [f["path"] for f in json.loads(listing) if f.get("type") == "file"
                  and f["name"].endswith((".yml", ".yaml"))]
    files += BUILD_FILES
    explicit, indirect, read = [], [], []
    for path in files:
        raw = gh(f"repos/{gr}/contents/{path}", accept="application/vnd.github.raw")
        if raw is None:
            continue
        read.append(path)
        lines = raw.splitlines()
        for n, ln in enumerate(lines):
            if "arm/v6" in ln:
                near = "\n".join(lines[max(0, n - 15):n + 16])
                explicit.append({"file": path, "line": n + 1, "text": ln.strip()[:300],
                                 "platforms_near": sorted(set(PLATFORM_RE.findall(near)))})
        if INDIRECT_RE.search(raw):
            indirect.append(path)
    cls = "explicit" if explicit else "indirect" if indirect else "not found"
    return {"class": cls, "files_read": read, "explicit": explicit, "indirect_files": indirect}


def i4(gr):
    q = f'repo:{gr} is:issue "illegal instruction" OR "pi zero" OR armv6 OR "exec format error"'
    try:
        out = gh("search/issues?per_page=100&q=" + urllib.parse.quote(q))
    except ValueError as e:
        time.sleep(SEARCH_PAUSE)
        return {"query": q, "error": str(e)}
    time.sleep(SEARCH_PAUSE)
    if out is None:
        return {"query": q, "error": "not found"}
    d = json.loads(out)
    items = [{"number": it["number"], "state": it["state"], "created_at": it["created_at"],
              "closed_at": it.get("closed_at"), "title": it["title"][:200],
              "terms": sorted({m["term"] for m in matches((it["title"] or "") + "\n" + (it.get("body") or ""),
                                                          ISSUE_TERMS)})}
             for it in d.get("items", [])]
    return {"query": q, "total_count": d.get("total_count"), "incomplete_results": d.get("incomplete_results"),
            "items": items}


def i2_class(texts):
    if not any(texts.values()):
        return "no description", []
    found = []
    for src, t in texts.items():
        for m in matches(t, V6_TERMS + PI_TERMS):
            found.append(dict(m, source=src))
    terms = {m["term"] for m in found}
    if terms & (set(V6_TERMS)):
        return "v6 named", found
    if terms & set(PI_TERMS):
        return "Pi named", found
    return "none", found


def main():
    import urllib.parse  # noqa: F401  (used through urllib.parse in i4)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    ap.add_argument("--limit", type=int, help="only the first N repositories (tooling check)")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    enriched = {}
    for p in glob.glob(os.path.join(ROOT, "results", "tier1-enriched", "*.json")):
        d = json.load(open(p))
        enriched[d["ref"]] = d
    rows = list(csv.DictReader(open(os.path.join(ROOT, "lab", "sweep", "t7-images.csv"))))
    repos = {}
    for r in rows:
        repos.setdefault((r["registry"], r["repository"]), []).append(r)
    keys = sorted(repos)[: a.limit] if a.limit else sorted(repos)
    outp = os.path.join(a.out, "t8-collected.jsonl")
    done = set()
    if os.path.exists(outp):
        done = {(d["registry"], d["repository"]) for d in map(json.loads, open(outp))}
    cfgp = os.path.join(a.out, "config.json")
    cfg = json.load(open(cfgp)) if os.path.exists(cfgp) else {
        "test": "T8", "protocol_version": "1.7", "started_utc": utc(),
        "gh_version": subprocess.run(["gh", "--version"], capture_output=True, text=True).stdout.splitlines()[0],
        "v6_terms": V6_TERMS, "pi_terms": PI_TERMS, "issue_terms": ISSUE_TERMS, "build_files": BUILD_FILES,
        "matching": "case-insensitive, whole words"}
    json.dump(cfg, open(cfgp, "w"), indent=1)
    print(f"{len(keys)} repositories, {len(done)} already done", flush=True)
    with open(outp, "a") as out:
        for n, key in enumerate(keys, 1):
            if key in done:
                continue
            registry, repo = key
            tags = repos[key]
            rec = {"registry": registry, "repository": repo, "collected_utc": utc(),
                   "tags": [dict(ref=t["ref"], role=t["role"],
                                 i1=i1((enriched.get(t["ref"]) or {}).get("platforms"))) for t in tags]}
            labels = sorted({s for s in (source_label(t["armv6_digest"]) for t in tags) if s})
            rec["source_labels"] = labels
            gr = next((g for g in map(github_repo, labels) if g), None)
            rec["github"] = gr
            texts = {}
            if registry == "registry-1.docker.io":
                hd = hub_description(repo)
                texts["hub"] = ((hd or {}).get("description", "") + "\n" + (hd or {}).get("full_description", "")).strip()
            if gr:
                meta = gh(f"repos/{gr}")
                if meta:
                    m = json.loads(meta)
                    rec["github_meta"] = {k: m.get(k) for k in ("full_name", "archived", "fork", "stargazers_count",
                                                                "pushed_at", "default_branch")}
                    # From record 92 on: use the canonical name (the label may name a renamed
                    # repository; search does not follow renames, the other endpoints do).
                    gr = m.get("full_name") or gr
                    readme = gh(f"repos/{gr}/readme", accept="application/vnd.github.raw")
                    texts["readme"] = readme or ""
                    rec["i3"] = i3(gr)
                    rec["i4"] = i4(gr)
                else:
                    rec["github_meta"] = None
                    rec["i3"] = {"class": "no source", "note": "source label points to a repository not found"}
            else:
                rec["i3"] = {"class": "no source"}
            cls, found = i2_class(texts)
            rec["i2"] = {"class": cls, "sources": {k: len(v) for k, v in texts.items()}, "matches": found[:50],
                         "match_count": len(found)}
            out.write(json.dumps(rec) + "\n")
            out.flush()
            if n % 25 == 0:
                print(f"  {n}/{len(keys)} {utc()}", flush=True)
    cfg["finished_utc"] = utc()
    json.dump(cfg, open(cfgp, "w"), indent=1)
    print("done", flush=True)


if __name__ == "__main__":
    import urllib.parse  # noqa: F401
    main()
