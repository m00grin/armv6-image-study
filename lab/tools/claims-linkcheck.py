#!/usr/bin/env python3
"""T12: check that every source a coder will open resolves (after amendment 1.12.2).

    python3 -E -s lab/tools/claims-linkcheck.py --out lab/claims

For every fetch.jsonl record: the Docker Hub API URL (hub), and the README pinned
to its commit on raw.githubusercontent.com (readme), each fetched once; the
status and, for READMEs, whether the bytes hash to the recorded SHA-256
("exact", or "line-endings" when equal after CRLF -> LF, which is how the
fetch tools stored them). Docker Hub requests are paced; 429 is retried.
Writes links-1.12.2.jsonl.
"""
import argparse, datetime as dt, hashlib, json, os, time, urllib.error, urllib.request

def get(url):
    for i in range(6):
        st, body = get1(url)
        if st != 429:
            return st, body
        time.sleep(30 * (i + 1))
    return st, body

def get1(url):
    if "hub.docker.com" in url:
        time.sleep(1.5)
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "armv6-image-study"}), timeout=60) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, b""
    except (urllib.error.URLError, TimeoutError) as e:
        return str(e), b""

ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True); a = ap.parse_args()
out = open(os.path.join(a.out, "links-1.12.2.jsonl"), "w")
for l in open(os.path.join(a.out, "fetch.jsonl")):
    r = json.loads(l)
    rec = {"id": r["id"], "source": r["source"]}
    if r["source"] == "hub":
        rec["url"] = r["url"]
        rec["status"], _ = get(r["url"])
    elif r.get("commit") and r.get("path"):
        repo = r["url"].split("github.com/")[1].split("/blob/")[0]
        rec["url"] = f"https://raw.githubusercontent.com/{repo}/{r['commit']}/{r['path']}"
        rec["status"], body = get(rec["url"])
        h = r.get("sha256")
        rec["sha256_match"] = ("exact" if hashlib.sha256(body).hexdigest() == h else
                               "line-endings" if hashlib.sha256(body.replace(b"\r\n", b"\n")).hexdigest() == h else False)
    else:
        rec.update(url=r.get("url"), status="no readme recorded")
    rec["checked_utc"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    out.write(json.dumps(rec) + "\n"); out.flush()
