#!/usr/bin/env python3
"""T10 (protocol 1.9): make the test files W1 (lossy) and W2 (lossless), once.

    python3 -I encode.py <out-dir>

256 x 256 RGBA, deterministic: a gradient, a texture of sine-like steps, and
seeded noise (random.Random(20261117)), alpha 255. Encoded with the system's
libwebp through ctypes: W1 with WebPEncodeRGBA at quality 75, W2 with
WebPEncodeLosslessRGBA. Run once in E-bookworm under P1 (protocol 1.9 section 2);
the outputs are committed with their SHA-256 before any decode run.
"""

import ctypes
import hashlib
import json
import os
import random
import sys

W = H = 256


def pixels():
    rnd = random.Random(20261117)
    buf = bytearray()
    for y in range(H):
        for x in range(W):
            tex = ((x * 7 + y * 13) % 32) * 4
            buf += bytes(((x + rnd.randrange(24)) & 255, (y + tex) & 255,
                          ((x ^ y) + rnd.randrange(48)) & 255, 255))
    return bytes(buf)


def main():
    out_dir = sys.argv[1]
    lib = ctypes.CDLL("libwebp.so.7")
    lib.WebPGetEncoderVersion.restype = ctypes.c_int
    out_ptr = ctypes.POINTER(ctypes.c_uint8)()
    for fn in (lib.WebPEncodeRGBA, lib.WebPEncodeLosslessRGBA):
        fn.restype = ctypes.c_size_t
    lib.WebPEncodeRGBA.argtypes = [ctypes.c_char_p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_float,
                                   ctypes.POINTER(ctypes.POINTER(ctypes.c_uint8))]
    lib.WebPEncodeLosslessRGBA.argtypes = [ctypes.c_char_p, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                           ctypes.POINTER(ctypes.POINTER(ctypes.c_uint8))]
    lib.WebPFree.argtypes = [ctypes.c_void_p]
    px = pixels()
    v = lib.WebPGetEncoderVersion()
    rec = {"libwebp_encoder": f"{v >> 16}.{(v >> 8) & 255}.{v & 255}",
           "source_rgba_md5": hashlib.md5(px).hexdigest(), "files": {}}
    for name, call in (("w1-lossy.webp", lambda: lib.WebPEncodeRGBA(px, W, H, W * 4, 75.0, ctypes.byref(out_ptr))),
                       ("w2-lossless.webp", lambda: lib.WebPEncodeLosslessRGBA(px, W, H, W * 4, ctypes.byref(out_ptr)))):
        n = call()
        if not n:
            sys.exit(f"encoding {name} failed")
        data = ctypes.string_at(out_ptr, n)
        lib.WebPFree(out_ptr)
        open(os.path.join(out_dir, name), "wb").write(data)
        rec["files"][name] = {"size": n, "sha256": hashlib.sha256(data).hexdigest()}
    print(json.dumps(rec, indent=1))


if __name__ == "__main__":
    main()
