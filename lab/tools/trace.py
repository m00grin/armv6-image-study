#!/usr/bin/env python3
"""T4 (protocol 1.5): which ARMv7-only instructions of one file actually ran under QEMU.

    python3 -E -s lab/tools/trace.py --platform P2 --image armv6study-decode:1.5 \\
        --lib /usr/lib/libdav1d.so.7 --disasm lab/trace/libdav1d-disasm-all.json \\
        --out lab/trace/runs --tag clip-a-auto -- dav1d -q -i /clips/clip-a.ivf --muxer md5 -o -

Runs the command once in a throwaway container (--rm --init --network none,
--platform linux/arm/v6, as my user) with QEMU_LOG=in_asm,nochain,strace. From the
log it finds where the library was mapped (the open() of a path ending in --lib,
then the first mmap2 of that file descriptor at offset 0), turns every translated
block inside the library's first LOAD segment into a range of file addresses, and
checks every address listed by `disasm.py --all` against those ranges.

Output: <out>/<platform>-<tag>.json (summary) and <out>/<platform>-<tag>.log.gz
(the full QEMU log, compressed).

Limits: QEMU logs a block when it translates it, so a block cut short by a fault
counts as if it ran to its end. Emulation only.
"""

import argparse
import bisect
import gzip
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "harness"))
from run import PLATFORMS, utc  # noqa: E402

OPEN_RE = re.compile(r'^(\d+) open(?:at)?\((?:AT_FDCWD,)?"([^"]+)",[^)]*\) = (\d+)$')
MMAP_RE = re.compile(r'^(\d+) mmap2?\(NULL,(\d+),([A-Z_|]+),[A-Z_|]+,(\d+),0\) = (0x[0-9a-f]+)$')
ADDR_RE = re.compile(r"^(0x[0-9a-f]+):")


def parse(log_path, lib):
    base = size = None
    fd = None
    blocks = []
    with open(log_path, errors="replace") as f:
        lines = f.read().splitlines()
    i = 0
    while i < len(lines):
        ln = lines[i]
        if base is None:
            mo = OPEN_RE.match(ln)
            if mo and mo.group(2).endswith(lib):
                fd = mo.group(3)
            mm = MMAP_RE.match(ln)
            if mm and fd is not None and mm.group(4) == fd and "PROT_EXEC" in mm.group(3):
                base, size = int(mm.group(5), 16), int(mm.group(2))
        if ln.startswith("IN:"):
            j = i + 1
            while j < len(lines) and not ADDR_RE.match(lines[j]):
                j += 1
            if j < len(lines):
                start = int(ADDR_RE.match(lines[j]).group(1), 16)
                nbytes = 0
                k = j + 1
                while k < len(lines) and lines[k].startswith("OBJD-"):
                    nbytes += len(lines[k].split(":", 1)[1].strip()) // 2
                    k += 1
                blocks.append((start, nbytes))
                i = k
                continue
        i += 1
    return base, size, blocks


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--platform", required=True)
    ap.add_argument("--image", required=True)
    ap.add_argument("--lib", required=True)
    ap.add_argument("--disasm", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--text-end", type=lambda v: int(v, 0), required=True,
                    help="end of the library's first LOAD segment (file size of the R E segment)")
    ap.add_argument("argv", nargs=argparse.REMAINDER)
    a = ap.parse_args()
    platform = PLATFORMS[a.platform]
    if platform["remote"]:
        ap.error("T4 runs on the workstation only")
    argv = a.argv[1:] if a.argv[:1] == ["--"] else a.argv
    os.makedirs(a.out, exist_ok=True)

    tmp = tempfile.mkdtemp(prefix="armv6trace-")
    cmd = ["docker", "run", "--rm", "--init", "--network", "none", "--dns", "192.0.2.1", "--dns-search", ".", "--platform", "linux/arm/v6",
           "--user", f"{os.getuid()}:{os.getgid()}", "-v", f"{tmp}:/q",
           "-e", "QEMU_LOG=in_asm,nochain,strace", "-e", "QEMU_LOG_FILENAME=/q/qemu.log"]
    if platform["qemu_cpu"]:
        cmd += ["-e", f"QEMU_CPU={platform['qemu_cpu']}"]
    cmd += ["--entrypoint", argv[0], a.image] + argv[1:]
    start = utc()
    t0 = time.monotonic()
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
    wall = time.monotonic() - t0
    log_path = os.path.join(tmp, "qemu.log")

    base, size, blocks = parse(log_path, a.lib)
    dis = json.load(open(a.disasm))["results"][0]
    # Record the command without this machine's paths or user IDs.
    public_cmd = [x.replace(tmp, "<tmpdir>") for x in cmd]
    public_cmd[public_cmd.index("--user") + 1] = "<uid>:<gid>"
    summary = {"platform": a.platform, "qemu_cpu": platform["qemu_cpu"], "tag": a.tag, "image": a.image,
               "lib": a.lib, "command": public_cmd, "start_utc": start, "wall_s": round(wall, 3),
               "exit_code": r.returncode, "stdout": r.stdout[-2000:], "stderr": r.stderr[-2000:],
               "blocks_total": len(blocks), "lib_base": hex(base) if base is not None else None}
    if base is not None:
        ranges = sorted({(s - base, s - base + n) for s, n in blocks if base <= s < base + a.text_end})
        starts = [s for s, _ in ranges]
        covered = set()
        for s, e in ranges:
            covered.update(range(s, e, 2))

        def ran(addr):
            k = bisect.bisect_right(starts, addr) - 1
            return any(ranges[m][0] <= addr < ranges[m][1] for m in range(max(0, k - 8), k + 1))

        summary["lib_blocks"] = len(ranges)
        summary["lib_bytes_covered"] = len(covered) * 2
        summary["text_bytes"] = a.text_end
        kinds = {}
        for kind, addrs in dis["addresses"].items():
            hit = [x for x in addrs if ran(x)]
            kinds[kind] = {"listed": len(addrs), "ran": len(hit), "ran_addresses": [hex(x) for x in hit[:50]]}
        summary["armv7_only_ran"] = kinds
        # For each MOVW/MOVT that ran: does its block also contain NEON that ran?
        neon = set(dis["addresses"].get("neon", []))
        co = 0
        for x in dis["addresses"].get("movw_movt", []):
            if not ran(x):
                continue
            for s, e in ranges:
                if s <= x < e:
                    co += any(s <= y < e for y in neon)
                    break
        summary["movw_movt_in_blocks_with_neon"] = co
    with open(log_path, "rb") as fi, gzip.open(os.path.join(a.out, f"{a.platform}-{a.tag}.log.gz"), "wb") as fo:
        shutil.copyfileobj(fi, fo)
    shutil.rmtree(tmp)
    json.dump(summary, open(os.path.join(a.out, f"{a.platform}-{a.tag}.json"), "w"), indent=1)
    k = summary.get("armv7_only_ran", {})
    print(f"{a.platform} {a.tag}: exit {r.returncode}, lib blocks {summary.get('lib_blocks')}, "
          + ", ".join(f"{n} {v['ran']}/{v['listed']}" for n, v in k.items()), flush=True)


if __name__ == "__main__":
    main()
