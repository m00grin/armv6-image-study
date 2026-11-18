#!/usr/bin/env python3
"""T10 (protocol 1.9): decode W1 and W2 with each environment's own libwebp.

    python3 -E -s lab/harness/webp.py --platform E           (workstation: E-bookworm, E-trixie on P1 and P2)
    python3 -E -s lab/harness/webp.py --platform P3 --ssh <target>   (native on a board; also P4)
    python3 -E -s lab/harness/webp.py --platform P4 --ssh <target> --environments   (protocol 1.16)

E: builds armv6study-webp-<release>:1.9 FROM the imported base images with
decode.py and the two files, records the image IDs, then runs, in this order:
the reference decode (E-bookworm, P1, W1 and W2, repeat 1), the rest of the
matrix (release x P1/P2 x file x 5 repeats), and the override run (E-trixie, P2,
--force-c, each file once). Containers: --rm --init --network none, workstation
caps, 60 s limit, one at a time.

Board: copies decode.py and the files to a new temporary directory on the board,
records the SHA-256 and package version of the board's libwebp, runs each file 5
times natively (`timeout 60 python3 -I`), then removes the directory.

Environments on a board (protocol 1.16): for E-bookworm, then E-trixie, check
the ready state, load armv6study-webp-<release>:1.9 from
lab/tools/images/armv6study-webp-<release>-1.9.tar.gz (unless already there),
check that its ID is one of the saved image's own digests, run the E matrix for
that image (W1 and W2, 5 repeats; for E-trixie also --force-c once each) with
T10's container settings minus the memory caps (the boards have no memory
cgroup), then remove the image if this run loaded it.

Outcomes as protocol section 6: ok (exit 0 and the reference MD5),
ok-wrong-output, crash-sigill, crash-other, error, stopped-at-limit. Records in
lab/runs/<date>-webp-<platform>-<n>/.
"""

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.dirname(HERE)
WEBP = os.path.join(LAB, "webp")
PROTOCOL_VERSION = "1.17"
LIMIT = 60
REPEATS = 5
FILES = ["w1-lossy.webp", "w2-lossless.webp"]
CAPS = ["--memory", "2g", "--memory-swap", "2g", "--pids-limit", "512"]
QEMU = {"P1": None, "P2": "arm1176"}
REF_FILE = os.path.join(WEBP, "files", "reference.json")


def utc():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def classify(rc, stopped, parsed, ref):
    if stopped:
        return "stopped-at-limit"
    if rc is not None and rc < 0:
        rc = 128 - rc
    sig = rc - 128 if rc is not None and 128 < rc < 193 else None
    if sig == 4:
        return "crash-sigill"
    if sig:
        return "crash-other"
    if rc != 0 or not parsed:
        return "error"
    if ref and parsed.get("rgba_md5") != ref:
        return "ok-wrong-output"
    return "ok"


def run_cmd(cmd):
    t0, stopped = time.monotonic(), False
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=LIMIT + 30)
        rc, out, err = r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired as e:
        stopped, rc = True, None
        out = e.stdout.decode() if isinstance(e.stdout, bytes) else (e.stdout or "")
        err = e.stderr.decode() if isinstance(e.stderr, bytes) else (e.stderr or "")
    wall = time.monotonic() - t0
    parsed = None
    for ln in out.splitlines():
        try:
            parsed = json.loads(ln)
        except ValueError:
            pass
    return rc, stopped, parsed, err, wall, out


class Recorder:
    def __init__(self, platform):
        day = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
        n = 1
        while os.path.exists(os.path.join(LAB, "runs", f"{day}-webp-{platform}-{n}")):
            n += 1
        self.dir = os.path.join(LAB, "runs", f"{day}-webp-{platform}-{n}")
        os.makedirs(os.path.join(self.dir, "output"))
        self.runs = open(os.path.join(self.dir, "runs.jsonl"), "w")
        self.n = 0

    def record(self, rec, err):
        self.n += 1
        rec["output_tag"] = f"{self.n:03d}"
        open(os.path.join(self.dir, "output", f"{self.n:03d}.err"), "w").write(err[-20000:])
        self.runs.write(json.dumps(rec) + "\n")
        self.runs.flush()
        print(f"  {rec.get('env', rec['platform'])} {rec['platform']} {rec['clip']}"
              f"{' force-c' if rec.get('force_c') else ''} r{rec['repeat']}: {rec['outcome']}", flush=True)


def build_images():
    ids = {}
    for rel in ("bookworm", "trixie"):
        tag = f"armv6study-webp-{rel}:1.9"
        df = (f"FROM armv6study-webp-base-{rel}:1.9\n"
              "COPY decode.py /t10/decode.py\nCOPY files/w1-lossy.webp files/w2-lossless.webp /t10/\n")
        subprocess.run(["docker", "build", "--platform", "linux/arm/v6", "-q", "-t", tag, "-f", "-", WEBP],
                       input=df, text=True, check=True, capture_output=True)
        ids[rel] = subprocess.run(["docker", "image", "inspect", tag, "--format", "{{.Id}}"],
                                  capture_output=True, text=True, check=True).stdout.strip()
    return ids


def e_run(rec, rel, platform, clip, rep, ref, force_c=False):
    cmd = ["docker", "run", "--rm", "--init", "--network", "none", "--dns", "192.0.2.1", "--dns-search", ".", "--platform", "linux/arm/v6"] + CAPS
    if QEMU[platform]:
        cmd += ["-e", f"QEMU_CPU={QEMU[platform]}"]
    cmd += [f"armv6study-webp-{rel}:1.9", "timeout", str(LIMIT), "python3", "-I", "/t10/decode.py", f"/t10/{clip}"]
    if force_c:
        cmd.append("--force-c")
    start = utc()
    rc, stopped, parsed, err, wall, _ = run_cmd(cmd)
    if rc == 124:
        stopped = True
    oc = classify(rc, stopped, parsed, ref)
    rec.record({"test": "T10", "env": f"E-{rel}", "platform": platform, "clip": clip, "repeat": rep,
                "force_c": force_c, "outcome": oc, "exit_code": rc, "result": parsed, "start_utc": start,
                "wall_s": round(wall, 3)}, err)
    return parsed, oc


def workstation(cfg, rec):
    cfg["images"] = build_images()
    ref = {}
    if os.path.exists(REF_FILE):
        ref = json.load(open(REF_FILE))["rgba_md5"]
        cfg["reference"] = "existing lab/webp/files/reference.json"
    else:
        for clip in FILES:
            parsed, oc = e_run(rec, "bookworm", "P1", clip, 1, None)
            if oc != "ok" or not parsed:
                cfg["stopped_early"] = f"reference decode of {clip} gave {oc}"
                return
            ref[clip] = parsed["rgba_md5"]
        json.dump({"made_by": rec.dir.split(os.sep)[-1], "env": "E-bookworm", "platform": "P1",
                   "rgba_md5": ref}, open(REF_FILE, "w"), indent=1)
        cfg["reference"] = "made in this run (first two records)"
    for rel in ("bookworm", "trixie"):
        for platform in ("P1", "P2"):
            for clip in FILES:
                first = 2 if (rel, platform) == ("bookworm", "P1") and cfg["reference"].startswith("made") else 1
                for rep in range(first, REPEATS + 1):
                    e_run(rec, rel, platform, clip, rep, ref[clip])
    for clip in FILES:
        e_run(rec, "trixie", "P2", clip, 1, ref[clip], force_c=True)


def ssh(target, cmd, timeout=120):
    return subprocess.run(["ssh", "-n", "-o", "BatchMode=yes", "-o", "ConnectTimeout=15", target, cmd],
                          capture_output=True, text=True, timeout=timeout)


def board(cfg, rec, platform, target):
    ref = json.load(open(REF_FILE))["rgba_md5"]
    r = ssh(target, "mktemp -d /tmp/armv6t10.XXXXXX")
    tmp = r.stdout.strip()
    if r.returncode or not tmp.startswith("/tmp/armv6t10."):
        cfg["stopped_early"] = "could not make a temporary directory on the board"
        return
    try:
        subprocess.run(["scp", "-q", "-o", "BatchMode=yes", os.path.join(WEBP, "decode.py")]
                       + [os.path.join(WEBP, "files", f) for f in FILES] + [f"{target}:{tmp}/"], check=True)
        info = ssh(target, "f=$(readlink -f /usr/lib/arm-linux-gnueabihf/libwebp.so.7); basename $f; "
                           "sha256sum $f | cut -d' ' -f1; dpkg-query -W -f='${Package} ${Version}\\n' 'libwebp7*'; "
                           "python3 --version; uname -m").stdout.split("\n")
        cfg["board_libwebp"] = {"file": info[0], "sha256": info[1], "package": info[2],
                                "python": info[3], "machine": info[4]}
        for clip in FILES:
            for rep in range(1, REPEATS + 1):
                start = utc()
                cmd = ["ssh", "-n", "-o", "BatchMode=yes", target,
                       f"cd {tmp} && timeout {LIMIT} python3 -I decode.py {clip}; echo EXIT=$?"]
                rc, stopped, parsed, err, wall, out = run_cmd(cmd)
                # ssh exits 0 here; the board's exit code is on the EXIT= line.
                rexit = next((int(l[5:]) for l in out.splitlines() if l.startswith("EXIT=")), None)
                if rexit is None and not stopped:
                    rexit = rc if rc != 0 else None
                limit_hit = stopped or rexit == 124
                oc = classify(rexit, limit_hit, parsed, ref[clip]) if rexit is not None or limit_hit else "infra"
                rec.record({"test": "T10", "env": f"{platform}-native", "platform": platform, "clip": clip,
                            "repeat": rep, "force_c": False, "outcome": oc, "exit_code": rexit,
                            "ssh_exit": rc, "result": parsed, "start_utc": start, "wall_s": round(wall, 3)}, err)
    finally:
        ssh(target, f"rm -rf -- {tmp}")


def tar_ids(path):
    """Index, manifest, and config digests of a saved image (not attestations), as t6.py."""
    import tarfile
    ids = set()
    with tarfile.open(path, "r:gz") as t:
        def blob(d):
            return json.load(t.extractfile(f"blobs/sha256/{d.split(':')[1]}"))
        for m in json.load(t.extractfile("index.json"))["manifests"]:
            ids.add(m["digest"])
            todo = [blob(m["digest"])]
            while todo:
                doc = todo.pop()
                for mm in doc.get("manifests", []):
                    if mm.get("platform", {}).get("architecture") == "unknown":
                        continue
                    ids.add(mm["digest"])
                    todo.append(blob(mm["digest"]))
                if "config" in doc:
                    ids.add(doc["config"]["digest"])
    return sorted(ids)


def environments(cfg, rec, platform, target):
    sys.path.insert(0, HERE)
    import batch
    ref = json.load(open(REF_FILE))["rgba_md5"]
    cfg["environments"] = {}
    for rel in ("bookworm", "trixie"):
        tag = f"armv6study-webp-{rel}:1.9"
        tar = os.path.join(LAB, "tools", "images", f"armv6study-webp-{rel}-1.9.tar.gz")
        env = {"image": tag, "tar_sha256": None, "loaded": False}
        cfg["environments"][rel] = env
        if not batch.check_ready(platform, target, lambda m: print(m.replace(target, "<board>"), flush=True)):
            cfg["stopped_early"] = f"ready state not met before E-{rel}"
            return
        ids = tar_ids(tar)
        env["tar_ids"] = ids
        if ssh(target, f"docker image inspect {tag}").returncode != 0:
            t0 = time.monotonic()
            with open(tar, "rb") as f:
                r = subprocess.run(["ssh", "-o", "BatchMode=yes", target, "gunzip | docker load"], stdin=f,
                                   capture_output=True, text=True, timeout=7200)
            env.update({"loaded": r.returncode == 0, "load_s": round(time.monotonic() - t0, 1)})
            if r.returncode:
                cfg["stopped_early"] = f"load of {tag} failed: {r.stderr[-200:]}"
                return
        got = ssh(target, f"docker image inspect --format '{{{{.Id}}}}' {tag}").stdout.strip()
        env["board_image_id"] = got
        if got not in ids:
            cfg["stopped_early"] = f"{tag} on the board is {got}, not one of {ids}"
            return
        try:
            runs = [(clip, rep, False) for clip in FILES for rep in range(1, REPEATS + 1)]
            if rel == "trixie":
                runs += [(clip, 1, True) for clip in FILES]
            for clip, rep, force_c in runs:
                inner = (f"docker run --rm --init --network none --dns 192.0.2.1 --dns-search . --platform linux/arm/v6 "
                         f"{tag} timeout {LIMIT} python3 -I /t10/decode.py /t10/{clip}" + (" --force-c" if force_c else ""))
                start = utc()
                rc, stopped, parsed, err, wall, _ = run_cmd(["ssh", "-n", "-o", "BatchMode=yes", target, inner])
                if rc == 124:
                    stopped = True
                oc = classify(rc, stopped, parsed, ref[clip]) if rc != 255 else "infra"
                rec.record({"test": "T10", "env": f"E-{rel}", "platform": platform, "clip": clip, "repeat": rep,
                            "force_c": force_c, "outcome": oc, "exit_code": rc, "result": parsed,
                            "start_utc": start, "wall_s": round(wall, 3)}, err)
        finally:
            if env["loaded"]:
                env["removed"] = ssh(target, f"docker image rm {tag}", timeout=600).returncode == 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--platform", required=True, choices=["E", "P3", "P4"])
    ap.add_argument("--ssh")
    ap.add_argument("--environments", action="store_true", help="protocol 1.16: T10's E images on a board")
    a = ap.parse_args()
    if a.environments and a.platform == "E":
        ap.error("--environments is for a board")
    if (a.platform == "E") == bool(a.ssh):
        ap.error("--ssh is required for P3 and P4, and not allowed for E")
    rec = Recorder(a.platform)
    cfg = {"run_id": os.path.basename(rec.dir), "test": "T10", "protocol_version": PROTOCOL_VERSION,
           "platform": a.platform, "limit_s": LIMIT, "repeats": REPEATS, "files": FILES, "started_utc": utc()}
    print(f"run {cfg['run_id']}", flush=True)
    if a.platform == "E":
        workstation(cfg, rec)
    elif a.environments:
        cfg["mode"] = "environments (protocol 1.16)"
        environments(cfg, rec, a.platform, a.ssh)
    else:
        board(cfg, rec, a.platform, a.ssh)
    cfg["finished_utc"] = utc()
    json.dump(cfg, open(os.path.join(rec.dir, "config.json"), "w"), indent=1)
    print(f"done: {rec.n} runs", flush=True)


if __name__ == "__main__":
    main()
