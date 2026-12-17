# Pilot run, 2026-11-16

Historical record: scanner 0.1.0 output. Later versions read Go's `GOARM` and
replace the "unknown" Go results and open questions below; see the report.

Scanner version 0.1.0. Input: [`data/pilot.txt`](../data/pilot.txt). Output:
[`data/pilot-images.csv`](../data/pilot-images.csv) and
[`data/pilot-files.jsonl`](../data/pilot-files.jsonl).

This is a hand-picked sample used to test the scanner, not a random sample. The
numbers below say nothing yet about how common the problem is.

## Validation pair

| Image | Expected | Result |
|---|---|---|
| `ghcr.io/m00grin/ph-intercept:1.5.4` | broken | **broken-on-use**: MarkupSafe `_speedups` from `markupsafe-3.0.4`, wheel tag `cp314-cp314-musllinux_1_2_armv7l`, `Tag_CPU_arch=v7` |
| `ghcr.io/m00grin/ph-intercept:1.5.5` | clean | **clean** |

The scanner finds the known bug, names the package and wheel tag that caused
it, and passes the fixed release.

## Results

12 other images scanned. 10 publish `linux/arm/v6`; `telegraf:alpine` and
`nodered/node-red:latest` do not.

| Image | Status | What was found |
|---|---|---|
| `certbot/certbot:latest` | broken-on-use | `uv` and `uvx` (from the `uv-0.13.4` armv7l wheel) and two `charset_normalizer` modules (`musllinux_1_2_armv7l`), all `Tag_CPU_arch=v7` |
| `nginx:alpine` | needs checking | `/usr/lib/libdav1d.so.7.0.0` from the Alpine package is marked v7 (see below) |
| `alpine:latest` | clean | |
| `python:3-alpine` | clean | |
| `redis:alpine` | clean | |
| `haproxy:alpine` | clean | |
| `eclipse-mosquitto:latest` | clean | |
| `traefik:latest` | clean | Go binary has no build attributes (unknown) |
| `pihole/pihole:latest` | clean | |
| `adguard/adguardhome:latest` | clean | Go binary has no build attributes (unknown) |

## What this means

**certbot is the same bug as ph-intercept 1.5.4.** pip, running under QEMU that
reports `armv7l`, installed armv7l wheels for `uv` and `charset_normalizer` into the
arm/v6 image. The `certbot` command itself starts, because Python is fine. It
should then crash on a Pi Zero when `charset_normalizer`'s compiled module is
imported, which `requests` does. That needs to be confirmed on the Pi Zero W
before it is reported anywhere.

**nginx:alpine may be a false positive.** `libdav1d` is an AV1 video decoder that
Alpine builds itself. Its ARM assembly declares ARMv7 and NEON so the assembler
accepts it, and dav1d picks those routines at run time only if the CPU has NEON.
If the rest of the library is ARMv6 code, it runs fine on a Pi Zero and the v7
tag is misleading. This is the exact case the next validation step is for:
disassemble it, and load it on the Pi Zero W.

**"mixed" files are expected and not counted as broken.** Every Alpine image has
`/lib/ld-musl-armhf.so.1` marked "Thumb-2" on top of an ARMv6KZ baseline. musl
checks the CPU at run time and only uses newer instructions when they exist, and
these images clearly run on Pi Zeros. `pihole-FTL`, `libyuv`, and `libnettle`
follow the same pattern with NEON. The scanner reports these as **mixed** and
only counts a file as broken when its baseline (`Tag_CPU_arch`) is newer than
ARMv6KZ.

**Go binaries have no build attributes.** Go does not write `.ARM.attributes`, so
`traefik` and `AdGuardHome` show as unknown. Go records `GOARM` in its build info,
so a later scanner version can read that instead.

## Cost

14 images, 51 seconds, about 9 Docker Hub manifest pulls out of 100 per hour.
The cache of layer summaries is 728 KB.
