#!/usr/bin/env python3
"""Protocol 1.14 section 3d: find ARMv6K-only instructions in the control images.

    python3 -E -s lab/tools/v6k-scan.py --work <empty scratch dir> > lab/sweep/v6k-scan-1.14.json

For each control image (run.CONTROL_SET, by its arm/v6 digest): pull if needed,
export its file system into --work, disassemble every ELF file with the pinned
tools image (armv6study-disasm:1.3, GNU objdump for ARM, mapping symbols decide
ARM or Thumb), and count the instructions QEMU 8.2.2 gates on ARMv6K
(ENABLE_ARCH_6K): LDREXB, LDREXH, LDREXD, STREXB, STREXH, STREXD, and CLREX.
CLREX is gated in ARM state only, so Thumb CLREX (a 32-bit Thumb-2 encoding) is
counted apart. Images not on the workstation before are removed after.

Output: per image, per file with any hit, counts per mnemonic and state, and up
to 5 addresses each. Limit as disasm.py: without mapping symbols, Thumb code can
be decoded as ARM.
"""

import argparse
import collections
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "harness"))
from run import CONTROL_SET, utc  # noqa: E402

IMAGE = "armv6study-disasm:1.3"
MNEM = re.compile(r"^\s*([0-9a-f]+):\s+((?:[0-9a-f]{4} ?){1,2}|[0-9a-f]{8})\s+(ldrex[bhd]|strex[bhd]|clrex)\b")


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def is_elf(path):
    try:
        with open(path, "rb") as f:
            return f.read(4) == b"\x7fELF"
    except OSError:
        return False


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--work", required=True)
    a = ap.parse_args()
    out = {"started_utc": utc(), "tools_image": IMAGE, "images": []}
    for c in CONTROL_SET:
        ref = f"{c['image']}@{c['digest']}"
        pre = run(["docker", "image", "inspect", ref]).returncode == 0
        if not pre:
            r = run(["docker", "pull", "-q", "--platform", "linux/arm/v6", ref])
            if r.returncode:
                out["images"].append({"id": c["id"], "ref": ref, "error": r.stderr[-300:]})
                continue
        root = os.path.join(a.work, c["id"])
        os.makedirs(root)
        cid = run(["docker", "create", "--platform", "linux/arm/v6", ref, "/nonexistent"]).stdout.strip()
        exp = subprocess.Popen(["docker", "export", cid], stdout=subprocess.PIPE)
        subprocess.run(["tar", "-x", "-C", root, "--no-same-owner", "--no-same-permissions",
                        "--exclude=dev/*", "-f", "-"], stdin=exp.stdout, stderr=subprocess.DEVNULL)
        exp.wait()
        run(["docker", "container", "rm", cid])
        elves = sorted(os.path.relpath(os.path.join(d, f), root) for d, _, fs in os.walk(root) for f in fs
                       if not os.path.islink(os.path.join(d, f)) and is_elf(os.path.join(d, f)))
        files = []
        for rel in elves:
            p = run(["docker", "run", "--rm", "--network", "none", "--dns", "192.0.2.1", "--dns-search", ".",
                     "-v", f"{root}:/in:ro", IMAGE, "arm-none-eabi-objdump", "-d", f"/in/{rel}"])
            hits = collections.defaultdict(list)
            for ln in p.stdout.splitlines():
                m = MNEM.match(ln)
                if m:
                    state = "arm" if len(m.group(2).replace(" ", "")) == 8 and " " not in m.group(2).strip() else "thumb"
                    hits[f"{m.group(3)}/{state}"].append("0x" + m.group(1))
            if hits:
                files.append({"path": "/" + rel, "counts": {k: len(v) for k, v in sorted(hits.items())},
                              "examples": {k: v[:5] for k, v in sorted(hits.items())}})
        out["images"].append({"id": c["id"], "ref": ref, "preexisting": pre, "elf_files": len(elves),
                              "files_with_hits": files})
        shutil.rmtree(root)
        if not pre:
            run(["docker", "image", "rm", ref])
        print(f"{c['id']}: {len(elves)} ELF files, {len(files)} with ARMv6K-only instructions", file=sys.stderr,
              flush=True)
    out["finished_utc"] = utc()
    json.dump(out, sys.stdout, indent=1)


if __name__ == "__main__":
    main()
