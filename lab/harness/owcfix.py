#!/usr/bin/env python3
"""T14 (protocols 1.21 and 1.22, proposals/owcfix-1.21.md and owcfix-1.22.md):
a fix for open-web-calendar, built and run.

    python3 -E -s lab/harness/owcfix.py build --build G6         (build, then the static check)
    python3 -E -s lab/harness/owcfix.py run --build G6 --platform P4
    python3 -E -s lab/harness/owcfix.py cleanup --build G6 --platform P4|workstation

Builds: F (1.21: lxml and charset-normalizer from source on arm/v6), and for
1.22 the same plus the piwheels extra index removed: G6 (linux/arm/v6), G7
(linux/arm/v7), and GX (linux/amd64, a tooling check of the tests).

build: clones the project at COMMIT into a new temporary directory, applies the
change (written to lab/owc/fix.patch or fix-1.22.patch), builds it under QEMU's
default CPU (natively for GX), saves the image to lab/tools/images/ (not
committed), removes the clone, and runs the static check on `docker export` of
the image. Records: lab/owc/<build>/. run: loads the image on the target if
needed (docker save/load), checks its ID, runs the tests. Records:
lab/runs/<date>-owcfix-<P>-<n>/ (F) or <date>-owcfix-<build>-<P>-<n>/. Board
targets come from boards.env through batch.boards() and are never printed or
recorded.
"""

import argparse
import datetime as dt
import gzip
import hashlib
import json
import os
import re
import shutil
import struct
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

REPO = "https://github.com/niccokunzmann/open-web-calendar"
COMMIT = "092437dbfa3df532c624f59f518d7739db124279"
BASE = "python:3.14-alpine"
OUT = os.path.join(LAB, "owc")
BUILDS = {
    "F": {"protocol": "1.21", "platform": "linux/arm/v6", "piwheels": True, "patch": "fix.patch",
          "runs_on": ["P2", "P4"], "timeout_h": 6},
    "G6": {"protocol": "1.22", "platform": "linux/arm/v6", "piwheels": False, "patch": "fix-1.22.patch",
           "runs_on": ["P2", "P4"], "timeout_h": 8},
    "G7": {"protocol": "1.22", "platform": "linux/arm/v7", "piwheels": False, "patch": "fix-1.22.patch",
           "runs_on": ["P1", "P3"], "timeout_h": 8},
    "GX": {"protocol": "1.22", "platform": "linux/amd64", "piwheels": False, "patch": "fix-1.22.patch",
           "runs_on": ["X"], "timeout_h": 2},
}
X = {"desc": "workstation, native linux/amd64 (tooling check)", "qemu_cpu": None, "remote": False}
LXML = ["lxml._elementpath", "lxml.builder", "lxml.etree", "lxml.html._difflib", "lxml.html.diff",
        "lxml.objectify", "lxml.sax"]
T2_CODE = ("import charset_normalizer.cd, charset_normalizer.md, " + ", ".join(LXML) +
           "; from lxml import etree; print(etree.tostring(etree.fromstring('<a>x</a>')).decode())")
T2 = ("T2", ["/usr/local/bin/python3", "-c", T2_CODE], 120, "<a>x</a>")
# 1.22 H: the image's own start script with one worker, then GET / on loopback until it answers.
H_SH = ("WORKERS=1 sh start-service.sh >/tmp/server.log 2>&1 & i=0; while [ $i -lt 280 ]; do "
        "if wget -q -O /tmp/index.html http://127.0.0.1:80/ && [ -s /tmp/index.html ]; then echo ok; exit 0; fi; "
        "i=$((i+1)); sleep 2; done; cat /tmp/server.log >&2; exit 1")
TESTS = {
    "1.21": [("T1", None, 60, None), T2,
             ("T3", ["/usr/local/bin/python3", "-c", "import open_web_calendar.app"], 120, None)],
    "1.22": [("H", ["/bin/sh", "-c", H_SH], 600, "ok"), T2,
             ("T3", ["/usr/local/bin/python3", "-c", "import open_web_calendar.app"], 300, None)],
}
REPEATS = {"F": 5, "G6": 5, "G7": 5, "GX": 1}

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
OLD_PIPCONF = """# make pip also use piwheels
COPY docker/pip.conf /etc/pip.conf

"""


def tag(b):
    return f"armv6study-owc:{b.lower()}"


def tar_path(b):
    return os.path.join(LAB, "tools", "images", f"armv6study-owc-{b.lower()}.tar.gz")


def rec_dir(b):
    return os.path.join(OUT, b)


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


def image_ids(b):
    """Index, manifest, and config digests in the saved tar (see t6.tar_ids)."""
    ids = set()
    with tarfile.open(tar_path(b), "r:gz") as t:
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


def apply_change(b, ctx):
    df = os.path.join(ctx, "Dockerfile")
    s = open(df).read()
    if s.count(OLD_RUN) != 1 or s.count(OLD_ARG) != 1 or s.count(OLD_PIPCONF) != 1:
        sys.exit("Dockerfile does not match the expected text; change not applied")
    s = s.replace(OLD_ARG, NEW_ARG).replace(OLD_RUN, NEW_RUN)
    if not BUILDS[b]["piwheels"]:
        s = s.replace(OLD_PIPCONF, "")
        os.remove(os.path.join(ctx, "docker", "pip.conf"))
    open(df, "w").write(s)
    diff = git("diff", cwd=ctx) + "\n"
    path = os.path.join(OUT, BUILDS[b]["patch"])
    if os.path.exists(path):
        if open(path).read() != diff:
            sys.exit(f"{path} exists with a different change")
    else:
        open(path, "w").write(diff)
    return sha(df)


def build(a):
    b, cfg = a.build, BUILDS[a.build]
    out = rec_dir(b)
    if os.path.exists(out):
        sys.exit(f"{out} exists: a build is recorded once")
    if subprocess.run(["docker", "image", "inspect", tag(b)], capture_output=True).returncode == 0:
        sys.exit(f"{tag(b)} already exists; not overwriting")
    os.makedirs(out)
    rec = {"build": b, "protocol_version": cfg["protocol"], "image": tag(b), "platform": cfg["platform"],
           "repo": REPO, "commit": COMMIT, "harness_commit": git("rev-parse", "--short", "HEAD", cwd=ROOT)}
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
        rec["dockerfile_sha256"] = apply_change(b, ctx)
        rec["started_utc"] = utc()
        t0 = dt.datetime.now(dt.timezone.utc)
        r = subprocess.run(["docker", "buildx", "build", "--progress", "plain", "--no-cache",
                            "--platform", cfg["platform"], "--load", "-t", tag(b), ctx],
                           capture_output=True, text=True, timeout=cfg["timeout_h"] * 3600)
        rec["wall_s"] = round((dt.datetime.now(dt.timezone.utc) - t0).total_seconds(), 1)
        rec["exit_code"] = r.returncode
        rec["finished_utc"] = utc()
        with open(os.path.join(out, "build.log"), "w") as f:
            f.write(r.stdout + r.stderr)
    finally:
        shutil.rmtree(ctx, ignore_errors=True)
        rec["context_removed"] = not os.path.exists(ctx)
    rec["base_digest_after"] = base_digest()
    if rec["exit_code"]:
        json.dump(rec, open(os.path.join(out, "build.json"), "w"), indent=1)
        sys.exit(f"build failed, exit {rec['exit_code']}")
    rec["image_id"] = subprocess.run(["docker", "image", "inspect", "--format", "{{.Id}}", tag(b)],
                                     capture_output=True, text=True).stdout.strip()
    os.makedirs(os.path.dirname(tar_path(b)), exist_ok=True)
    with open(tar_path(b), "wb") as f:
        p = subprocess.Popen(["docker", "save", tag(b)], stdout=subprocess.PIPE)
        with gzip.GzipFile(fileobj=f, mode="wb", mtime=0) as gz:
            shutil.copyfileobj(p.stdout, gz)
        p.wait()
    rec["image_tar_sha256"] = sha(tar_path(b))
    rec["image_ids"] = image_ids(b)
    json.dump({"target": "workstation", "preexisting": False, "built_utc": rec["finished_utc"]},
              open(os.path.join(out, "loaded-workstation.json"), "w"), indent=1)
    json.dump(rec, open(os.path.join(out, "build.json"), "w"), indent=1)
    print(f"{b}: exit 0, {rec['wall_s']} s", flush=True)
    static(b)


def needed(data):
    """DT_NEEDED names of a little-endian ELF (32 or 64 bit), or None if it has no dynamic section."""
    if data[:4] != b"\x7fELF" or data[5] != 1 or len(data) < 52:
        return None
    is64 = data[4] == 2
    if is64:
        shoff, = struct.unpack_from("<Q", data, 0x28)
        shentsize, shnum = struct.unpack_from("<HH", data, 0x3A)
    else:
        shoff, = struct.unpack_from("<I", data, 0x20)
        shentsize, shnum = struct.unpack_from("<HH", data, 0x2E)
    secs = []
    for i in range(shnum):
        fmt = "<IIQQQQIIQQ" if is64 else "<IIIIIIIIII"
        _, typ, _, _, off, size, link, _, _, _ = struct.unpack_from(fmt, data, shoff + i * shentsize)
        secs.append((typ, off, size, link))
    out = None
    for typ, off, size, link in secs:
        if typ != 6:  # SHT_DYNAMIC
            continue
        out = []
        stroff = secs[link][1]
        step = 16 if is64 else 8
        for p in range(off, off + size, step):
            t, v = struct.unpack_from("<qQ" if is64 else "<iI", data, p)
            if t == 0:
                break
            if t == 1:
                out.append(data[stroff + v:data.index(b"\0", stroff + v)].decode())
    return out


def glibc_lib(name):
    return name in ("libc.so.6", "libm.so.6", "libpthread.so.0", "libdl.so.2") or name.startswith("ld-linux")


def export(b, handler):
    cid = subprocess.run(["docker", "create", "--platform", BUILDS[b]["platform"], tag(b), "/nonexistent"],
                         capture_output=True, text=True, check=True).stdout.strip()
    try:
        p = subprocess.Popen(["docker", "export", cid], stdout=subprocess.PIPE)
        with tarfile.open(fileobj=p.stdout, mode="r|") as tf:
            res = handler(tf)
        p.wait()
    finally:
        subprocess.run(["docker", "container", "rm", cid], capture_output=True)
    return res


def glibc_needs(tf):
    hits, n = [], 0
    for ti in tf:
        if not ti.isfile():
            continue
        f = tf.extractfile(ti)
        head = f.read(4)
        if head != b"\x7fELF":
            continue
        n += 1
        nd = needed(head + f.read()) or []
        if any(glibc_lib(x) for x in nd):
            hits.append({"path": ti.name, "needed": nd})
    return n, hits


def static(b):
    """Every ELF in the image's file system: the scanner's verdicts, wheel tags, and (1.22) glibc linkage."""
    fs, _, _ = export(b, _read_tar)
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
    out = {"test": "A", "protocol_version": BUILDS[b]["protocol"], "image": tag(b), "checked_utc": utc(),
           "counts": counts, "dist_wheel_tags": dict(sorted(dists.items())),
           "not_compatible": [x for x in elfs if x["verdict"] != "compatible"], "elf_files": len(elfs)}
    if BUILDS[b]["protocol"] == "1.21":
        out["armv7_wheels"] = sorted(d for d, tags in dists.items() if any("armv7" in t for t in tags))
    else:
        log = open(os.path.join(rec_dir(b), "build.log")).read()
        created = sorted(set(re.findall(r"Created wheel for [^:]+: filename=(\S+\.whl)", log)))
        downloaded = sorted(set(re.findall(r"Downloading (\S+\.whl) \(", log)))
        n, hits = export(b, glibc_needs)
        # Installed packages with a platform wheel tag whose wheel was not built from source in this build.
        not_built = sorted(d for d, tags in dists.items() if not all(t.endswith("-none-any") for t in tags)
                           and not any(w.startswith(d + "-") for w in created))
        out.update({"installed_platform_not_built_here": {d: dists[d] for d in not_built},
                    "wheels_created_in_build": created, "wheels_downloaded": downloaded,
                    "platform_wheels_downloaded": [w for w in downloaded if not w.endswith("-none-any.whl")],
                    "piwheels_in_log": log.count("piwheels"), "glibc_linked": hits, "elf_files_checked": n})
        if n != len(elfs):
            out["elf_count_mismatch"] = [n, len(elfs)]
    json.dump(out, open(os.path.join(rec_dir(b), "static.json"), "w"), indent=1)
    print(f"A {b}: {len(elfs)} ELF files {counts}", flush=True)
    for k in ("armv7_wheels", "installed_platform_not_built_here", "platform_wheels_downloaded", "piwheels_in_log", "glibc_linked", "elf_count_mismatch"):
        if k in out:
            print(f"  {k}: {out[k]}", flush=True)
    if BUILDS[b]["platform"] == "linux/arm/v6":
        for x in out["not_compatible"]:
            print(f"  {x['verdict']} {x['cpu_arch']} {x['path']} {x['reasons']}", flush=True)


def ensure_loaded(m, b, target):
    path = os.path.join(rec_dir(b), f"loaded-{target}.json")
    if m.run(["docker", "image", "inspect", tag(b)], timeout=60).returncode == 0:
        if not os.path.exists(path):
            json.dump({"target": target, "preexisting": True, "checked_utc": utc()}, open(path, "w"), indent=1)
        return
    with open(tar_path(b), "rb") as f:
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
    if platform == "X" or not PLATFORMS[platform]["remote"]:
        return None
    t = batch.boards().get(batch.BOARD_OF[platform])
    if not t:
        sys.exit(f"no {batch.BOARD_OF[platform]} entry in boards.env")
    return t


def run(a):
    b, cfg = a.build, BUILDS[a.build]
    if a.platform not in cfg["runs_on"]:
        sys.exit(f"protocol {cfg['protocol']} runs {b} on {cfg['runs_on']} only")
    plat = X if a.platform == "X" else PLATFORMS[a.platform]
    m = Machine(target_for(a.platform))
    built = json.load(open(os.path.join(rec_dir(b), "build.json")))
    ensure_loaded(m, b, a.platform if plat["remote"] else "workstation")
    image_id = m.run(["docker", "image", "inspect", "--format", "{{.Id}}", tag(b)], timeout=60).stdout.strip()
    if image_id not in built["image_ids"]:
        sys.exit(f"image ID {image_id} is not one of the built image's digests")
    day = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    stem = f"{day}-owcfix-{a.platform}" if b == "F" else f"{day}-owcfix-{b.lower()}-{a.platform}"
    n = 1
    while os.path.exists(os.path.join(LAB, "runs", f"{stem}-{n}")):
        n += 1
    rdir = os.path.join(LAB, "runs", f"{stem}-{n}")
    odir = os.path.join(rdir, "output")
    os.makedirs(odir)
    tests = TESTS[cfg["protocol"]]
    rc = {"run_id": os.path.basename(rdir), "test": "T14", "protocol_version": cfg["protocol"], "build": b,
          "platform": a.platform, "docker_platform": cfg["platform"], "image": tag(b), "image_id": image_id,
          "repeats": REPEATS[b],
          "tests": [{"test": t, "argv": argv, "limit_s": lim, "expected_stdout": exp} for t, argv, lim, exp in tests],
          "started_utc": utc()}
    print(f"run {rc['run_id']}", flush=True)
    with open(os.path.join(rdir, "snapshot-before.txt"), "w") as f:
        f.write(snapshot(m, plat))
    with open(os.path.join(rdir, "runs.jsonl"), "w") as runs:
        for t, argv, lim, exp in tests:
            for rep in range(1, REPEATS[b] + 1):
                otag = f"{t}-r{rep}"
                rec = docker_run(m, plat, tag(b), f"armv6test-{uuid.uuid4().hex[:12]}", argv, lim, odir, otag,
                                 docker_platform=cfg["platform"])
                rec["command"] = [("<name>" if x.startswith("armv6test-") else x) for x in rec["command"]]
                out = open(os.path.join(odir, f"{otag}.stdout")).read().strip()
                rec.update({"run_id": rc["run_id"], "platform": a.platform, "build": b, "test": t, "repeat": rep,
                            "outcome": outcome(rec, out, exp), "output_tag": otag})
                runs.write(json.dumps(rec) + "\n")
                runs.flush()
                print(f"  {t} r{rep}: {rec['outcome']} (exit {rec['exit_code']}, signal {rec['signal']}, "
                      f"{rec['wall_s']} s)", flush=True)
    with open(os.path.join(rdir, "snapshot-after.txt"), "w") as f:
        f.write(snapshot(m, plat))
    rc["finished_utc"] = utc()
    json.dump(rc, open(os.path.join(rdir, "config.json"), "w"), indent=1)
    print(f"done {rc['run_id']}", flush=True)


def cleanup(a):
    target = a.platform
    m = Machine(None if target == "workstation" else target_for(target))
    path = os.path.join(rec_dir(a.build), f"loaded-{target}.json")
    info = json.load(open(path))
    if info.get("preexisting") or info.get("removed_utc"):
        print(f"{a.build} on {target}: nothing to remove", flush=True)
        return
    r = m.run(["docker", "image", "rm", tag(a.build)], timeout=300)
    info["remove_exit"] = r.returncode
    info["removed_utc"] = utc() if r.returncode == 0 else None
    json.dump(info, open(path, "w"), indent=1)
    print(f"{a.build} on {target}: rm exit {r.returncode}", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("build", "static", "run", "cleanup"):
        s = sub.add_parser(name)
        s.add_argument("--build", required=True, choices=sorted(BUILDS))
        if name == "run":
            s.add_argument("--platform", required=True, choices=["P1", "P2", "P3", "P4", "X"])
        if name == "cleanup":
            s.add_argument("--platform", required=True, choices=["workstation", "P3", "P4"])
    a = ap.parse_args()
    if a.cmd in ("build", "run") and a.build == "F":
        sys.exit("build F (protocol 1.21) is recorded; it is not built or run again")
    {"build": build, "static": lambda a: static(a.build), "run": run, "cleanup": cleanup}[a.cmd](a)


if __name__ == "__main__":
    main()
