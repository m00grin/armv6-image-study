#!/usr/bin/env python3
"""Draft a lab notebook entry from run records, so every time and count comes from data.

    python3 -E -s lab/tools/notebook-entry.py lab/runs/<run-id> [lab/runs/<run-id> ...]

For each run directory: run ID, platform, protocol version, start and finish
times (UTC, from config.json), and per test group the outcome counts, wall time
(median, min to max), and the temperature and throttling readings recorded before
each run. Works with the T1/T2 (run.py), T3 (decode.py), T5 (probes.py), and
benchmark (bench.py) records. Prints Markdown; interpretation is added by hand.
"""

import collections
import json
import os
import re
import statistics
import sys


def hms(ts):
    return ts[11:19] if ts else "?"


def temp(v):
    try:
        return float(v.split("=")[1].split("'")[0])
    except (AttributeError, IndexError, ValueError):
        return None


def metric(rdir, r):
    """Benchmark result from the tool output: (value, unit), or None."""
    if "benchmark" not in r:
        return None
    path = os.path.join(rdir, "output", f"{r['benchmark']}-r{r['repeat']}.stdout")
    if not os.path.exists(path):
        return None
    text = open(path).read()
    m = re.search(r"events per second:\s*([0-9.]+)", text)
    if m:
        return float(m.group(1)), "events/s"
    m = re.search(r"MiB transferred \(([0-9.]+) MiB/sec\)", text)
    if m:
        return float(m.group(1)), "MiB/s"
    try:
        job = json.loads(text[text.index("{"):])["jobs"][0]
    except (ValueError, KeyError, IndexError):
        return None
    side = job["write"] if r["benchmark"] in ("seq-write", "rand-write") else job["read"]
    if r["benchmark"].startswith("seq"):
        return side["bw"] / 1024, "MiB/s"
    return side["iops"], "IOPS"


def group_key(r):
    if "benchmark" in r:
        return r["benchmark"]
    if r.get("test") == "T3":
        return f"T3 {r['clip']} {r['mode']}"
    if r.get("test") == "T10":
        return f"T10 {r['env']} {r['platform']} {r['clip']}" + (" force-c" if r.get("force_c") else "")
    if r.get("test") == "T5":
        return f"T5 {r['probe']}"
    return f"{r.get('image_id', '')} {r.get('test', '')} {os.path.basename(r.get('file') or '')}".strip()


def outcome(r):
    if "outcome" in r:
        return r["outcome"]
    if r.get("stopped_at_limit"):
        return "stopped-at-limit"
    if r.get("signal"):
        return f"signal-{r['signal']}"
    return f"exit-{r.get('exit_code')}"


def entry(rdir):
    cfg = json.load(open(os.path.join(rdir, "config.json")))
    recs = []
    for name in ("runs.jsonl", "bench.jsonl"):
        p = os.path.join(rdir, name)
        if os.path.exists(p):
            recs += [json.loads(l) for l in open(p) if l.strip()]
    lines = [f"- **`{cfg['run_id']}`**, platform {cfg.get('platform')}, protocol {cfg.get('protocol_version')}, "
             f"{hms(cfg.get('started_utc'))} to {hms(cfg.get('finished_utc'))} UTC, {len(recs)} runs."]
    if cfg.get("stopped_early"):
        lines.append(f"  - **Stopped early:** {cfg['stopped_early']}")
    temps = [t for t in (temp(r.get("temp_before")) for r in recs) if t is not None]
    thr = sorted({r.get("throttled_before") for r in recs if r.get("throttled_before")})
    if temps:
        lines.append(f"  - Before each run: {min(temps)} to {max(temps)} °C; get_throttled {', '.join(thr)}.")
    klog = os.path.join(rdir, "kernel-log.txt")
    if os.path.exists(klog):
        n = sum(1 for l in open(klog) if l.strip())
        lines.append(f"  - Matching kernel log lines: {n}.")
    groups = collections.OrderedDict()
    for r in recs:
        groups.setdefault(group_key(r), []).append(r)
    lines.append("")
    bench = any("benchmark" in r for r in recs)
    if bench:
        lines.append("  | Benchmark | Median | Min | Max | CV | Runs |")
        lines.append("  |---|---|---|---|---|---|")
    else:
        lines.append("  | Test | Outcomes | Wall time, median (min to max) |")
        lines.append("  |---|---|---|")
    for k, rs in groups.items():
        oc = collections.Counter(outcome(r) for r in rs)
        w = [r["wall_s"] for r in rs if r.get("wall_s") is not None]
        if bench:
            ms = [m for m in (metric(rdir, r) for r in rs) if m]
            if ms:
                v, unit = [x for x, _ in ms], ms[0][1]
                cv = statistics.pstdev(v) / statistics.mean(v) * 100 if statistics.mean(v) else 0
                lines.append(f"  | {k} | {statistics.median(v):,.2f} {unit} | {min(v):,.2f} | {max(v):,.2f} | "
                             f"{cv:.1f}% | {', '.join(f'{n} {o}' for o, n in sorted(oc.items()))} |")
                continue
        wt = f"{statistics.median(w):.2f} s ({min(w):.2f} to {max(w):.2f})" if w else "-"
        lines.append(f"  | {k} | {', '.join(f'{n} {o}' for o, n in sorted(oc.items()))} | {wt} |")
    return "\n".join(lines)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    print("\n\n".join(entry(d.rstrip("/")) for d in sys.argv[1:]))
