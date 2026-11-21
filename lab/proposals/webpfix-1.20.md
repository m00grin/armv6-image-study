# Proposal for protocol 1.20: libwebp's upstream fix, built and run (T13)

**Status: approved 2026-11-21 as protocol 1.20** (approval in chat: "Yes", in reply to "Do you approve protocol 1.20 as drafted?"; draft 60b0248).

libwebp fixed the CMake bug this study reported (issue 587464232) in commit
129bfbabbeabd361b7dc88cafaa73660c05d847a (2026-11-20, "Enable runtime NEON
detection in CMake when -mfpu=neon is needed"). Here libwebp is built with
CMake from that commit and from the commit before it, the way Raspberry Pi OS
Trixie's toolchain builds it, and both builds decode T10's files on emulation,
the Zero 2 W, and the Zero W.

## 1. Facts the predictions rest on (read 2026-11-21, before any build)

- **F** (fixed): 129bfbabbeabd361b7dc88cafaa73660c05d847a. **B** (before):
  its parent, ef1ef5a8d2a926e0fbdb5768a56d0310c2822284. The only difference
  is `cmake/cpu.cmake` and `cmake/config.h.in`: F defines
  `WEBP_HAVE_NEON_RTCD` on Linux when the NEON sources need `-mfpu=neon`.
- In `src/dsp/cpu.c`, `armCPUInfo(kNEON)` reads `/proc/cpuinfo` (looking for
  ` neon ` on the `Features` line) only when `WEBP_HAVE_NEON_RTCD` is defined;
  otherwise it returns 1. `kNEON` is 6 in `src/dsp/cpu.h`.
- libwebp's NEON check in CMake is compile only (`check_c_source_compiles`),
  so building under QEMU does not change what it finds.
- Raspberry Pi OS Trixie's gcc targets ARMv6 with VFP and no NEON, so the NEON
  sources need `-mfpu=neon` there: the case the fix covers.
- Both commits report decoder version 1.6.0; Trixie's system library reports
  1.5.0, so every run shows which library it used.
- QEMU 8.2.2 (the host's binfmt handler) answers `/proc/cpuinfo` itself for
  arm guests (`linux-user/arm/target_proc.h`): a `Features` line built from
  the emulated CPU, each name with a space before it. The default CPU lists
  `neon` followed by later features; `arm1176` has no NEON.
- P3's Trixie is 32-bit (`armv7l`, T10 record `2026-11-18-webp-P3-1`), so the
  armhf builds load there.

## 2. Builds

`lab/webp/Dockerfile.build-1.20`, `FROM armv6study-webp-base-trixie:1.9`
(T10's Trixie root file system), built with `--platform linux/arm/v6` on the
workstation under QEMU's default CPU:

- `apt-get install --no-install-recommends cmake make gcc libc6-dev` from the
  image's own Raspbian sources (network only for this); versions recorded.
- Source: `git archive` of each commit from a clone of
  `https://chromium.googlesource.com/webm/libwebp`, commit checked.
- `cmake -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=ON`, every tool and
  extra off, target `webp` only. Output: `libwebp.so.7*` and
  `libsharpyuv.so.0*`, the generated `config.h`, and the build log, copied to
  `lab/webp/build-1.20/<B|F>/` (the libraries are not committed; their
  SHA-256 are).

## 3. Runs (T13)

Harness `lab/harness/webpfix.py`. For each build: `lab/webp/neon.py` once
(prints the decoder version and `VP8GetCPUInfo(kNEON)`), then T10's
`decode.py` on W1 and W2, 5 repeats each, with `LD_LIBRARY_PATH` pointing at
that build. Outcomes, reference MD5s, and the 60 s limit as in T10.

| Where | How |
|---|---|
| P1, P2 | in `armv6study-webp-trixie:1.9` with the build mounted read-only, T10's container settings |
| P3 (Zero 2 W), P4 (Zero W) | natively, copied to a new temporary directory and removed after, as T10; ready state checked first; one board at a time |

Per platform: 2 builds × (1 NEON report + 10 decodes).

## 4. Expected (written before any build or run)

| | config.h `WEBP_HAVE_NEON_RTCD` | NEON reported: P1, P2, P3, P4 | Decode W1, W2: P1, P2, P3, P4 |
|---|---|---|---|
| B | not defined | 1, 1, 1, **1** | ok, crash-sigill, ok, **crash-sigill** |
| F | defined | 1, 0, 1, **0** | ok, ok, ok, **ok** |

- Both builds compile the NEON sources (`WEBP_HAVE_NEON` defined) and report
  1.6.0.
- `ok` means the reference MD5. No mixed outcomes within 5 repeats.
- **If B does not crash on P4**, the builds did not reproduce the bug, and the
  run cannot test the fix; I report that and stop.

**What the result would show:** that libwebp's fix stops the crash on the real
ARMv6 chip and still uses NEON on an ARMv7 CPU that has it (P3), in a build
like the one Raspberry Pi OS ships.

## 5. Limits

- Built with the distribution's compiler but not its packaging (no Debian
  patches or `dpkg-buildflags`), from `main`, not a release.
- One ARMv6 CPU (ARM1176) and one ARMv7 CPU (Cortex-A53, 32-bit).
- Downloads: the libwebp source and four Raspbian packages.

## 6. Order

Commit this proposal, the Dockerfile, `neon.py`, and the harness; get
approval; build B and F; P1 and P2; P3; P4 (board runs need the ready state);
analysis in `lab/webp/results-1.20.md`; then update the report and the
responses table. Any reply to libwebp or Debian is drafted separately and sent
only with the user's OK on the exact text.
