#!/usr/bin/env python3
"""T14 (protocol 1.21, proposals/owcfix-1.21.md): a fix for open-web-calendar, built and run.

    python3 -E -s lab/harness/owcfix.py build              (B, then A; workstation)
    python3 -E -s lab/harness/owcfix.py run --platform P2  (T1 to T3 under QEMU_CPU=arm1176)
    python3 -E -s lab/harness/owcfix.py run --platform P4  (T1 to T3 on the Zero W)
    python3 -E -s lab/harness/owcfix.py cleanup --platform P4|workstation

build: clones the project at COMMIT into a new temporary directory, applies the
change (written to lab/owc/fix.patch), builds it for linux/arm/v6 under QEMU's
default CPU, saves the image to lab/tools/images/ (not committed), removes the
clone, and runs the static check A on `docker export` of the image. Records:
lab/owc/F/. run: loads the image on the target if needed (docker save/load),
checks its ID, runs T1, T2, T3 5 times each. Records: lab/runs/<date>-owcfix-<P>-<n>/.
The board target comes from boards.env through batch.boards() and is never
printed or recorded.
"""

import argparse
import datetime as dt
import gzip
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from run import LAB, PLATFORMS, Machine, docker_run, snapshot, utc  # noqa: E402
import batch  # noqa: E402

ROOT = os.path.dirname(LAB)
sys.path.insert(0, ROOT)
from armv6scan.scan import _read_tar, apply_verdict, wheel_index  # noqa: E402

PROTOCOL_VERSION = "1.21"
REPO = "https://github.com/niccokunzmann/open-web-calendar"
COMMIT = "092437dbfa3df532c624f59f518d7739db124279"
BASE = "python:3.14-alpine"
OUT = os.path.join(LAB, "owc")
REC = os.path.join(OUT, "F")
TAG = "armv6study-owc:f"
TAR = os.path.join(LAB, "tools", "images", "armv6study-owc-f.tar.gz")
REPEATS = 5
LXML = ["lxml._elementpath", "lxml.builder", "lxml.etree", "lxml.html._difflib", "lxml.html.diff",
        "lxml.objectify", "lxml.sax"]
T2_CODE = ("import charset_normalizer.cd, charset_normalizer.md, " + ", ".join(LXML) +
           "; from lxml import etree; print(etree.tostring(etree.fromstring('<a>x</a>')).decode())")
TESTS = [("T1", None, 60, None),
         ("T2", ["/usr/local/bin/python3", "-c", T2_CODE], 120, "<a>x</a>"),
         ("T3", ["/usr/local/bin/python3", "-c", "import open_web_calendar.app"], 120, None)]

OLD_RUN = """ && pip install --upgrade --no-cache-dir pip \\
 && pip install --upgrade --no-cache-dir -r requirements.txt \\
"""
NEW_RUN = """ && pip install --upgrade --no-cache-dir pip \\
 && if [ "$TARGETVARIANT" = "v6" ]; then export PIP_NO_BINARY=lxml,charset-normalizer; fi \\
 && pip install --upgrade --no-cache-dir -r requirements.txt \\
"""
OLD_ARG = "COPY pyproject.toml .\n"
NEW_ARG = """COPY pyproject.toml .
# On linux/arm/v6, build lxml and charset-normalizer from source: QEMU reports
# armv7l during the build, so pip would install ARMv7 wheels that the ARMv6 CPU
# (Raspberry Pi Zero and 1) cannot run.
ARG TARGETVARIANT
"""


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git(*args, cwd):
    return subprocess.run(["git", "-C", cwd, *args], capture_output=True, text=True, check=True).stdout.strip()


def base_digest():
    r = subprocess.run(["docker", "buildx", "imagetools", "inspect", BASE], capture_output=True, text=True, timeout=120)
    for ln in r.stdout.splitlines():
        if ln.startswith("Digest:"):
            return ln.split()[1]
    return None


def image_ids():
    """Index, manifest, and config digests in the saved tar (see t6.tar_ids)."""
    ids = set()
    with tarfile.open(TAR, "r:gz") as t:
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


def build(a):
    if os.path.exists(REC):
        sys.exit(f"{REC} exists: the build is recorded once")
    if subprocess.run(["docker", "image", "inspect", TAG], capture_output=True).returncode == 0:
        sys.exit(f"{TAG} already exists; not overwriting")
    os.makedirs(REC)
    rec = {"build": "F", "protocol_version": PROTOCOL_VERSION, "image": TAG, "repo": REPO, "commit": COMMIT,
           "harness_commit": git("rev-parse", "--short", "HEAD", cwd=ROOT)}
    rec["docker_version"] = subprocess.run(["docker", "version", "--format", "{{.Server.Version}}"],
                                           capture_output=True, text=True).stdout.strip()
    rec["buildx_version"] = subprocess.run(["docker", "buildx", "version"], capture_output=True, text=True).stdout.strip()
    rec["base"] = BASE
    rec["base_digest_before"] = base_digest()
    ctx = tempfile.mkdtemp(prefix="armv6owc-")
    try:
        subprocess.run(["git", "clone", "--quiet", REPO, ctx], check=True, timeout=600)
        git("checkout", "--quiet", COMMIT, cwd=ctx)
        rec["checked_out"] = git("rev-parse", "HEAD", cwd=ctx)
        if rec["checked_out"] != COMMIT:
            sys.exit("checkout does not match COMMIT")
        df = os.path.join(ctx, "Dockerfile")
        s = open(df).read()
        if s.count(OLD_RUN) != 1 or s.count(OLD_ARG) != 1:
            sys.exit("Dockerfile does not match the expected text; change not applied")
        open(df, "w").write(s.replace(OLD_ARG, NEW_ARG).replace(OLD_RUN, NEW_RUN))
        with open(os.path.join(OUT, "fix.patch"), "w") as f:
            f.write(git("diff", cwd=ctx) + "\n")
        rec["dockerfile_sha256"] = sha(df)
        rec["started_utc"] = utc()
        t0 = dt.datetime.now(dt.timezone.utc)
        r = subprocess.run(["docker", "buildx", "build", "--progress", "plain", "--no-cache",
                            "--platform", "linux/arm/v6", "--load", "-t", TAG, ctx],
                           capture_output=True, text=True, timeout=6 * 3600)
        rec["wall_s"] = round((dt.datetime.now(dt.timezone.utc) - t0).total_seconds(), 1)
        rec["exit_code"] = r.returncode
        rec["finished_utc"] = utc()
        with open(os.path.join(REC, "build.log"), "w") as f:
            f.write(r.stdout + r.stderr)
    finally:
        shutil.rmtree(ctx, ignore_errors=True)
        rec["context_removed"] = not os.path.exists(ctx)
    rec["base_digest_after"] = base_digest()
    if rec["exit_code"]:
        json.dump(rec, open(os.path.join(REC, "build.json"), "w"), indent=1)
        sys.exit(f"build failed, exit {rec['exit_code']}")
    rec["image_id"] = subprocess.run(["docker", "image", "inspect", "--format", "{{.Id}}", TAG],
                                     capture_output=True, text=True).stdout.strip()
    os.makedirs(os.path.dirname(TAR), exist_ok=True)
    with open(TAR, "wb") as f:
        p = subprocess.Popen(["docker", "save", TAG], stdout=subprocess.PIPE)
        with gzip.GzipFile(fileobj=f, mode="wb", mtime=0) as gz:
            shutil.copyfileobj(p.stdout, gz)
        p.wait()
    rec["image_tar_sha256"] = sha(TAR)
    rec["image_ids"] = image_ids()
    json.dump({"target": "workstation", "preexisting": False, "built_utc": rec["finished_utc"]},
              open(os.path.join(REC, "loaded-workstation.json"), "w"), indent=1)
    json.dump(rec, open(os.path.join(REC, "build.json"), "w"), indent=1)
    print(f"B: exit 0, {rec['wall_s']} s", flush=True)
    static()


def static():
    """A: every ELF in the image's file system, with the scanner's verdicts and wheel tags."""
    cid = subprocess.run(["docker", "create", "--platform", "linux/arm/v6", TAG, "/nonexistent"],
                         capture_output=True, text=True, check=True).stdout.strip()
    try:
        p = subprocess.Popen(["docker", "export", cid], stdout=subprocess.PIPE)
        with tarfile.open(fileobj=p.stdout, mode="r|") as tf:
            fs, _, _ = _read_tar(tf)
        p.wait()
    finally:
        subprocess.run(["docker", "container", "rm", cid], capture_output=True)
    wheels = wheel_index(fs)
    elfs, counts = [], {}
    for path, e in sorted(fs.items()):
        if not e.get("elf"):
            continue
        apply_verdict(e)
        counts[e["verdict"]] = counts.get(e["verdict"], 0) + 1
        w = wheels.get(path)
        elfs.append({"path": path, "verdict": e["verdict"], "reasons": e["reasons"],
                     "cpu_arch": (e.get("info") or {}).get("cpu_arch"),
                     "wheel": w[0] if w else None, "wheel_tags": w[1] if w else None})
    dists = {}
    for path, e in fs.items():
        if path.endswith(".dist-info/WHEEL") and "text" in e:
            tags = [ln.split(":", 1)[1].strip() for ln in e["text"].splitlines() if ln.startswith("Tag:")]
            dists[os.path.basename(os.path.dirname(path))[: -len(".dist-info")]] = tags
    armv7_wheels = sorted(d for d, tags in dists.items() if any("armv7" in t for t in tags))
    out = {"test": "A", "protocol_version": PROTOCOL_VERSION, "image": TAG, "checked_utc": utc(),
           "counts": counts, "armv7_wheels": armv7_wheels, "dist_wheel_tags": dict(sorted(dists.items())),
           "not_compatible": [x for x in elfs if x["verdict"] != "compatible"], "elf_files": len(elfs)}
    json.dump(out, open(os.path.join(REC, "static.json"), "w"), indent=1)
    print(f"A: {len(elfs)} ELF files {counts}; armv7 wheels {armv7_wheels}; not compatible:", flush=True)
    for x in out["not_compatible"]:
        print(f"  {x['verdict']} {x['cpu_arch']} {x['path']} {x['reasons']}", flush=True)


def ensure_loaded(m, target):
    path = os.path.join(REC, f"loaded-{target}.json")
    if m.run(["docker", "image", "inspect", TAG], timeout=60).returncode == 0:
        if not os.path.exists(path):
            json.dump({"target": target, "preexisting": True, "checked_utc": utc()}, open(path, "w"), indent=1)
        return
    with open(TAR, "rb") as f:
        r = subprocess.run(m.cmd(["sh", "-c", "gunzip | docker load"]), stdin=f, capture_output=True, timeout=3600)
    if r.returncode:
        sys.exit(f"load failed, exit {r.returncode}")
    json.dump({"target": target, "preexisting": False, "loaded_utc": utc()}, open(path, "w"), indent=1)


def outcome(rec, out, expected):
    if rec["stopped_at_limit"]:
        return "running"
    rc = rec["exit_code"]
    if rc in (125, 126, 127):
        return "infra"
    if rec["signal"] == 4:
        return "crash-sigill"
    if rec["signal"]:
        return "crash-other"
    if rc == 0:
        return "ok" if expected is None or out == expected else "ok-wrong-output"
    return "error"


def target_for(platform):
    if not PLATFORMS[platform]["remote"]:
        return None
    t = batch.boards().get(batch.BOARD_OF[platform])
    if not t:
        sys.exit(f"no {batch.BOARD_OF[platform]} entry in boards.env")
    return t


def run(a):
    plat = PLATFORMS[a.platform]
    m = Machine(target_for(a.platform))
    built = json.load(open(os.path.join(REC, "build.json")))
    ensure_loaded(m, a.platform if plat["remote"] else "workstation")
    image_id = m.run(["docker", "image", "inspect", "--format", "{{.Id}}", TAG], timeout=60).stdout.strip()
    if image_id not in built["image_ids"]:
        sys.exit(f"image ID {image_id} is not one of the built image's digests")
    day = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    n = 1
    while os.path.exists(os.path.join(LAB, "runs", f"{day}-owcfix-{a.platform}-{n}")):
        n += 1
    rdir = os.path.join(LAB, "runs", f"{day}-owcfix-{a.platform}-{n}")
    odir = os.path.join(rdir, "output")
    os.makedirs(odir)
    cfg = {"run_id": os.path.basename(rdir), "test": "T14", "protocol_version": PROTOCOL_VERSION,
           "platform": a.platform, "image": TAG, "image_id": image_id, "repeats": REPEATS,
           "tests": [{"test": t, "argv": argv, "limit_s": lim, "expected_stdout": exp} for t, argv, lim, exp in TESTS],
           "started_utc": utc()}
    print(f"run {cfg['run_id']}", flush=True)
    with open(os.path.join(rdir, "snapshot-before.txt"), "w") as f:
        f.write(snapshot(m, plat))
    with open(os.path.join(rdir, "runs.jsonl"), "w") as runs:
        for t, argv, lim, exp in TESTS:
            for rep in range(1, REPEATS + 1):
                tag = f"{t}-r{rep}"
                rec = docker_run(m, plat, TAG, f"armv6test-{uuid.uuid4().hex[:12]}", argv, lim, odir, tag)
                rec["command"] = [("<name>" if x.startswith("armv6test-") else x) for x in rec["command"]]
                out = open(os.path.join(odir, f"{tag}.stdout")).read().strip()
                rec.update({"run_id": cfg["run_id"], "platform": a.platform, "test": t, "repeat": rep,
                            "outcome": outcome(rec, out, exp), "output_tag": tag})
                runs.write(json.dumps(rec) + "\n")
                runs.flush()
                print(f"  {t} r{rep}: {rec['outcome']} (exit {rec['exit_code']}, signal {rec['signal']})", flush=True)
    with open(os.path.join(rdir, "snapshot-after.txt"), "w") as f:
        f.write(snapshot(m, plat))
    cfg["finished_utc"] = utc()
    json.dump(cfg, open(os.path.join(rdir, "config.json"), "w"), indent=1)
    print(f"done {cfg['run_id']}", flush=True)


def cleanup(a):
    target = "workstation" if a.platform == "workstation" else a.platform
    m = Machine(None if target == "workstation" else target_for(target))
    path = os.path.join(REC, f"loaded-{target}.json")
    info = json.load(open(path))
    if info.get("preexisting") or info.get("removed_utc"):
        print(f"{target}: nothing to remove", flush=True)
        return
    r = m.run(["docker", "image", "rm", TAG], timeout=300)
    info["remove_exit"] = r.returncode
    info["removed_utc"] = utc() if r.returncode == 0 else None
    json.dump(info, open(path, "w"), indent=1)
    print(f"{target}: rm exit {r.returncode}", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("build")
    sub.add_parser("static")
    s = sub.add_parser("run")
    s.add_argument("--platform", required=True, choices=["P2", "P4"])
    s = sub.add_parser("cleanup")
    s.add_argument("--platform", required=True, choices=["workstation", "P4"])
    a = ap.parse_args()
    {"build": build, "static": lambda a: static(), "run": run, "cleanup": cleanup}[a.cmd](a)


if __name__ == "__main__":
    main()
