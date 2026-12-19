# T9: Raspberry Pi OS images, scanned offline (protocol 1.8)

Raspberry Pi OS Lite (32-bit), build 2026-10-06, Bookworm and Trixie, from
downloads.raspberrypi.com, each checked against the published SHA-256. Read with
`debugfs` from the image file (nothing mounted, booted, or run), scanned with
`armv6scan.scanfs` 0.3.0. Tools: [`lab/tools/osimage-scan.py`](../tools/osimage-scan.py),
[`disasm.py`](../tools/disasm.py), [`dispatch-evidence.py`](../tools/dispatch-evidence.py).
Per release: `config.json` (hashes, tools, times), `scan-usr-opt.json` (primary),
`scan-root.json`, `flagged.json` (package, version, SHA-256), `disasm.json`,
`dispatch-evidence.json`, `debugfs-stderr.txt.gz` (all ownership warnings from
running as a normal user; every path in each image's dpkg database was present in
the copy).

## Counts (`usr` and `opt`, runnable ELF)

| Release | Files | Compatible | Mixed | Incompatible | Wrong-arch | Unknown |
|---|---|---|---|---|---|---|
| Bookworm | 55,002 | 2,194 | 8 | 6 | 32 | 5 |
| Trixie | 58,904 | 1,864 | 8 | 6 | 38 | 10 |

The whole root file system gives the same ELF counts in both. In both, 2 of the
6 incompatible files are firmware (excluded by rule), leaving 4 incompatible and
8 mixed: 12 flagged files per release.

## Classification of the flagged files

Evidence is from the code: CPU-feature imports, feature-check strings, and, where
those are missing, the dispatch code itself.

| File (package) | Bookworm | Trixie | Evidence |
|---|---|---|---|
| `libcrypto.so.3`, `ossl-modules/legacy.so` (OpenSSL) | dispatch | dispatch | imports `getauxval`, `sigaction`; `OPENSSL_armcap`. 15 to 16 MOVW/MOVT, 5 bit-field, 1 barrier not yet located in a dispatched function (open) |
| `libfreeblpriv3.so` (NSS) | dispatch | dispatch | `getauxval`, `/proc/cpuinfo`, `NSS_DISABLE_ARM_NEON`. 1 to 6 MOVW/MOVT open |
| `libgcrypt.so.20` | dispatch | dispatch | `getauxval`, `/proc/cpuinfo`, `/proc/self/auxv`, `arm-neon`. 2 to 5 MOVW/MOVT, 0 to 2 bit-field open |
| `libjpeg.so.62` (libjpeg-turbo) | dispatch | dispatch | `/proc/cpuinfo`, `JSIMD_FORCENEON` |
| `libnettle.so.8` | dispatch | dispatch | `/proc/cpuinfo`, "libnettle: enabling neon code." |
| `libfftw3f.so.3` | dispatch | dispatch | `getauxval`, `*_neon` codelets |
| `libaom.so.3` | dispatch | (not in image) | `/proc/cpuinfo`, ` neon`, `AOM_SIMD_CAPS` |
| `libabsl_random_internal_randen_hwaes*` | dispatch | dispatch | selector imports `getauxval`; the `_impl` file has no ARMv7-only instructions found |
| `libarmmem-v7l.so` | not loaded on ARMv6 | not loaded on ARMv6 | `/etc/ld.so.preload` loads `libarmmem-${PLATFORM}.so`; an ARMv6 CPU gets `-v6l` |
| `libwebp.so.7` | dispatch (1.2.4) | **unconditional (1.5.0)** | see below |
| `libsharpyuv.so.0` | (not in image) | follows libwebp | `SharpYuvInit` takes libwebp's CPU-info function |

### libwebp 1.5.0 on Trixie: NEON chosen on every ARM CPU

- libwebp picks its DSP code through the exported pointer `VP8GetCPUInfo`.
  In Trixie's `libwebp.so.7.1.10` (package `libwebp7` 1.5.0-0.1, SHA-256 in
  `flagged.json`), it holds `0x00011a10` (`.data` at `0x63310`, an
  `R_ARM_RELATIVE` relocation). The function there is four instructions:
  `sub r0, r0, #6; clz r0, r0; lsr r0, r0, #5; bx lr`, that is,
  `return feature == 6`.
- In libwebp v1.5.0's `src/dsp/cpu.h`, `CPUFeature` value 6 is `kNEON`. In
  `src/dsp/cpu.c`, `armCPUInfo` reads `/proc/cpuinfo` only when
  `WEBP_HAVE_NEON_RTCD` is defined, and otherwise returns 1 for `kNEON`. The
  Trixie build has no `/proc/cpuinfo` string and no `fopen` or `fgets` import,
  so it is the build without the check. `src/dsp/dec.c` then calls
  `VP8DspInitNEON()` when `VP8GetCPUInfo(kNEON)` is true.
- Bookworm's `libwebp.so.7.1.5` (1.2.4-0.2+deb12u1) has the check:
  `/proc/cpuinfo`, `Features`, ` neon `, and imports `fopen`, `fgets`, `strstr`.
- **Static expectation:** decoding a WebP image with Trixie's libwebp on an
  ARMv6 CPU runs NEON code and gets SIGILL. Bookworm's falls back to C.
  This is a prediction from code, not yet an observed crash. Confirming it needs
  a run (T4 under P2, then P4 on the Zero W), which protocol 1.8 does not cover
  for a file it reads without running. Confirmed later by T10 (protocol 1.16,
  `lab/runs/2026-11-18-webp-P4-2`, `lab/webp/`): on the Zero W, Trixie's
  libwebp is killed by SIGILL decoding both files, 10 of 10; Bookworm's decodes
  them, and so does Trixie's with the check forced off.
- Sources read: libwebp tag v1.5.0, `src/dsp/cpu.h`, `src/dsp/cpu.c`,
  `src/dsp/dec.c`, `sharpyuv/sharpyuv.c` (github.com/webmproject/libwebp).

## Against the expectations written before looking

- Trixie image against the live zero2w scan: the same 4 incompatible crypto files
  (different package versions: zero2w was upgraded) and the same 8 mixed file
  kinds, as expected.
- Bookworm: a similar small number, as expected, all with run-time checks.
- Not expected: one mixed file (libwebp on Trixie) whose run-time check is
  compiled out. The zero2w scan had listed it among the "mixed, picked at run
  time" files without checking its code.
