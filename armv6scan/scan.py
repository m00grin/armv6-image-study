"""Scan the linux/arm/v6 variant of container images for code an ARMv6 CPU cannot run.

Nothing is pulled into Docker, written to disk, or executed. Layer blobs are
streamed from the registry and read as tar archives in memory; only small JSON
summaries are cached.

    python3 -I -m armv6scan.scan ghcr.io/m00grin/ph-intercept:1.5.4
    python3 -I -m armv6scan.scan --list data/pilot.txt
"""

import argparse
import datetime as dt
import gzip
import hashlib
import json
import os
import posixpath
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zlib
import threading
import time

from . import __version__
from .elfarm import ELF_MAGIC, armv6_verdict, parse_elf
from .mirror import MirroredRegistry
from .registry import Registry, RateLimited, log, parse_ref

MAX_ELF_BYTES = 1 << 30
# Bump when layer summaries gain new fields, so old cache entries are not reused.
LAYER_CACHE = "layers-v2"
SYSTEM_DIRS = ("bin/", "sbin/", "lib/", "lib32/", "usr/bin/", "usr/sbin/", "usr/lib/", "usr/libexec/")
LOCAL_DIRS = ("usr/local/", "opt/")


# ---------------------------------------------------------------- caching

class Cache:
    def __init__(self, root):
        self.root = root
        for sub in ("manifests", LAYER_CACHE, "configs"):
            os.makedirs(os.path.join(root, sub), exist_ok=True)

    def _path(self, kind, digest):
        return os.path.join(self.root, kind, digest.replace(":", "_") + ".json.gz")

    def get(self, kind, digest):
        p = self._path(kind, digest)
        if os.path.exists(p):
            with gzip.open(p, "rt") as f:
                return json.load(f)
        return None

    def put(self, kind, digest, obj):
        p = self._path(kind, digest)
        tmp = p + ".tmp"
        with gzip.open(tmp, "wt") as f:
            json.dump(obj, f, separators=(",", ":"))
        os.replace(tmp, p)


def manifest(reg, cache, ref):
    if ref.startswith("sha256:"):
        m = cache.get("manifests", ref)
        if m is not None:
            return m, ref
        m, digest = reg.get_manifest(ref)
        cache.put("manifests", ref, m)
        return m, ref
    digest, _ = reg.head_manifest(ref)
    if digest:
        m = cache.get("manifests", digest)
        if m is not None:
            return m, digest
    m, digest2 = reg.get_manifest(ref)
    digest = digest or digest2
    if digest:
        cache.put("manifests", digest, m)
    return m, digest


# ---------------------------------------------------------------- layer scan

def _norm(name):
    while name.startswith("./"):
        name = name[2:]
    name = name.lstrip("/")
    return posixpath.normpath(name) if name else name


def _decompressed_stream(resp, media_type):
    """Return (fileobj, cleanup) yielding the uncompressed tar stream."""
    head = resp.read(4)
    is_zstd = "zstd" in (media_type or "") or head == b"\x28\xb5\x2f\xfd"
    if is_zstd:
        if not shutil.which("zstd"):
            raise RuntimeError("zstd layer and no zstd binary available")
        proc = subprocess.Popen(["zstd", "-dc", "-q"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)

        def pump():
            try:
                proc.stdin.write(head)
                shutil.copyfileobj(resp, proc.stdin, 1 << 20)
            except BrokenPipeError:
                pass
            finally:
                proc.stdin.close()

        t = threading.Thread(target=pump, daemon=True)
        t.start()

        def cleanup():
            proc.stdout.close()
            proc.wait()
            t.join()
        return proc.stdout, "r|", cleanup, head

    class Prefixed:
        def __init__(self):
            self.buf = head

        def read(self, n=-1):
            if self.buf:
                if n is None or n < 0:
                    out, self.buf = self.buf + resp.read(), b""
                    return out
                out, self.buf = self.buf[:n], self.buf[n:]
                if len(out) < n:
                    out += resp.read(n - len(out))
                return out
            return resp.read(n)

    if head[:2] == b"\x1f\x8b":
        # Decompress here instead of tarfile's "r|gz": a gzip file may hold several
        # members back to back (valid, and seen in tier 1), and tarfile's stream mode
        # stops after the first one, which can silently drop the rest of the layer.
        return MultiGzip(Prefixed()), "r|", lambda: None, head
    return Prefixed(), "r|", lambda: None, head


class MultiGzip:
    """Readable stream of the concatenated output of every gzip member in `raw`.

    Zero bytes between or after members are padding and are skipped. A stream that
    ends inside a member is passed on as is, so tarfile reports the missing data.
    """

    def __init__(self, raw):
        self.raw, self.buf, self.pending, self.done = raw, b"", b"", False
        self.d = zlib.decompressobj(16 + zlib.MAX_WBITS)
        self.members = 1

    def _fill(self, n):
        while len(self.buf) < n and not self.done:
            chunk, self.pending = (self.pending, b"") if self.pending else (self.raw.read(1 << 16), b"")
            if not chunk:
                self.done = True
                break
            if self.d.eof:  # between members
                chunk = chunk.lstrip(b"\0")
                if not chunk:
                    continue
                self.d = zlib.decompressobj(16 + zlib.MAX_WBITS)
                self.members += 1
            self.buf += self.d.decompress(chunk)
            if self.d.eof:
                self.pending = self.d.unused_data

    def read(self, n=-1):
        if n is None or n < 0:
            self._fill(float("inf"))
            out, self.buf = self.buf, b""
            return out
        self._fill(n)
        out, self.buf = self.buf[:n], self.buf[n:]
        return out
        self._fill(n)
        out, self.buf = self.buf[:n], self.buf[n:]
        return out


def scan_layer(reg, cache, layer):
    digest = layer["digest"]
    cached = cache.get(LAYER_CACHE, digest)
    if cached is not None:
        return cached
    resp = reg.open_blob(digest)
    stream, mode, cleanup, _ = _decompressed_stream(resp, layer.get("mediaType"))
    try:
        with tarfile.open(fileobj=stream, mode=mode) as tf:
            entries, whiteouts, opaque = _read_tar(tf)
    except tarfile.ReadError as e:
        # Python's streaming tar reader fails on some valid layers that GNU tar and
        # Python's random-access mode read fine (seen in tier 1). Download this one
        # layer to a temporary file, verify it, and read it in random-access mode.
        cleanup()
        log(f"  stream read failed ({e}); rereading {digest[:19]} from a temporary file")
        result = _scan_layer_from_file(reg, layer)
        cache.put(LAYER_CACHE, digest, result)
        return result
    finally:
        cleanup()
    if hasattr(resp, "verify"):  # fetched through a mirror: check every byte before caching
        resp.verify()
    result = {"digest": digest, "entries": entries, "whiteouts": whiteouts, "opaque": opaque}
    cache.put(LAYER_CACHE, digest, result)
    return result


def _scan_layer_from_file(reg, layer):
    digest = layer["digest"]
    resp = reg.open_blob(digest)
    h = hashlib.sha256()
    with tempfile.TemporaryFile() as tmp:
        for chunk in iter(lambda: resp.read(1 << 20), b""):
            h.update(chunk)
            tmp.write(chunk)
        if "sha256:" + h.hexdigest() != digest:
            raise RuntimeError(f"layer {digest} did not match its digest on the second read")
        tmp.seek(0)
        head = tmp.read(4)
        tmp.seek(0)
        if "zstd" in (layer.get("mediaType") or "") or head == b"\x28\xb5\x2f\xfd":
            raise RuntimeError("zstd layer failed in stream mode; no file fallback for zstd")
        with tarfile.open(fileobj=tmp, mode="r:gz" if head[:2] == b"\x1f\x8b" else "r:") as tf:
            entries, whiteouts, opaque = _read_tar(tf)
    return {"digest": digest, "entries": entries, "whiteouts": whiteouts, "opaque": opaque,
            "read_mode": "file-fallback"}


def _read_tar(tf):
    entries, whiteouts, opaque = {}, [], []
    for ti in tf:
        path = _norm(ti.name)
        if not path or path == ".":
            continue
        base = posixpath.basename(path)
        parent = posixpath.dirname(path)
        if base == ".wh..wh..opq":
            opaque.append(parent)
            continue
        if base.startswith(".wh."):
            whiteouts.append(posixpath.join(parent, base[4:]))
            continue
        if ti.issym():
            entries[path] = {"t": "sym", "to": ti.linkname}
            continue
        if ti.islnk():
            entries[path] = {"t": "hard", "to": _norm(ti.linkname)}
            continue
        if not ti.isfile():
            continue
        rec = _scan_member(tf, ti, path)
        entries[path] = rec
    return entries, whiteouts, opaque


def _scan_member(tf, ti, path):
    rec = {"t": "f"}
    f = tf.extractfile(ti)
    head = f.read(4)
    if head == ELF_MAGIC:
        if ti.size > MAX_ELF_BYTES:
            rec.update(elf=True, error="too large to read")
            return rec
        info = parse_elf(head + f.read())
        if info is None:  # ELF magic, but shorter than an ELF header: not an ELF file
            rec["note"] = "ELF magic but shorter than an ELF header"
            return rec
        raw = info.pop("_raw", None)
        # Keep the raw attribute tags so verdicts can be recomputed from cache.
        rec.update(elf=True, size=ti.size, info=info, raw=raw)
    elif head[:2] == b"#!" and ti.mode & 0o111:
        line = (head + f.read(254)).split(b"\n", 1)[0]
        rec["shebang"] = line[2:].decode("latin-1").strip()
    elif path.endswith(".dist-info/WHEEL") or path.endswith(".dist-info/RECORD"):
        if ti.size < 4 << 20:
            rec["text"] = (head + f.read()).decode("utf-8", "replace")
    return rec


# ---------------------------------------------------------------- image view

def apply_verdict(e):
    if "verdict" in e:
        return
    if "info" not in e:
        e["verdict"], e["reasons"] = "unknown", [e.get("error", "unreadable")]
        return
    raw = e.get("raw")
    raw = {int(k): v for k, v in raw.items()} if raw is not None else None
    e["verdict"], e["reasons"] = armv6_verdict(dict(e["info"], _raw=raw))


def merge_layers(layers):
    fs = {}
    for lay in layers:
        for d in lay["opaque"]:
            pre = d + "/"
            for k in [k for k in fs if k.startswith(pre)]:
                del fs[k]
        for w in lay["whiteouts"]:
            fs.pop(w, None)
            pre = w + "/"
            for k in [k for k in fs if k.startswith(pre)]:
                del fs[k]
        fs.update(lay["entries"])
    return fs


def resolve(fs, path, depth=0):
    """Follow symlinks and hard links inside the merged image view."""
    path = _norm(path)
    if depth > 40:
        return None
    # Resolve symlinked parent directories too.
    parts = path.split("/")
    cur = ""
    for i, part in enumerate(parts):
        cur = posixpath.join(cur, part) if cur else part
        e = fs.get(cur)
        if e and e["t"] == "sym":
            to = e["to"]
            target = to if to.startswith("/") else posixpath.join(posixpath.dirname(cur), to)
            rest = "/".join(parts[i + 1:])
            return resolve(fs, posixpath.join(target, rest) if rest else target, depth + 1)
    e = fs.get(cur)
    if e and e["t"] == "hard":
        return resolve(fs, e["to"], depth + 1)
    return cur if e else None


def which(fs, name, env):
    if "/" in name:
        return resolve(fs, name)
    path_var = next((v.split("=", 1)[1] for v in env if v.startswith("PATH=")),
                    "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin")
    for d in path_var.split(":"):
        r = resolve(fs, posixpath.join(d, name))
        if r:
            return r
    return None


def startup_chain(fs, config):
    """ELF files that must run for the container's default command to start."""
    cc = config.get("config") or {}
    argv = (cc.get("Entrypoint") or []) + (cc.get("Cmd") or [])
    env = cc.get("Env") or []
    chain, notes = [], []
    if not argv:
        return chain, ["no Entrypoint or Cmd"]
    target = which(fs, argv[0], env)
    seen = set()
    while target and target not in seen:
        seen.add(target)
        e = fs.get(target, {})
        if e.get("elf"):
            chain.append(target)
            interp = (e.get("info") or {}).get("interp")
            if interp:
                r = resolve(fs, interp)
                if r:
                    chain.append(r)
            break
        sb = e.get("shebang")
        if not sb:
            notes.append(f"{target}: not ELF and no shebang")
            break
        words = sb.split()
        if posixpath.basename(words[0]) == "env" and len(words) > 1:
            words = [w for w in words[1:] if not w.startswith("-")]
            target = which(fs, words[0], env) if words else None
        else:
            target = resolve(fs, words[0])
    if not chain and target is None:
        notes.append(f"could not resolve {argv[0]!r}")
    return chain, notes


def wheel_index(fs):
    """Map file path -> (distribution, wheel tags) from *.dist-info/RECORD."""
    out = {}
    for path, e in fs.items():
        if not path.endswith(".dist-info/RECORD") or "text" not in e:
            continue
        dist_dir = posixpath.dirname(path)
        site = posixpath.dirname(dist_dir)
        dist = posixpath.basename(dist_dir)[: -len(".dist-info")]
        wheel = fs.get(dist_dir + "/WHEEL", {}).get("text", "")
        tags = [ln.split(":", 1)[1].strip() for ln in wheel.splitlines() if ln.startswith("Tag:")]
        for line in e["text"].splitlines():
            rel = line.rsplit(",", 2)[0] if line.count(",") >= 2 else line
            if rel:
                out[posixpath.normpath(posixpath.join(site, rel))] = (dist, tags)
    return out


def origin(path, wheels):
    if path in wheels:
        return "python-wheel"
    if "site-packages/" in path or "dist-packages/" in path:
        return "python-other"
    if path.endswith(".node") or "node_modules/" in path:
        return "node-addon"
    if path.startswith(SYSTEM_DIRS):
        return "system"
    if path.startswith(LOCAL_DIRS):
        return "local"
    return "other"


# ---------------------------------------------------------------- image scan

def platform_str(p):
    return p.get("os", "?") + "/" + p.get("architecture", "?") + ("/" + p["variant"] if p.get("variant") else "")


def scan_image(ref, cache, min_remaining=5, compare_v7=False, mirror=None):
    host, repo, tag = parse_ref(ref)
    reg = Registry(host, repo, min_remaining=min_remaining)
    if mirror and host == "registry-1.docker.io":
        reg = MirroredRegistry(reg, mirror)
    res = {
        "ref": ref, "registry": host, "repository": repo, "tag": tag,
        "scanned_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "scanner_version": __version__,
    }
    index, index_digest = manifest(reg, cache, tag)
    res["index_digest"] = index_digest
    if "manifests" not in index:
        res["status"] = "single-platform"
        return res, reg
    plats = {}
    for m in index["manifests"]:
        p = m.get("platform") or {}
        if p.get("os") == "unknown":
            continue  # attestation manifests
        plats.setdefault(platform_str(p), m["digest"])
    res["platforms"] = sorted(plats)
    v6 = plats.get("linux/arm/v6")
    v7 = plats.get("linux/arm/v7")
    res["armv6_digest"], res["armv7_digest"] = v6, v7
    if not v6:
        res["status"] = "no-armv6"
        return res, reg
    res["armv6_is_armv7_digest"] = bool(v7 and v6 == v7)

    m6, _ = manifest(reg, cache, v6)
    layers6 = [l["digest"] for l in m6["layers"]]
    if v7 and compare_v7:
        m7, _ = manifest(reg, cache, v7)
        l7 = {l["digest"] for l in m7["layers"]}
        res["layers_shared_with_armv7"] = sum(d in l7 for d in layers6)
    res["layer_count"] = len(layers6)
    res["compressed_bytes"] = sum(l.get("size", 0) for l in m6["layers"])

    cfg_digest = m6["config"]["digest"]
    config = cache.get("configs", cfg_digest)
    if config is None:
        config = reg.get_blob_json(cfg_digest)
        cache.put("configs", cfg_digest, config)
    res["config_arch"] = config.get("architecture"), config.get("variant")

    scanned = []
    for i, lay in enumerate(m6["layers"], 1):
        log(f"  layer {i}/{len(layers6)} {lay['digest'][:19]} {lay.get('size', 0) / 1e6:.1f} MB")
        scanned.append(scan_layer(reg, cache, lay))
    fs = merge_layers(scanned)
    wheels = wheel_index(fs)

    counts = {"compatible": 0, "mixed": 0, "incompatible": 0, "unknown": 0, "wrong-arch": 0}
    files = []
    for path, e in sorted(fs.items()):
        if not e.get("elf"):
            continue
        apply_verdict(e)
        v = e["verdict"]
        counts[v] = counts.get(v, 0) + 1
        if v != "compatible":
            dist, tags = wheels.get(path, (None, []))
            files.append({
                "path": "/" + path, "verdict": v, "reasons": e.get("reasons"),
                "origin": origin(path, wheels), "dist": dist, "wheel_tags": tags,
                "cpu_arch": ((e.get("info") or {}).get("attrs") or {}).get("cpu_arch"),
                "cpu_name": ((e.get("info") or {}).get("attrs") or {}).get("cpu_name"),
                "machine": (e.get("info") or {}).get("machine"), "size": e.get("size"),
                "go": (e.get("info") or {}).get("go"),
            })
    res["elf_counts"] = counts
    by_origin = {}
    for f in files:
        if f["verdict"] in ("incompatible", "wrong-arch"):
            by_origin[f["origin"]] = by_origin.get(f["origin"], 0) + 1
    res["bad_by_origin"] = by_origin

    chain, notes = startup_chain(fs, config)
    chain_v = {}
    for p in chain:
        if p in fs:
            apply_verdict(fs[p])
            chain_v[p] = fs[p]["verdict"]
    res["startup_chain"] = [{"path": "/" + p, "verdict": v} for p, v in chain_v.items()]
    res["startup_notes"] = notes
    res["startup_broken"] = any(v in ("incompatible", "wrong-arch") for v in chain_v.values())

    bad = counts["incompatible"] + counts["wrong-arch"]
    if bad == 0:
        res["status"] = "clean"
    elif res["startup_broken"]:
        res["status"] = "broken-at-start"
    else:
        res["status"] = "broken-on-use"
    res["files"] = files
    if isinstance(reg, MirroredRegistry):
        res["fetched_from"] = dict(reg.sources, mirror_host=reg.mirror.host)
    return res, reg


def summary_line(res):
    s = res.get("status")
    if s in ("no-armv6", "single-platform"):
        return f"{s:16} {res['ref']}"
    c = res.get("elf_counts", {})
    bad = res.get("bad_by_origin", {})
    origins = ",".join(f"{k}={v}" for k, v in sorted(bad.items())) or "-"
    return (f"{s:16} {res['ref']}  elf={sum(c.values())} bad={c.get('incompatible', 0) + c.get('wrong-arch', 0)} "
            f"mixed={c.get('mixed', 0)} unknown={c.get('unknown', 0)} origins[{origins}]")


def safe_name(ref):
    return ref.replace("/", "_").replace(":", "_").replace("@", "_")


RESUME_MARGIN = 20   # resume when this many pulls above --min-remaining are back
POLL_S = 60


def wait_registry(ref):
    """A registry client for polling the allowance of the registry that limited us."""
    host, repo, what = parse_ref(ref)
    return Registry(host, repo, min_remaining=0), what


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("refs", nargs="*", help="image references, for example python:3.13-alpine")
    ap.add_argument("--list", help="file with one image reference per line (# comments allowed)")
    ap.add_argument("--cache", default="cache", help="cache directory (default: cache)")
    ap.add_argument("--out", default="results", help="per-image JSON output directory (default: results)")
    ap.add_argument("--min-remaining", type=int, default=5,
                    help="stop when Docker Hub reports fewer manifest pulls left than this")
    ap.add_argument("--rescan", action="store_true", help="ignore existing result files")
    ap.add_argument("--wait-on-limit", type=int, default=0, metavar="SECONDS",
                    help="when rate limited, wait this long and retry instead of stopping")
    ap.add_argument("--mirror", metavar="HOST",
                    help="fetch Docker Hub manifests and layers by digest from this mirror (for example "
                         "mirror.gcr.io), verifying every byte; falls back to Docker Hub")
    ap.add_argument("--compare-v7", action="store_true",
                    help="also fetch the arm/v7 manifest to count shared layers (costs one more pull)")
    a = ap.parse_args(argv)

    refs = list(a.refs)
    if a.list:
        with open(a.list) as f:
            refs += [ln.split("#", 1)[0].strip() for ln in f if ln.split("#", 1)[0].strip()]
    if not refs:
        ap.error("no images given")
    cache = Cache(a.cache)
    os.makedirs(a.out, exist_ok=True)
    rc = 0
    for ref in refs:
        out = os.path.join(a.out, safe_name(ref) + ".json")
        if os.path.exists(out) and not a.rescan:
            with open(out) as f:
                print(summary_line(json.load(f)), "(cached)")
            continue
        log(f"scanning {ref}")
        try:
            res, reg = scan_image(ref, cache, a.min_remaining, a.compare_v7, a.mirror)
        except RateLimited as e:
            if not a.wait_on_limit:
                log(f"stopping: {e}. Rerun later; finished images are kept.")
                return 3
            # Docker Hub sends no reset time. Retrying with a GET would spend one of the
            # few pulls left, so poll with free HEAD requests until the allowance is back
            # above a margin, for at most --wait-on-limit seconds, then retry.
            need = a.min_remaining + RESUME_MARGIN
            log(f"rate limited: {e}. Waiting for {need} pulls (HEAD every {POLL_S} s, "
                f"at most {a.wait_on_limit} s), then retrying {ref}.")
            waited, left = 0, None
            while waited < a.wait_on_limit:
                time.sleep(POLL_S)
                waited += POLL_S
                try:
                    reg_w, what = wait_registry(ref)
                    left = reg_w.allowance(what)
                except Exception as err:  # noqa: BLE001  (a failed poll just means wait more)
                    log(f"  allowance check failed: {err!r}")
                    continue
                if left is None or left >= need:
                    break
            log(f"  resuming after {waited} s, {left} pulls left")
            refs.insert(refs.index(ref) + 1, ref)
            continue
        except Exception as e:  # keep going; record the failure
            res = {"ref": ref, "status": "error", "error": f"{type(e).__name__}: {e}"}
            rc = 1
        else:
            if reg.ratelimit:
                res["ratelimit_remaining_after"] = reg.ratelimit
        with open(out, "w") as f:
            json.dump(res, f, indent=1)
        print(summary_line(res) if res["status"] != "error" else f"error            {ref}  {res['error']}",
              flush=True)
    return rc


if __name__ == "__main__":
    sys.exit(main())
