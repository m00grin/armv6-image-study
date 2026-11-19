#!/usr/bin/env python3
"""T6 results against the expected outcomes (protocol 1.15).

    python3 -E -s lab/tools/t6-analyze.py > lab/build/t6-results-1.15.md

Inputs: lab/build/B*/build.json and the runs lab/runs/2026-11-18-t6-b*-P*-1.
EXPECTED is section 5 of lab/proposals/build-1.15.md: "ok" is outcome ok,
SIGILL is crash-sigill, SIGSEGV is crash-other with signal 11; v6KZ may print
as v6KZ or v6K.
"""

import collections
import json
import os

LAB = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILDS = ["B1", "B2", "B3", "B4"]
PLATFORMS = ["P1", "P2", "P3", "P4"]
EXPECTED = {
    "B1": {"uname": "armv7l", "wheel": True, "arch": {"v7"}, "thumb": "Thumb-2",
           "T2": {"P1": ("ok", None), "P2": ("crash-sigill", 4), "P3": ("ok", None), "P4": ("crash-other", 11)}},
    **{b: {"uname": u, "wheel": False, "arch": {"v6KZ", "v6K"}, "thumb": "Thumb-1",
           "T2": {p: ("ok", None) for p in PLATFORMS}}
       for b, u in (("B2", "armv6l"), ("B3", "armv7l"), ("B4", "armv6l"))},
}


def main():
    out = ["# T6 results against the expected outcomes (protocol 1.15)", "",
           "Generated from `lab/build/B*/build.json` and `lab/runs/2026-11-18-t6-*`. "
           "Expected: proposals/build-1.15.md section 5.", "",
           "| Build | `uname -m` in build | pip installed | `_speedups` SHA-256 | Attributes | T2 P1 | T2 P2 | T2 P3 | T2 P4 |",
           "|---|---|---|---|---|---|---|---|---|"]
    misses, notes = [], []
    for b in BUILDS:
        d = json.load(open(os.path.join(LAB, "build", b, "build.json")))
        e = EXPECTED[b]
        cells = []
        for p in PLATFORMS:
            recs = [json.loads(l) for l in open(os.path.join(LAB, "runs", f"2026-11-18-t6-{b.lower()}-{p}-1",
                                                               "runs.jsonl"))]
            c = collections.Counter(r["outcome"] for r in recs)
            cells.append(", ".join(f"{k} x{v}" for k, v in c.items()))
            want, sig = e["T2"][p]
            if set(c) != {want} or (sig and {r["signal"] for r in recs} != {sig}):
                misses.append(f"{b} {p}")
            if want == "crash-other":
                s = {(r["signal"], r["exit_code"]) for r in recs}
                notes.append(f"{b}'s {p} runs: " + "; ".join(f"signal {sg} (SIGSEGV), exit {ex}" if sg == 11 else
                                                              f"signal {sg}, exit {ex}" for sg, ex in sorted(s))
                             + f", in all {len(recs)}." if len(s) == 1 else ".")
        if (d["uname"] != e["uname"] or d["pip_is_wheel"] != e["wheel"] or d["so_cpu_arch"] not in e["arch"]
                or d["so_thumb"] != e["thumb"]):
            misses.append(f"{b} build")
        out.append(f"| {b} | `{d['uname']}` | `{d['pip_installed']}` | `{d['so_sha256'][:16]}...` | "
                   f"{d['so_cpu_arch']}, {d['so_thumb']}, {d['so_fp']} | " + " | ".join(cells) + " |")
    out += ["", " ".join(notes) + (" Every cell as expected." if not misses else
                                    " **Not as expected:** " + ", ".join(misses) + ".")]
    print("\n".join(out))


if __name__ == "__main__":
    main()
