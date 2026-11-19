#!/usr/bin/env python3
"""T6, the build experiment (protocol 1.15, proposals/build-1.15.md).

    python3 -E -s lab/harness/t6.py build --build B1            (B1 to B3: workstation)
    python3 -E -s lab/harness/t6.py build --build B4 --ssh <zerow>
    python3 -E -s lab/harness/t6.py t2 --build B1 --platform P2 [--ssh <board>]
    python3 -E -s lab/harness/t6.py cleanup --build B1 [--ssh <board>]

build: builds lab/build/Dockerfile as armv6study-t6:<b> (B1 default QEMU, B2
  BUILD_QEMU_CPU=arm1176, B3 PIP_NO_BINARY=markupsafe, B4 natively on the Zero W
  with the context in a temporary directory there, removed after), saves the image
  to lab/tools/images/armv6study-t6-<b>.tar.gz (not committed), and writes
  lab/build/<b>/: build.json, build.log, the image's /t6 files, and the installed
  _speedups module's hash, `readelf -A`, and frame_dummy's first instructions
  (pinned tools image armv6study-disasm:1.3).
t2: loads the image on the target if it is not there (from the tar), runs T2 5
  times (run.docker_run settings, 120 s limit) and records
  lab/runs/<date>-t6-<b>-<platform>-<n>/. Outcome "ok" needs exit 0 and the
  output line "&lt;a&gt;".
cleanup: removes armv6study-t6:<b> from the target unless it was there before
  this study's first load of it (recorded in lab/build/<b>/loaded-<target>.json).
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
import tempfile
import time
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from run import LAB, PLATFORMS, PROTOCOL_VERSION, Machine, docker_run, snapshot, utc  # noqa: E402

ROOT = os.path.dirname(LAB)
CTX = os.path.join(LAB, "build")
TOOLS = "armv6study-disasm:1.3"
ARGS = {"B1": [], "B2": ["--build-arg", "BUILD_QEMU_CPU=arm1176"],
        "B3": ["--build-arg", "PIP_NO_BINARY=markupsafe"], "B4": [],
        # Protocol 1.18 (proposals/emulation-1.18.md, section 4): QEMU_CPU set by ENV for every RUN. Build only.
        "B5": ["-f", os.path.join(CTX, "Dockerfile.b5")],
        # Protocol 1.19 (proposals/buildkit-1.19.md): T6 Dockerfile, no args, on BuildKit without and with the change.
        "B6": ["--builder", "armv6study-bk-stock"], "B7": ["--builder", "armv6study-bk-patched"]}
DOCKERFILE = {"B5": "Dockerfile.b5"}
T2_ARGV = ["python3", "-c", "import markupsafe._speedups, markupsafe; print(markupsafe.escape('<a>'))"]
EXPECTED_OUT = "&lt;a&gt;"
REPEATS, LIMIT = 5, 120
SO = "/usr/local/lib/python3.14/site-packages/markupsafe/_speedups.cpython-314-arm-linux-musleabihf.so"


def tag(b):
    return f"armv6study-t6:{b.lower()}"


def tar_path(b):
    return os.path.join(LAB, "tools", "images", f"armv6study-t6-{b.lower()}.tar.gz")


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def tar_ids(b):
    """Every digest that names this image: index, manifests, and configs, read from the saved tar.
    Docker reports different ones as the image ID (list digest with the containerd store on the
    workstation, config digest on the boards), so a match on any of them is the same image."""
    import tarfile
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
                        continue  # build attestation, shared by builds; not the image
                    ids.add(mm["digest"])
                    todo.append(blob(mm["digest"]))
                if "config" in doc:
                    ids.add(doc["config"]["digest"])
    return sorted(ids)


def build(a):
    b = a.build
    if (b == "B4") != bool(a.ssh):
        sys.exit("B4 builds on the Zero W (--ssh); B1 to B3 on the workstation (no --ssh)")
    out = os.path.join(CTX, b)
    if os.path.exists(out):
        sys.exit(f"{out} exists: a build is recorded once")
    os.makedirs(out)
    m = Machine(a.ssh)
    rec = {"build": b, "protocol_version": {"B5": "1.18", "B6": "1.19", "B7": "1.19"}.get(b, PROTOCOL_VERSION), "image": tag(b),
           "build_args": [x.replace(ROOT + "/", "") for x in ARGS[b]],
           "dockerfile_sha256": sha(os.path.join(CTX, DOCKERFILE.get(b, "Dockerfile"))),
           "requirements_sha256": sha(os.path.join(CTX, "requirements.txt")),
           "harness_commit": subprocess.run(["git", "-C", ROOT, "rev-parse", "--short", "HEAD"],
                                            capture_output=True, text=True).stdout.strip()}
    rec["docker_version"] = m.run(["docker", "version", "--format", "{{.Server.Version}}"], timeout=60).stdout.strip()
    rec["buildx_version"] = m.run(["docker", "buildx", "version"], timeout=60).stdout.strip()
    rec["preexisting"] = m.run(["docker", "image", "inspect", tag(b)], timeout=60).returncode == 0
    if rec["preexisting"]:
        sys.exit(f"{tag(b)} already exists on the target; not overwriting")
    rec["started_utc"] = utc()
    t0 = time.monotonic()
    if b == "B4":
        rdir = m.run(["mktemp", "-d", "/tmp/armv6study-t6-XXXXXX"], timeout=60).stdout.strip()
        tarball = subprocess.run(["tar", "-C", CTX, "-c", "Dockerfile", "requirements.txt"], capture_output=True).stdout
        subprocess.run(m.cmd(["tar", "-C", rdir, "-x"]), input=tarball, check=True, timeout=120)
        r = m.run(["docker", "build", "--progress", "plain", "--platform", "linux/arm/v6", "-t", tag(b), rdir],
                  timeout=7200)
        rec["context_removed"] = m.run(["rm", "-r", rdir], timeout=60).returncode == 0
        rec["system_df_after"] = m.run(["docker", "system", "df"], timeout=120).stdout
    else:
        r = subprocess.run(["docker", "buildx", "build", "--progress", "plain", "--platform", "linux/arm/v6",
                            "--load", "-t", tag(b), *ARGS[b], CTX], capture_output=True, text=True, timeout=7200)
    rec["wall_s"] = round(time.monotonic() - t0, 1)
    rec["exit_code"] = r.returncode
    rec["finished_utc"] = utc()
    with open(os.path.join(out, "build.log"), "w") as f:
        f.write(r.stdout + r.stderr)
    if r.returncode:
        json.dump(rec, open(os.path.join(out, "build.json"), "w"), indent=1)
        sys.exit(f"build failed, exit {r.returncode}")
    rec["image_id"] = m.run(["docker", "image", "inspect", "--format", "{{.Id}}", tag(b)], timeout=60).stdout.strip()
    # Save the image (from the board for B4) and load B4 on the workstation for the inspection below.
    with open(tar_path(b), "wb") as f:
        p = subprocess.Popen(m.cmd(["docker", "save", tag(b)]), stdout=subprocess.PIPE)
        with gzip.GzipFile(fileobj=f, mode="wb", mtime=0) as gz:
            shutil.copyfileobj(p.stdout, gz)
        p.wait()
    rec["image_tar_sha256"] = sha(tar_path(b))
    rec["image_ids"] = tar_ids(b)
    if b != "B4":
        json.dump({"target": "workstation", "preexisting": False, "built_utc": rec["finished_utc"]},
                  open(os.path.join(out, "loaded-workstation.json"), "w"), indent=1)
    else:
        local_pre = subprocess.run(["docker", "image", "inspect", tag(b)], capture_output=True).returncode == 0
        with open(tar_path(b), "rb") as f:
            subprocess.run(["sh", "-c", "gunzip | docker load"], stdin=f, capture_output=True, check=True)
        json.dump({"target": "workstation", "preexisting": local_pre, "loaded_utc": utc()},
                  open(os.path.join(out, "loaded-workstation.json"), "w"), indent=1)
        json.dump({"target": "P4", "preexisting": False, "built_utc": rec["finished_utc"]},
                  open(os.path.join(out, "loaded-P4.json"), "w"), indent=1)
    inspect(b, out, rec)
    json.dump(rec, open(os.path.join(out, "build.json"), "w"), indent=1)
    print(f"{b}: exit 0, {rec['wall_s']} s, uname {rec.get('uname')}, installed {rec.get('pip_installed')}, "
          f"_speedups {rec.get('so_sha256', '')[:16]} {rec.get('so_cpu_arch')}", flush=True)


def inspect(b, out, rec):
    """Copy /t6 and the module out of the image (workstation), read them."""
    cid = subprocess.run(["docker", "create", "--platform", "linux/arm/v6", tag(b), "/nonexistent"],
                         capture_output=True, text=True, check=True).stdout.strip()
    tmp = tempfile.mkdtemp(prefix="armv6t6-")
    try:
        subprocess.run(["docker", "cp", f"{cid}:/t6/.", out], check=True, capture_output=True)
        got = subprocess.run(["docker", "cp", f"{cid}:{SO}", tmp], capture_output=True)
    finally:
        subprocess.run(["docker", "container", "rm", cid], capture_output=True)
    rec["uname"] = open(os.path.join(out, "uname.txt")).read().strip()
    rep = json.load(open(os.path.join(out, "pip-report.json")))
    inst = [i for i in rep.get("install", []) if i["metadata"]["name"].lower() == "markupsafe"]
    if inst:
        di = inst[0].get("download_info", {})
        rec["pip_installed"] = os.path.basename(di.get("url", ""))
        rec["pip_installed_hash"] = di.get("archive_info", {}).get("hash")
        rec["pip_is_wheel"] = rec["pip_installed"].endswith(".whl")
    if got.returncode:
        rec["so"] = "missing"
        shutil.rmtree(tmp)
        return
    so = os.path.join(tmp, os.path.basename(SO))
    rec["so_sha256"] = sha(so)
    rec["so_size"] = os.path.getsize(so)
    tools = ["docker", "run", "--rm", "--network", "none", "--dns", "192.0.2.1", "--dns-search", ".",
             "-v", f"{tmp}:/in:ro", TOOLS]
    attrs = subprocess.run(tools + ["arm-none-eabi-readelf", "-A", f"/in/{os.path.basename(SO)}"],
                           capture_output=True, text=True).stdout
    nm = subprocess.run(tools + ["arm-none-eabi-nm", f"/in/{os.path.basename(SO)}"], capture_output=True, text=True).stdout
    fd = [ln.split()[0] for ln in nm.splitlines() if ln.endswith(" frame_dummy")]
    dis = ""
    if fd:
        start = int(fd[0], 16)
        dis = subprocess.run(tools + ["arm-none-eabi-objdump", "-d", f"--start-address={start:#x}",
                                      f"--stop-address={start + 16:#x}", f"/in/{os.path.basename(SO)}"],
                             capture_output=True, text=True).stdout
    with open(os.path.join(out, "speedups-readelf-A.txt"), "w") as f:
        f.write(attrs)
    with open(os.path.join(out, "speedups-frame_dummy.txt"), "w") as f:
        f.write(dis)
    for ln in attrs.splitlines():
        k, _, v = ln.strip().partition(":")
        if k in ("Tag_CPU_arch", "Tag_THUMB_ISA_use", "Tag_FP_arch"):
            rec["so_" + {"Tag_CPU_arch": "cpu_arch", "Tag_THUMB_ISA_use": "thumb", "Tag_FP_arch": "fp"}[k]] = v.strip()
    shutil.rmtree(tmp)


def ensure_loaded(m, b, target):
    path = os.path.join(CTX, b, f"loaded-{target}.json")
    if m.run(["docker", "image", "inspect", tag(b)], timeout=60).returncode == 0:
        if not os.path.exists(path):
            json.dump({"target": target, "preexisting": True, "checked_utc": utc()}, open(path, "w"), indent=1)
        return
    with open(tar_path(b), "rb") as f:
        r = subprocess.run(m.cmd(["sh", "-c", "gunzip | docker load"]), stdin=f, capture_output=True, timeout=3600)
    if r.returncode:
        sys.exit(f"load failed: {r.stderr[-300:]!r}")
    json.dump({"target": target, "preexisting": False, "loaded_utc": utc()}, open(path, "w"), indent=1)


def t2(a):
    b, plat = a.build, PLATFORMS[a.platform]
    if plat["remote"] != bool(a.ssh):
        sys.exit("boards need --ssh; workstation platforms must not use it")
    m = Machine(a.ssh)
    target = a.platform if plat["remote"] else "workstation"
    ensure_loaded(m, b, target)
    image_id = m.run(["docker", "image", "inspect", "--format", "{{.Id}}", tag(b)], timeout=60).stdout.strip()
    built = json.load(open(os.path.join(CTX, b, "build.json")))
    ids = built.get("image_ids") or tar_ids(b)
    if image_id not in ids:
        sys.exit(f"image ID {image_id} is not one of the built image's digests {ids}")
    day = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    n = 1
    while os.path.exists(os.path.join(LAB, "runs", f"{day}-t6-{b.lower()}-{a.platform}-{n}")):
        n += 1
    rdir = os.path.join(LAB, "runs", f"{day}-t6-{b.lower()}-{a.platform}-{n}")
    odir = os.path.join(rdir, "output")
    os.makedirs(odir)
    cfg = {"run_id": os.path.basename(rdir), "test": "T6/T2", "protocol_version": PROTOCOL_VERSION, "build": b,
           "platform": a.platform, "image": tag(b), "image_id": image_id, "argv": T2_ARGV, "limit_s": LIMIT,
           "repeats": REPEATS, "started_utc": utc()}
    with open(os.path.join(rdir, "snapshot-before.txt"), "w") as f:
        f.write(snapshot(m, plat))
    runs = open(os.path.join(rdir, "runs.jsonl"), "w")
    for rep in range(1, REPEATS + 1):
        t = f"T2-r{rep}"
        rec = docker_run(m, plat, tag(b), f"armv6test-{uuid.uuid4().hex[:12]}", T2_ARGV, LIMIT, odir, t)
        rec["command"] = [("<name>" if x.startswith("armv6test-") else x) for x in rec["command"]]
        outtxt = open(os.path.join(odir, f"{t}.stdout")).read().strip()
        if rec["stopped_at_limit"]:
            oc = "timeout"
        elif rec["signal"] == 4:
            oc = "crash-sigill"
        elif rec["signal"]:
            oc = "crash-other"
        elif rec["exit_code"] in (125, 126, 127):
            oc = "infra"
        elif rec["exit_code"] == 0 and outtxt == EXPECTED_OUT:
            oc = "ok"
        elif rec["exit_code"] == 0:
            oc = "ok-wrong-output"
        else:
            oc = "error"
        rec.update({"run_id": cfg["run_id"], "platform": a.platform, "build": b, "test": "T2", "repeat": rep,
                    "outcome": oc, "output_tag": t})
        runs.write(json.dumps(rec) + "\n")
        runs.flush()
        print(f"  {b} {a.platform} r{rep}: {oc} (exit {rec['exit_code']}, signal {rec['signal']})", flush=True)
    runs.close()
    with open(os.path.join(rdir, "snapshot-after.txt"), "w") as f:
        f.write(snapshot(m, plat))
    cfg["finished_utc"] = utc()
    json.dump(cfg, open(os.path.join(rdir, "config.json"), "w"), indent=1)
    print(f"done {cfg['run_id']}", flush=True)


def cleanup(a):
    m = Machine(a.ssh)
    for b in ([a.build] if a.build != "all" else list(ARGS)):
        for path in sorted(p for p in os.listdir(os.path.join(CTX, b)) if p.startswith("loaded-")):
            info = json.load(open(os.path.join(CTX, b, path)))
            on_this = (info["target"] == "workstation") == (not a.ssh)
            if not on_this or info.get("preexisting") or info.get("removed_utc"):
                continue
            if a.ssh and a.platform and info["target"] != a.platform:
                continue
            r = m.run(["docker", "image", "rm", tag(b)], timeout=300)
            info["removed_utc"] = utc() if r.returncode == 0 else None
            info["remove_exit"] = r.returncode
            json.dump(info, open(os.path.join(CTX, b, path), "w"), indent=1)
            print(f"{b} on {info['target']}: rm exit {r.returncode}", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("build")
    s.add_argument("--build", required=True, choices=sorted(ARGS))
    s.add_argument("--ssh")
    s = sub.add_parser("t2")
    s.add_argument("--build", required=True, choices=sorted(ARGS))
    s.add_argument("--platform", required=True, choices=["P1", "P2", "P3", "P4"])
    s.add_argument("--ssh")
    s = sub.add_parser("cleanup")
    s.add_argument("--build", required=True, choices=sorted(ARGS) + ["all"])
    s.add_argument("--platform", choices=["P3", "P4"])
    s.add_argument("--ssh")
    a = ap.parse_args()
    if a.cmd == "t2" and a.build == "B5" and a.platform != "P4":
        sys.exit("B5 has QEMU_CPU in its image: T2 on P4 only (protocol 1.18 section 4)")
    if a.cmd == "t2" and a.build in ("B6", "B7") and (a.build, a.platform) != ("B7", "P4"):
        sys.exit("protocol 1.19 runs T2 for B7 on P4 only")
    {"build": build, "t2": t2, "cleanup": cleanup}[a.cmd](a)


if __name__ == "__main__":
    main()
