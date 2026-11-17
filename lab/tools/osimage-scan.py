#!/usr/bin/env python3
"""T9 (protocol 1.8): scan a Raspberry Pi OS image offline, without mounting or booting it.

    python3 -E -s lab/tools/osimage-scan.py --image cache/os-images/<file>.img.xz --label <name>

Steps, all as the normal user: decompress (`xz -dk`, kept next to the .xz), read
the partition table (`sfdisk --json`), copy the root ext4 partition's files out of
the image file with `debugfs -R "rdump / <dir>"` (the image opened read-only with
an `offset=` io option), then scan with armv6scan.scanfs twice: `usr` and `opt`
(primary, as the zero2w scan) and the whole root file system (secondary). Flagged
files (incompatible or mixed, runnable ELF, outside /firmware/) are mapped to
their Debian package and version from the image's own dpkg database, and copied
to <dir>-flagged/ for lab/tools/disasm.py. Writes lab/osimages/<label>/: config.json
(files, sizes, SHA-256s, tool versions, UTC times), scan-usr-opt.json,
scan-root.json, flagged.json, debugfs-stderr.txt.gz (the first two runs wrote
it plain and it was gzipped afterward). No local paths are written to records.
"""

import argparse
import datetime as dt
import glob
import gzip
import hashlib
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RUNNABLE = ("exec", "dyn")


def utc():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def first_line(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    return (r.stdout or r.stderr).strip().splitlines()[0]


def scan(rootdir, dirs, label):
    tar = subprocess.Popen(["tar", "-cf", "-", "-C", rootdir] + dirs, stdout=subprocess.PIPE)
    r = subprocess.run([sys.executable, "-E", "-s", "-m", "armv6scan.scanfs", "--label", label],
                       stdin=tar.stdout, capture_output=True, text=True, cwd=ROOT)
    tar.stdout.close()
    if tar.wait() != 0 or r.returncode != 0:
        sys.exit(f"scan failed: tar {tar.returncode}, scanfs {r.returncode}: {r.stderr[-500:]}")
    print(r.stderr.strip(), flush=True)
    return json.loads(r.stdout)


def dpkg_owner(rootdir):
    owner = {}
    for lst in glob.glob(os.path.join(rootdir, "var/lib/dpkg/info/*.list")):
        pkg = os.path.basename(lst)[:-5]
        for ln in open(lst, errors="replace"):
            owner.setdefault(ln.strip(), pkg)
    version, cur = {}, None
    for ln in open(os.path.join(rootdir, "var/lib/dpkg/status"), errors="replace"):
        if ln.startswith("Package: "):
            cur = ln.split(": ", 1)[1].strip()
        elif ln.startswith("Version: ") and cur:
            version[cur] = ln.split(": ", 1)[1].strip()
    return owner, version


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--image", required=True)
    ap.add_argument("--label", required=True)
    a = ap.parse_args()
    out = os.path.join(ROOT, "lab", "osimages", a.label)
    os.makedirs(out, exist_ok=False)
    xzf = os.path.abspath(a.image)
    img = xzf[:-3]
    cfg = {"test": "T9", "protocol_version": "1.8", "label": a.label, "started_utc": utc(),
           "image_xz": {"file": os.path.basename(xzf), "size": os.path.getsize(xzf), "sha256": sha256(xzf)},
           "tools": {"xz": first_line(["xz", "--version"]), "debugfs": first_line(["debugfs", "-V"]),
                     "sfdisk": first_line(["sfdisk", "--version"]), "tar": first_line(["tar", "--version"])}}
    if not os.path.exists(img):
        subprocess.run(["xz", "-dk", xzf], check=True)
    cfg["image"] = {"file": os.path.basename(img), "size": os.path.getsize(img), "sha256": sha256(img)}
    parts = json.loads(subprocess.run(["sfdisk", "--json", img], capture_output=True, text=True,
                                      check=True).stdout)["partitiontable"]
    cfg["partition_table"] = {k: v for k, v in parts.items() if k != "device"}
    for p in cfg["partition_table"]["partitions"]:
        p["node"] = os.path.basename(p["node"])
    linux = [p for p in parts["partitions"] if p.get("type") in ("83", "0fc63daf-8483-4772-8e79-3d69d8477de4")]
    if len(linux) != 1:
        sys.exit(f"expected one Linux partition, found {len(linux)}")
    offset = linux[0]["start"] * parts.get("sectorsize", 512)
    cfg["root_partition_offset"] = offset
    rootdir = img + ".root"
    if os.path.exists(rootdir):
        shutil.rmtree(rootdir)
    os.makedirs(rootdir)
    r = subprocess.run(["debugfs", "-R", f"rdump / {rootdir}", f"{img}?offset={offset}"],
                       capture_output=True, text=True)
    cfg["debugfs_exit"] = r.returncode
    cfg["debugfs_stderr_lines"] = len([l for l in r.stderr.splitlines() if l.strip()])
    with gzip.open(os.path.join(out, "debugfs-stderr.txt.gz"), "wt") as f:  # about 64,000 chown warnings
        f.write(r.stderr.replace(rootdir, "<root>"))
    if r.returncode != 0 or not os.path.isdir(os.path.join(rootdir, "usr")):
        sys.exit(f"debugfs failed: {r.returncode}")
    for rel in ("etc/os-release", "usr/lib/os-release", "etc/rpi-issue"):
        p = os.path.join(rootdir, rel)
        if os.path.isfile(p):
            cfg.setdefault("os_files", {})[rel] = open(p, errors="replace").read()
    primary = scan(rootdir, ["usr", "opt"] if os.path.isdir(os.path.join(rootdir, "opt")) else ["usr"],
                   f"{a.label} usr+opt")
    full = scan(rootdir, ["."], f"{a.label} root")
    json.dump(primary, open(os.path.join(out, "scan-usr-opt.json"), "w"), indent=1)
    json.dump(full, open(os.path.join(out, "scan-root.json"), "w"), indent=1)
    owner, version = dpkg_owner(rootdir)
    fdir = rootdir + "-flagged"
    if os.path.exists(fdir):
        shutil.rmtree(fdir)
    os.makedirs(fdir)
    flagged = []
    for f in full["files"]:
        path = f["path"].lstrip("./") if f["path"].startswith("/./") else f["path"]
        path = "/" + path.lstrip("/").removeprefix("./")
        if f["verdict"] not in ("incompatible", "mixed") or f["elf_type"] not in RUNNABLE or "/firmware/" in path:
            continue
        src = os.path.join(rootdir, path.lstrip("/"))
        pkg = owner.get(path) or owner.get(os.path.realpath(src).replace(rootdir, "", 1))
        name = path.strip("/").replace("/", "__")
        shutil.copy2(src, os.path.join(fdir, name))
        flagged.append(dict(f, path=path, package=pkg, package_version=version.get((pkg or "").split(":")[0]),
                            sha256=sha256(src), disasm_name=name))
    json.dump(flagged, open(os.path.join(out, "flagged.json"), "w"), indent=1)
    cfg["flagged"] = len(flagged)
    cfg["finished_utc"] = utc()
    json.dump(cfg, open(os.path.join(out, "config.json"), "w"), indent=1)
    print(f"{a.label}: {len(flagged)} flagged runnable files; records in lab/osimages/{a.label}/", flush=True)


if __name__ == "__main__":
    main()
