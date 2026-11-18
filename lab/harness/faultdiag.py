#!/usr/bin/env python3
"""Protocol 1.13, section 4b: fault-address diagnostic on P4 (not a result run).

    python3 -E -s lab/harness/faultdiag.py --ssh <zerow> C1:T2 C3:T1
    python3 -E -s lab/harness/faultdiag.py --ssh <zerow> L64:T1 L66:T1   (1.13.1: T11 list entries)

Needs kernel.print-fatal-signals = 1 on the board, set by the user beforehand
(the script only reads it, and refuses to run if it is not 1). Each case runs
ONCE, with the same container settings as run.py (docker_run). A case is a
control (`C1:T2`, every T2 file of that control) or, from 1.13.1, a T11 list
entry (`L64:T1`, `L64:T2`), pulled by the list's arm/v6 manifest digest the way
t11.py pulls it (mirror.gcr.io first when it has the digest, then the image's
own registry), with T11's time limits (T1 60 s, T2 120 s). The full new
kernel log lines (not only the KERNEL_LOG_RE matches) are saved, because the
register dump (pc, lr, psr) is what this check is for.

Records: lab/runs/<date>-faultdiag-P4-<n>/ (config.json, runs.jsonl,
kernel-log-full.txt, output/). Not counted in any result table.
"""

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import t11  # noqa: E402
from run import (CONTROL_SET, LAB, PLATFORMS, PROTOCOL_VERSION, T1_LIMIT, T2_LIMIT, Machine,  # noqa: E402
                 docker_run, kernel_log_lines, snapshot, utc)


def sysctl(m):
    r = m.run(["cat", "/proc/sys/kernel/print-fatal-signals"], timeout=60)
    return r.stdout.strip() if r.returncode == 0 else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ssh", required=True)
    ap.add_argument("cases", nargs="+", help="C<n>:T1, C<n>:T2 (every T2 file of that control), or L<n>:T1/T2 "
                    "(T11 list entry n)")
    a = ap.parse_args()
    platform = PLATFORMS["P4"]
    m = Machine(a.ssh)
    controls = {c["id"]: c for c in CONTROL_SET}
    listed = json.load(open(t11.LIST))["images"]
    plan, sources = [], {}
    for case in a.cases:
        cid, _, test = case.partition(":")
        if cid.startswith("L"):
            row = listed[int(cid[1:]) - 1]
            refs = t11.pull_ref(row)
            sources[refs[0][1]] = refs
            if test == "T1":
                plan.append((cid, "T1", None, refs[0][1], None, t11.T1_LIMIT))
            elif test == "T2" and row.get("t2"):
                plan.append((cid, "T2", row["t2"]["file"], refs[0][1], row["t2"]["argv"], t11.T2_LIMIT))
            else:
                ap.error(f"{case}: no such test for that list entry")
            continue
        c = controls[cid]
        ref = f"{c['image']}@{c['digest']}"
        if test == "T1":
            plan.append((cid, "T1", None, ref, None, T1_LIMIT))
        else:
            for t in c["t2"]:
                plan.append((cid, "T2", t["file"], ref, t["argv"], T2_LIMIT))
    pfs = sysctl(m)
    if pfs != "1":
        print(f"STOP: kernel.print-fatal-signals is {pfs!r}, not 1 (set it first, section 4b step 1)", flush=True)
        return 1
    day = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    n = 1
    while os.path.exists(os.path.join(LAB, "runs", f"{day}-faultdiag-P4-{n}")):
        n += 1
    rdir = os.path.join(LAB, "runs", f"{day}-faultdiag-P4-{n}")
    odir = os.path.join(rdir, "output")
    os.makedirs(odir)
    commit = subprocess.run(["git", "-C", LAB, "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    config = {"run_id": os.path.basename(rdir), "test": "T5/4b fault diagnostic (not a result)",
              "protocol_version": PROTOCOL_VERSION, "platform": "P4", "harness_commit": commit,
              "print_fatal_signals_before": pfs, "cases": [p[:3] for p in plan], "started_utc": utc()}
    with open(os.path.join(rdir, "before.txt"), "w") as f:
        f.write(snapshot(m, platform))
    pulls = []
    used = {}
    for ref in dict.fromkeys(p[3] for p in plan):
        for source, cand in sources.get(ref, [(None, ref)]):
            pre = m.run(["docker", "image", "inspect", cand], timeout=60).returncode == 0
            r = m.run(["docker", "pull", "--platform", "linux/arm/v6", cand], timeout=3600)
            pulls.append({"ref": cand, "source": source, "preexisting": pre, "exit_code": r.returncode,
                          "stderr": r.stderr[-300:] if r.returncode else ""})
            print(f"  pull {cand.split('@')[0]}: exit {r.returncode}", flush=True)
            if r.returncode == 0:
                used[ref] = cand
                break
        if ref not in used:
            config["pulls"] = pulls
            json.dump(config, open(os.path.join(rdir, "config.json"), "w"), indent=1)
            print("STOP: pull failed", flush=True)
            return 1
    config["pulls"] = pulls
    runs = open(os.path.join(rdir, "runs.jsonl"), "w")
    full = []
    for cid, test, file, ref, argv, limit in plan:
        ref = used[ref]
        before = kernel_log_lines(m) or []
        tag = f"{cid}-{test}-{os.path.basename(file) if file else 'default'}"
        rec = docker_run(m, platform, ref, f"armv6test-{uuid.uuid4().hex[:12]}", argv, limit, odir, tag)
        after = kernel_log_lines(m) or []
        new = after[len(before):] if len(after) >= len(before) else after
        rec.update({"run_id": config["run_id"], "platform": "P4", "image_id": cid, "test": test, "file": file,
                    "kernel_log_new_lines": len(new)})
        runs.write(json.dumps(rec) + "\n")
        runs.flush()
        full += [f"### {tag} ({rec['start_utc']})"] + new
        print(f"  {tag}: exit={rec['exit_code']} signal={rec['signal']} limit={rec['stopped_at_limit']} "
              f"kernel lines={len(new)}", flush=True)
    runs.close()
    with open(os.path.join(rdir, "kernel-log-full.txt"), "w") as f:
        f.write("\n".join(full) + "\n")
    with open(os.path.join(rdir, "after.txt"), "w") as f:
        f.write(snapshot(m, platform))
    for p in pulls:
        if p["exit_code"] == 0 and not p["preexisting"]:
            p["removed"] = m.run(["docker", "image", "rm", p["ref"]], timeout=300).returncode == 0
    config["print_fatal_signals_after"] = sysctl(m)
    config["finished_utc"] = utc()
    json.dump(config, open(os.path.join(rdir, "config.json"), "w"), indent=1)
    print(f"done {config['run_id']}; set kernel.print-fatal-signals back to 0 now", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
