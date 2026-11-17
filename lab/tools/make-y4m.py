#!/usr/bin/env python3
"""Write a synthetic Y4M test pattern for the protocol 1.4 decode test.

    python3 -E -s lab/tools/make-y4m.py 8  > clip-a.y4m
    python3 -E -s lab/tools/make-y4m.py 10 > clip-b.y4m
    python3 -E -s lab/tools/make-y4m.py 8 444 > clip-e.y4m      (protocol 1.5)
    python3 -E -s lab/tools/make-y4m.py 12 > clip-f.y4m         (protocol 1.5)

352x288, 4:2:0, 30 frames at 30 fps. Every frame has a moving diagonal gradient,
a moving bright rectangle with hard edges, a slowly rotating chroma pattern, and
seeded noise from a fixed linear congruential generator. The committed IVF clips,
not a re-run of this script, are the test input; their SHA-256 is in the repo.
10- and 12-bit output uses 16-bit little-endian samples. The optional second
argument `444` writes full-resolution chroma instead of 4:2:0.
"""

import math
import struct
import sys

W, H, FRAMES = 352, 288, 30


def main():
    depth = int(sys.argv[1])
    chroma = sys.argv[2] if len(sys.argv) > 2 else "420"
    if depth not in (8, 10, 12) or chroma not in ("420", "444"):
        sys.exit("usage: make-y4m.py 8|10|12 [420|444]")
    cw, ch = (W, H) if chroma == "444" else (W // 2, H // 2)
    peak = (1 << depth) - 1
    out = sys.stdout.buffer
    if depth == 8:
        cs = "C444" if chroma == "444" else "C420jpeg"
    else:
        cs = f"C{chroma}p{depth} XYSCSS={chroma}P{depth}"
    out.write(f"YUV4MPEG2 W{W} H{H} F30:1 Ip A1:1 {cs}\n".encode())
    seed = 12345

    def rnd():
        nonlocal seed
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        return seed

    def pack(vals):
        if depth == 8:
            return bytes(vals)
        return struct.pack(f"<{len(vals)}H", *vals)

    for f in range(FRAMES):
        out.write(b"FRAME\n")
        rx, ry = 20 + 8 * f, 40 + 4 * f
        y = []
        for j in range(H):
            for i in range(W):
                v = ((i + j + 6 * f) % 256) / 255 * 0.6 + 0.1
                if rx <= i < rx + 64 and ry <= j < ry + 48:
                    v = 0.9
                v += 0.05 * math.sin(i * i / 97 + j / 5 - f / 3)  # fine texture, varying frequency
                v += ((rnd() >> 16) % 121 - 60) / 1000
                y.append(max(0, min(peak, round(v * peak))))
        out.write(pack(y))
        for plane in (0, 1):
            c = []
            a = f * 0.1 + plane * math.pi / 2
            for j in range(ch):
                for i in range(cw):
                    v = 0.5 + 0.25 * math.sin(i / 17 + a) * math.cos(j / 13 - a)
                    c.append(max(0, min(peak, round(v * peak))))
            out.write(pack(c))


if __name__ == "__main__":
    main()
