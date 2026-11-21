#!/usr/bin/env python3
"""T13 (protocol 1.20, proposals/webpfix-1.20.md): libwebp's CMake fix, built and run.

    python3 -E -s lab/harness/webpfix.py build             (B and F, on the workstation)
    python3 -E -s lab/harness/webpfix.py run --platform E  (P1 and P2, in containers)
    python3 -E -s lab/harness/webpfix.py run --platform P3 (natively on the Zero 2 W)
    python3 -E -s lab/harness/webpfix.py run --platform P4 (natively on the Zero W)

build: clones libwebp, checks both commits, `git archive`s each into a new
context, builds lab/webp/Dockerfile.build-1.20 for linux/arm/v6, and copies
/out to lab/webp/build-1.20/<B|F>/ (libraries git-ignored; build.json has their
SHA-256). run: for each build, neon.py once, then decode.py on W1 and W2, 5
repeats each, with LD_LIBRARY_PATH at that build. Board targets come from
boards.env through batch.boards() and are never printed or recorded.
Records: lab/runs/<date>-webpfix-<platform>-<n>/.
"""

import argparse
import datetime as dt
import hashlib
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import batch  # noqa: E402
from webp import FILES, LIMIT, REF_FILE, REPEATS, WEBP, classify, run_cmd, ssh, utc  # noqa: E402

LAB = os.path.dirname(HERE)
PROTOCOL_VERSION = "1.20"
REPO = "https://chromium.googlesource.com/webm/libwebp"
COMMITS = {"B": "ef1ef5a8d2a926e0fbdb5768a56d0310c2822284", "F": "129bfbabbeabd361b7dc88cafaa73660c05d847a"}
OUT = os.path.join(WEBP, "build-1.20")
BASE = "armv6study-webp-trixie:1.9"
CAPS = ["--memory", "2g", "--memory-swap", "2g", "--pids-limit", "512"]
QEMU = {"P1": None, "P2": "arm1176"}
BOARD = {"P3": "zero2w", "P4": "zerow"}


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def build():
    rec = {"protocol_version": PROTOCOL_VERSION, "repo": REPO, "commits": COMMITS, "started_utc": utc()}
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, "libwebp")
        subprocess.run(["git", "clone", "-q", REPO, src], check=True)
        for name, c in COMMITS.items():
            got = subprocess.run(["git", "-C", src, "rev-parse", f"{c}^{{commit}}"], capture_output=True,
                                 text=True, check=True).stdout.strip()
            if got != c:
                sys.exit(f"{name}: {got} != {c}")
        parent = subprocess.run(["git", "-C", src, "rev-parse", f"{COMMITS['F']}^"], capture_output=True,
                                text=True, check=True).stdout.strip()
        if parent != COMMITS["B"]:
            sys.exit(f"B is not F's parent: {parent}")
        for name, c in COMMITS.items():
            ctx = os.path.join(tmp, f"ctx-{name}")
            os.makedirs(os.path.join(ctx, "src"))
            subprocess.run(f"git -C {src} archive {c} | tar -x -C {ctx}/src", shell=True, check=True)
            tag = f"armv6study-webpfix-{name.lower()}:1.20"
            print(f"building {name} ({c[:12]})", flush=True)
            subprocess.run(["docker", "build", "--platform", "linux/arm/v6", "--progress", "plain", "-t", tag,
                            "-f", os.path.join(WEBP, "Dockerfile.build-1.20"), ctx], check=True)
            os.makedirs(OUT, exist_ok=True)
            dest = os.path.join(OUT, name)
            if os.path.exists(dest):
                sys.exit(f"{dest} exists; remove it to rebuild")
            cid = subprocess.run(["docker", "create", "--platform", "linux/arm/v6", tag, "/x"],
                                 capture_output=True, text=True, check=True).stdout.strip()
            try:
                subprocess.run(["docker", "cp", f"{cid}:/out", dest], check=True)
            finally:
                subprocess.run(["docker", "rm", cid], capture_output=True)
            files = {f: (os.readlink(os.path.join(dest, f)) if os.path.islink(os.path.join(dest, f))
                         else sha(os.path.join(dest, f))) for f in sorted(os.listdir(dest))}
            cfg = open(os.path.join(dest, "config.h")).read()
            rec[name] = {"image": tag, "image_id": subprocess.run(
                ["docker", "image", "inspect", "--format", "{{.Id}}", tag], capture_output=True, text=True).stdout.strip(),
                "files": files, "config_h": [l for l in cfg.splitlines() if "WEBP_HAVE_NEON" in l],
                "packages": open(os.path.join(dest, "packages.txt")).read().split("\n"),
                "gcc_target": open(os.path.join(dest, "gcc-target.txt")).read().split("\n")}
            print(f"  {name}: {rec[name]['config_h']}", flush=True)
    rec["finished_utc"] = utc()
    json.dump(rec, open(os.path.join(OUT, "build.json"), "w"), indent=1)


class Recorder:
    def __init__(self, platform):
        day = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
        n = 1
        while os.path.exists(os.path.join(LAB, "runs", f"{day}-webpfix-{platform}-{n}")):
            n += 1
        self.dir = os.path.join(LAB, "runs", f"{day}-webpfix-{platform}-{n}")
        os.makedirs(os.path.join(self.dir, "output"))
        self.f = open(os.path.join(self.dir, "runs.jsonl"), "w")
        self.n = 0

    def record(self, rec, err):
        self.n += 1
        rec["output_tag"] = f"{self.n:03d}"
        open(os.path.join(self.dir, "output", f"{self.n:03d}.err"), "w").write(err[-20000:])
        self.f.write(json.dumps(rec) + "\n")
        self.f.flush()
        print(f"  {rec['build']} {rec['platform']} {rec['what']} r{rec['repeat']}: {rec['outcome']}", flush=True)


def matrix():
    for b in COMMITS:
        yield b, "neon.py", 1
        for clip in FILES:
            for rep in range(1, REPEATS + 1):
                yield b, clip, rep


def outcome(rc, stopped, parsed, what, ref):
    if what == "neon.py":
        return classify(rc, stopped, parsed, None)
    return classify(rc, stopped, parsed, ref[what])


def run_e(rec, ref):
    for platform in ("P1", "P2"):
        for b, what, rep in matrix():
            cmd = ["docker", "run", "--rm", "--init", "--network", "none", "--dns", "192.0.2.1", "--dns-search", ".",
                   "--platform", "linux/arm/v6"] + CAPS + ["-v", f"{os.path.join(OUT, b)}:/lib120:ro",
                   "-v", f"{os.path.join(WEBP, 'neon.py')}:/t13/neon.py:ro", "-e", "LD_LIBRARY_PATH=/lib120"]
            if QEMU[platform]:
                cmd += ["-e", f"QEMU_CPU={QEMU[platform]}"]
            cmd += [BASE, "timeout", str(LIMIT), "python3", "-I"]
            cmd += ["/t13/neon.py"] if what == "neon.py" else ["/t10/decode.py", f"/t10/{what}"]
            start = utc()
            rc, stopped, parsed, err, wall, _ = run_cmd(cmd)
            stopped = stopped or rc == 124
            rec.record({"test": "T13", "build": b, "platform": platform, "what": what, "repeat": rep,
                        "outcome": outcome(rc, stopped, parsed, what, ref), "exit_code": rc, "result": parsed,
                        "start_utc": start, "wall_s": round(wall, 3)}, err)


def run_board(rec, cfg, platform, target, ref):
    if not batch.check_ready(platform, target, lambda m: print(m.replace(target, "<board>"), flush=True)):
        cfg["stopped_early"] = "ready state not met"
        return
    r = ssh(target, "mktemp -d /tmp/armv6t13.XXXXXX")
    tmp = r.stdout.strip()
    if r.returncode or not tmp.startswith("/tmp/armv6t13."):
        cfg["stopped_early"] = "could not make a temporary directory on the board"
        return
    try:
        subprocess.run(["scp", "-q", "-r", "-o", "BatchMode=yes", os.path.join(WEBP, "decode.py"),
                        os.path.join(WEBP, "neon.py")] + [os.path.join(WEBP, "files", f) for f in FILES]
                       + [os.path.join(OUT, b) for b in COMMITS] + [f"{target}:{tmp}/"], check=True)
        info = ssh(target, "python3 --version; uname -m").stdout.split("\n")
        cfg["board"] = {"python": info[0], "machine": info[1]}
        for b, what, rep in matrix():
            script = "neon.py" if what == "neon.py" else f"decode.py {what}"
            start = utc()
            rc, stopped, parsed, err, wall, out = run_cmd(
                ["ssh", "-n", "-o", "BatchMode=yes", target,
                 f"cd {tmp} && LD_LIBRARY_PATH={tmp}/{b} timeout {LIMIT} python3 -I {script}; echo EXIT=$?"])
            rexit = next((int(l[5:]) for l in out.splitlines() if l.startswith("EXIT=")), None)
            limit_hit = stopped or rexit == 124
            oc = outcome(rexit, limit_hit, parsed, what, ref) if rexit is not None or limit_hit else "infra"
            rec.record({"test": "T13", "build": b, "platform": platform, "what": what, "repeat": rep,
                        "outcome": oc, "exit_code": rexit, "ssh_exit": rc, "result": parsed,
                        "start_utc": start, "wall_s": round(wall, 3)}, err)
    finally:
        ssh(target, f"rm -rf -- {tmp}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("build")
    r = sub.add_parser("run")
    r.add_argument("--platform", required=True, choices=["E", "P3", "P4"])
    a = ap.parse_args()
    if a.cmd == "build":
        build()
        return
    for b in COMMITS:
        if not os.path.exists(os.path.join(OUT, b, "libwebp.so.7")):
            sys.exit(f"build {b} missing; run `build` first")
    ref = json.load(open(REF_FILE))["rgba_md5"]
    rec = Recorder(a.platform)
    cfg = {"run_id": os.path.basename(rec.dir), "test": "T13", "protocol_version": PROTOCOL_VERSION,
           "platform": a.platform, "commits": COMMITS, "limit_s": LIMIT, "repeats": REPEATS,
           "build_json_sha256": sha(os.path.join(OUT, "build.json")), "started_utc": utc()}
    print(f"run {cfg['run_id']}", flush=True)
    if a.platform == "E":
        run_e(rec, ref)
    else:
        target = batch.boards().get(BOARD[a.platform])
        if not target:
            sys.exit(f"no {BOARD[a.platform]} entry in boards.env")
        run_board(rec, cfg, a.platform, target, ref)
    cfg["finished_utc"] = utc()
    json.dump(cfg, open(os.path.join(rec.dir, "config.json"), "w"), indent=1)
    print(f"done: {rec.n} records", flush=True)


if __name__ == "__main__":
    main()
