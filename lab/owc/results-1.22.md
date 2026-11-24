# Results, protocol 1.22 (T14): open-web-calendar fix with piwheels removed

Change G (`fix-1.22.patch` on 092437dbfa3d: 1.21's change, plus the piwheels
`pip.conf` removed), base `python:3.14-alpine@sha256:5862d971…` (same before
and after each build), harness fd3d428. Records in `GX/`, `G6/`, `G7/`; runs
`lab/runs/2026-11-24-owcfix-{gx-X,g6-P2,g6-P4,g7-P1,g7-P3}-1`.

Builds (UTC): GX 19:23:48 to 19:24:15 (27 s); GX run 19:24:59 to 19:25:04,
all ok, so the arm builds started (stop rule); G6 19:26:46 to 20:05:56
(2,350 s) and G7 19:27:02 to 19:45:47 (1,125 s), in parallel.

| | Expected | GX | G6 | G7 | |
|---|---|---|---|---|---|
| B | exit 0 | 0 | 0 | 0 | met |
| P | "piwheels" in log: 0 | 0 | 0 | 0 | met |
| W | G6 none; G7 lxml and charset-normalizer only, `musllinux_1_2_armv7l` | (all 7 compiled pins from `musllinux_1_2_x86_64` wheels) | none | exactly those two | met |
| L | no glibc-linked ELF | none of 133 | none of 128 | none of 131 | met |
| A | G6: no `incompatible`, `mixed` only musl's loader | | 127 compatible, 1 mixed (`ld-musl-armhf.so.1`) | | met |

Built from source in the build (log): G6 bcrypt, cffi, charset-normalizer
(pure-Python wheel), cryptography, lxml, markupsafe, pyyaml; G7 the same
without charset-normalizer and lxml. So cryptography now builds from source
on both arm platforms, as it did for the published images (proposal 1.22,
section 1: their `_rust.abi3.so` needs `libc.musl-armhf.so.1` on arm/v6 and
`libc.musl-armv7.so.1` on arm/v7).

| Build | Platform | H (`ok`) | T2 (`<a>x</a>`) | T3 (exit 0) | |
|---|---|---|---|---|---|
| GX | X, native amd64 | 1/1 (2.4 s) | 1/1 | 1/1 | met |
| G6 | P2, QEMU arm1176 | 5/5 (11.6 to 11.8 s) | 5/5 | 5/5 | met |
| G6 | P4, Zero W | 5/5 (63.0 to 67.4 s) | 5/5 | 5/5 (56.0 to 57.4 s) | met, no CPU fault |
| G7 | P1, QEMU default CPU | 5/5 (11.5 to 11.6 s) | 5/5 | 5/5 | met |
| G7 | P3, Zero 2 W | 5/5 (15.4 to 21.5 s) | 5/5 | 5/5 | met |

Every prediction met; no misses. Images removed from both boards and the
workstation (`*/loaded-*.json`); both boards had 0 containers after their
runs, `throttled=0x0`.
