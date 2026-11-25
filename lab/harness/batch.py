#!/usr/bin/env python3
"""Run a list of test batches in order, unattended, with the protocol's checks.

    python3 -E -s lab/harness/batch.py P4:controls P4:decode P4:probes P4:bench
    python3 -E -s lab/harness/batch.py --dry-run P1:probes P2:probes

Each step is <platform>:<test>, test one of controls (run.py, T1 and T2), decode
(T3), probes (T5), bench (benchmarks), webp (T10, boards only). Boards are found by name in
~/.config/armv6-image-study/boards.env (private, outside the repo), so no address
appears in commands, logs, or run records: P3 uses `zero2w`, P4 uses `zerow`.

Before every step the ready state (protocol section 4) is checked and enforced:
boards must report `running` (or `degraded`), no containers, get_throttled 0x0,
and 1-minute load below 0.5; the workstation must have load below 2 and 8 GiB
available. Nothing runs until the state is met. On a board, a load that stays
too high for 10 minutes stops the batch. The workstation is also its owner's
own computer, so there the runner waits as long as needed (checking every 30 s,
logging every 10 minutes) instead of stopping. It also stops when a step exits non-zero or its run
record says `stopped_early`. After each step it prints the notebook draft from
lab/tools/notebook-entry.py. Everything goes to logs/batch-<UTC time>.log.
"""

import argparse
import datetime as dt
import glob
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.dirname(HERE)
ROOT = os.path.dirname(LAB)
BOARDS_FILE = os.path.expanduser("~/.config/armv6-image-study/boards.env")
BOARD_OF = {"P3": "zero2w", "P4": "zerow"}
TESTS = {"controls": ("run.py", ""), "decode": ("decode.py", "decode-"), "probes": ("probes.py", "probes-"),
         "bench": ("bench.py", "bench-"), "webp": ("webp.py", "webp-"), "t11": ("t11.py", "t11-"),
         "probes113": ("probes.py --set 1.13", "probes113-"),
         "probes114": ("probes.py --set 1.14", "probes114-"),
         "t11ext": ("t11.py --ext", "t11ext-"),
         "fixcheck": ("t11.py --fixcheck", "fixcheck-")}
LOAD_WAIT_S, LOAD_POLL_S = 600, 30


def utc():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def boards():
    out = {}
    if os.path.exists(BOARDS_FILE):
        for ln in open(BOARDS_FILE):
            ln = ln.strip()
            if ln and not ln.startswith("#") and "=" in ln:
                k, v = ln.split("=", 1)
                out[k.strip()] = v.strip()
    return out


class Log:
    def __init__(self, path):
        self.f = open(path, "a")

    def __call__(self, msg):
        line = f"{utc()} {msg}"
        print(line, flush=True)
        self.f.write(line + "\n")
        self.f.flush()


def ssh(target, cmd, timeout=60):
    from run import redact_target  # board address never reaches a log or record
    r = subprocess.run(["ssh", "-n", "-o", "BatchMode=yes", "-o", "ConnectTimeout=15", target, cmd],
                       capture_output=True, text=True, timeout=timeout)
    r.stdout, r.stderr = redact_target(r.stdout, target), redact_target(r.stderr, target)
    return r


def ready_board(target):
    r = ssh(target, 'systemctl is-system-running; docker ps -q | wc -l; vcgencmd get_throttled; '
                    'cut -d" " -f1 /proc/loadavg; vcgencmd measure_temp')
    vals = r.stdout.split()
    if r.returncode not in (0, 1) or len(vals) < 5:
        return False, f"could not read ready state (ssh exit {r.returncode})", None
    state, containers, thr, load, temp = vals[:5]
    problems = []
    if state not in ("running", "degraded"):
        problems.append(f"system {state}")
    if containers != "0":
        problems.append(f"{containers} containers running")
    if thr != "throttled=0x0":
        problems.append(thr)
    desc = f"{state}, {containers} containers, {thr}, load {load}, {temp}"
    return not problems, desc if not problems else "; ".join(problems), float(load)


def ready_workstation():
    load = os.getloadavg()[0]
    avail = next(int(l.split()[1]) for l in open("/proc/meminfo") if l.startswith("MemAvailable:")) / 2**20
    ok = avail >= 8
    return ok, f"load {load:.2f}, {avail:.1f} GiB available", load


def check_ready(platform, target, log):
    """Boards: wait up to LOAD_WAIT_S for load, stop on anything else. Workstation (also
    the owner's own computer): wait as long as it takes for both load and memory, so
    other use of it pauses a run instead of stopping it; nothing runs until ready."""
    limit = 0.5 if target else 2.0
    waited = 0
    while True:
        ok, desc, load = ready_board(target) if target else ready_workstation()
        if not ok and target:
            log(f"  ready state FAILED: {desc}")
            return False
        if ok and load is not None and load < limit:
            if waited:
                log(f"  ready after waiting {waited} s")
            log(f"  ready state OK: {desc}")
            return True
        if target and waited >= LOAD_WAIT_S:
            log(f"  ready state FAILED: load {load} still at or above {limit} after {waited} s")
            return False
        if waited % 600 == 0:
            log(f"  not ready ({desc}); waiting, checking every {LOAD_POLL_S} s")
        time.sleep(LOAD_POLL_S)
        waited += LOAD_POLL_S


def newest_run(prefix, platform, since):
    runs = [d for d in glob.glob(os.path.join(LAB, "runs", f"*-{prefix}{platform}-*"))
            if os.path.getmtime(d) >= since]
    return max(runs, key=os.path.getmtime) if runs else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("steps", nargs="+")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    known = boards()
    plan = []
    for s in a.steps:
        platform, _, test = s.partition(":")
        if test not in TESTS:
            ap.error(f"unknown test in {s!r}; use one of {sorted(TESTS)}")
        target = None
        if platform in BOARD_OF:
            target = known.get(BOARD_OF[platform])
            if not target:
                ap.error(f"{platform} needs `{BOARD_OF[platform]}=` in {BOARDS_FILE}")
        plan.append((platform, test, target))
    os.makedirs(os.path.join(ROOT, "logs"), exist_ok=True)
    log = Log(os.path.join(ROOT, "logs", f"batch-{utc().replace(':', '')}.log"))
    log(f"batch: {' '.join(a.steps)}")
    for platform, test, target in plan:
        script, prefix = TESTS[test]
        script, *extra = script.split()
        cmd = [sys.executable, "-E", "-s", os.path.join(HERE, script), *extra, "--platform", platform]
        if target:
            cmd += ["--ssh", target]
        shown = " ".join([script, *extra]) + f" --platform {platform}" + (f" --ssh <{BOARD_OF[platform]}>" if target else "")
        log(f"step {platform}:{test}: {shown}")
        if a.dry_run:
            continue
        if not check_ready(platform, target, log):
            log("STOP: ready state not met (protocol section 4)")
            return 1
        since = time.time() - 1
        with open(os.path.join(ROOT, "logs", f"{test}-{platform}-{utc().replace(':', '')}.log"), "w") as out:
            r = subprocess.run(cmd, stdout=out, stderr=subprocess.STDOUT, cwd=ROOT)
        rdir = newest_run(prefix, platform, since)
        log(f"  exit {r.returncode}, run {os.path.basename(rdir) if rdir else 'none'}")
        if rdir:
            cfg = json.load(open(os.path.join(rdir, "config.json")))
            draft = subprocess.run([sys.executable, "-E", "-s", os.path.join(LAB, "tools", "notebook-entry.py"), rdir],
                                   capture_output=True, text=True).stdout
            log("  notebook draft:\n" + draft)
            if cfg.get("stopped_early"):
                log(f"STOP: run stopped early: {cfg['stopped_early']}")
                return 1
        if r.returncode != 0:
            log("STOP: step failed")
            return 1
    log("batch done")
    return 0


if __name__ == "__main__":
    sys.exit(main())
