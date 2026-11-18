#!/usr/bin/env python3
"""Run the protocol 1.3 benchmarks on one machine.

    python3 -E -s lab/harness/bench.py --platform P3 --ssh <user>@<board>
    python3 -E -s lab/harness/bench.py --platform P1          (CPU and memory only)

Every benchmark runs 10 times inside armv6study-bench:1.3 with
--rm --init --network none. Raw tool output (JSON for fio) is kept for every run.

Settings (fixed for protocol 1.3):
  cpu-1      sysbench cpu --cpu-max-prime=20000 --threads=1 --time=10
  cpu-all    sysbench cpu --cpu-max-prime=20000 --threads=<cores> --time=10
  memory     sysbench memory --memory-block-size=1M --memory-total-size=2G --threads=1
  storage, boards only, on a named Docker volume (ext4 on the SD card), O_DIRECT,
  synchronous I/O, queue depth 1, test file 1 GiB (larger than the boards' memory):
  seq-write  fio --rw=write     --bs=1M --size=1G --end_fsync=1
  seq-read   fio --rw=read      --bs=1M --size=1G
  rand-read  fio --rw=randread  --bs=4k --size=1G --runtime=30 --time_based
  rand-write fio --rw=randwrite --bs=4k --size=1G --runtime=30 --time_based
The volume is removed at the end.
On the workstation (protocol 1.4, section 6) each container is capped at 2 GiB of
memory and 512 processes, and the run refuses to start unless the machine is idle
and the tier 1 scan has finished.
"""

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from run import LAB, PLATFORMS, Machine, snapshot, utc  # noqa: E402

IMAGE = "armv6study-bench:1.3"
# The same image has two digests: its manifest (what Docker's containerd image store,
# used on the workstation, reports as the image ID) and its config (what the classic
# overlay2 store, used on the boards, reports). Either one identifies this exact image.
IMAGE_IDS = {"sha256:1ccc978984c93899d8dec663fb653e01fa3077c791fd892273d1f16728c013d1",   # manifest
             "sha256:77ffa5061cebc0142b5f4491e84821c1b5e554dc847e0b9dfdfcd516e35385f0"}   # config
IMAGE_TAR = os.path.join(LAB, "tools", "images", "armv6study-bench-1.3.tar.gz")
REPEATS = 10
VOLUME = "armv6study-bench-data"
# Workstation only (protocol 1.4, section 6): caps per container, and when not to start.
WS_LIMITS = ["--memory", "2g", "--memory-swap", "2g", "--pids-limit", "512"]
WS_MIN_AVAILABLE_GIB = 8
WS_MAX_LOAD1 = 2.0
SCAN_PATTERN = "^python3 -E -s scan.py"


def workstation_ok():
    """Return None if the workstation is idle enough to benchmark, else the reason."""
    avail = None
    for ln in open("/proc/meminfo"):
        if ln.startswith("MemAvailable:"):
            avail = int(ln.split()[1]) / 1024 / 1024
    load1 = os.getloadavg()[0]
    scan = subprocess.run(["pgrep", "-f", SCAN_PATTERN], capture_output=True, text=True).stdout.split()
    if avail is None or avail < WS_MIN_AVAILABLE_GIB:
        return f"available memory {avail} GiB is under {WS_MIN_AVAILABLE_GIB} GiB"
    if load1 > WS_MAX_LOAD1:
        return f"1-minute load average {load1:.2f} is over {WS_MAX_LOAD1}"
    if scan:
        return f"the scan is still running (pid {', '.join(scan)})"
    return None
FIO = ["fio", "--name=t", "--filename=/data/testfile", "--direct=1", "--ioengine=psync",
       "--iodepth=1", "--output-format=json"]


def benchmarks(cores, storage):
    b = [("cpu-1", ["sysbench", "cpu", "--cpu-max-prime=20000", "--threads=1", "--time=10", "run"]),
         ("cpu-all", ["sysbench", "cpu", "--cpu-max-prime=20000", f"--threads={cores}", "--time=10", "run"]),
         ("memory", ["sysbench", "memory", "--memory-block-size=1M", "--memory-total-size=2G",
                     "--threads=1", "run"])]
    if storage:
        b += [("seq-write", FIO + ["--rw=write", "--bs=1M", "--size=1G", "--end_fsync=1"]),
              ("seq-read", FIO + ["--rw=read", "--bs=1M", "--size=1G"]),
              ("rand-read", FIO + ["--rw=randread", "--bs=4k", "--size=1G", "--runtime=30", "--time_based"]),
              ("rand-write", FIO + ["--rw=randwrite", "--bs=4k", "--size=1G", "--runtime=30", "--time_based"])]
    return b


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--platform", required=True, choices=sorted(PLATFORMS))
    ap.add_argument("--ssh")
    a = ap.parse_args()
    platform = PLATFORMS[a.platform]
    if platform["remote"] != bool(a.ssh):
        ap.error("boards need --ssh; workstation platforms must not use it")
    m = Machine(a.ssh)
    storage = platform["remote"]
    if not platform["remote"]:
        why = workstation_ok()
        if why:
            print(f"STOP before starting: {why}", flush=True)
            return 1

    day = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    n = 1
    while os.path.exists(os.path.join(LAB, "runs", f"{day}-bench-{a.platform}-{n}")):
        n += 1
    run_id = f"{day}-bench-{a.platform}-{n}"
    rdir = os.path.join(LAB, "runs", run_id)
    odir = os.path.join(rdir, "output")
    os.makedirs(odir)
    print(f"run {run_id}", flush=True)

    config = {"run_id": run_id, "protocol_version": "1.13.1", "platform": a.platform,
              "qemu_cpu": platform["qemu_cpu"], "image": IMAGE, "expected_image_ids": sorted(IMAGE_IDS),
              "repeats": REPEATS, "started_utc": utc()}

    # Make sure the board has the exact same image, copied from the workstation.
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
        config["stopped_early"] = "tools image mismatch"
        json.dump(config, open(os.path.join(rdir, "config.json"), "w"), indent=1)
        return 1

    cores = int(m.run(["nproc"], timeout=60).stdout.strip())
    config["cores"] = cores
    with open(os.path.join(rdir, "before.txt"), "w") as f:
        f.write(snapshot(m, platform))
    if storage:
        m.run(["docker", "volume", "create", VOLUME], timeout=60)

    out = open(os.path.join(rdir, "bench.jsonl"), "w")
    base = ["docker", "run", "--rm", "--init", "--network", "none", "--dns", "192.0.2.1", "--dns-search", ".", "--platform", "linux/arm/v6"]
    if platform["qemu_cpu"]:
        base += ["-e", f"QEMU_CPU={platform['qemu_cpu']}"]
    if not platform["remote"]:
        base += WS_LIMITS
        config["workstation_limits"] = WS_LIMITS
    if storage:
        base += ["-v", f"{VOLUME}:/data"]
    for rep in range(1, REPEATS + 1):
        for name, argv in benchmarks(cores, storage):
            if platform["remote"]:
                thr = m.run(["vcgencmd", "get_throttled"], timeout=60).stdout.strip()
                temp = m.run(["vcgencmd", "measure_temp"], timeout=60).stdout.strip()
            else:
                thr = temp = None
            t0 = time.monotonic()
            start = utc()
            r = m.run(base + [IMAGE] + argv, timeout=900)
            wall = time.monotonic() - t0
            tag = f"{name}-r{rep}"
            open(os.path.join(odir, f"{tag}.stdout"), "w").write(r.stdout)
            open(os.path.join(odir, f"{tag}.stderr"), "w").write(r.stderr)
            rec = {"run_id": run_id, "benchmark": name, "repeat": rep, "start_utc": start,
                   "wall_s": round(wall, 3), "exit_code": r.returncode,
                   "throttled_before": thr, "temp_before": temp}
            out.write(json.dumps(rec) + "\n")
            out.flush()
            print(f"  {tag}: exit {r.returncode}, {wall:.1f} s {temp or ''} {thr or ''}", flush=True)
            if thr and thr != "throttled=0x0":
                print("STOP: board reports throttling (protocol section 9)", flush=True)
                config["stopped_early"] = f"throttling: {thr}"
                break
        if config.get("stopped_early"):
            break
    out.close()

    if storage:
        m.run(["docker", "volume", "rm", VOLUME], timeout=120)
    with open(os.path.join(rdir, "after.txt"), "w") as f:
        f.write(snapshot(m, platform))
    config["finished_utc"] = utc()
    json.dump(config, open(os.path.join(rdir, "config.json"), "w"), indent=1)
    print(f"done: {rdir}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
