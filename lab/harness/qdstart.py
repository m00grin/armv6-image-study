#!/usr/bin/env python3
"""Startup check of qd `dev` (fix-check entry 13), at the user's request on
2026-12-03 after the 60 s T1 ended before the server had logged its start on
the Zero W. Plan and predictions: lab/outreach/qdstart-plan.md, committed
before any run.
From 2026-12-06 also entry 14, the release `20261206` (plan:
lab/outreach/qd-release-plan.md, committed before any run).

    python3 -I lab/harness/qdstart.py --platform P2 [--entry 14]
    python3 -I lab/harness/qdstart.py --platform P4 --ssh <target>   (target from batch.boards())

Per run (5 runs): the ready check, then the image's own command with the same
flags as T1 (run.docker_run: --init --network none --dns 192.0.2.1
--dns-search ., QEMU_CPU=arm1176 on P2), but detached and without --rm, so the
exit code survives. Every 5 s: container state and its log. When the log shows
"Http Server started", one HTTP GET to http://127.0.0.1:80/ from inside the
container (docker exec, the image's own Python, 60 s limit), then the container
is left running HOLD_S more and checked once more. Stops waiting at START_LIMIT_S.
Then docker stop and rm. Records: lab/runs/<date>-qdstart-<P>-<n>/.
"""

import argparse
import datetime as dt
import json
import os
import sys
import time
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from run import LAB, PLATFORMS, Machine, snapshot, utc  # noqa: E402
import batch  # noqa: E402
from t11 import FIX_LIST, pull_ref  # noqa: E402

PLANS = {13: "lab/outreach/qdstart-plan.md", 14: "lab/outreach/qd-release-plan.md"}
START_LIMIT_S, HOLD_S, POLL_S, REPEATS = 300, 60, 5, 5
MARK = "Http Server started"
PY = "/usr/src/app/.venv/bin/python3"
PROBE = ("import urllib.request, urllib.error\n"
         "try:\n"
         "    r = urllib.request.urlopen('http://127.0.0.1:80/', timeout=50)\n"
         "    print('HTTP', r.status, r.geturl(), len(r.read()))\n"
         "except urllib.error.HTTPError as e:\n"
         "    print('HTTP', e.code, e.geturl())\n")


def state(m, name):
    r = m.run(["docker", "inspect", "-f", "{{.State.Running}} {{.State.ExitCode}} {{.State.OOMKilled}}", name], timeout=60)
    p = r.stdout.split()
    return {"running": p[0] == "true", "exit_code": int(p[1]), "oom_killed": p[2] == "true"} if len(p) == 3 else None


def logs(m, name):
    r = m.run(["docker", "logs", name], timeout=60)
    return r.stdout, r.stderr


def one(m, plat, ref, odir, tag):
    name = f"armv6test-{uuid.uuid4().hex[:12]}"
    cmd = ["docker", "run", "-d", "--init", "--name", name, "--network", "none", "--dns", "192.0.2.1",
           "--dns-search", ".", "--platform", "linux/arm/v6"]
    if plat["qemu_cpu"]:
        cmd += ["-e", f"QEMU_CPU={plat['qemu_cpu']}"]
    cmd.append(ref)
    rec = {"start_utc": utc(), "command": [c if c != name else "<name>" for c in cmd]}
    t0 = time.monotonic()
    r = m.run(cmd, timeout=120)
    rec["run_exit_code"] = r.returncode
    started_s = st = None
    try:
        if r.returncode == 0:
            while time.monotonic() - t0 < START_LIMIT_S:
                time.sleep(POLL_S)
                st = state(m, name)
                out, err = logs(m, name)
                if MARK in out or MARK in err:
                    started_s = round(time.monotonic() - t0, 1)
                    break
                if st and not st["running"]:
                    break
            rec["started_s"] = started_s
            rec["state_at_start_check"] = st
            if started_s is not None:
                p = m.run(["docker", "exec", name, PY, "-c", PROBE], timeout=60)
                rec["probe"] = {"exit_code": p.returncode, "stdout": p.stdout.strip()[-500:], "stderr": p.stderr.strip()[-1000:]}
                time.sleep(HOLD_S)
                rec["state_after_hold"] = state(m, name)
                rec["held_s"] = round(time.monotonic() - t0, 1)
        out, err = logs(m, name)
        with open(os.path.join(odir, f"{tag}.stdout"), "w") as f:
            f.write(out)
        with open(os.path.join(odir, f"{tag}.stderr"), "w") as f:
            f.write(err)
        rec["final_state"] = state(m, name)
    finally:
        m.run(["docker", "stop", "-t", "10", name], timeout=120)
        m.run(["docker", "rm", "-f", name], timeout=60)
    fs, sa = rec.get("final_state") or {}, rec.get("state_after_hold") or {}
    code = fs.get("exit_code") if fs and not fs.get("running") else None
    if started_s is not None and rec["probe"]["exit_code"] == 0 and rec["probe"]["stdout"].startswith("HTTP ") and sa.get("running"):
        rec["outcome"] = "started-serving"
    elif code is not None and code > 128:
        rec["outcome"] = "crash-sigill" if code == 132 else "crash-other"
    elif started_s is None and (fs.get("running") if fs else False):
        rec["outcome"] = "not-started-in-limit"
    else:
        rec["outcome"] = "other"
    rec["wall_s"] = round(time.monotonic() - t0, 1)
    return rec


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--platform", required=True, choices=["P2", "P4"])
    ap.add_argument("--ssh")
    ap.add_argument("--entry", type=int, default=13, choices=sorted(PLANS), help="fix-check list entry (13: dev, 14: release 20261206)")
    a = ap.parse_args()
    plat = PLATFORMS[a.platform]
    if plat["remote"] != bool(a.ssh):
        ap.error("--ssh is required for P4 and not allowed for P2")
    m = Machine(a.ssh)
    row = json.load(open(FIX_LIST))["images"][a.entry - 1]
    assert row["repository"] == "qdtoday/qd", row["ref"]
    day = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    n = 1
    while os.path.exists(os.path.join(LAB, "runs", f"{day}-qdstart-{a.platform}-{n}")):
        n += 1
    rdir = os.path.join(LAB, "runs", f"{day}-qdstart-{a.platform}-{n}")
    odir = os.path.join(rdir, "output")
    os.makedirs(odir)
    cfg = {"run_id": os.path.basename(rdir), "test": "qd startup check", "plan": PLANS[a.entry], "entry": a.entry,
           "platform": a.platform, "ref": row["ref"], "armv6_digest": row["armv6_digest"],
           "start_limit_s": START_LIMIT_S, "hold_s": HOLD_S, "poll_s": POLL_S, "repeats": REPEATS, "started_utc": utc()}
    open(os.path.join(rdir, "snapshot-before.txt"), "w").write(snapshot(m, plat))
    log = batch.Log(os.path.join(rdir, "log.txt"))
    runs = open(os.path.join(rdir, "runs.jsonl"), "w")
    ref = preexisting = None
    try:
        for source, cand in pull_ref(row):
            if m.run(["docker", "image", "inspect", cand], timeout=60).returncode == 0:
                ref, preexisting = cand, True
                break
            r = m.run(["docker", "pull", "-q", "--platform", "linux/arm/v6", cand], timeout=7200)
            log(f"pull from {source}: exit {r.returncode}")
            if r.returncode == 0:
                ref, preexisting = cand, False
                break
        cfg["pulled_as"], cfg["preexisting"] = ref, preexisting
        if not ref:
            cfg["stopped_early"] = "pull failed"
            return
        for rep in range(1, REPEATS + 1):
            if not batch.check_ready(a.platform, a.ssh, log):
                cfg["stopped_early"] = f"ready state not met before run {rep}"
                break
            rec = one(m, plat, ref, odir, f"r{rep}")
            rec.update({"repeat": rep, "platform": a.platform, "pulled_as": ref})
            runs.write(json.dumps(rec) + "\n")
            runs.flush()
            log(f"run {rep}: {rec['outcome']}; started_s {rec.get('started_s')}; probe "
                f"{(rec.get('probe') or {}).get('stdout', '-')[:80]}; after hold {rec.get('state_after_hold')}")
    finally:
        if ref and not preexisting:
            m.run(["docker", "image", "rm", ref], timeout=600)
        cfg["finished_utc"] = utc()
        open(os.path.join(rdir, "snapshot-after.txt"), "w").write(snapshot(m, plat))
        json.dump(cfg, open(os.path.join(rdir, "config.json"), "w"), indent=1)
        print(f"done: {rdir}", flush=True)


if __name__ == "__main__":
    main()
