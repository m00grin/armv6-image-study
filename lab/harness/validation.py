#!/usr/bin/env python3
"""T11 (protocol 1.11): draw the Zero W validation set from T7's records.

    python3 -E -s lab/harness/validation.py select --out lab/validation/t11-list.json

Groups (proposals/validation-1.11.md section 2), from T7 run 2026-11-17-sweep-1
and the enriched scan records:
  G1 SIGILL in all 5 P2 runs, none on P1, not mislabeled: 30, stratified by the
     origin of the image's incompatible runnable files (one origin, or "mixed
     origins"), largest-remainder proportional, at least 3 per stratum that has 3
     or more images
  G2 flagged, same outcome set on P1 and P2, no SIGILL: 10
  G3 T7 clean controls: 20
  G4 P1 and P2 differ, no SIGILL: all
  G5 wrong-arch class mislabeled: 3
Each arm/v6 manifest digest enters once (the alphabetically first name), since
the same image under several names is one test, not several. Seed 20261118;
images over 300 MiB compressed are skipped (recorded) and the next
one drawn. For G1, G2, and G4 a T2 command is written when a flagged file can be
loaded in one line: a Python extension module (import by its dotted name, with
the interpreter of the environment it sits in) or a program in a bin directory
(`--version`). The prediction for each image is its T7 P2 outcome; for G5,
"exec format error".
"""

import argparse
import collections
import glob
import json
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.dirname(HERE)
ROOT = os.path.dirname(LAB)
SEED = 20261118
EXT_SEED = 20261120  # protocol 1.17
MAX_MIB = 300
SIZES = {"G1": 30, "G2": 10, "G3": 20, "G5": 3}
BIN_DIRS = ("/bin/", "/sbin/", "/usr/bin/", "/usr/sbin/", "/usr/local/bin/", "/usr/local/sbin/")
SITE_RE = re.compile(r"^(?P<prefix>.*)/lib/(?P<py>python3(?:\.\d+)?)/(?:site|dist)-packages/(?P<mod>.+)$")


def counts_file(f):
    return f.get("elf_type") in ("exec", "dyn") and "/firmware/" not in f["path"]


def t2_command(d):
    bad = sorted((f for f in d["files"] if f["verdict"] == "incompatible" and counts_file(f)), key=lambda f: f["path"])
    for f in bad:
        m = SITE_RE.match(f["path"])
        if m and f["path"].endswith(".so"):
            mod = m.group("mod")[:-3]
            parts = mod.split("/")
            parts[-1] = parts[-1].split(".")[0]
            if all(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", p) for p in parts):
                prefix = m.group("prefix") or "/usr"
                interp = "/usr/bin/python3" if prefix == "/usr" else f"{prefix}/bin/python3"
                return {"file": f["path"], "argv": [interp, "-c", "import " + ".".join(parts)], "kind": "import"}
    for f in bad:
        if f["path"].startswith(BIN_DIRS) and f["path"].count("/") <= 4:
            return {"file": f["path"], "argv": [f["path"], "--version"], "kind": "version"}
    return None


def origin(d):
    o = {f.get("origin") for f in d["files"] if f["verdict"] == "incompatible" and counts_file(f)}
    return next(iter(o)) if len(o) == 1 else "mixed origins"


def largest_remainder(counts, total, floor=3):
    alloc = {k: (floor if n >= floor else n) for k, n in counts.items()}
    left = total - sum(alloc.values())
    rest = {k: n - alloc[k] for k, n in counts.items()}
    pool = sum(rest.values())
    quotas = {k: left * r / pool for k, r in rest.items()} if pool else {k: 0 for k in rest}
    for k in alloc:
        alloc[k] += int(quotas[k])
    short = total - sum(alloc.values())
    for k in sorted(quotas, key=lambda k: (-(quotas[k] - int(quotas[k])), k))[:short]:
        alloc[k] += 1
    return alloc


def select(a):
    enr = {}
    for p in glob.glob(os.path.join(ROOT, "results", "tier1-enriched", "*.json")):
        d = json.load(open(p))
        enr[d["ref"]] = d
    by = collections.defaultdict(lambda: {"P1": [], "P2": []})
    role = {}
    for ln in open(os.path.join(LAB, "runs", "2026-11-17-sweep-1", "runs.jsonl")):
        r = json.loads(ln)
        by[r["ref"]][r["platform"]].append(r["outcome"])
        role[r["ref"]] = r["role"]
    groups = collections.defaultdict(list)
    seen_digest = set()
    for ref, v in sorted(by.items()):
        if role[ref].startswith("calibration") or ref not in enr:
            continue
        # One entry per arm/v6 image: the same digest under several names is one test.
        if enr[ref]["armv6_digest"] in seen_digest:
            continue
        seen_digest.add(enr[ref]["armv6_digest"])
        d = enr[ref]
        if d["wrong_arch_class"] == "mislabeled":
            g = "G5"
        elif all(o == "crash-sigill" for o in v["P2"]) and "crash-sigill" not in v["P1"]:
            g = "G1"
        elif role[ref] == "clean-control":
            g = "G3"
        elif "crash-sigill" in v["P1"] + v["P2"]:
            continue
        elif set(v["P1"]) != set(v["P2"]):
            g = "G4"
        else:
            g = "G2"
        groups[g].append(ref)
    rnd = random.Random(SEED)
    chosen, skipped = [], []

    def draw(pool, k, g, stratum=None):
        pool = sorted(pool)
        rnd.shuffle(pool)
        got = 0
        for ref in pool:
            if got == k:
                break
            mib = (enr[ref].get("compressed_bytes") or 0) / 2**20
            if mib > MAX_MIB:
                skipped.append({"group": g, "ref": ref, "mib": round(mib, 1)})
                continue
            chosen.append((g, stratum, ref))
            got += 1

    strata = collections.defaultdict(list)
    for ref in groups["G1"]:
        strata[origin(enr[ref])].append(ref)
    alloc = largest_remainder({k: len(v) for k, v in strata.items()}, SIZES["G1"])
    for s in sorted(strata):
        draw(strata[s], alloc[s], "G1", s)
    for g in ("G2", "G3", "G5"):
        draw(groups[g], SIZES[g], g)
    draw(groups["G4"], len(groups["G4"]), "G4")
    rows = []
    for g, s, ref in chosen:
        d, v = enr[ref], by[ref]
        rows.append({"group": g, "stratum": s, "ref": ref, "registry": d["registry"], "repository": d["repository"],
                     "armv6_digest": d["armv6_digest"], "status_v2": d["status_v2"],
                     "compressed_mib": round((d.get("compressed_bytes") or 0) / 2**20, 1),
                     "t7_p1": v["P1"], "t7_p2": v["P2"],
                     "expected_p4": "exec format error" if g == "G5" else collections.Counter(v["P2"]).most_common(1)[0][0],
                     "t2": t2_command(d) if g in ("G1", "G2", "G4") else None})
    out = {"protocol_version": "1.11", "seed": SEED, "max_mib": MAX_MIB, "group_sizes_in_t7": {g: len(v) for g, v in sorted(groups.items())},
           "g1_strata_in_t7": {k: len(v) for k, v in sorted(strata.items())}, "g1_allocation": dict(sorted(alloc.items())),
           "skipped_over_size": skipped, "images": rows}
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    json.dump(out, open(a.out, "w"), indent=1)
    tot = sum(r["compressed_mib"] for r in rows)
    print(f"{len(rows)} images, {tot:,.0f} MiB compressed; groups {collections.Counter(r['group'] for r in rows)}; "
          f"G1 allocation {alloc}; skipped {len(skipped)}; T2 commands {sum(bool(r['t2']) for r in rows)}")


def extend(a):
    """Protocol 1.17: 30 flagged images with a T2 command (A) and 30 clean controls (B), none in T11."""
    enr = {}
    for p in glob.glob(os.path.join(ROOT, "results", "tier1-enriched", "*.json")):
        d = json.load(open(p))
        enr[d["ref"]] = d
    by = collections.defaultdict(lambda: {"P1": [], "P2": []})
    role = {}
    for ln in open(os.path.join(LAB, "runs", "2026-11-17-sweep-1", "runs.jsonl")):
        r = json.loads(ln)
        by[r["ref"]][r["platform"]].append(r["outcome"])
        role[r["ref"]] = r["role"]
    used = {x["armv6_digest"] for x in json.load(open(os.path.join(LAB, "validation", "t11-list.json")))["images"]}
    pools = {"A": [], "B": [], "flagged without T2": []}
    seen = set()
    for ref, v in sorted(by.items()):
        if role[ref].startswith("calibration") or ref not in enr:
            continue
        d = enr[ref]
        if d["armv6_digest"] in used or d["armv6_digest"] in seen:
            continue
        seen.add(d["armv6_digest"])
        if d["wrong_arch_class"] == "mislabeled":
            continue
        if role[ref] == "clean-control":
            pools["B"].append(ref)
        elif t2_command(d):
            pools["A"].append(ref)
        else:
            pools["flagged without T2"].append(ref)
    rnd = random.Random(EXT_SEED)
    rows, skipped = [], []
    for g in ("A", "B"):
        pool = sorted(pools[g])
        rnd.shuffle(pool)
        got = 0
        for ref in pool:
            if got == 30:
                break
            d, v = enr[ref], by[ref]
            mib = (d.get("compressed_bytes") or 0) / 2**20
            if mib > MAX_MIB:
                skipped.append({"group": g, "ref": ref, "mib": round(mib, 1)})
                continue
            rows.append({"group": g, "stratum": None, "ref": ref, "registry": d["registry"],
                         "repository": d["repository"], "armv6_digest": d["armv6_digest"],
                         "status_v2": d["status_v2"], "compressed_mib": round(mib, 1),
                         "t7_p1": v["P1"], "t7_p2": v["P2"],
                         "expected_p4": collections.Counter(v["P2"]).most_common(1)[0][0],
                         "t2": t2_command(d) if g == "A" else None})
            got += 1
    out = {"protocol_version": "1.17", "seed": EXT_SEED, "max_mib": MAX_MIB,
           "pools": {k: len(v) for k, v in pools.items()}, "skipped_over_size": skipped, "images": rows}
    json.dump(out, open(a.out, "w"), indent=1)
    print(f"{len(rows)} images ({collections.Counter(r['group'] for r in rows)}), "
          f"{sum(r['compressed_mib'] for r in rows):,.0f} MiB compressed; pools {out['pools']}; skipped {len(skipped)}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("extend")
    e.add_argument("--out", required=True)
    s = sub.add_parser("select")
    s.add_argument("--out", required=True)
    a = ap.parse_args()
    extend(a) if a.cmd == "extend" else select(a)


if __name__ == "__main__":
    sys.exit(main())
