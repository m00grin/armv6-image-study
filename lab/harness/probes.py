#!/usr/bin/env python3
"""Test T5 (protocol 1.5): run every instruction probe on one platform.

    python3 -E -s lab/harness/probes.py --platform P1
    python3 -E -s lab/harness/probes.py --platform P3 --ssh <user>@<board>

Each probe in armv6study-probe:1.5 runs 5 times (--rm --init --network none,
30 s limit). Outcome: ok (exit 0), crash-sigill, crash-other, error, timeout,
infra, as in protocol section 6. Expected outcomes: lab/probes/EXPECTED.md.

    --set 1.13: the protocol 1.13 probes (lab/probes-1.13/, image
    armv6study-probe:1.13), which exit with r0 as status; outcome exit-<n>
    instead of ok/error. Expected: lab/probes-1.13/EXPECTED.md.
"""

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
import time
import uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from run import LAB, PLATFORMS, Machine, docker_run, kernel_log_lines, snapshot, utc, KERNEL_LOG_RE  # noqa: E402

PROTOCOL_VERSION = "1.17"
SETS = {
    "1.5": {"image": "armv6study-probe:1.5", "dir": "probes", "exit_status": False,
            "ids": {"sha256:d690f16294f4d0fe63ad57bcee8987dd957009fff89c39859ba2bf71708563ae",   # list
                    "sha256:3ed1d580f213f42a8090c73c4a39449640c3db223c1f94ef59d223cc89a6ea7d",   # manifest
                    "sha256:7e73f5e90b041f700b69df6b8c97061851106ad79edf294ac5a2e7b87ed4e3d0"}},  # config
    "1.13": {"image": "armv6study-probe:1.13", "dir": "probes-1.13", "exit_status": True,
             "ids": {"sha256:416c62532db07e7d84aca5b3ee44a1b76ab879ea36285f5b4ab60987d299bfbe",   # list
                     "sha256:6f11f360395307da564aea8a152f85b8d381bdba502c5e439f32e9fa59d6f34f",   # manifest
                     "sha256:1668f78982a8f8b1b116b6db6333a03cc757c568449e04f8b7274091f0f3ea24"}},  # config
    "1.14": {"image": "armv6study-probe:1.14", "dir": "probes-1.14", "exit_status": True,
             "ids": {"sha256:acd7db3663f96662492778aa6880b86d013ad3ec8997ac2474802734ea58e5b5",   # list
                     "sha256:2beb485a8f7e80e7b87f2bd9b5d44941223a60ba80aa7ac6abbf7e0917c194b8",   # manifest
                     "sha256:57ae66949aef8c8e0f68550651cd697a7b237bdf1afdd6575df67fc03eca467d"}},  # config
}
REPEATS = 5
LIMIT = 30


def outcome(rec, exit_status=False):
    if rec["stopped_at_limit"]:
        return "timeout"
    if rec["exit_code"] in (125, 126, 127):
        return "infra"
    if rec["signal"] == 4:
        return "crash-sigill"
    if rec["signal"]:
        return "crash-other"
    if exit_status:
        return f"exit-{rec['exit_code']}"
    return "ok" if rec["exit_code"] == 0 else "error"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--platform", required=True, choices=sorted(PLATFORMS))
    ap.add_argument("--ssh")
    ap.add_argument("--set", default="1.5", choices=sorted(SETS))
    a = ap.parse_args()
    ps = SETS[a.set]
    IMAGE, IMAGE_IDS = ps["image"], ps["ids"]
    IMAGE_TAR = os.path.join(LAB, "tools", "images", IMAGE.replace(":", "-") + ".tar.gz")
    PROBES = sorted(l.split()[1][4:] for l in open(os.path.join(LAB, ps["dir"], "SHA256SUMS")))
    platform = PLATFORMS[a.platform]
    if platform["remote"] != bool(a.ssh):
        ap.error("boards need --ssh; workstation platforms must not use it")
    m = Machine(a.ssh)
    day = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    n = 1
    kind = {"1.5": "probes", "1.13": "probes113", "1.14": "probes114"}[a.set]
    while os.path.exists(os.path.join(LAB, "runs", f"{day}-{kind}-{a.platform}-{n}")):
        n += 1
    run_id = f"{day}-{kind}-{a.platform}-{n}"
    rdir = os.path.join(LAB, "runs", run_id)
    odir = os.path.join(rdir, "output")
    os.makedirs(odir)
    print(f"run {run_id}", flush=True)
    config = {"run_id": run_id, "protocol_version": PROTOCOL_VERSION, "test": "T5", "probe_set": a.set, "platform": a.platform,
              "platform_desc": platform["desc"], "qemu_cpu": platform["qemu_cpu"], "image": IMAGE,
              "expected_image_ids": sorted(IMAGE_IDS), "probes": PROBES, "repeats": REPEATS,
              "limit_s": LIMIT, "started_utc": utc()}
    have = m.run(["docker", "image", "inspect", "--format", "{{.Id}}", IMAGE], timeout=60)
    if have.returncode != 0 and platform["remote"]:
        t0 = time.monotonic()
        with open(IMAGE_TAR, "rb") as f:
            r = subprocess.run(m.cmd(["sh", "-c", "gunzip | docker load"]), stdin=f, capture_output=True,
                               timeout=1800)
        config["image_transfer"] = {"exit_code": r.returncode, "wall_s": round(time.monotonic() - t0, 3)}
        have = m.run(["docker", "image", "inspect", "--format", "{{.Id}}", IMAGE], timeout=60)
    config["image_id"] = have.stdout.strip()
    if config["image_id"] not in IMAGE_IDS:
        print(f"STOP: image ID {config['image_id']!r} is not one of {sorted(IMAGE_IDS)}", flush=True)
        config["stopped_early"] = "probe image mismatch"
        json.dump(config, open(os.path.join(rdir, "config.json"), "w"), indent=1)
        return 1
    with open(os.path.join(rdir, "before.txt"), "w") as f:
        f.write(snapshot(m, platform))
    klog_before = kernel_log_lines(m)
    config["kernel_log"] = "available" if klog_before is not None else "unavailable"
    runs = open(os.path.join(rdir, "runs.jsonl"), "w")
    infra_streak = 0
    for rep in range(1, REPEATS + 1):
        for probe in PROBES:
            thr = m.run(["vcgencmd", "get_throttled"], timeout=60).stdout.strip() if platform["remote"] else None
            tag = f"T5-{probe}-r{rep}"
            rec = docker_run(m, platform, IMAGE, f"armv6test-{uuid.uuid4().hex[:12]}", [f"/probes/{probe}"],
                             LIMIT, odir, tag)
            rec.update({"run_id": run_id, "platform": a.platform, "test": "T5", "probe": probe, "repeat": rep,
                        "throttled_before": thr})
            rec["outcome"] = outcome(rec, ps["exit_status"])
            runs.write(json.dumps(rec) + "\n")
            runs.flush()
            print(f"  {tag}: {rec['outcome']} exit={rec['exit_code']} {rec['wall_s']} s", flush=True)
            infra_streak = infra_streak + 1 if rec["outcome"] == "infra" else 0
            if infra_streak >= 3:
                config["stopped_early"] = "3 infra failures in a row"
            elif thr and thr != "throttled=0x0":
                config["stopped_early"] = f"throttling: {thr}"
            if config.get("stopped_early"):
                print(f"STOP: {config['stopped_early']} (protocol section 9)", flush=True)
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
    config["finished_utc"] = utc()
    json.dump(config, open(os.path.join(rdir, "config.json"), "w"), indent=1)
    print(f"done: {rdir}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
