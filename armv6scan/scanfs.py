"""Scan a file system given as a tar stream (gap review A8: a known-good corpus).

    ssh <user>@<board> 'tar -cf - --one-file-system -C / usr opt' \\
        | python3 -E -s -m armv6scan.scanfs --label <name> > result.json

Every regular file is checked exactly as an image layer is (same ELF and ARM
attribute parser, same verdict rules). Output: verdict counts for all ELF files
and for runnable ones (exec, dyn), a count per ELF type, and every file whose
verdict is not "compatible", with its reasons. Paths only, no file contents.
"""

import argparse
import collections
import json
import platform
import sys
import tarfile

from . import __version__
from .scan import _norm, _scan_member, apply_verdict

RUNNABLE = ("exec", "dyn")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--label", required=True)
    a = ap.parse_args(argv)
    counts, runnable, types = collections.Counter(), collections.Counter(), collections.Counter()
    files, members, regular = [], 0, 0
    with tarfile.open(fileobj=sys.stdin.buffer, mode="r|") as tf:
        for ti in tf:
            members += 1
            if not ti.isfile():
                continue
            regular += 1
            path = _norm(ti.name)
            e = _scan_member(tf, ti, path)
            if not e.get("elf"):
                continue
            apply_verdict(e)
            etype = (e.get("info") or {}).get("type")
            v = e["verdict"]
            counts[v] += 1
            types[etype] += 1
            if etype in RUNNABLE:
                runnable[v] += 1
            if v != "compatible":
                attrs = (e.get("info") or {}).get("attrs") or {}
                files.append({"path": "/" + path, "verdict": v, "reasons": e.get("reasons"), "elf_type": etype,
                              "machine": (e.get("info") or {}).get("machine"), "cpu_arch": attrs.get("cpu_arch"),
                              "cpu_name": attrs.get("cpu_name"), "size": e.get("size")})
    out = {"label": a.label, "scanner_version": __version__, "python_version": platform.python_version(),
           "tar_members": members, "regular_files": regular, "elf_counts": dict(counts),
           "runnable_elf_counts": dict(runnable), "elf_types": dict(types), "files": files}
    json.dump(out, sys.stdout, indent=1)
    print(f"{a.label}: {regular} files, ELF {dict(counts)}, runnable {dict(runnable)}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
