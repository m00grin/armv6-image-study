# libwebp NEON check: fixed anywhere yet? (checked 2026-11-17)

**Update 2026-11-23:** fixed upstream. After the report (issue 587464232,
2026-11-19 UTC), libwebp committed 129bfbabbeab on 2026-11-20, which defines
`WEBP_HAVE_NEON_RTCD` in CMake when NEON needs `-mfpu=neon`. T13 (protocol
1.20, [results-1.20.md](results-1.20.md)) confirmed it on the Zero W. Not yet
in a release (newest tag v1.6.0); Debian #1154426 has no reply. The rest of
this file is as checked on 2026-11-17.

Read-only checks that protocol 1.9 (section 6) planned for after the Zero W runs,
done early on request. They change nothing in T10. Every item was read from the
source named.

## Versions

| Where | Release | libwebp7 version |
|---|---|---|
| Raspbian archive (`archive.raspbian.org`, pool) | Bookworm | 1.2.4-0.2+deb12u1 |
| | Trixie | 1.5.0-0.1 (no update) |
| | newer (forky/testing) | 1.6.0-0.1, armhf .deb dated 2026-09-22 |
| Debian (`qa.debian.org/madison`) | bookworm, bookworm-security | 1.2.4-0.2+deb12u1 |
| | bookworm-backports | 1.5.0-0.1~bpo12+1 |
| | trixie | 1.5.0-0.1 |
| | forky, sid | 1.6.0-0.1 |
| upstream (`webmproject/libwebp` tags) | latest | v1.6.0 |

## Probable cause: the switch from autotools to CMake

- Debian packaging (`debian/rules` on sources.debian.org): 1.2.4-0.2+deb12u1
  builds with autotools (`./autogen.sh`, `dh_auto_configure -- --enable-libwebpmux
  --enable-libwebpdemux`). 1.5.0-0.1 and 1.6.0-0.1 build with `dh $@
  --buildsystem=cmake`, with no NEON options. The request for the switch is
  Debian bug #1040972 ("libwebp: Please consider the switch to CMake
  buildsystem").
- Upstream autotools (`configure.ac`, v1.2.4): when NEON code needs the extra
  flag `-mfpu=neon` (as on Raspbian's ARMv6 and Debian's armhf baseline), it
  defines `WEBP_HAVE_NEON_RTCD`, which makes `armCPUInfo` in `src/dsp/cpu.c`
  read `/proc/cpuinfo`.
- Upstream CMake (`cmake/cpu.cmake`, v1.5.0, v1.6.0): compiles the `_neon.c`
  files with `-mfpu=neon` and sets `WEBP_HAVE_NEON`, but nothing sets
  `WEBP_HAVE_NEON_RTCD`. `cmake/config.h.in` has a `#cmakedefine` for it, and a
  GitHub code search of the repository finds the name only in `config.h.in`,
  `configure.ac`, `src/dsp/cpu.c`, and `src/dsp/quant.h`. So a CMake build never
  has runtime NEON detection, and `armCPUInfo` returns 1 for NEON on any 32-bit
  ARM CPU. The same holds on upstream `main` today.
- Consistent with T9 and T10: Bookworm's binary has the `/proc/cpuinfo` check,
  Trixie's does not, and only NEON code (not ordinary code) is affected, since
  Trixie's library decodes correctly under P2 with the check forced off.
- Probably not Raspbian-only: Debian's armhf baseline does not require NEON
  either, so a Debian armhf system on an ARMv7 CPU without NEON would take the
  same path. Not tested.

## Reports

- Debian bug tracker, all libwebp bugs (open and archived): none about NEON,
  SIGILL, or ARMv6. (Read in the app's browser; the tracker serves a bot
  challenge to scripts.)
- Raspbian bug tracker on Launchpad, search "webp": no bugs.
- Web search: no report found. The closest, a DietPi forum thread about
  `php8.4-fpm` failing with SIGILL on a Zero W after the Trixie upgrade, is a
  different bug (PHP built for VFPv3), fixed in Raspbian. Raspbian fixed an
  earlier ARMv6 PHP crash the same way, by correcting a build flag
  (Launchpad #2012833, fix released 2023-07-23).

## The 1.6.0 binary (checked the same day, after approval in chat)

- Downloaded `libwebp7_1.6.0-0.1_armhf.deb` from Raspbian's pool: 271,976 bytes,
  SHA-256 `204b261757f73c531867957c43faf3892888eb04f9b7589e082dda47b741131b`; package fields Package libwebp7,
  Version 1.6.0-0.1, Architecture armhf; every file matches the package's own
  `md5sums` (the archive signature was not checked, as in T9).
- `libwebp.so.7.2.0`: no `/proc/cpuinfo` or ` neon ` string, no `fopen`,
  `fgets`, `strstr`, or `getauxval` import. `VP8GetCPUInfo` (`.data` at
  `0x8000c`, `R_ARM_RELATIVE`) holds `0x00012308`, where the function is
  `sub r0, r0, #6; clz r0, r0; lsr r0, r0, #5; bx lr`, i.e. `return feature ==
  6`, and `kNEON` is 6 in v1.6.0's `src/dsp/cpu.h`. Build attributes:
  `Tag_CPU_arch: v6`, `Tag_FP_arch: VFPv3`, `Tag_Advanced_SIMD_arch: NEONv1`.
- **Result: 1.6.0-0.1 has the same always-yes NEON check as 1.5.0-0.1.** The
  newest packaged libwebp, in Debian testing and unstable and in Raspbian, is
  affected too (static reading, not run).
