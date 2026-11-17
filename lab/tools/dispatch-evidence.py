#!/usr/bin/env python3
"""Collect evidence of run-time CPU dispatch for flagged files (protocol 1.8, T9).

    python3 -E -s lab/tools/dispatch-evidence.py <dir-with-files> > evidence.json

For each file, with the pinned tools image (protocol 1.3), read-only mount, no network:
- dynamic imports that read CPU features: getauxval, __getauxval, (OpenSSL and
  others call getauxval(AT_HWCAP)); and imports of sigsetjmp/sigaction, which
  older probing code uses to try an instruction and catch SIGILL;
- strings that point to feature checks: /proc/cpuinfo, /proc/self/auxv,
  AT_HWCAP, OPENSSL_armcap, neon, HWCAP names;
- every address of every ARMv7-only instruction kind (lab/tools/disasm.py --all),
  mapped to the nearest preceding dynamic (exported) symbol, so it is visible
  which functions hold the code. Stripped libraries have only dynamic symbols, so
  a function name is the nearest exported one, not proof the code belongs to it.
The verdict (dispatch or unconditional) is made by hand from this record.
"""

import collections
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib.util  # noqa: E402

spec = importlib.util.spec_from_file_location("disasm", os.path.join(os.path.dirname(os.path.abspath(__file__)), "disasm.py"))
disasm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(disasm)

IMAGE = disasm.IMAGE
FEATURE_IMPORTS = {"getauxval", "__getauxval", "sigsetjmp", "__sigsetjmp", "siglongjmp", "sigaction", "signal"}
STRINGS = re.compile(r"/proc/cpuinfo|/proc/self/auxv|AT_HWCAP|OPENSSL_armcap|armcap|\bneon\b|NEON|hwcap|HWCAP"
                     r"|asimd|vfpv3|vfpd32", re.I)


def tool(src, *args):
    return subprocess.run(["docker", "run", "--rm", "--network", "none", "--dns", "192.0.2.1", "--dns-search", ".", "-v", f"{src}:/in:ro", IMAGE] + list(args),
                          capture_output=True, text=True).stdout


def dyn_symbols(src, name):
    syms, imports = [], set()
    for ln in tool(src, "arm-none-eabi-objdump", "-T", f"/in/{name}").splitlines():
        p = ln.split()
        if len(p) >= 6 and re.fullmatch(r"[0-9a-f]{8}", p[0]):
            sym = p[-1]
            if "*UND*" in ln:
                imports.add(sym.split("@")[0])
            elif "F" in p[1:3] or "DF" in ln:
                syms.append((int(p[0], 16) & ~1, sym))
    return sorted(syms), imports


def main():
    src = os.path.abspath(sys.argv[1])
    disasm.SRC = src
    out = []
    for name in sorted(os.listdir(src)):
        if not os.path.isfile(os.path.join(src, name)):
            continue
        syms, imports = dyn_symbols(src, name)
        strs = collections.Counter(s.strip() for s in tool(src, "arm-none-eabi-strings", "-n", "4", f"/in/{name}").splitlines()
                                   if STRINGS.search(s))
        d = disasm.analyse(f"/in/{name}", name, True)
        where = {}
        for kind, addrs in (d.get("addresses") or {}).items():
            c = collections.Counter()
            for a in addrs:
                lo, hi, best = 0, len(syms) - 1, None
                while lo <= hi:
                    m = (lo + hi) // 2
                    if syms[m][0] <= a:
                        best, lo = syms[m][1], m + 1
                    else:
                        hi = m - 1
                c[best or "(before first exported symbol)"] += 1
            where[kind] = dict(c.most_common(15))
        out.append({"file": name, "feature_imports": sorted(imports & FEATURE_IMPORTS),
                    "feature_strings": dict(strs.most_common(20)), "exported_functions": len(syms),
                    "armv7_only_counts": d["armv7_only_counts"], "nearest_exported_symbol": where})
    json.dump({"image": IMAGE, "results": out}, sys.stdout, indent=1)


if __name__ == "__main__":
    main()
