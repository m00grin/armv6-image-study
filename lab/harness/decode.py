#!/usr/bin/env python3
"""Test T3 (protocol 1.5): decode six AV1 clips with C4's own libdav1d.

    python3 -E -s lab/harness/decode.py --platform P1
    python3 -E -s lab/harness/decode.py --platform P3 --ssh <user>@<board>

Runs `dav1d` from armv6study-decode:1.5 (C4 plus Alpine's dav1d 1.5.3-r0; the
library file is byte-identical to C4's, checked at build time) on clips A to F
(lab/decode/README.md; C and D with film grain, applied with --filmgrain 1), in
two modes: auto (dav1d picks code by CPU features) and
C only (--cpumask 0). 5 repeats each, 600 s limit per run, --rm --init
--network none. Each run's MD5 of the decoded frames is compared with the
reference from x86_64 dav1d 1.5.3 (AV1 decoding is bit-exact).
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

PROTOCOL_VERSION = "1.13.1"
IMAGE = "armv6study-decode:1.5"
# One image, three digests: the manifest list (what the workstation's containerd
# store reports), the arm/v6 manifest, and the config (what a board's overlay2
# store reports after docker load).
IMAGE_IDS = {"sha256:5da299993f1e216dc12393e18cefa2659aac8a947c5833ef99a5bf85ee4217ae",   # list
             "sha256:9c0542239a4a5f11cc015ba951f08a79770b47bf7973d6217a708ecf7bbe9a6b",   # manifest
             "sha256:18be913d01a7ccb6b61558eb5bb6b99c7e0c4d443de5093274d648b6679dd212"}   # config
IMAGE_TAR = os.path.join(LAB, "tools", "images", "armv6study-decode-1.5.tar.gz")
REFERENCE_MD5 = {"clip-a": "aa658f6366f0017d59138bba2b39558b",
                 "clip-b": "f823d16c265397f8afde6a89a50f8f1a",
                 "clip-c": "be880290d176d5f270fec53da9ecdc57",
                 "clip-d": "ad6486ced5d07d10d907f0501d1fea8f",
                 "clip-e": "eea1048fb4cd5e90a264edb917dcded4",
                 "clip-f": "09dbba7b97dd81e315a530fd2b3f49f5"}
CLIP_ARGS = {"clip-c": ["--filmgrain", "1"], "clip-d": ["--filmgrain", "1"]}
MODES = {"auto": [], "c-only": ["--cpumask", "0"]}
REPEATS = 5
LIMIT = 600


def outcome(rec, md5):
    if rec["stopped_at_limit"]:
        return "timeout"
    rc = rec["exit_code"]
    if rc in (125, 126, 127):
        return "infra"
    if rec["signal"] == 4:
        return "crash-sigill"
    if rec["signal"]:
        return "crash-other"
    if rc != 0:
        return "error"
    return "ok" if md5 == rec["reference_md5"] else "ok-wrong-output"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--platform", required=True, choices=sorted(PLATFORMS))
    ap.add_argument("--ssh")
    a = ap.parse_args()
    platform = PLATFORMS[a.platform]
    if platform["remote"] != bool(a.ssh):
        ap.error("boards need --ssh; workstation platforms must not use it")
    m = Machine(a.ssh)

    day = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    n = 1
    while os.path.exists(os.path.join(LAB, "runs", f"{day}-decode-{a.platform}-{n}")):
        n += 1
    run_id = f"{day}-decode-{a.platform}-{n}"
    rdir = os.path.join(LAB, "runs", run_id)
    odir = os.path.join(rdir, "output")
    os.makedirs(odir)
    print(f"run {run_id}", flush=True)
    config = {"run_id": run_id, "protocol_version": PROTOCOL_VERSION, "test": "T3",
              "platform": a.platform, "platform_desc": platform["desc"], "qemu_cpu": platform["qemu_cpu"],
              "image": IMAGE, "expected_image_ids": sorted(IMAGE_IDS), "reference_md5": REFERENCE_MD5,
              "modes": MODES, "clip_args": CLIP_ARGS, "repeats": REPEATS, "limit_s": LIMIT, "started_utc": utc()}

    have = m.run(["docker", "image", "inspect", "--format", "{{.Id}}", IMAGE], timeout=60)
    if have.returncode != 0 and platform["remote"]:
        t0 = time.monotonic()
        with open(IMAGE_TAR, "rb") as f:
            r = subprocess.run(m.cmd(["sh", "-c", "gunzip | docker load"]), stdin=f,
                               capture_output=True, timeout=1800)
        config["image_transfer"] = {"exit_code": r.returncode, "wall_s": round(time.monotonic() - t0, 3)}
        have = m.run(["docker", "image", "inspect", "--format", "{{.Id}}", IMAGE], timeout=60)
    config["image_id"] = have.stdout.strip()
    if config["image_id"] not in IMAGE_IDS:
        print(f"STOP: image ID {config['image_id']!r} is not one of {sorted(IMAGE_IDS)}", flush=True)
        config["stopped_early"] = "test image mismatch"
        json.dump(config, open(os.path.join(rdir, "config.json"), "w"), indent=1)
        return 1

    with open(os.path.join(rdir, "before.txt"), "w") as f:
        f.write(snapshot(m, platform))
    klog_before = kernel_log_lines(m)
    config["kernel_log"] = "available" if klog_before is not None else "unavailable"

    runs = open(os.path.join(rdir, "runs.jsonl"), "w")
    infra_streak = 0
    for rep in range(1, REPEATS + 1):
        for clip in sorted(REFERENCE_MD5):
            for mode, extra in MODES.items():
                tag = f"T3-{clip}-{mode}-r{rep}"
                if platform["remote"]:
                    thr = m.run(["vcgencmd", "get_throttled"], timeout=60).stdout.strip()
                    temp = m.run(["vcgencmd", "measure_temp"], timeout=60).stdout.strip()
                else:
                    thr = temp = None
                argv = ["dav1d", "-q", "-i", f"/clips/{clip}.ivf", "--muxer", "md5", "-o", "-"] + CLIP_ARGS.get(clip, []) + extra
                name = f"armv6test-{uuid.uuid4().hex[:12]}"
                rec = docker_run(m, platform, IMAGE, name, argv, LIMIT, odir, tag)
                out = open(os.path.join(odir, f"{tag}.stdout")).read().strip()
                rec.update({"run_id": run_id, "platform": a.platform, "test": "T3", "clip": clip,
                            "mode": mode, "repeat": rep, "md5": out or None,
                            "reference_md5": REFERENCE_MD5[clip],
                            "throttled_before": thr, "temp_before": temp})
                rec["outcome"] = outcome(rec, out)
                runs.write(json.dumps(rec) + "\n")
                runs.flush()
                print(f"  {tag}: {rec['outcome']} exit={rec['exit_code']} signal={rec['signal']} "
                      f"{rec['wall_s']} s {temp or ''} {thr or ''}", flush=True)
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
