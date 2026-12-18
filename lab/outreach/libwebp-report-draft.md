# Sent 2026-11-19: libwebp report

Sent from this text as raspberrypi/trixie-feedback#122 (01:55 UTC), Debian
#1154426 (by email, 01:55 UTC), and libwebp's issue 587464232 (filed by hand
by the study owner, 02:05 UTC) (`sent.jsonl`). The draft notes below were
written before sending.

Final text for review (2026-11-19). Nothing sent. Evidence: protocol 1.9 and
1.16, runs `2026-11-18-webp-P4-2` (Zero W, Bookworm and Trixie) and
`2026-11-18-webp-P3-1` (Zero 2 W), `lab/webp/upstream-status.md`. Rechecked
2026-11-19: no existing report in raspberrypi/trixie-feedback, the Debian BTS,
or GitHub; upstream `main` (820b4c7118b1) still never sets
`WEBP_HAVE_NEON_RTCD`. Upstream form:
https://issues.webmproject.org/issues/new?component=1618983&template=2023995

## Common body

**What's wrong**

libwebp built with CMake has no run-time NEON check on 32-bit ARM (checked in
v1.5.0, v1.6.0, and `main` as of 2026-11-18): `VP8GetCPUInfo(kNEON)` always returns 1. On a CPU without NEON, the first
decode is killed by SIGILL. Raspberry Pi OS Trixie ships this build for ARMv6,
so decoding WebP images (both lossy and lossless files tested) crashes on a
Raspberry Pi Zero W, and should do the same on a Zero or Pi 1 (same CPU).

On a Raspberry Pi Zero W (ARM1176JZF-S, no NEON), `WebPDecodeRGBA` on a lossy
and a lossless WebP file, 5 runs each:

| libwebp7 | Result |
|---|---|
| 1.2.4-0.2+deb12u1 (Bookworm) | decodes, 10 of 10 |
| 1.5.0-0.1 (Trixie) | SIGILL, 10 of 10 |
| 1.5.0-0.1, `VP8GetCPUInfo` set to NULL (plain C) | decodes, 2 of 2 |

The same Trixie build decodes correctly on a Zero 2 W (Cortex-A53, has NEON),
10 of 10.

**Why**

- autotools: when the NEON code needs `-mfpu=neon`, `configure.ac` defines
  `WEBP_HAVE_NEON_RTCD`, so `armCPUInfo` in `src/dsp/cpu.c` reads
  `/proc/cpuinfo` at run time.
- CMake (`cmake/cpu.cmake`, v1.5.0 and v1.6.0) builds the `_neon.c` files with
  `-mfpu=neon` and sets `WEBP_HAVE_NEON`, but never sets `WEBP_HAVE_NEON_RTCD`
  (`cmake/config.h.in` has a `#cmakedefine` for it). So `armCPUInfo` reports
  NEON on every 32-bit ARM CPU.
- The armhf binaries agree: in 1.2.4 `armCPUInfo` reads `/proc/cpuinfo`; in
  1.5.0-0.1 and 1.6.0-0.1 it is `return feature == kNEON`.

**How to fix**

In `cmake/cpu.cmake`, when the NEON sources need `-mfpu=neon` (the compiler's
baseline has no NEON), also define `WEBP_HAVE_NEON_RTCD`, as `configure.ac`
does. Until then, a distribution can add `-DWEBP_HAVE_NEON_RTCD` to its armhf
CFLAGS. (I have not built either change.)

The test files and a short ctypes decoder are in my study's repository, public
on 2026-12-18; happy to share them sooner.

## 1. Raspberry Pi: `raspberrypi/trixie-feedback` (posted with `gh`)

**Title:** libwebp7 crashes with SIGILL on Pi Zero W (ARMv6, no NEON): no
run-time NEON check in the CMake build

Body: the common body.

## 2. Upstream: issues.webmproject.org, WebP component (filed by hand)

**Title:** CMake build has no run-time NEON check on 32-bit ARM
(`WEBP_HAVE_NEON_RTCD` is never set)

Body: the common body, with the first paragraph's last sentence kept (it is the
real-world impact).

## 3. Debian BTS: email to `submit@bugs.debian.org` (from the study owner)

**Subject:** libwebp: CMake build has no run-time NEON check on armhf, SIGILL
on CPUs without NEON

First lines of the body (BTS pseudo-header):

```
Package: libwebp7
Version: 1.5.0-0.1
Severity: normal
```

Then the common body, plus:

> Since the switch to CMake (#1040972, first in 1.3.2-0.1~exp1), this affects
> Debian's own armhf packages too: the armhf baseline does not require NEON, so ARMv7 CPUs
> without it should crash the same way (I have not tested one). The armhf
> 1.6.0-0.1 in forky/sid has the same code; bookworm-backports carries
> 1.5.0-0.1~bpo12+1 (I have not checked that binary).

## Not claimed

- That Debian armhf on a non-NEON ARMv7 CPU crashes (not tested).
- That the suggested CMake change works (not built).
