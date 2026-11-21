#!/usr/bin/env python3
"""T13 (protocol 1.20): what the loaded libwebp says about NEON, through ctypes only.

    python3 -I neon.py

Prints one JSON line: the decoder version of the libwebp.so.7 that was loaded,
VP8GetCPUInfo(kNEON) (kNEON is 6 in src/dsp/cpu.h; null if the pointer is
NULL), and the Features line of /proc/cpuinfo as this process sees it.
Standard library only.
"""

import ctypes
import json

K_NEON = 6


def main():
    lib = ctypes.CDLL("libwebp.so.7")
    v = lib.WebPGetDecoderVersion()
    fn = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_int).in_dll(lib, "VP8GetCPUInfo")
    neon = fn(K_NEON) if ctypes.cast(fn, ctypes.c_void_p).value else None
    features = next((l.rstrip("\n") for l in open("/proc/cpuinfo") if l.startswith("Features")), None)
    print(json.dumps({"libwebp": f"{v >> 16}.{(v >> 8) & 255}.{v & 255}", "neon": neon,
                      "cpuinfo_features": features}), flush=True)


if __name__ == "__main__":
    main()
