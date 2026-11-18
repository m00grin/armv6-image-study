# DRAFT, not sent: libwebp report

**Status:** draft for review. Nothing here has been sent or posted. Sending needs
the study owner's explicit OK, and the recipients below are to be confirmed
first (section 4).

Evidence: `lab/webp/upstream-status.md`, protocol 1.9 (T9, T10), runs
`2026-11-18-webp-P4-1` and `2026-11-18-webp-P3-1`, and the notebook.

---

## 1. Proposed text (one report, adapted per recipient)

**Title:** libwebp built with CMake has no runtime NEON check on 32-bit ARM, so
it crashes with SIGILL on CPUs without NEON (Raspberry Pi Zero, Zero W, Pi 1)

**Summary.** Since Debian's libwebp moved from autotools to CMake (1.5.0-0.1,
after #1040972), `libwebp7` on armhf always reports NEON as available.
`VP8GetCPUInfo(kNEON)` returns 1 without reading `/proc/cpuinfo`. On a CPU
without NEON, the first NEON code path is killed by SIGILL. Raspberry Pi OS
(Raspbian) Trixie ships this build for ARMv6, so decoding any WebP image crashes
on a Raspberry Pi Zero, Zero W, or Pi 1. Bookworm's 1.2.4 (autotools) is not
affected.

**Observed.** On a Raspberry Pi Zero W (ARM1176JZF-S, no NEON), Raspberry Pi OS
Lite Trixie 2026-10-06 with its own `libwebp7` 1.5.0-0.1, `WebPDecodeRGBA` on a
lossy and on a lossless WebP file: killed by SIGILL, 5 of 5 runs each. The same
files decode correctly on a Raspberry Pi Zero 2 W (Cortex-A53, NEON), 5 of 5.
Setting the exported `VP8GetCPUInfo` pointer to NULL before decoding (libwebp's
documented switch to the plain C code) makes the decode succeed under QEMU's
arm1176 model.

**Cause, from reading the sources.**
- autotools (`configure.ac`): when NEON code needs the extra flag `-mfpu=neon`,
  it defines `WEBP_HAVE_NEON_RTCD`, which makes `armCPUInfo` in
  `src/dsp/cpu.c` check `/proc/cpuinfo` at run time.
- CMake (`cmake/cpu.cmake`, v1.5.0 and v1.6.0): compiles the `_neon.c` files
  with `-mfpu=neon` and sets `WEBP_HAVE_NEON`, but nothing sets
  `WEBP_HAVE_NEON_RTCD` (`cmake/config.h.in` has a `#cmakedefine` for it).
  So `armCPUInfo` returns 1 for NEON on every 32-bit ARM CPU.
- The armhf binaries agree. In Bookworm's 1.2.4, `armCPUInfo` reads
  `/proc/cpuinfo`. In Trixie's 1.5.0-0.1 and in 1.6.0-0.1 (Debian
  testing/unstable, Raspbian), it is `return feature == kNEON`: no `fopen`,
  no `/proc/cpuinfo`.

**Who is affected.** Raspberry Pi OS / Raspbian Trixie and later on ARMv6
boards. Probably also Debian armhf on ARMv7 CPUs without NEON, since Debian's
armhf baseline does not require NEON (not tested).

**Suggested fix (untested).** In `cmake/cpu.cmake`, when the NEON sources need
`-mfpu=neon` (that is, the compiler's baseline has no NEON), also define
`WEBP_HAVE_NEON_RTCD`, as `configure.ac` does. Until then, distributions could
pass the define in their build flags.

**Files to reproduce.** Two test images (SHA-256 `aebfbaf7...` lossy,
`ac0e6ba3...` lossless) and a 40-line Python ctypes decoder are in the study's
repository (link once public).

---

## 2. Where to send it (checked 2026-11-18)

1. **Raspberry Pi OS:** GitHub `raspberrypi/trixie-feedback` (issues open; no
   issue mentions webp). Can be posted with `gh` from the study owner's account.
   Title: "libwebp7 crashes with SIGILL on Pi Zero / Zero W / Pi 1 (no runtime
   NEON check in the CMake build)".
2. **Upstream libwebp:** the WebP component of `issues.webmproject.org` (the
   README's "Bugs" section links it). Needs a Google sign-in: the study owner
   files it by hand from a paste-ready copy.
3. **Debian BTS (`libwebp`):** reports go by email, which publishes the
   sender's address. Optional, and only if the study owner wants to.

The text in section 1 is used as is, laid out as **What's wrong**, **Why**,
and **How to fix**, like the image issues.

## 3. Before sending

- Re-check that no report has appeared since 2026-11-17 (Debian BTS, Launchpad,
  upstream tracker, web).
- Decide whether to link the repository (it is not public yet) or attach the
  files.
- The report must not include anything about the study owner's network or
  setup beyond the board model and OS image.

## 4. Not claimed

- That Debian armhf on non-NEON ARMv7 crashes (not tested).
- That the suggested CMake change works (not built).
