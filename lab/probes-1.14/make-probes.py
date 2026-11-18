#!/usr/bin/env python3
"""Write and build the protocol 1.14 probes (proposals/secondary-1.14.md, section 3c).

    python3 -E -s lab/probes-1.14/make-probes.py

Like lab/probes-1.13/: Thumb state, exit status = r0, same pinned tools
(armv6study-disasm:1.3) and flags. Each tests one 16-bit ARMv6T2 encoding that
ARM DDI 0100I A6.8 lists as UNDEFINED in ARMv6 Thumb and that QEMU 8.2.2 runs
without an architecture check. Exit 1: the instruction ran as written. Exit 2:
it ran as something else. SIGILL: it is UNDEFINED.
"""

import hashlib
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
IMAGE = "armv6study-disasm:1.3"

# name: (body lines, what it is); all in Thumb state
PROBES = {
    "thumb-cbz-r0": (["movs r0, #1", "movs r1, #0", "cbz r1, 2f", "movs r0, #2", "2:"],
                     "CBZ (ARMv6T2, 16-bit): r1 is 0, so it branches over the move; exit 1 if it ran as written"),
    "thumb-it-r0": (["movs r0, #1", "cmp r0, #0", "it eq", "moveq r0, #2"],
                    "IT (ARMv6T2, 16-bit): the condition is false, so the move is skipped; exit 1 if it ran as written"),
}


def source(body, what):
    return (f"@ {what}\n    .syntax unified\n    .text\n    .global _start\n    .arm\n_start:\n"
            "    adr r12, 1f + 1\n    bx r12\n    .thumb\n1:\n"
            + "".join(f"{ln}\n" if ln.endswith(":") else f"    {ln}\n" for ln in body)
            + "    movs r7, #1\n    svc #0\n")


def main():
    src, out = os.path.join(HERE, "src"), os.path.join(HERE, "bin")
    os.makedirs(src, exist_ok=True)
    os.makedirs(out, exist_ok=True)
    for name, (body, what) in PROBES.items():
        with open(os.path.join(src, f"{name}.S"), "w") as f:
            f.write(source(body, what))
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
