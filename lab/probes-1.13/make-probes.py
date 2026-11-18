#!/usr/bin/env python3
"""Write and build the protocol 1.13 probes (proposals/signals-1.13.md, section 4a).

    python3 -E -s lab/probes-1.13/make-probes.py

Like lab/probes/ (protocol 1.5), but each probe exits with r0 as its status, so
the exit code shows what the instruction under test computed. r0 is set to 0
first, then the instruction adds 1, so exit 1 means it ran as written.
Built with the same pinned tools (armv6study-disasm:1.3) and the same flags.
The 1.5 probes in lab/probes/ are not changed.
"""

import hashlib
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
IMAGE = "armv6study-disasm:1.3"

# name: (instruction under test, what it is); all in Thumb state
PROBES = {
    "ctl-thumb1-r0":   ("adds r0, r0, #1", "control: 16-bit Thumb add, exit status = r0"),
    "thumb2-addw-r0":  ("add.w r0, r0, #1", "Thumb-2: 32-bit Thumb add, exit status = r0"),
}


def source(insn, what):
    return (f"@ {what}\n    .syntax unified\n    .text\n    .global _start\n    .arm\n_start:\n"
            "    adr r12, 1f + 1\n    bx r12\n    .thumb\n1:\n"
            f"    movs r0, #0\n    {insn}\n    movs r7, #1\n    svc #0\n")


def main():
    src, out = os.path.join(HERE, "src"), os.path.join(HERE, "bin")
    os.makedirs(src, exist_ok=True)
    os.makedirs(out, exist_ok=True)
    for name, (insn, what) in PROBES.items():
        with open(os.path.join(src, f"{name}.S"), "w") as f:
            f.write(source(insn, what))
    script = "set -e; cd /p; for s in src/*.S; do n=$(basename $s .S); " \
             "arm-none-eabi-as -march=armv7ve -mfpu=neon-vfpv4 -o /tmp/$n.o $s; " \
             "arm-none-eabi-ld -static -e _start -Ttext=0x10000 -o bin/$n /tmp/$n.o; done"
    subprocess.run(["docker", "run", "--rm", "--network", "none", "--user", f"{os.getuid()}:{os.getgid()}",
                    "-v", f"{HERE}:/p", IMAGE, "sh", "-c", script], check=True)
    with open(os.path.join(HERE, "SHA256SUMS"), "w") as f:
        for name in sorted(PROBES):
            h = hashlib.sha256(open(os.path.join(out, name), "rb").read()).hexdigest()
            f.write(f"{h}  bin/{name}\n")


if __name__ == "__main__":
    main()
