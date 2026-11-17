#!/usr/bin/env python3
"""T10 (protocol 1.9): decode a WebP file with the system's libwebp, through ctypes only.

    python3 -I decode.py <file.webp> [--force-c]

Prints one JSON line: libwebp decoder version, the file's SHA-256, width, height,
MD5 of the decoded RGBA pixels, and whether --force-c was used. --force-c sets
libwebp's exported VP8GetCPUInfo pointer to NULL before the first decode, the
switch libwebp's source documents for turning NEON off at run time, so the C code
is used. Exit 0 on success, 2 if decoding fails. Standard library only.
"""

import ctypes
import ctypes.util
import hashlib
import json
import sys


def main():
    args = [a for a in sys.argv[1:] if a != "--force-c"]
    force_c = "--force-c" in sys.argv[1:]
    lib = ctypes.CDLL("libwebp.so.7")
    if force_c:
        ctypes.c_void_p.in_dll(lib, "VP8GetCPUInfo").value = None
    lib.WebPGetDecoderVersion.restype = ctypes.c_int
    lib.WebPDecodeRGBA.restype = ctypes.POINTER(ctypes.c_uint8)
    lib.WebPDecodeRGBA.argtypes = [ctypes.c_char_p, ctypes.c_size_t,
                                   ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int)]
    lib.WebPFree.argtypes = [ctypes.c_void_p]
    data = open(args[0], "rb").read()
    w, h = ctypes.c_int(), ctypes.c_int()
    v = lib.WebPGetDecoderVersion()
    out = {"libwebp": f"{v >> 16}.{(v >> 8) & 255}.{v & 255}", "file_sha256": hashlib.sha256(data).hexdigest(),
           "force_c": force_c}
    ptr = lib.WebPDecodeRGBA(data, len(data), ctypes.byref(w), ctypes.byref(h))
    if not ptr:
        out["error"] = "WebPDecodeRGBA returned NULL"
        print(json.dumps(out), flush=True)
        return 2
    pixels = ctypes.string_at(ptr, w.value * h.value * 4)
    lib.WebPFree(ptr)
    out.update(width=w.value, height=h.value, rgba_md5=hashlib.md5(pixels).hexdigest())
    print(json.dumps(out), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
