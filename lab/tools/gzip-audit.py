#!/usr/bin/env python3
"""Count gzip members in every layer of the tier 1 sample (scanner 0.2.0 read only the first).

    python3 -E -s lab/tools/gzip-audit.py --out lab/audit/tier1-gzip-members.jsonl [--workers 8]

Python's tarfile stream mode ("r|gz"), which scanner 0.2.0 used, stops after the
first gzip member. A layer made of several members (valid gzip) was then read only
in part: with an error if the cut fell inside a file, silently if it fell on a
file boundary. This reads every unique layer of every tier 1 result once, verifies
its SHA-256 against the digest, and records how many gzip members it has. Layers
with more than one member must be rescanned. Blob downloads do not count against
Docker Hub's pull limit. Resumable: digests already in --out are skipped.
"""

import argparse
import concurrent.futures as cf
import glob
import gzip
import hashlib
import json
import os
import sys
import threading
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from armv6scan.registry import Registry  # noqa: E402


def layers():
    seen = {}
    for p in sorted(glob.glob(os.path.join(ROOT, "results", "tier1", "*.json"))):
        d = json.load(open(p))
        if not d.get("armv6_digest"):
            continue
        m = None
        for cdir in ("cache", "cache-nonhub"):
            mp = os.path.join(ROOT, cdir, "manifests", d["armv6_digest"].replace(":", "_") + ".json.gz")
            if os.path.exists(mp):
                m = json.load(gzip.open(mp))
                break
        if m is None:
            continue
        for lay in m["layers"]:
            seen.setdefault(lay["digest"], {"digest": lay["digest"], "size": lay.get("size"),
                                            "media_type": lay.get("mediaType"), "registry": d["registry"],
                                            "repository": d["repository"], "refs": []})["refs"].append(d["ref"])
    return seen


def audit(lay):
    reg = Registry(lay["registry"], lay["repository"], min_remaining=0)
    resp = reg.open_blob(lay["digest"])
    h, members, out_bytes, n = hashlib.sha256(), 0, 0, 0
    d, between = None, True
    head = None
    while True:
        chunk = resp.read(1 << 20)
        if not chunk:
            break
        h.update(chunk)
        n += len(chunk)
        if head is None:
            head = chunk[:4]
        if head[:2] != b"\x1f\x8b":
            continue  # zstd (the zstd tool reads all frames) or plain tar: count bytes only
        while chunk:
            if between:
                chunk = chunk.lstrip(b"\0")
                if not chunk:
                    break
                d, between = zlib.decompressobj(16 + zlib.MAX_WBITS), False
                members += 1
            out_bytes += len(d.decompress(chunk))
            if d.eof:
                chunk, between = d.unused_data, True
            else:
                chunk = b""
    ok = "sha256:" + h.hexdigest() == lay["digest"]
    return {"digest": lay["digest"], "size": n, "digest_ok": ok, "media_type": lay["media_type"],
            "gzip": bool(head and head[:2] == b"\x1f\x8b"), "gzip_members": members,
            "ended_inside_member": bool(d is not None and not between), "uncompressed_bytes": out_bytes,
            "refs": lay["refs"]}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    done = set()
    if os.path.exists(a.out):
        done = {json.loads(l)["digest"] for l in open(a.out) if l.strip()}
    todo = [v for k, v in layers().items() if k not in done]
    print(f"{len(done)} done, {len(todo)} to audit, {sum(v['size'] or 0 for v in todo) / 2**30:.1f} GiB", flush=True)
    lock = threading.Lock()
    multi = failed = 0
    with open(a.out, "a") as out, cf.ThreadPoolExecutor(a.workers) as ex:
        futs = {ex.submit(audit, v): v for v in todo}
        for i, f in enumerate(cf.as_completed(futs), 1):
            try:
                rec = f.result()
            except Exception as e:  # noqa: BLE001  (record; rerun picks it up again)
                failed += 1
                print(f"FAILED {futs[f]['digest'][:19]}: {e!r}", flush=True)
                continue
            multi += rec["gzip_members"] > 1
            with lock:
                out.write(json.dumps(rec) + "\n")
                out.flush()
            if i % 250 == 0 or rec["gzip_members"] > 1 or not rec["digest_ok"]:
                print(f"{i}/{len(todo)} multi-member so far {multi}; {rec['digest'][:19]} members="
                      f"{rec['gzip_members']} digest_ok={rec['digest_ok']}", flush=True)
    print(f"done: {len(todo) - failed} audited, {multi} with more than one gzip member, {failed} failed", flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
