#!/usr/bin/env python3
"""Run the control-set tests from lab/PROTOCOL.md on one platform.

    python3 -E -s lab/harness/run.py --platform P1
    python3 -E -s lab/harness/run.py --platform P2
    python3 -E -s lab/harness/run.py --platform P3 --ssh <user>@<board>

Records raw facts only: exit code, signal, whether the run was stopped at the
time limit, wall time, and full output. Outcome labels (ok, crash-sigill, ...)
are applied afterwards by the analysis, so raw data never depends on them.

Writes lab/runs/<UTC date>-<platform>-<n>/ as described in the protocol.
"""

import argparse
import datetime as dt
import json
import os
import re
import shlex
import subprocess
import sys
import time
import uuid

PROTOCOL_VERSION = "1.17"
REPEATS = 5
T1_LIMIT = 30
T2_LIMIT = 120
HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.dirname(HERE)

# Control set version 1 (protocol section 3): arm/v6 manifest digests from the
# pilot scan of 2026-11-16.
CONTROL_SET = [
    {"id": "C1", "image": "ghcr.io/m00grin/ph-intercept",
     "digest": "sha256:fe58fb012d342aa6b9f5420646d21d28bd8f8127ac0012fca31d35fe25a781c1",
     "t2": [{"file": "/usr/local/lib/python3.14/site-packages/markupsafe/_speedups.cpython-314-arm-linux-musleabihf.so",
             "argv": ["python3", "-c", "import markupsafe._speedups"]}]},
    {"id": "C2", "image": "ghcr.io/m00grin/ph-intercept",
     "digest": "sha256:ffb14a4e0ba071c3868e229f5bdcc1324df0983672d66db343f48d1c57826132",
     "t2": [{"file": "markupsafe (unflagged counterpart of C1)",
             "argv": ["python3", "-c", "import markupsafe; print(markupsafe.escape('<a>'))"]}]},
    {"id": "C3", "image": "docker.io/certbot/certbot",
     "digest": "sha256:f277d69dff93f2209b32115bff6bc1d62669fae1c8e3b145314238b3b8c06d60",
     "t2": [{"file": "/usr/local/bin/uv", "argv": ["/usr/local/bin/uv", "--version"]},
            {"file": "/usr/local/bin/uvx", "argv": ["/usr/local/bin/uvx", "--version"]},
            {"file": "/usr/local/lib/python3.14/site-packages/charset_normalizer/cd.cpython-314-arm-linux-musleabihf.so",
             "argv": ["python3", "-c", "import charset_normalizer.cd"]},
            {"file": "/usr/local/lib/python3.14/site-packages/charset_normalizer/md.cpython-314-arm-linux-musleabihf.so",
             "argv": ["python3", "-c", "import charset_normalizer.md"]}]},
    {"id": "C4", "image": "docker.io/library/nginx",
     "digest": "sha256:4e57cc6f25c92d88b452640a71db9b9072e1df98ba3ef613bb283e4aac6f24f4",
     "t2": []},  # libdav1d: not executable in isolation; disassembly only (protocol 5, 7)
    {"id": "C5", "image": "docker.io/library/alpine",
     "digest": "sha256:24744e247e00c323a54ca655da31f3ac39761bab0247939599b711d7f7a4b0e3",
     "t2": []},
]

PLATFORMS = {
    "P1": {"desc": "workstation, QEMU default CPU", "qemu_cpu": None, "remote": False},
    "P2": {"desc": "workstation, QEMU_CPU=arm1176", "qemu_cpu": "arm1176", "remote": False},
    "P3": {"desc": "zero2w, Pi Zero 2 W", "qemu_cpu": None, "remote": True},
    "P4": {"desc": "zerow, Pi Zero W", "qemu_cpu": None, "remote": True},
}
for cpu in ("arm1136-r2", "arm1136", "arm11mpcore", "cortex-a7"):
    PLATFORMS["Q-" + cpu] = {"desc": f"workstation, QEMU_CPU={cpu}", "qemu_cpu": cpu, "remote": False}

KERNEL_LOG_RE = re.compile(r"illegal|undefined instruction|traps:|segfault|qemu", re.I)


def utc():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def redact_target(text, target):
    """Replace a board's SSH target (user@host and host) with <board>, so an ssh error such as
    "connect to host ... : No route to host" never writes the board's address into a record."""
    if not text or not target:
        return text
    host = target.rsplit("@", 1)[-1]
    return text.replace(target, "<board>").replace(host, "<board>")


class Machine:
    """Runs commands locally or on a board over SSH. Output from a board has its address redacted."""

    def __init__(self, ssh):
        self.ssh = ssh

    def redact(self, text):
        return redact_target(text, self.ssh)

    def cmd(self, argv):
        if not self.ssh:
            return argv
        return ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=15", self.ssh, shlex.join(argv)]

    def run(self, argv, timeout=None, stdin=None):
        r = subprocess.run(self.cmd(argv), capture_output=True, text=True, timeout=timeout,
                           input=stdin)
        if self.ssh:
            r.stdout, r.stderr = self.redact(r.stdout), self.redact(r.stderr)
        return r


def snapshot(m, platform):
    parts = []
    if platform["remote"]:
        with open(os.path.join(LAB, "inventory.sh")) as f:
            r = m.run(["sh", "-s"], timeout=300, stdin=f.read())
    else:
        r = subprocess.run(["sh", os.path.join(LAB, "inventory-workstation.sh")],
                           capture_output=True, text=True, timeout=300)
    parts.append(r.stdout)
    for argv in (["cat", "/proc/loadavg"], ["free", "-b"], ["df", "-B1", "/"], ["uptime"],
                 ["docker", "ps", "--filter", "name=armv6test", "--format", "{{.Names}} {{.Status}}"],
                 ["sh", "-c", "echo other running containers: $(docker ps -q | wc -l)"]):
        r = m.run(argv, timeout=60)
        parts.append(f"\n## {' '.join(argv)}\n{r.stdout}{r.stderr}")
    if platform["remote"]:
        for v in ("get_throttled", "measure_temp", "measure_clock arm", "measure_volts core"):
            r = m.run(["vcgencmd"] + v.split(), timeout=60)
            parts.append(f"## vcgencmd {v}\n{r.stdout}")
        r = m.run(["systemctl", "is-system-running"], timeout=60)
        parts.append(f"## systemctl is-system-running\n{r.stdout}")
    return "".join(parts)


def kernel_log_lines(m):
    r = m.run(["dmesg"], timeout=60)
    if r.returncode != 0:
        return None
    return r.stdout.splitlines()


def classify_raw(rc, stopped):
    if stopped:
        return {"stopped_at_limit": True, "exit_code": None, "signal": None}
    sig = rc - 128 if 128 < rc < 128 + 65 else None
    return {"stopped_at_limit": False, "exit_code": rc, "signal": sig}


def docker_run(m, platform, ref, name, argv, limit, outdir, tag, docker_platform="linux/arm/v6"):
    # docker_platform: only protocol 1.22's arm/v7 build passes another value.
    base = ["docker", "run", "--rm", "--init", "--name", name, "--network", "none", "--dns", "192.0.2.1", "--dns-search", ".", "--platform", docker_platform]
    if platform["qemu_cpu"]:
        base += ["-e", f"QEMU_CPU={platform['qemu_cpu']}"]
    if argv:
        base += ["--entrypoint", argv[0], ref] + argv[1:]
    else:
        base += [ref]
    start = utc()
    t0 = time.monotonic()
    stopped = False
    try:
        r = m.run(base, timeout=limit)
        out, err, rc = r.stdout, r.stderr, r.returncode
    except subprocess.TimeoutExpired as e:
        stopped = True
        out = (e.stdout or b"").decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
        err = (e.stderr or b"").decode("utf-8", "replace") if isinstance(e.stderr, bytes) else (e.stderr or "")
        rc = None
        out, err = m.redact(out), m.redact(err)
    wall = time.monotonic() - t0
    if stopped:
        m.run(["docker", "stop", "-t", "2", name], timeout=60)
        m.run(["docker", "rm", "-f", name], timeout=60)
    with open(os.path.join(outdir, f"{tag}.stdout"), "w") as f:
        f.write(out)
    with open(os.path.join(outdir, f"{tag}.stderr"), "w") as f:
        f.write(err)
    rec = {"start_utc": start, "wall_s": round(wall, 3), "command": base}
    rec.update(classify_raw(rc, stopped))
    return rec


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--platform", required=True, choices=sorted(PLATFORMS))
    ap.add_argument("--ssh", help="user@host for a board (P3, P4)")
    ap.add_argument("--repeats", type=int, default=REPEATS)
    ap.add_argument("--only", nargs="*", help="limit to these control IDs (for reruns of inconsistent tests)")
    a = ap.parse_args()
    platform = PLATFORMS[a.platform]
    if platform["remote"] != bool(a.ssh):
        ap.error("boards need --ssh; workstation platforms must not use it")
    m = Machine(a.ssh)
    images = [c for c in CONTROL_SET if not a.only or c["id"] in a.only]

    day = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    n = 1
    while os.path.exists(os.path.join(LAB, "runs", f"{day}-{a.platform}-{n}")):
        n += 1
    run_id = f"{day}-{a.platform}-{n}"
    rdir = os.path.join(LAB, "runs", run_id)
    odir = os.path.join(rdir, "output")
    os.makedirs(odir)
    print(f"run {run_id}: {platform['desc']}", flush=True)

    harness_commit = subprocess.run(["git", "-C", LAB, "rev-parse", "--short", "HEAD"],
                                    capture_output=True, text=True).stdout.strip()
    config = {"run_id": run_id, "protocol_version": PROTOCOL_VERSION, "platform": a.platform,
              "platform_desc": platform["desc"], "qemu_cpu": platform["qemu_cpu"],
              "repeats": a.repeats, "t1_limit_s": T1_LIMIT, "t2_limit_s": T2_LIMIT,
              "harness_commit": harness_commit, "started_utc": utc(),
              "control_set": [{k: c[k] for k in ("id", "image", "digest")} | {"t2": [t["file"] for t in c["t2"]]}
                              for c in images]}

    with open(os.path.join(rdir, "before.txt"), "w") as f:
        f.write(snapshot(m, platform))
    klog_before = kernel_log_lines(m)
    config["kernel_log_readable"] = klog_before is not None

    runs = open(os.path.join(rdir, "runs.jsonl"), "w")
    pulls, preexisting = [], set()
    infra_streak = 0
    for c in images:
        ref = f"{c['image']}@{c['digest']}"
        if m.run(["docker", "image", "inspect", ref], timeout=60).returncode == 0:
            preexisting.add(ref)
        t0 = time.monotonic()
        r = m.run(["docker", "pull", "--platform", "linux/arm/v6", ref], timeout=3600)
        pull = {"id": c["id"], "ref": ref, "preexisting": ref in preexisting, "exit_code": r.returncode,
                "wall_s": round(time.monotonic() - t0, 3)}
        size = m.run(["docker", "image", "inspect", "--format", "{{.Size}}", ref], timeout=60)
        pull["size_bytes"] = int(size.stdout.strip()) if size.returncode == 0 and size.stdout.strip().isdigit() else None
        pulls.append(pull)
        print(f"  pull {c['id']}: exit {r.returncode}, {pull['wall_s']} s", flush=True)
        if r.returncode != 0:
            pull["stderr"] = r.stderr[-2000:]
            continue

        tests = [("T1", None, None, T1_LIMIT)] + [("T2", t["file"], t["argv"], T2_LIMIT) for t in c["t2"]]
        for ti, (test, file, argv, limit) in enumerate(tests):
            for rep in range(1, a.repeats + 1):
                tag = f"{c['id']}-{test}-{ti}-r{rep}"
                name = f"armv6test-{uuid.uuid4().hex[:12]}"
                rec = docker_run(m, platform, ref, name, argv, limit, odir, tag)
                rec.update({"run_id": run_id, "platform": a.platform, "image_id": c["id"], "ref": ref,
                            "test": test, "file": file, "repeat": rep})
                runs.write(json.dumps(rec) + "\n")
                runs.flush()
                infra = (rec["exit_code"] in (125, 126, 127))
                infra_streak = infra_streak + 1 if infra else 0
                print(f"  {tag}: exit={rec['exit_code']} signal={rec['signal']} "
                      f"stopped={rec['stopped_at_limit']} {rec['wall_s']} s", flush=True)
                if infra_streak >= 3:
                    print("STOP: 3 infrastructure failures in a row (protocol section 9)", flush=True)
                    config["stopped_early"] = "3 infra failures in a row"
                    break
            if config.get("stopped_early"):
                break
        if config.get("stopped_early"):
            break
    runs.close()

    with open(os.path.join(rdir, "after.txt"), "w") as f:
        f.write(snapshot(m, platform))
    klog_after = kernel_log_lines(m)
    if klog_before is not None and klog_after is not None:
        new = klog_after[len(klog_before):] if len(klog_after) >= len(klog_before) else klog_after
        with open(os.path.join(rdir, "kernel-log.txt"), "w") as f:
            f.write("".join(l + "\n" for l in new if KERNEL_LOG_RE.search(l)))

    for p in pulls:
        if not p["preexisting"] and p["exit_code"] == 0:
            r = m.run(["docker", "image", "rm", p["ref"]], timeout=300)
            p["removed"] = r.returncode == 0
    config["pulls"] = pulls
    config["finished_utc"] = utc()
    with open(os.path.join(rdir, "config.json"), "w") as f:
        json.dump(config, f, indent=1)
    print(f"done: {rdir}", flush=True)


if __name__ == "__main__":
    main()
