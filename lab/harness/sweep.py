#!/usr/bin/env python3
"""T7 (protocol 1.6): emulated startup sweep of every flagged tier 1 image.

    python3 -E -s lab/harness/sweep.py select --enriched results/tier1-enriched --out lab/sweep/t7-images.csv
    (commit the list)
    python3 -E -s lab/harness/sweep.py run --list lab/sweep/t7-images.csv [--workers 8] [--limit N]

select: every tag with status_v2 broken-at-start or broken-on-use, plus a seeded
random 10% of clean tags (negative controls), plus the calibration controls C1 and
C3 (known start-up crashes).

run: per image, pull once by its arm/v6 manifest digest (from mirror.gcr.io when
the mirror has that digest, else from the image's own registry), run T1 (own
entrypoint and command, 60 s limit) once on P1 and once on P2, add 4 more runs on
each when P1 and P2 differ or P2 is not exit-0, then remove the image. Up to
--workers images at once (protocol 1.6: outcome only; wall times are marked
parallel). Containers: --rm --init --network none --memory 2g --memory-swap 2g
--pids-limit 512. Docker Hub pulls wait while fewer than 10 pulls are left
(checked with free HEAD requests).
"""

import argparse
import concurrent.futures as cf
import csv
import datetime as dt
import json
import os
import random
import subprocess
import sys
import threading
import time
import uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from run import CONTROL_SET, LAB, utc  # noqa: E402

sys.path.insert(0, os.path.dirname(LAB))
from armv6scan.registry import Registry, parse_ref  # noqa: E402

PROTOCOL_VERSION = "1.13.1"
LIMIT = 60
EXTRA = 4
SEED = 20261117
CAPS = ["--memory", "2g", "--memory-swap", "2g", "--pids-limit", "512"]
PLATFORMS = {"P1": None, "P2": "arm1176"}
HUB_MIN_LEFT = 10
FIELDS = ["role", "ref", "repository", "registry", "armv6_digest", "status_v2"]


def select(a):
    rows, clean = [], []
    for n in sorted(os.listdir(a.enriched)):
        d = json.load(open(os.path.join(a.enriched, n)))
        row = {"ref": d["ref"], "repository": d["repository"], "registry": d["registry"],
               "armv6_digest": d["armv6_digest"], "status_v2": d["status_v2"]}
        if d["status_v2"] in ("broken-at-start", "broken-on-use"):
            rows.append(dict(row, role="flagged"))
        elif d["status_v2"] == "clean":
            clean.append(dict(row, role="clean-control"))
    rnd = random.Random(SEED)
    rows += sorted(rnd.sample(clean, round(len(clean) * 0.10)), key=lambda r: r["ref"])
    for c in CONTROL_SET:
        if c["id"] in ("C1", "C3"):
            host, repo, _ = parse_ref(c["image"] + "@" + c["digest"])
            rows.append({"role": f"calibration-{c['id']}", "ref": c["image"] + "@" + c["digest"],
                         "repository": repo, "registry": host, "armv6_digest": c["digest"],
                         "status_v2": "broken-at-start"})
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} images: {sum(r['role'] == 'flagged' for r in rows)} flagged, "
          f"{sum(r['role'] == 'clean-control' for r in rows)} clean controls (of {len(clean)}), 2 calibration")


class Runner:
    def __init__(self, rdir):
        self.rdir, self.odir = rdir, os.path.join(rdir, "output")
        os.makedirs(self.odir)
        self.lock, self.hub_lock = threading.Lock(), threading.Lock()
        self.runs = open(os.path.join(rdir, "runs.jsonl"), "w")
        self.pulls = open(os.path.join(rdir, "pulls.jsonl"), "w")

    def write(self, f, rec):
        with self.lock:
            f.write(json.dumps(rec) + "\n")
            f.flush()

    def wait_hub(self, row):
        with self.hub_lock:
            reg = Registry(row["registry"], row["repository"], min_remaining=0)
            while True:
                left = reg.allowance(row["armv6_digest"])
                if left is None or left >= HUB_MIN_LEFT:
                    return left
                time.sleep(60)

    def pull(self, row):
        hub = row["registry"] == "registry-1.docker.io"
        refs = []
        if hub:
            try:
                Registry("mirror.gcr.io", row["repository"], min_remaining=0).head_manifest(row["armv6_digest"])
                refs.append(("mirror.gcr.io", f"mirror.gcr.io/{row['repository']}@{row['armv6_digest']}"))
            except Exception:  # noqa: BLE001  (not on the mirror: use Docker Hub)
                pass
        own = row["ref"].split("@")[0].rsplit(":", 1)[0] if ":" in row["ref"].split("@")[0].split("/")[-1] \
            else row["ref"].split("@")[0]
        refs.append((row["registry"], f"{own}@{row['armv6_digest']}"))
        for source, ref in refs:
            # Never remove an image that was here before the sweep.
            if subprocess.run(["docker", "image", "inspect", ref], capture_output=True).returncode == 0:
                self.write(self.pulls, {"ref": row["ref"], "pulled_as": ref, "source": "preexisting",
                                        "exit_code": 0, "end_utc": utc()})
                return ref, True
            left = self.wait_hub(row) if source == "registry-1.docker.io" else None
            t0 = time.monotonic()
            r = subprocess.run(["docker", "pull", "-q", "--platform", "linux/arm/v6", ref],
                               capture_output=True, text=True, timeout=3600)
            self.write(self.pulls, {"ref": row["ref"], "pulled_as": ref, "source": source,
                                    "hub_left_before": left, "exit_code": r.returncode,
                                    "wall_s": round(time.monotonic() - t0, 3), "stderr": r.stderr[-500:],
                                    "end_utc": utc()})
            if r.returncode == 0:
                return ref, False
        return None, False

    def t1(self, row, ref, platform, rep):
        name = f"armv6test-{uuid.uuid4().hex[:12]}"
        cmd = ["docker", "run", "--rm", "--init", "--name", name, "--network", "none", "--dns", "192.0.2.1", "--dns-search", ".",
               "--platform", "linux/arm/v6"] + CAPS
        if PLATFORMS[platform]:
            cmd += ["-e", f"QEMU_CPU={PLATFORMS[platform]}"]
        cmd += [ref]
        start, t0, stopped = utc(), time.monotonic(), False
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=LIMIT)
            rc, out, err = r.returncode, r.stdout, r.stderr
        except subprocess.TimeoutExpired as e:
            stopped, rc = True, None
            out = e.stdout.decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
            err = e.stderr.decode("utf-8", "replace") if isinstance(e.stderr, bytes) else (e.stderr or "")
            subprocess.run(["docker", "rm", "-f", name], capture_output=True, timeout=120)
        wall = time.monotonic() - t0
        sig = rc - 128 if rc is not None and 128 < rc < 193 else None
        if stopped:
            oc = "running"
        elif rc in (125, 126, 127):
            oc = "infra"
        elif sig == 4:
            oc = "crash-sigill"
        elif sig:
            oc = "crash-other"
        else:
            oc = "exit-0" if rc == 0 else "error"
        tag = f"{name}"
        with open(os.path.join(self.odir, f"{tag}.out"), "w") as f:
            f.write(out[-20000:])
        with open(os.path.join(self.odir, f"{tag}.err"), "w") as f:
            f.write(err[-20000:])
        rec = {"ref": row["ref"], "role": row["role"], "status_v2": row["status_v2"], "platform": platform,
               "repeat": rep, "outcome": oc, "exit_code": rc, "signal": sig, "stopped_at_limit": stopped,
               "start_utc": start, "wall_s": round(wall, 3), "parallel": True, "output_tag": tag}
        self.write(self.runs, rec)
        return oc

    def image(self, row):
        ref, preexisting = self.pull(row)
        if not ref:
            return row["ref"], "pull-failed"
        try:
            o1, o2 = self.t1(row, ref, "P1", 1), self.t1(row, ref, "P2", 1)
            if o1 != o2 or o2 != "exit-0":
                for rep in range(2, 2 + EXTRA):
                    self.t1(row, ref, "P1", rep)
                    self.t1(row, ref, "P2", rep)
        finally:
            if not preexisting:
                subprocess.run(["docker", "image", "rm", ref], capture_output=True, timeout=300)
        return row["ref"], f"P1 {o1}, P2 {o2}"


def public_path(p):
    """Path relative to the repo, or only the file name if it lies outside (no local paths in records)."""
    rel = os.path.relpath(os.path.abspath(p), os.path.dirname(LAB))
    return rel if not rel.startswith("..") else "<outside repo>/" + os.path.basename(p)


def run(a):
    rows = list(csv.DictReader(open(a.list)))
    if a.limit:
        rows = rows[:a.limit]
    day = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    n = 1
    while os.path.exists(os.path.join(LAB, "runs", f"{day}-sweep-{n}")):
        n += 1
    rdir = os.path.join(LAB, "runs", f"{day}-sweep-{n}")
    runner = Runner(rdir)
    config = {"run_id": os.path.basename(rdir), "protocol_version": PROTOCOL_VERSION, "test": "T7",
              "list": public_path(a.list), "images": len(rows), "workers": a.workers,
              "limit_s": LIMIT, "extra_repeats": EXTRA, "caps": CAPS, "started_utc": utc()}
    print(f"run {config['run_id']}: {len(rows)} images, {a.workers} workers", flush=True)
    with cf.ThreadPoolExecutor(a.workers) as ex:
        for fut in cf.as_completed([ex.submit(runner.image, r) for r in rows]):
            ref, res = fut.result()
            print(f"  {ref[:80]}: {res}", flush=True)
    config["finished_utc"] = utc()
    json.dump(config, open(os.path.join(rdir, "config.json"), "w"), indent=1)
    print(f"done: {rdir}", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("select")
    s.add_argument("--enriched", required=True)
    s.add_argument("--out", required=True)
    r = sub.add_parser("run")
    r.add_argument("--list", required=True)
    r.add_argument("--workers", type=int, default=8)
    r.add_argument("--limit", type=int, help="only the first N images (for a tooling check)")
    a = ap.parse_args()
    if a.cmd == "run" and not 1 <= a.workers <= 8:
        ap.error("protocol 1.6 allows at most 8 workers")
    select(a) if a.cmd == "select" else run(a)


if __name__ == "__main__":
    main()
