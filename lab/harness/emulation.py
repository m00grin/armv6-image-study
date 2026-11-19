#!/usr/bin/env python3
"""Protocol 1.18, E1 to E3 (proposals/emulation-1.18.md, section 3).

    python3 -E -s lab/harness/emulation.py --qemu E1 --cpu default
    python3 -E -s lab/harness/emulation.py --qemu E1 --cpu arm1176

Runs one QEMU's qemu-arm directly (not through the host's binfmt) in a container
with --init --network none, on each probe and on `uname -m` (busybox from the
T6 base image's arm/v6 root, through -L), 5 times each. Outcome exit-<n>, or
sigill for status 132. Records lab/runs/<date>-emulation-<E>-<cpu>-<n>/.
"""

import argparse
import datetime as dt
import hashlib
import json
import os
import subprocess
import sys
import tarfile
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from run import LAB, utc  # noqa: E402

QEMU = {
    "E1": "docker.io/tonistiigi/binfmt@sha256:400a4873b838d1b89194d982c45e5fb3cda4593fbfd7e08a02e76b03b21166f0",
    "E2": "docker.io/tonistiigi/binfmt@sha256:de293ee92375004d4b785bf906f563ea0e122354f7c2366aebfee55766093d69",
    "E3": "armv6study-qemu:11.1.2",
}
BASE = "docker.io/library/python:3.14-alpine@sha256:3e2746a947c69b870a5bda04c854e37d3f07308ec6a7b7132764b8fc677a217c"
PROBES = [("probes-1.13", "ctl-thumb1-r0"), ("probes-1.13", "thumb2-addw-r0"),
          ("probes-1.14", "thumb-cbz-r0"), ("probes-1.14", "thumb-it-r0")]
REPEATS, LIMIT = 5, 30


def sh(argv, **kw):
    return subprocess.run(argv, capture_output=True, text=True, **kw)


def check_probes():
    for d in {d for d, _ in PROBES}:
        want = dict(reversed(l.split()) for l in open(os.path.join(LAB, d, "SHA256SUMS")) if l.strip())
        for name, h in want.items():
            name = name.lstrip("*").removeprefix("bin/")
            got = hashlib.sha256(open(os.path.join(LAB, d, "bin", name), "rb").read()).hexdigest()
            if got != h:
                sys.exit(f"{d}/bin/{name}: SHA-256 {got} != {h}")


def qemu_path(image):
    cid = sh(["docker", "create", "--platform", "linux/amd64", image, "/x"], check=True).stdout.strip()
    try:
        p = subprocess.Popen(["docker", "export", cid], stdout=subprocess.PIPE)
        with tarfile.open(fileobj=p.stdout, mode="r|") as t:
            names = [m.name for m in t if m.name.endswith("/qemu-arm") or m.name == "usr/local/bin/qemu-arm"]
        p.wait()
    finally:
        sh(["docker", "rm", cid])
    if "usr/local/bin/qemu-arm" in names:  # E3: the installed copy, not the one in the build tree
        names = ["usr/local/bin/qemu-arm"]
    if len(names) != 1:
        sys.exit(f"qemu-arm in {image}: {names}")
    return "/" + names[0]


def root_fs(tmp):
    cid = sh(["docker", "create", "--platform", "linux/arm/v6", BASE, "/x"], check=True).stdout.strip()
    try:
        p = subprocess.Popen(["docker", "export", cid], stdout=subprocess.PIPE)
        subprocess.run(["tar", "-C", tmp, "-x", "--exclude=dev/*"], stdin=p.stdout, check=True)
        p.wait()
    finally:
        sh(["docker", "rm", cid])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--qemu", required=True, choices=sorted(QEMU))
    ap.add_argument("--cpu", required=True, choices=["default", "arm1176"])
    a = ap.parse_args()
    check_probes()
    image = QEMU[a.qemu]
    n = 1
    while True:
        out = os.path.join(LAB, "runs", f"{dt.date.today()}-emulation-{a.qemu}-{a.cpu}-{n}")
        if not os.path.exists(out):
            break
        n += 1
    os.makedirs(out)
    qemu = qemu_path(image)
    env = [] if a.cpu == "default" else ["-e", "QEMU_CPU=arm1176"]
    base = ["docker", "run", "--rm", "--init", "--network", "none", "--platform", "linux/amd64",
            "--entrypoint", qemu]
    meta = {"protocol_version": "1.18", "qemu": a.qemu, "image": image, "qemu_path": qemu, "cpu": a.cpu,
            "image_id": sh(["docker", "image", "inspect", "--format", "{{.Id}}", image]).stdout.strip(),
            "version": sh(base + [image, "--version"], timeout=60).stdout.strip().splitlines()[:1],
            "started_utc": utc()}
    with tempfile.TemporaryDirectory() as tmp:
        root_fs(tmp)
        cases = [(name, ["-v", f"{os.path.join(LAB, d, 'bin')}:/p:ro"], [f"/p/{name}"]) for d, name in PROBES]
        cases.append(("uname-m", ["-v", f"{tmp}:/rootfs:ro"], ["-L", "/rootfs", "/rootfs/bin/busybox", "uname", "-m"]))
        with open(os.path.join(out, "runs.jsonl"), "w") as f:
            for name, vol, argv in cases:
                for i in range(1, REPEATS + 1):
                    r = sh(base + env + vol + [image] + argv, timeout=LIMIT)
                    o = ("sigill" if r.returncode == 132 else f"exit-{r.returncode}") if name != "uname-m" else \
                        (r.stdout.strip() if r.returncode == 0 else f"exit-{r.returncode}")
                    rec = {"case": name, "run": i, "exit_code": r.returncode, "outcome": o,
                           "stdout": r.stdout[-200:], "stderr": r.stderr[-300:], "utc": utc()}
                    f.write(json.dumps(rec) + "\n")
                    print(a.qemu, a.cpu, name, i, o, flush=True)
    meta["finished_utc"] = utc()
    json.dump(meta, open(os.path.join(out, "meta.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
