#!/usr/bin/env python3
"""Write and build the T5 instruction probes (protocol 1.5).

    python3 -E -s lab/probes/make-probes.py

Each probe is a tiny static ARM program: set up registers, run ONE instruction
under test, then exit(0) with a raw system call. Exit 0 means the CPU (or QEMU)
accepted the instruction; SIGILL (exit 132 through Docker) means it did not.
No libc, so nothing but the instruction under test can differ between platforms.

Sources go to lab/probes/src/, binaries to lab/probes/bin/, built with the
pinned assembler and linker in armv6study-disasm:1.3 (binutils 2.45.1, arm-none-eabi).
"""

import hashlib
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
IMAGE = "armv6study-disasm:1.3"

# name: (state, setup, instruction under test, what it is)
PROBES = {
    "ctl-nop":       ("arm", "", "mov r0, r0", "control: ARMv4 move"),
    "ctl-v6-rev":    ("arm", "", "rev r0, r1", "control: ARMv6 byte reverse"),
    "ctl-v6-ldrex":  ("arm", "sub sp, sp, #8", "ldrex r0, [sp]\n    strex r1, r0, [sp]", "control: ARMv6 exclusive load/store"),
    "ctl-v6k-clrex": ("arm", "", "clrex", "ARMv6K: clear exclusive (Pi Zero is ARMv6KZ, so it has it)"),
    "ctl-vfpv2-add": ("arm", "", "vadd.f32 s0, s0, s1", "control: VFPv2 single-precision add"),
    "ctl-thumb1":    ("thumb", "", "adds r0, r0, #1", "control: 16-bit Thumb (Thumb-1)"),
    "v6t2-movw":     ("arm", "", "movw r0, #0x1234", "ARMv6T2+: MOVW"),
    "v6t2-movt":     ("arm", "", "movt r0, #0x1234", "ARMv6T2+: MOVT"),
    "v6t2-ubfx":     ("arm", "", "ubfx r0, r1, #0, #4", "ARMv6T2+: bit-field extract"),
    "v6t2-rbit":     ("arm", "", "rbit r0, r1", "ARMv6T2+: bit reverse"),
    "v7-dmb":        ("arm", "", "dmb ish", "ARMv7: data memory barrier"),
    "v7-isb":        ("arm", "", "isb sy", "ARMv7: instruction barrier"),
    "v7ve-sdiv":     ("arm", "mov r1, #6\n    mov r2, #3", "sdiv r0, r1, r2", "ARMv7 with divide extension: SDIV"),
    "thumb2-addw":   ("thumb", "", "add.w r0, r0, #1", "Thumb-2: 32-bit Thumb add"),
    "neon-vadd":     ("arm", "", "vadd.i32 d0, d0, d0", "NEON: integer vector add"),
    "vfpv3-vmovimm": ("arm", "", "vmov.f32 s0, #1.0", "VFPv3: floating-point move immediate"),
    "vfpd32-d16":    ("arm", "", "vmov.f64 d16, d0", "VFPv3-D32 or NEON: register D16"),
    "dep-swp":       ("arm", "sub sp, sp, #8\n    mov r1, #1", "swp r0, r1, [sp]",
                      "ARMv6 has SWP; ARMv8 removed it from AArch32 (kernels may emulate it)"),
}

EXIT_ARM = "mov r0, #0\n    mov r7, #1\n    svc #0"
EXIT_THUMB = "movs r0, #0\n    movs r7, #1\n    svc #0"


def source(state, setup, insn, what):
    head = f"@ {what}\n    .syntax unified\n    .text\n    .global _start\n    .arm\n_start:\n"
    if state == "arm":
        return head + (f"    {setup}\n" if setup else "") + f"    {insn}\n    {EXIT_ARM}\n"
    # Switch to Thumb state with BX to an odd address, then run the Thumb code.
    return (head + "    adr r12, 1f + 1\n    bx r12\n    .thumb\n1:\n"
            + (f"    {setup}\n" if setup else "") + f"    {insn}\n    {EXIT_THUMB}\n")


def main():
    src, out = os.path.join(HERE, "src"), os.path.join(HERE, "bin")
    os.makedirs(src, exist_ok=True)
    os.makedirs(out, exist_ok=True)
    for name, (state, setup, insn, what) in PROBES.items():
        with open(os.path.join(src, f"{name}.S"), "w") as f:
            f.write(source(state, setup, insn, what))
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
