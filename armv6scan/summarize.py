"""Turn per-image result JSON into the dataset files.

    python3 -E -s -m armv6scan.summarize results data/pilot
writes data/pilot-images.csv (one row per image) and data/pilot-files.jsonl
(one row per ELF file that is not plainly compatible).
"""

import csv
import glob
import json
import os
import sys

IMAGE_FIELDS = [
    "ref", "registry", "repository", "tag", "index_digest", "armv6_digest", "status",
    "startup_broken", "elf_total", "incompatible", "wrong_arch", "mixed", "unknown",
    "bad_python_wheel", "bad_node_addon", "bad_system", "bad_other",
    "armv6_is_armv7_digest", "compressed_bytes", "scanned_at", "scanner_version",
]


def image_row(r):
    c = r.get("elf_counts") or {}
    b = r.get("bad_by_origin") or {}
    row = {k: r.get(k) for k in IMAGE_FIELDS}
    row.update(
        elf_total=sum(c.values()) if c else None,
        incompatible=c.get("incompatible"), wrong_arch=c.get("wrong-arch"),
        mixed=c.get("mixed"), unknown=c.get("unknown"),
        bad_python_wheel=b.get("python-wheel", 0) + b.get("python-other", 0) if c else None,
        bad_node_addon=b.get("node-addon", 0) if c else None,
        bad_system=b.get("system", 0) if c else None,
        bad_other=b.get("local", 0) + b.get("other", 0) if c else None,
    )
    return row


def main(argv=None):
    argv = argv or sys.argv[1:]
    src, prefix = argv[0], argv[1]
    os.makedirs(os.path.dirname(prefix) or ".", exist_ok=True)
    results = [json.load(open(p)) for p in sorted(glob.glob(os.path.join(src, "*.json")))]
    with open(prefix + "-images.csv", "w", newline="") as f:
        w = csv.DictWriter(f, IMAGE_FIELDS)
        w.writeheader()
        for r in results:
            w.writerow(image_row(r))
    with open(prefix + "-files.jsonl", "w") as f:
        for r in results:
            for fl in r.get("files", []):
                f.write(json.dumps({"ref": r["ref"], "armv6_digest": r.get("armv6_digest"), **fl}) + "\n")
    print(f"wrote {prefix}-images.csv ({len(results)} images) and {prefix}-files.jsonl")


if __name__ == "__main__":
    main()
