"""Mirror coverage check (protocol 1.6, section 4): does a mirror serve the same index
digest as Docker Hub for a seeded random sample of tier 1 tags?

    python3 -E -s lab/tools/mirror-check.py
"""
import csv, json, glob, random, sys, urllib.error
import os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from armv6scan.registry import Registry
res = {}
for p in glob.glob(os.path.join(ROOT, "results", "tier1", "*.json")):
    d = json.load(open(p))
    if d.get("registry") == "registry-1.docker.io" and d.get("armv6_digest"):
        res[d["ref"]] = d
refs = sorted(res)
random.seed(20261117)
pick = random.sample(refs, 60)
off = [r for r in refs if "/" not in r.split("@")[0].split(":")[0]][:20]  # official images
out = {"mirror.gcr.io": [0, 0, 0], "public.ecr.aws": [0, 0, 0]}
for ref in pick + off:
    d = res[ref]
    repo = d["repository"]
    for host in out:
        r_repo = repo if host == "mirror.gcr.io" else ("docker/" + repo if repo.startswith("library/") else None)
        if r_repo is None:
            continue
        out[host][0] += 1
        try:
            dig, _ = Registry(host, r_repo, min_remaining=0).head_manifest(d["index_digest"])
            out[host][1] += dig == d["index_digest"]
        except urllib.error.HTTPError as e:
            out[host][2] += 1
        except Exception as e:
            out[host][2] += 1
print("sampled", len(pick), "random +", len(off), "official")
for h, (n, ok, miss) in out.items():
    print(f"{h}: asked {n}, same index digest {ok}, missing/error {miss}")
