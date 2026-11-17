"""Add the analysis-plan fields to finished scan results (scanner 0.3.0).

    python3 -E -s -m armv6scan.enrich --results results/tier1 --cache cache --out results/tier1-enriched

Reads each result written by scan.py, rebuilds the image's file view from the
cache, and adds (docs/analysis-plan.md, gap review items A3, A4, A7, F2):

- elf_type per flagged file ("exec", "dyn", "rel", ...). Only runnable files
  (exec and dyn) count toward the two rules below; object files (`.o`, Go
  `.syso`) are linker inputs, never run, and are reported only
- arm32_elf / wrong_arch_elf counts (runnable files only) and wrong_arch_class:
    "none", "mislabeled" (the startup chain has a wrong-arch file, or runnable
    wrong-arch files outnumber runnable 32-bit ARM ones), or "bundled"
- files under a directory named `firmware` never count (analysis plan, changes)
- status_v2: the scan status under the plan's rules; bundled wrong-arch files no
  longer make an image broken, mislabeled images are broken at start, and only
  runnable incompatible files count
- os_release: ID, VERSION_ID, and PRETTY_NAME from /etc/os-release (or
  /usr/lib/os-release), read from the layer that holds it
- sha256 for every incompatible, wrong-arch, and mixed file
- enrich_version, python_version

Only layers that hold os-release or a flagged file are downloaded again. Blob
downloads do not count against Docker Hub's pull limit. Per-layer results are
cached under <cache>/enrich-v1/, so a rerun downloads nothing.

The original result files are never modified.
"""

import argparse
import hashlib
import json
import os
import platform
import posixpath
import sys
import tarfile

from . import __version__
from .registry import Registry
from .scan import Cache, _decompressed_stream, _norm, apply_verdict, merge_layers, resolve

ENRICH_VERSION = "0.3.0"
ENRICH_CACHE = "enrich-v1"
FLAGGED = ("incompatible", "wrong-arch", "mixed")
RUNNABLE = ("exec", "dyn")


def is_firmware(path):
    """Firmware for other processors (Wi-Fi chips, GPUs, coprocessors); never run by the CPU."""
    return "/firmware/" in "/" + path.lstrip("/")
OS_RELEASE = ("etc/os-release", "usr/lib/os-release")


def log(msg):
    print(msg, file=sys.stderr, flush=True)


def read_layer(reg, cache, layer, want):
    """Hash the files in `want` and return os-release text, for one layer."""
    digest = layer["digest"]
    cached = cache.get(ENRICH_CACHE, digest)
    if cached is not None and set(want) <= set(cached["hashes"]) | set(cached.get("missing", [])):
        return cached
    hashes, osr, found = {}, {}, set()
    resp = reg.open_blob(digest)
    stream, mode, cleanup, _ = _decompressed_stream(resp, layer.get("mediaType"))
    try:
        with tarfile.open(fileobj=stream, mode=mode) as tf:
            for ti in tf:
                path = _norm(ti.name)
                if path in want and ti.isfile():
                    h = hashlib.sha256()
                    f = tf.extractfile(ti)
                    for chunk in iter(lambda: f.read(1 << 20), b""):
                        h.update(chunk)
                    hashes[path] = h.hexdigest()
                    found.add(path)
                elif path in OS_RELEASE and ti.isfile() and ti.size < 65536:
                    osr[path] = tf.extractfile(ti).read().decode("utf-8", "replace")
    finally:
        cleanup()
    result = {"digest": digest, "hashes": hashes, "os_release": osr,
              "missing": sorted(set(want) - found)}
    cache.put(ENRICH_CACHE, digest, result)
    return result


def parse_os_release(text):
    out = {}
    for ln in text.splitlines():
        if "=" in ln and not ln.startswith("#"):
            k, v = ln.split("=", 1)
            out[k.strip()] = v.strip().strip('"')
    return {k: out.get(k) for k in ("ID", "VERSION_ID", "PRETTY_NAME")}


def enrich(res, cache):
    m6 = cache.get("manifests", res["armv6_digest"])
    if m6 is None:
        raise RuntimeError("arm/v6 manifest not in cache")
    layer_docs = [cache.get("layers-v2", l["digest"]) for l in m6["layers"]]
    if any(d is None for d in layer_docs):
        raise RuntimeError("layer missing from cache")
    fs = merge_layers(layer_docs)

    arm32 = wrong = 0
    for path, e in fs.items():
        if e.get("elf"):
            apply_verdict(e)
            if (e.get("info") or {}).get("type") not in RUNNABLE or is_firmware(path):
                continue
            if e["verdict"] == "wrong-arch":
                wrong += 1
            elif e["verdict"] != "unknown" or (e.get("info") or {}).get("machine") == "arm":
                arm32 += 1
    chain_wrong = any(c["verdict"] == "wrong-arch" for c in res.get("startup_chain", []))
    if wrong == 0:
        wclass = "none"
    elif chain_wrong or wrong > arm32:
        wclass = "mislabeled"
    else:
        wclass = "bundled"

    def etype(f):
        e = fs.get(f["path"].lstrip("/")) or {}
        return (e.get("info") or {}).get("type")

    def counts(f):
        return etype(f) in RUNNABLE and not is_firmware(f["path"])

    incompatible = sum(f["verdict"] == "incompatible" and counts(f) for f in res["files"])
    chain_incompat = any(c["verdict"] == "incompatible" for c in res.get("startup_chain", []))
    if wclass == "mislabeled" or chain_incompat:
        status = "broken-at-start"
    elif incompatible:
        status = "broken-on-use"
    else:
        status = "clean"

    # Which layer provides each flagged file and os-release (the topmost layer
    # whose entries hold the resolved path, as merge_layers would).
    targets = {}
    for f in res["files"]:
        if f["verdict"] in FLAGGED:
            targets[f["path"].lstrip("/")] = None
    osr_path = None
    for p in OS_RELEASE:
        rp = resolve(fs, p)
        if rp and rp in fs:
            osr_path = rp
            break
    if osr_path:
        targets[osr_path] = None
    for p in targets:
        for i in range(len(layer_docs) - 1, -1, -1):
            if p in layer_docs[i]["entries"]:
                targets[p] = i
                break
    per_layer = {}
    for p, i in targets.items():
        if i is not None:
            per_layer.setdefault(i, set()).add(p)

    reg = Registry(res["registry"], res["repository"])
    hashes, os_text = {}, None
    for i, paths in sorted(per_layer.items()):
        want = {p for p in paths if p != osr_path}
        doc = read_layer(reg, cache, m6["layers"][i], sorted(want))
        hashes.update(doc["hashes"])
        if osr_path and osr_path in doc["os_release"]:
            os_text = doc["os_release"][osr_path]

    out = dict(res)
    out["files"] = [dict(f, elf_type=etype(f), sha256=hashes.get(f["path"].lstrip("/")))
                    if f["verdict"] in FLAGGED else dict(f, elf_type=etype(f)) for f in res["files"]]
    out.update({"arm32_elf": arm32, "wrong_arch_elf": wrong, "wrong_arch_class": wclass,
                "status_v2": status, "os_release": parse_os_release(os_text) if os_text else None,
                "os_release_path": "/" + osr_path if osr_path else None,
                "enrich_version": ENRICH_VERSION, "scanner_version_original": res.get("scanner_version"),
                "python_version": platform.python_version(), "package_version": __version__})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--results", required=True)
    ap.add_argument("--cache", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", action="append", help="enrich only result files whose name contains this text (repeatable)")
    a = ap.parse_args(argv)
    cache = Cache(a.cache)
    os.makedirs(os.path.join(a.cache, ENRICH_CACHE), exist_ok=True)
    os.makedirs(a.out, exist_ok=True)
    names = sorted(n for n in os.listdir(a.results) if n.endswith(".json") and (not a.only or any(o in n for o in a.only)))
    done = skipped = failed = 0
    for n in names:
        res = json.load(open(os.path.join(a.results, n)))
        if not res.get("armv6_digest") or "files" not in res:
            skipped += 1
            continue
        try:
            out = enrich(res, cache)
        except Exception as e:  # noqa: BLE001  (record and continue; one bad image must not stop the run)
            failed += 1
            log(f"FAILED {n}: {e!r}")
            continue
        json.dump(out, open(os.path.join(a.out, n), "w"), indent=1)
        done += 1
        log(f"{n}: {out['status_v2']} wrong-arch={out['wrong_arch_class']} "
            f"os={(out['os_release'] or {}).get('ID')} {(out['os_release'] or {}).get('VERSION_ID')}")
    log(f"enriched {done}, skipped {skipped} (no arm/v6 image or no file list), failed {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
