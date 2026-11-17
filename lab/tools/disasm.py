#!/usr/bin/env python3
"""Count instructions an ARMv6KZ CPU (Pi Zero, Zero W, Pi 1) does not have.

    python3 -E -s lab/tools/disasm.py <dir-with-files> > result.json
    python3 -E -s lab/tools/disasm.py --all <dir-with-files> > result.json   (every address, protocol 1.5)

Disassembles every file in the directory with GNU objdump for ARM, run inside the
pinned tools image (protocol 1.3), with the directory mounted read-only. Writes
JSON: per file, counts per instruction kind, up to 5 example addresses per kind,
and how many ARM and Thumb mapping symbols the file has.

Kinds counted (each exists only from ARMv6T2 or ARMv7 on):
  movw_movt   MOVW / MOVT                       (ARMv6T2+)
  barrier     DMB / DSB / ISB                   (ARMv7)
  bitfield    UBFX / SBFX / BFI / BFC           (ARMv6T2+)
  divide      SDIV / UDIV                       (ARMv7 with the divide extension)
  thumb2      32-bit Thumb encodings other than BL / BLX (Thumb-2)
  neon        Advanced SIMD: Q registers, integer or polynomial vector types,
              VLDn / VSTn element loads and stores
  vfp_d32     use of D16 to D31 (VFPv3-D32 or NEON; the Pi Zero's VFPv2 has D0 to D15)

Limit: objdump tells ARM from Thumb code using mapping symbols ($a, $t). Without
them, Thumb code may be decoded as ARM, so counts are strong evidence, not proof.
"""

import json
import os
import re
import subprocess
import sys

IMAGE = "armv6study-disasm:1.3"
OBJDUMP = "arm-none-eabi-objdump"

LINE = re.compile(r"^\s*([0-9a-f]+):\s+((?:[0-9a-f]{4,8}\s)+)\s*([a-z][\w.]*)\s*(.*)$")
NEON_TYPES = re.compile(r"\.(i8|i16|i32|i64|s8|s16|u8|u16|p8|p16)\b")
QREG = re.compile(r"\bq(1[0-5]|[0-9])\b")
DHIGH = re.compile(r"\bd(1[6-9]|2[0-9]|3[01])\b")


def kinds(mnemonic, operands, raw, thumb):
    m = mnemonic.split(".")[0]
    base = re.sub(r"(eq|ne|cs|hs|cc|lo|mi|pl|vs|vc|hi|ls|ge|lt|gt|le|al)$", "", m) if len(m) > 3 else m
    out = []
    if base in ("movw", "movt"):
        out.append("movw_movt")
    if base in ("dmb", "dsb", "isb"):
        out.append("barrier")
    if base in ("ubfx", "sbfx", "bfi", "bfc"):
        out.append("bitfield")
    if base in ("sdiv", "udiv"):
        out.append("divide")
    if thumb and len(raw.split()) == 2 and base not in ("bl", "blx"):
        out.append("thumb2")
    if m.startswith("v") and (QREG.search(operands) or NEON_TYPES.search(mnemonic)
                              or re.match(r"v(ld|st)[1-4]$", m)):
        out.append("neon")
    if m.startswith("v") and DHIGH.search(operands):
        out.append("vfp_d32")
    return out


def analyse(path_in_container, name, all_addresses=False):
    sym = subprocess.run(["docker", "run", "--rm", "--network", "none", "--dns", "192.0.2.1", "--dns-search", ".", "-v", f"{SRC}:/in:ro", IMAGE,
                          OBJDUMP, "-t", path_in_container], capture_output=True, text=True)
    mapping = {"$a": 0, "$t": 0, "$d": 0}
    for ln in sym.stdout.splitlines():
        parts = ln.split()
        if parts and parts[-1] in mapping:
            mapping[parts[-1]] += 1
    proc = subprocess.Popen(["docker", "run", "--rm", "--network", "none", "--dns", "192.0.2.1", "--dns-search", ".", "-v", f"{SRC}:/in:ro", IMAGE,
                             OBJDUMP, "-d", "--wide", path_in_container],
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    counts, examples, total, every = {}, {}, 0, {}
    for ln in proc.stdout:
        mo = LINE.match(ln)
        if not mo:
            continue
        addr, raw, mnem, ops = mo.groups()
        total += 1
        raw = raw.strip()
        # objdump prints Thumb as 4-hex-digit halfwords, ARM as one 8-digit word.
        thumb = all(len(h) == 4 for h in raw.split())
        for k in kinds(mnem, ops, raw, thumb):
            counts[k] = counts.get(k, 0) + 1
            ex = examples.setdefault(k, [])
            if len(ex) < 5:
                ex.append(f"0x{addr}: {mnem} {ops}".strip())
            if all_addresses:
                every.setdefault(k, []).append(int(addr, 16))
    err = proc.stderr.read()
    proc.wait()
    out = {"file": name, "instructions": total, "mapping_symbols": mapping,
           "armv7_only_counts": counts, "examples": examples, "objdump_exit": proc.returncode,
           "objdump_stderr": err[-500:]}
    if all_addresses:
        out["addresses"] = every
    return out


if __name__ == "__main__":
    ALL = "--all" in sys.argv[1:]
    SRC = os.path.abspath([a for a in sys.argv[1:] if a != "--all"][0])
    results = [analyse(f"/in/{f}", f, ALL) for f in sorted(os.listdir(SRC)) if os.path.isfile(os.path.join(SRC, f))]
    tool = subprocess.run(["docker", "run", "--rm", "--network", "none", "--dns", "192.0.2.1", "--dns-search", ".", IMAGE, OBJDUMP, "--version"],
                          capture_output=True, text=True).stdout.splitlines()[0]
    json.dump({"tool": tool, "image": IMAGE, "results": results}, sys.stdout, indent=1)
