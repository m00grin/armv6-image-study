"""Freeze a tier of the sample: apply the tier's cutoff and pin every row to a digest.

    python3 -E -s -m armv6scan.freeze --tier 1 --min-pulls 100000

Reads data/sample.csv (every arm/v6 tag the select step found). Writes:

  data/tier1-sample.csv   rows in the tier, each with an index digest
  data/tier1-sample.txt   scanner input: one ref@digest per line
  data/tier1-reserve.csv  Docker Hub rows below the cutoff, kept for later tiers

GitHub-sourced rows use the star cutoff applied when they were collected, since
GHCR has no pull counts. Quay rows have no pull counts and are kept. Rows the
select step found without a digest are resolved with a registry HEAD request,
which does not count against Docker Hub's pull limit.
"""

import argparse
import csv
import datetime as dt
import sys

from .registry import Registry, log, parse_ref


def resolve_digest(ref):
    host, repo, tag = parse_ref(ref)
    digest, _ = Registry(host, repo).head_manifest(tag)
    return digest


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tier", required=True)
    ap.add_argument("--min-pulls", type=int, required=True)
    ap.add_argument("--sample", default="data/sample.csv")
    a = ap.parse_args(argv)

    with open(a.sample) as f:
        rows = list(csv.DictReader(f))
    fields = list(rows[0].keys()) + ["digest_source", "tier"]
    keep, reserve, resolved, failed = [], [], 0, []
    for r in rows:
        pulls = int(r["pull_count"]) if r.get("pull_count") else None
        from_github = "github" in (r.get("sources") or "").split()
        if r["repo"].startswith("docker.io/") and not from_github and pulls is not None and pulls < a.min_pulls:
            reserve.append(dict(r, digest_source="", tier=""))
            continue
        src = "select"
        if not r.get("index_digest"):
            try:
                r["index_digest"] = resolve_digest(r["ref"])
                src = "head"
                resolved += 1
            except Exception as e:
                failed.append((r["ref"], f"{type(e).__name__}: {e}"))
                continue
        keep.append(dict(r, digest_source=src, tier=a.tier))

    frozen = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    base = f"data/tier{a.tier}"
    for path, data in ((f"{base}-sample.csv", keep), (f"{base}-reserve.csv", reserve)):
        with open(path, "w", newline="") as f:
            w = csv.DictWriter(f, fields)
            w.writeheader()
            w.writerows(data)
    with open(f"{base}-sample.txt", "w") as f:
        f.write(f"# Tier {a.tier} sample, frozen {frozen}, cutoff {a.min_pulls} pulls; ref@digest\n")
        f.writelines(f"{r['ref']}@{r['index_digest']}\n" for r in keep)
    log(f"tier {a.tier}: {len(keep)} rows kept ({resolved} digests resolved by HEAD), "
        f"{len(reserve)} to reserve, {len(failed)} failed")
    for ref, err in failed:
        log(f"  failed: {ref}: {err}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
