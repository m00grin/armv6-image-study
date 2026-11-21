# T13 results (protocol 1.20): libwebp's CMake fix, built and run

Proposal: [proposals/webpfix-1.20.md](../proposals/webpfix-1.20.md), approved
before any build. Every prediction was met.

## Builds (2026-11-21, `build-1.20/build.json`)

In T10's Raspberry Pi OS Trixie root file system: cmake 3.31.6-2+rpi1, gcc
14.2.0 (`-march=armv6+fp`, `-mfloat-abi=hard`). In both builds CMake's NEON
check fails without a flag and passes with `-mfpu=neon`.

| | Commit | `config.h` | `libwebp.so.7.2.0` SHA-256 |
|---|---|---|---|
| B | ef1ef5a8d2a9 (before) | `#define WEBP_HAVE_NEON`, `WEBP_HAVE_NEON_RTCD` undefined | `880ef1c3...02a95f23` |
| F | 129bfbabbeab (fix) | `#define WEBP_HAVE_NEON 1`, `#define WEBP_HAVE_NEON_RTCD 1` | `92e87d01...43a73868` |

## Runs (T13)

Records: `lab/runs/2026-11-21-webpfix-{E,P3,P4}-1/`. Each cell: NEON reported
by `VP8GetCPUInfo(kNEON)`; then W1 and W2, 5 runs each. Every run reported
libwebp 1.6.0 (the build, not the system's 1.5.0); every `ok` is the reference
MD5.

| | P1 | P2 | P3 (Zero 2 W) | P4 (Zero W) |
|---|---|---|---|---|
| B | 1; ok 10/10 | 1; crash-sigill 10/10 | 1; ok 10/10 | 1; **crash-sigill 10/10** |
| F | 1; ok 10/10 | 0; ok 10/10 | 1; ok 10/10 | 0; **ok 10/10** |

- `/proc/cpuinfo` `Features` as each process saw it: P1 (QEMU default) lists
  `neon`; P2 (QEMU `arm1176`) `swp half thumb fast_mult vfp edsp tls`; P3
  lists `neon`; P4 `half thumb fastmult vfp edsp java tls`.
- No mixed outcomes. Both boards passed the ready state; the temporary
  directories were removed (checked after).

## What it shows

B reproduces the bug on the real ARM1176 (SIGILL, exit 132, both files), so
the test could detect a fix. With libwebp's fix, the same CMake build reads
`/proc/cpuinfo`, reports no NEON on the Zero W, and decodes both files
correctly; on the Zero 2 W it still reports and uses NEON. The fix does what
the issue asked, in a build like Raspberry Pi OS's, without turning NEON off
where it exists.

Limits as in the proposal: built from `main` without Debian's packaging; one
ARMv6 and one ARMv7 CPU.
