"""Build the candidate list and the frozen sample.

Step 1, collect: gather candidate repositories from public listings.
    python3 -E -s -m armv6scan.candidates collect
  writes data/candidates.csv (every repository seen, with where it came from).

Step 2, select: check which candidates publish linux/arm/v6, choose the tags
to scan, and record their digests.
    python3 -E -s -m armv6scan.candidates select
  writes data/sample.csv (the frozen sample) and data/sample.txt (scanner input).

Sources (each row records which ones found it):
  official    every Docker Official Image
  hub-search  Docker Hub search sorted by pull count, for each query in QUERIES
  hub-ns      every repository of a namespace that shows up at least twice in search
  quay        Quay.io public repositories sorted by popularity

Only read-only public APIs are used. A Docker Hub login (see creds.py) lets
search go deeper than 200 results per query.
"""

import argparse
import csv
import datetime as dt
import gzip
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

from . import creds as _creds
from .registry import USER_AGENT, Registry, log

HUB = "https://hub.docker.com"
QUERIES = [
    "", "python", "node", "golang", "rust", "java", "php", "ruby", "dotnet",
    "raspberry", "raspberrypi", "rpi", "pi", "arm", "armhf", "armv6", "arm32v6",
    "alpine", "debian", "busybox", "base", "builder",
    "home", "homeassistant", "homebridge", "iot", "mqtt", "zigbee", "esphome", "nodered",
    "dns", "adblock", "pihole", "adguard", "dhcp", "ddns", "cloudflare",
    "vpn", "wireguard", "openvpn", "tailscale", "proxy", "reverse-proxy", "nginx", "caddy", "traefik",
    "web", "server", "api", "dashboard", "startpage",
    "media", "plex", "jellyfin", "emby", "music", "audio", "airplay", "spotify", "squeezebox",
    "download", "torrent", "usenet", "sonarr", "radarr",
    "backup", "sync", "syncthing", "nextcloud", "storage", "file", "samba", "nas", "ftp",
    "photo", "camera", "nvr", "frigate", "octoprint", "printer",
    "monitoring", "metrics", "exporter", "prometheus", "grafana", "telegraf", "influxdb",
    "logging", "uptime", "speedtest", "netdata", "ping",
    "database", "postgres", "mysql", "mariadb", "mongo", "sqlite", "redis", "cache", "queue",
    "git", "gitea", "ci", "runner", "jenkins", "drone",
    "automation", "bot", "discord", "telegram", "notification", "ntfy", "gotify",
    "security", "password", "vault", "auth", "ldap", "certbot", "letsencrypt", "acme", "ssh",
    "mail", "smtp", "chat", "matrix", "notes", "wiki", "rss", "bookmarks",
    "weather", "sensor", "bluetooth", "unifi", "router",
    "docker", "watchtower", "portainer", "kubernetes", "k3s", "helm", "operator",
    "ai", "llm", "ollama",
]
SEARCH_PAGE = 100


# ---------------------------------------------------------------- Docker Hub web API

class Hub:
    SEARCH_PAUSE = 3.0  # seconds between search calls; search has a stricter limit

    def __init__(self, raw_dir):
        self.jwt = None
        c = _creds.dockerhub()
        if c:
            self.jwt = _creds.hub_jwt(c, USER_AGENT)
            log("Docker Hub: logged in")
        else:
            log("Docker Hub: anonymous")
        path = os.path.join(raw_dir, "hub-responses.jsonl.gz")
        # Reuse saved responses so an interrupted run resumes without refetching.
        self.saved = {}
        if os.path.exists(path):
            try:
                with gzip.open(path, "rt") as f:
                    for line in f:
                        rec = json.loads(line)
                        if "_error" not in rec["body"]:
                            self.saved[rec["url"]] = rec["body"]
            except (EOFError, OSError, json.JSONDecodeError):
                pass  # a truncated last record from an interrupted run
            log(f"reusing {len(self.saved)} saved responses")
        self.raw = gzip.open(path, "at")
        self.last_search = 0.0

    def get(self, url):
        if url in self.saved:
            return self.saved[url]
        if "/search/" in url:
            wait = self.last_search + self.SEARCH_PAUSE - time.time()
            if wait > 0:
                time.sleep(wait)
            self.last_search = time.time()
        backoff = 60
        for attempt in range(40):
            headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
            if self.jwt:
                headers["Authorization"] = "Bearer " + self.jwt
            try:
                resp = urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=60)
                body = json.load(resp)
                rem = resp.headers.get("x-ratelimit-remaining")
                if rem is not None and int(rem) < 3:
                    reset = int(resp.headers.get("x-ratelimit-reset", time.time() + 60))
                    time.sleep(max(1, reset - time.time()) + 1)
                self.raw.write(json.dumps({"url": url, "body": body}) + "\n")
                self.raw.flush()
                self.saved[url] = body
                return body
            except urllib.error.HTTPError as e:
                if e.code == 429:
                    reset = e.headers.get("x-ratelimit-reset")
                    if reset:
                        wait = max(5, int(reset) - time.time()) + 1
                    else:
                        wait, backoff = backoff, min(backoff * 2, 900)
                    log(f"  hub API rate limited, waiting {wait:.0f}s")
                    time.sleep(wait)
                    continue
                if e.code == 401 and self.jwt:
                    self.jwt = _creds.hub_jwt(_creds.dockerhub(), USER_AGENT)  # token expired
                    continue
                if e.code in (500, 502, 503, 504):
                    time.sleep(min(2 ** attempt, 300))
                    continue
                if e.code in (400, 403, 404):
                    try:
                        return {"_error": e.code, **json.load(e)}
                    except Exception:
                        return {"_error": e.code}
                raise
            except (urllib.error.URLError, TimeoutError, ConnectionError):
                time.sleep(min(2 ** attempt, 300))
        raise RuntimeError(f"giving up on {url}")

    def official(self):
        url = f"{HUB}/v2/repositories/library/?page_size=100"
        while url:
            d = self.get(url)
            for r in d.get("results", []):
                yield r
            url = d.get("next")

    def search(self, query, depth=1000):
        start = 0
        while start < depth:
            q = urllib.parse.urlencode({"query": query, "from": start, "size": SEARCH_PAGE,
                                        "sort": "pull_count", "order": "desc", "type": "image"})
            d = self.get(f"{HUB}/api/search/v3/catalog/search?{q}")
            res = d.get("results") or []
            for r in res:
                yield r
            if len(res) < SEARCH_PAGE or "_error" in d:
                return
            start += SEARCH_PAGE

    def namespace(self, ns, limit=1000):
        url = f"{HUB}/v2/repositories/{ns}/?page_size=100&ordering=-pull_count"
        n = 0
        while url and n < limit:
            d = self.get(url)
            for r in d.get("results", []):
                n += 1
                yield r
            url = d.get("next")

    def tags(self, ns, name, page_size=100):
        return self.get(f"{HUB}/v2/namespaces/{ns}/repositories/{name}/tags?page_size={page_size}&ordering=last_updated")

    def tag(self, ns, name, tag):
        return self.get(f"{HUB}/v2/namespaces/{ns}/repositories/{name}/tags/{urllib.parse.quote(tag)}")

    def repo(self, ns, name):
        return self.get(f"{HUB}/v2/namespaces/{ns}/repositories/{name}")


def quay_popular(limit=1000):
    url = "https://quay.io/api/v1/repository?public=true&popularity=true"
    n = 0
    while url and n < limit:
        d = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": USER_AGENT}),
                                             timeout=60))
        for r in d.get("repositories", []):
            n += 1
            yield r
        nxt = d.get("next_page")
        url = (f"https://quay.io/api/v1/repository?public=true&popularity=true&next_page={nxt}" if nxt else None)


# ---------------------------------------------------------------- collect

PULL_BUCKET = re.compile(r"^(\d+(?:\.\d+)?)([KMB]?)\+?$")


def bucket_to_int(v):
    """Docker Hub search shows pulls as "995", "1.1K", "10K+", "1M+", or "1B+"."""
    if isinstance(v, int):
        return v
    m = PULL_BUCKET.match(str(v or "").strip())
    if not m:
        return None
    return int(float(m.group(1)) * {"": 1, "K": 1e3, "M": 1e6, "B": 1e9}[m.group(2)])


def collect(args):
    os.makedirs(args.raw, exist_ok=True)
    hub = Hub(args.raw)
    cands = {}

    def add(key, source, **kw):
        c = cands.setdefault(key, {"repo": key, "sources": set(), "queries": set()})
        c["sources"].add(source)
        for k, v in kw.items():
            if k == "query":
                c["queries"].add(v)
            elif v is not None and c.get(k) is None:
                c[k] = v

    log("official images")
    for r in hub.official():
        add("docker.io/library/" + r["name"], "official", pull_count=r.get("pull_count"),
            stars=r.get("star_count"))

    ns_hits = {}
    for i, q in enumerate(args.queries or QUERIES, 1):
        n = 0
        for r in hub.search(q, args.search_depth):
            rp = (r.get("rate_plans") or [{}])[0]
            repo = (rp.get("repositories") or [{}])[0]
            ns = repo.get("namespace") or r.get("publisher", {}).get("name")
            name = repo.get("name") or r.get("name")
            if not ns or not name:
                continue
            archs = {a["name"] for a in rp.get("architectures", [])}
            add(f"docker.io/{ns}/{name}", "hub-search", query=q,
                pull_bucket=repo.get("pull_count"), stars=r.get("star_count"),
                search_arm="arm" in archs if archs else None)
            ns_hits[ns] = ns_hits.get(ns, 0) + 1
            n += 1
        log(f"search {i}/{len(args.queries or QUERIES)} {q!r}: {n}")

    namespaces = sorted(ns for ns, k in ns_hits.items() if k >= 2 and ns != "library")
    log(f"listing {len(namespaces)} namespaces")
    for ns in namespaces:
        for r in hub.namespace(ns, args.ns_limit):
            add(f"docker.io/{ns}/{r['name']}", "hub-ns", pull_count=r.get("pull_count"),
                stars=r.get("star_count"))

    if not args.no_quay:
        log("quay")
        for r in quay_popular(args.quay_limit):
            add(f"quay.io/{r['namespace']}/{r['name']}", "quay", stars=r.get("popularity"))

    rows = sorted(cands.values(), key=lambda c: -(c.get("pull_count") or bucket_to_int(c.get("pull_bucket")) or 0))
    with open(args.candidates, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["repo", "sources", "queries", "pull_count", "pull_bucket", "stars", "search_arm"])
        for c in rows:
            w.writerow([c["repo"], " ".join(sorted(c["sources"])), " ".join(sorted(repr(q) for q in c["queries"])),
                        c.get("pull_count"), c.get("pull_bucket"), c.get("stars"), c.get("search_arm")])
    log(f"wrote {args.candidates}: {len(rows)} candidates")


# ---------------------------------------------------------------- select

STABLE = re.compile(r"^v?\d+(\.\d+){1,3}$")


def has_v6(images):
    return any(i.get("os") == "linux" and i.get("architecture") == "arm" and i.get("variant") == "v6"
               for i in images or [])


def _semver_key(name):
    return tuple(int(x) for x in name.lstrip("v").split("."))


STABLE_ALPINE = re.compile(r"^v?\d+(\.\d+){1,3}-alpine$")


def pick_tags(tag_list):
    """Choose up to three tags to scan, each with arm/v6:

    latest   the "latest" tag
    release  the newest stable version tag (1.2 or v1.2.3 style)
    alpine   the "alpine" tag, or the newest stable "-alpine" tag. Many official
             images only build arm/v6 on Alpine, so this keeps them in the sample.
    """
    by_name = {t["name"]: t for t in tag_list}
    latest = by_name.get("latest")
    stable = [t for t in tag_list if STABLE.match(t["name"]) and has_v6(t.get("images"))]
    release = max(stable, key=lambda t: _semver_key(t["name"]), default=None)
    alpine = by_name.get("alpine")
    if not (alpine and has_v6(alpine.get("images"))):
        st_alp = [t for t in tag_list if STABLE_ALPINE.match(t["name"]) and has_v6(t.get("images"))]
        alpine = max(st_alp, key=lambda t: _semver_key(t["name"][: -len("-alpine")]), default=None)
    return latest, release, alpine


def select(args):
    os.makedirs(args.raw, exist_ok=True)
    hub = Hub(args.raw)
    cands, seen = [], set()
    for path in [args.candidates] + [p for p in args.extra_candidates if os.path.exists(p)]:
        with open(path) as f:
            for c in csv.DictReader(f):
                if c["repo"] not in seen:
                    seen.add(c["repo"])
                    cands.append(c)
    done = {}
    if os.path.exists(args.sample) and not args.restart:
        with open(args.sample) as f:
            for r in csv.DictReader(f):
                done.setdefault(r["repo"], []).append(r)
    checked_path = args.sample + ".checked"
    checked = set()
    if os.path.exists(checked_path) and not args.restart:
        checked = set(open(checked_path).read().split())
    out_new = not os.path.exists(args.sample) or args.restart
    fields = ["repo", "ref", "tag_role", "tag", "index_digest", "tag_last_updated", "pull_count",
              "stars", "sources", "frozen_at"]
    sf = open(args.sample, "w" if out_new else "a", newline="")
    w = csv.DictWriter(sf, fields)
    if out_new:
        w.writeheader()
    ck = open(checked_path, "w" if out_new else "a")
    frozen = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    todo = [c for c in cands if c["repo"] not in checked]
    if args.limit:
        todo = todo[: args.limit]
    log(f"{len(todo)} candidates to check ({len(checked)} already done)")
    found = 0
    for i, c in enumerate(todo, 1):
        repo = c["repo"]
        rows = []
        pulls = int(c["pull_count"]) if c.get("pull_count") else bucket_to_int(c.get("pull_bucket"))
        if repo.startswith("docker.io/") and pulls is not None and pulls < args.min_pulls:
            pass  # below the popularity cutoff
        elif c.get("search_arm") == "False":
            pass  # Docker Hub search says no ARM image at all
        elif repo.startswith("docker.io/"):
            ns, name = repo[len("docker.io/"):].split("/", 1)
            tl = hub.tags(ns, name)
            tags = tl.get("results") or []
            latest, release, alpine = pick_tags(tags)
            if latest is None:
                t = hub.tag(ns, name, "latest")
                latest = t if "_error" not in t else None
            pc = c.get("pull_count")
            if not pc and (has_v6((latest or {}).get("images")) or release or alpine):
                pc = hub.repo(ns, name).get("pull_count")
            for role, t in (("latest", latest), ("release", release), ("alpine", alpine)):
                if t and has_v6(t.get("images")):
                    rows.append({"tag_role": role, "tag": t["name"], "index_digest": t.get("digest"),
                                 "tag_last_updated": t.get("last_updated"), "pull_count": pc})
        elif repo.startswith(("quay.io/", "ghcr.io/")):
            rows = registry_rows(repo)
        # Same digest under several roles: keep one row and list all its roles.
        merged = {}
        for r in rows:
            key = r["index_digest"] or r["tag"]
            if key in merged:
                merged[key]["tag_role"] += "+" + r["tag_role"]
            else:
                merged[key] = r
        rows = list(merged.values())
        short = repo.replace("docker.io/library/", "").replace("docker.io/", "")
        for r in rows:
            r.update(repo=repo, ref=f"{short}:{r['tag']}", stars=c.get("stars"),
                     sources=c.get("sources"), frozen_at=frozen)
            w.writerow(r)
        found += bool(rows)
        ck.write(repo + "\n")
        if i % 50 == 0:
            sf.flush()
            ck.flush()
            log(f"  checked {i}/{len(todo)}, {found} with arm/v6 so far")
    sf.close()
    ck.close()
    with open(args.sample) as f:
        refs = [r["ref"] + ("@" + r["index_digest"] if r["index_digest"] else "") for r in csv.DictReader(f)]
    with open(args.sample_txt, "w") as f:
        f.write(f"# Frozen sample, generated {frozen} from {args.sample}\n")
        f.writelines(r + "\n" for r in refs)
    log(f"done: {found} new repositories with arm/v6; {len(refs)} refs in {args.sample_txt}")


def registry_rows(repo):
    """Pick tags for a non-Docker Hub repository (GHCR, Quay) via the registry API."""
    host, path = repo.split("/", 1)
    reg = Registry(host, path)
    try:
        names = reg.tags()
    except Exception:
        return []
    rows = []
    stable = sorted((n for n in names if STABLE.match(n)), key=_semver_key, reverse=True)[:3]
    alpine = ["alpine"] if "alpine" in names else sorted(
        (n for n in names if STABLE_ALPINE.match(n)), key=lambda n: _semver_key(n[:-7]), reverse=True)[:2]
    plan = [("latest", ["latest"]), ("release", stable), ("alpine", alpine)]
    for role, tags in plan:
        for tag in tags:
            if tag not in names:
                continue
            try:
                idx, digest = reg.get_manifest(tag)
            except Exception:
                continue
            if has_v6(m.get("platform") for m in idx.get("manifests", [])):
                rows.append({"tag_role": role, "tag": tag, "index_digest": digest, "tag_last_updated": None,
                             "pull_count": None})
                break
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", choices=["collect", "select"])
    ap.add_argument("--candidates", default="data/candidates.csv")
    ap.add_argument("--extra-candidates", nargs="*", default=["data/candidates-github.csv"],
                    help="select: more candidate files to merge (default: the GitHub list, if present)")
    ap.add_argument("--sample", default="data/sample.csv")
    ap.add_argument("--sample-txt", default="data/sample.txt")
    ap.add_argument("--raw", default="data/raw", help="where raw API responses are kept (gzip JSONL)")
    ap.add_argument("--queries", nargs="*", help="override the search query list")
    ap.add_argument("--search-depth", type=int, default=1000, help="max results read per search query")
    ap.add_argument("--ns-limit", type=int, default=300, help="max repositories listed per namespace")
    ap.add_argument("--quay-limit", type=int, default=1000)
    ap.add_argument("--no-quay", action="store_true")
    ap.add_argument("--min-pulls", type=int, default=100_000,
                    help="select: skip Docker Hub repositories with fewer pulls (default 100000)")
    ap.add_argument("--limit", type=int, help="select: only check this many candidates (for testing)")
    ap.add_argument("--restart", action="store_true", help="select: start over instead of resuming")
    a = ap.parse_args(argv)
    (collect if a.step == "collect" else select)(a)


if __name__ == "__main__":
    sys.exit(main())
