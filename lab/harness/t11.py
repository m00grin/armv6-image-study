#!/usr/bin/env python3
"""T11 (protocol 1.11): run the validation list on P2 (workstation) or P4 (Zero W).

    python3 -E -s lab/harness/t11.py --platform P2
    python3 -E -s lab/harness/t11.py --platform P4 --ssh <target>   (through batch.py: P4:t11)

One image at a time, in list order: ready state (protocol section 4), pull by
arm/v6 manifest digest (from mirror.gcr.io when it has that digest, checked from
the workstation), T1 5 times (image's own command, 60 s limit), T2 5 times when
the list gives a command (120 s limit), remove the image unless it was there
before, record free disk space. Containers use run.docker_run: `--rm --init
--network none --dns 192.0.2.1 --dns-search .`, no memory cap (the boards'
kernel disables the memory cgroup, and P2 uses the same settings). Outcomes as in
T7: running, infra (exit 125 to 127), crash-sigill, crash-other, exit-0, error;
plus a flag when stderr says "exec format error". Stops on the protocol's stop
rules (board throttling, over 70 C, 3 images in a row whose pull failed or whose
T1 was infra where T7 did not record infra; counted per image, not per run).
Records: lab/runs/<date>-t11-<platform>-<n>/.
"""

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
import time
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from run import LAB, PLATFORMS, PROTOCOL_VERSION, Machine, docker_run, snapshot, utc  # noqa: E402
import batch  # noqa: E402

sys.path.insert(0, os.path.dirname(LAB))
from armv6scan.registry import Registry  # noqa: E402

LIST = os.path.join(LAB, "validation", "t11-list.json")
EXT_LIST = os.path.join(LAB, "validation", "t11-ext-list.json")  # protocol 1.17
FIX_LIST = os.path.join(LAB, "outreach", "fixcheck-list.json")  # disclosure: republished images
T1_LIMIT, T2_LIMIT, REPEATS = 60, 120, 5


def outcome(rec, err):
    if rec["stopped_at_limit"]:
        return "running"
    rc = rec["exit_code"]
    if rc in (125, 126, 127):
        return "infra"
    if rec["signal"] == 4:
        return "crash-sigill"
    if rec["signal"]:
        return "crash-other"
    return "exit-0" if rc == 0 else "error"


def pull_ref(row):
    own = row["ref"].split("@")[0]
    if ":" in own.split("/")[-1]:
        own = own.rsplit(":", 1)[0]
    refs = []
    if row["registry"] == "registry-1.docker.io":
        try:
            Registry("mirror.gcr.io", row["repository"], min_remaining=0).head_manifest(row["armv6_digest"])
            refs.append(("mirror.gcr.io", f"mirror.gcr.io/{row['repository']}@{row['armv6_digest']}"))
        except Exception:  # noqa: BLE001  (not on the mirror)
            pass
    refs.append((row["registry"], f"{own}@{row['armv6_digest']}"))
    return refs


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--platform", required=True, choices=["P2", "P4"])
    ap.add_argument("--ssh")
    ap.add_argument("--limit", type=int, help="first N images only (tooling check)")
    ap.add_argument("--start", type=int, default=1, help="continue from image N of the list (after a stopped run)")
    ap.add_argument("--ext", action="store_true", help="protocol 1.17: the extension list (t11-ext-list.json), runs t11ext-*")
    ap.add_argument("--fixcheck", action="store_true", help="republished images after a fix (lab/outreach/fixcheck-list.json), runs fixcheck-*")
    a = ap.parse_args()
    plat = PLATFORMS[a.platform]
    if plat["remote"] != bool(a.ssh):
        ap.error("--ssh is required for P4 and not allowed for P2")
    m = Machine(a.ssh)
    lst = FIX_LIST if a.fixcheck else EXT_LIST if a.ext else LIST
    rows = json.load(open(lst))["images"]
    kind = "fixcheck" if a.fixcheck else "t11ext" if a.ext else "t11"
    if a.limit:
        rows = rows[: a.limit]
    first = a.start
    day = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    n = 1
    while os.path.exists(os.path.join(LAB, "runs", f"{day}-{kind}-{a.platform}-{n}")):
        n += 1
    rdir = os.path.join(LAB, "runs", f"{day}-{kind}-{a.platform}-{n}")
    odir = os.path.join(rdir, "output")
    os.makedirs(odir)
    cfg = {"run_id": os.path.basename(rdir), "test": "T11", "list": os.path.basename(lst), "protocol_version": PROTOCOL_VERSION,
           "protocol_1_11": True, "platform": a.platform, "images": len(rows), "t1_limit_s": T1_LIMIT,
           "t2_limit_s": T2_LIMIT, "repeats": REPEATS, "start_image": a.start, "started_utc": utc()}
    open(os.path.join(rdir, "snapshot-before.txt"), "w").write(snapshot(m, plat))
    runs = open(os.path.join(rdir, "runs.jsonl"), "w")
    pulls = open(os.path.join(rdir, "pulls.jsonl"), "w")
    log = batch.Log(os.path.join(rdir, "log.txt"))
    infra_streak = 0
    try:
        for i, row in enumerate(rows, 1):
            if i < first:
                continue
            if not batch.check_ready(a.platform, a.ssh, log):
                cfg["stopped_early"] = f"ready state not met before image {i}"
                break
            ref = preexisting = None
            for source, cand in pull_ref(row):
                if m.run(["docker", "image", "inspect", cand], timeout=60).returncode == 0:
                    ref, preexisting = cand, True
                    pulls.write(json.dumps({"ref": row["ref"], "pulled_as": cand, "source": "preexisting"}) + "\n")
                    break
                t0 = time.monotonic()
                r = m.run(["docker", "pull", "-q", "--platform", "linux/arm/v6", cand], timeout=7200)
                pulls.write(json.dumps({"ref": row["ref"], "pulled_as": cand, "source": source,
                                        "exit_code": r.returncode, "wall_s": round(time.monotonic() - t0, 1),
                                        "stderr": r.stderr[-500:], "end_utc": utc()}) + "\n")
                pulls.flush()
                if r.returncode == 0:
                    ref, preexisting = cand, False
                    break
            if not ref:
                log(f"{i}/{len(rows)} {row['ref'][:70]}: pull failed")
                infra_streak += 1
                if infra_streak >= 3:
                    cfg["stopped_early"] = "3 infra outcomes in a row (pulls)"
                    break
                continue
            tests = [("T1", None, T1_LIMIT)]
            if row.get("t2"):
                tests.append(("T2", row["t2"]["argv"], T2_LIMIT))
            summary, efe, t1_all_infra = [], False, False
            for test, argv, limit in tests:
                ocs = []
                for rep in range(1, REPEATS + 1):
                    name = f"armv6test-{uuid.uuid4().hex[:12]}"
                    tag = f"{i:03d}-{test}-r{rep}"
                    rec = docker_run(m, plat, ref, name, argv, limit, odir, tag)
                    err = open(os.path.join(odir, f"{tag}.stderr")).read()
                    oc = outcome(rec, err)
                    rec.update({"test": test, "group": row["group"], "ref": row["ref"], "pulled_as": ref,
                                "platform": a.platform, "repeat": rep, "outcome": oc, "output_tag": tag,
                                "exec_format_error": "exec format error" in err.lower(),
                                "expected_p4": row["expected_p4"], "t2_file": (row.get("t2") or {}).get("file")
                                if test == "T2" else None})
                    rec["command"] = [c if not c.startswith("armv6test-") else "<name>" for c in rec["command"]]
                    runs.write(json.dumps(rec) + "\n")
                    runs.flush()
                    ocs.append(oc)
                    efe = efe or rec["exec_format_error"]
                summary.append(f"{test} {','.join(sorted(set(ocs)))}")
                if test == "T1":
                    t1_all_infra = all(o == "infra" for o in ocs)
            if not preexisting:
                m.run(["docker", "image", "rm", ref], timeout=600)
            free = m.run(["df", "-B1", "--output=avail", "/"], timeout=60).stdout.split()[-1:]
            log(f"{i}/{len(rows)} {row['group']} {row['ref'][:60]}: {'; '.join(summary)}; free {free}")
            # Stop rule: 3 images in a row whose T1 is infra where T7 did not record infra
            # (an image with no default command is a real outcome, not a tooling fault).
            unexpected = t1_all_infra and "infra" not in row["t7_p2"] and not efe
            infra_streak = infra_streak + 1 if unexpected else 0
            if infra_streak >= 3:
                cfg["stopped_early"] = "3 images in a row with unexpected infra outcomes"
                break
    finally:
        cfg["finished_utc"] = utc()
        open(os.path.join(rdir, "snapshot-after.txt"), "w").write(snapshot(m, plat))
        json.dump(cfg, open(os.path.join(rdir, "config.json"), "w"), indent=1)
    print(f"done: {rdir}", flush=True)


if __name__ == "__main__":
    main()
