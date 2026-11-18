# How many arm/v6 container images are quietly broken? (first draft)

**Status:** first draft, 2026-11-18. Every number below comes from a committed
record, named next to it. T12 (what the images claim) is not done, and its
section is a placeholder. References use the numbering of
`docs/related-work.md` for now, plus R1 to R4 at the end, to be merged before
publishing. Not yet checked against `docs/reporting-guides.md` item by item.

## Abstract (to write last)

## 1. Introduction

Docker images can be published for `linux/arm/v6`, the platform of the
Raspberry Pi Zero, Zero W, and Pi 1. Their CPU, the ARM1176JZF-S, implements
ARMv6KZ: no Thumb-2, no NEON, and VFPv2 only. An image labeled arm/v6 can still
hold ARMv7 code. When that code runs on an ARMv6 CPU, the program is killed, or,
as this study shows, can compute the wrong result without any error.

I found this in my own project. Release 1.5.4 of ph-intercept shipped an arm/v6
image whose MarkupSafe module came from a `musllinux_1_2_armv7l` wheel, and it
crashed on a Pi Zero with "Illegal instruction" [1], [2], [3]. My CI did not
notice, because it built and tested the image under QEMU, whose default CPU
accepts ARMv7 code.

This study asks four questions:

1. How many arm/v6 images on public registries contain ARMv7 code? (static scan)
2. Does that code actually fail, under emulation and on a real ARMv6 board?
3. Why does it get there? (a controlled build experiment)
4. Do the maintainers mean to support ARMv6, and do their images say so? (T8,
   T12)

## 2. Method

### 2.1 Sample and scan

- Candidates from Docker Hub, GHCR, and Quay; a frozen tier 1 sample of 1,714
  tags in 1,402 repositories (`data/tier1-sample.csv`, notebook 2026-11-17
  01:20 to 03:01). 1,685 tags had an arm/v6 image that could be read completely
  (`analysis/out/tier1-analysis.md`, section 1).
- The scanner (`armv6scan/`) reads every ELF file in the arm/v6 image and gives
  each a verdict from its build attributes and its instructions: `incompatible`
  (ARMv7, Thumb-2, NEON, or VFPv3 or later), `mixed`, `unknown`, or
  `compatible`. Rules and the units of analysis were fixed in
  `docs/analysis-plan.md` before the scan finished.
- A tag is **statically broken** if a runnable file is incompatible or the image
  is mislabeled (an arm/v6 entry pointing to another architecture). "Broken at
  start" means the entrypoint, its interpreter, or the loader is incompatible.

### 2.2 Platforms

| ID | Platform | CPU |
|---|---|---|
| P1 | workstation, QEMU 8.2.2 default CPU | emulated, ARMv7 and later |
| P2 | workstation, `QEMU_CPU=arm1176` | emulated ARMv6KZ |
| P3 | Raspberry Pi Zero 2 W, 32-bit Raspberry Pi OS | Cortex-A53 (positive control) |
| P4 | Raspberry Pi Zero W | ARM1176JZF-S, ARMv6KZ (ground truth) |

Every platform runs the same bytes: the arm/v6 manifest, pulled by digest.
Containers run with `--network none`, one at a time on the boards, 5 runs per
test, with ready-state checks (temperature, throttling, load) before each.

### 2.3 Pre-registration

Every test was written as a protocol amendment (`lab/proposals/`), with its
expected outcomes, and committed before it ran; the protocol is now at version
1.15 (`lab/PROTOCOL.md`). Misses are kept and described, not rerun. The lab
notebook (`lab/NOTEBOOK.md`) records every run, every correction, and every
error of mine.

## 3. Results

### 3.1 Static prevalence (RQ1)

From `analysis/out/tier1-analysis.md`:

| Group | Broken at start | Broken (either level) |
|---|---|---|
| All tags (1,685) | 99, 5.9% (95% CI 4.8 to 7.1) | 541, 32.1% (29.9 to 34.4) |
| Docker Official Images (41) | 1, 2.4% (0.4 to 12.6) | 5, 12.2% (5.3 to 25.5) |
| GHCR and Quay (274) | 20, 7.3% (4.8 to 11.0) | 101, 36.9% (31.4 to 42.7) |
| Repositories (1,380) | | 449, 32.5% (30.1 to 35.1) |

- The largest origin is `system` files (352 tags), mostly Alpine (269). Many
  of these are libraries with runtime CPU dispatch, such as OpenSSL, which
  carry ARMv7 code and choose it only when the CPU has it. So "statically
  broken" is an upper bound on "fails". Sections 3.2 and 3.3 measure the gap.
- Wheels: of incompatible wheel files, 512 carry the tag
  `musllinux_1_2_armv7l`, and 42 distinct Python distributions are involved.
- Sensitivity checks (re-pushed copies removed, recent tags only, GitHub-sourced
  tags removed) move the share between 30.8% and 37.6%.

### 3.2 Under emulation (T7)

From the T7 sweep (`lab/runs/2026-11-17-sweep-1/`, `-sweep-2/`): of the 541
statically broken tags, **138 crash with SIGILL at startup** in all 5 runs
under QEMU arm1176 and never under QEMU's default CPU, including 56 of the 99
broken at start. None of the 114 clean controls did. 26 mislabeled tags cannot
be tested by emulation on an x86-64 host.

### 3.3 On a real ARMv6 board (T11)

T11 ran a stratified set of 66 images from T7 on the Zero W
(`lab/validation/t11-analysis.md`, protocol 1.11 as amended by 1.13). 58 were
compared; 8 were excluded by rules fixed before the runs.

- **P2 against P4, CPU fault** (SIGILL, SIGTRAP, SIGBUS, or SIGSEGV not seen on
  P1): agreement 55 of 58, 94.8% (95% CI 85.9 to 98.2), Cohen's kappa 0.895.
- **SIGILL only**, as first pre-registered in 1.11: 47 of 58, 81.0% (69.1 to
  89.1), kappa 0.626. The difference is the real CPU's SIGSEGVs (section 3.4).
- Images that crash under QEMU arm1176 (G1): 29 of 30 also crash on the Zero W.
  Clean images (G3): 16 of 16 do not.
- All three disagreements are explained:
  - netalertx is not about the CPU. Its `python3` has file capabilities that
    Docker's default capability set cannot grant, so the real kernel refuses
    to start it. QEMU's binfmt handler (no `C` flag) never applies them.
  - Two images (trilium-cn, mediatracker) trap on the real CPU, not under QEMU:
    the QEMU CBZ gap in section 3.4.
- No image had mixed outcomes over its 5 repeats on either platform.

**Not computed:** the model-based corrected prevalence (analysis plan section
5). The plan computes it only if the validation set has at least 30 on each
side; the clean side has 20 (G3). The rule was fixed before T11, so the
estimate is not reported.

### 3.4 Where QEMU arm1176 and the real ARM1176 differ

1. **QEMU traps Thumb-2 code that the real CPU runs.** Before Thumb-2, Thumb BL
   is two separate 16-bit halves, and an unpaired half is UNPREDICTABLE
   [R1, A7.1.17]. Every 32-bit Thumb-2 instruction begins with a halfword that
   looks like such a half. QEMU raises UNDEF for these pairs. The ARM1176 runs
   the halves instead.
   - A one-instruction probe, `add.w r0, r0, #1` with r0 = 0, exits 1 on P1
     and P3, gives SIGILL on P2, and **exits 0 on P4**: the add never happened,
     and nothing reported an error (`lab/probes-1.13/`).
   - In real images, this turns QEMU's SIGILL into SIGSEGV on the Zero W. Fault
     registers, logged with `kernel.print-fatal-signals=1`, put both crashes
     at the first instruction of `frame_dummy` (`f44f 5c80`), in Thumb state,
     where `5c80` loads from address 0 (`lab/runs/2026-11-18-faultdiag-P4-1`).
2. **QEMU runs 16-bit ARMv6T2 instructions that the real CPU traps.** CBZ, CBNZ,
   and IT are UNDEFINED in ARMv6 Thumb [R1, A6.8], but QEMU 8.2.2 decodes them
   with no architecture check.
   - Probes: CBZ and IT exit 1 on P1, P2, and P3, and give **SIGILL on P4**
     (`lab/probes-1.14/`).
   - In real images (T11 64 and 66): P4's fault PC is the `cbz` in
     `better_sqlite3.node`'s first constructor, with r2 and r3 holding exactly
     the values the instructions before it set (`faultdiag-P4-2`, `-3`). QEMU
     runs the `cbz`, then decodes the next Thumb-2 halfword as a lone BLX
     suffix, jumps into the loader (the target matches the BLX rule exactly),
     and crashes there with SIGSEGV (`lab/trace/t11-look/`).
   - Fixed upstream: QEMU 11.0.5 and 11.1.2, 2026-09-28 [R2]. **Not** fixed in
     QEMU 10.2.x, in `tonistiigi/binfmt:latest` (QEMU 10.2.3, the default of
     `docker/setup-qemu-action`), or in Ubuntu 24.04's 8.2.2
     (`lab/outreach/qemu-cbz-it-status.md`).
3. **Other QEMU ARMv6 models do not help.** arm1136 and arm11mpcore match
   arm1176 on every control and probe. arm1136-r2 (plain ARMv6) cannot start
   any of these images at all: it lacks the ARMv6K thread-ID register that musl
   reads at startup (`lab/sweep/secondary-1.14.md`).

### 3.5 Why the code gets there: a controlled build (T6)

One Dockerfile (`python:3.14-alpine` by digest, `pip install markupsafe==3.0.4`
with both allowed files pinned by hash), built four ways
(`lab/build/t6-results-1.15.md`):

| Build | `uname -m` | pip installed | Result on the Zero W |
|---|---|---|---|
| B1, QEMU default CPU | `armv7l` | the `musllinux_1_2_armv7l` wheel | SIGSEGV, 5 of 5 |
| B2, QEMU arm1176 | `armv6l` | the sdist, built (ARMv6KZ code) | runs, 5 of 5 |
| B3, QEMU default, `PIP_NO_BINARY` | `armv7l` | the sdist, built | runs, 5 of 5 |
| B4, natively on the Zero W | `armv6l` | the sdist, built | runs, 5 of 5 |

B1 and B2 differ only in the CPU the build runs on. QEMU's default CPU reports
`armv7l`, pip believes it, and the ARMv7 wheel goes into the arm/v6 image. All
16 cells (4 builds on 4 platforms) matched the outcomes written before the
build.

### 3.6 Runtime dispatch: when flagged code is safe, and when it is not

- **Safe when the check works:** libdav1d in C4 decodes AV1 bit-exactly on P2,
  P3, and P4 (T3, 60 of 60 on P4), and a coverage trace shows that none of its
  ARMv7-only instructions run under P2 (T4).
- **Broken when the check is compiled out: libwebp.** Debian's libwebp moved to
  CMake, whose build never defines `WEBP_HAVE_NEON_RTCD`, so the library always
  reports NEON. On a Zero W with Raspberry Pi OS Trixie and its own
  `libwebp7` 1.5.0-0.1, decoding a lossy or lossless WebP is killed by SIGILL, 5
  of 5 each; the same files decode on the Zero 2 W (`lab/webp/`, T9, T10). The
  newest package, 1.6.0-0.1, has the same always-yes check (static reading).
  No report found (`lab/webp/upstream-status.md`); a draft report is in
  `lab/outreach/` and has not been sent.

### 3.7 Intent (T8)

Of 117 repositories whose images crash in T7, 18 (15%) name ARMv6 hardware or
the arm/v6 platform in their documentation (`lab/intent/t8-analysis.md`,
exploratory table). Of the 73 with a GitHub source, 39 build from a platform
list that at least 5 unrelated owners also use. The most common,
`linux/amd64,linux/arm/v6,linux/arm/v7,linux/arm64`, appears in the build files
of 37 owners. The pre-registered rule (any arm/v7 build counts as intent) gives
73 of 117 "intended"; I report it, and its flaw: a copied list satisfies it on
its own.

### 3.8 What the images claim (T12) [placeholder]

Pending: coder B's 40, coder A's 345, agreement, then the shares by group
(protocol 1.12, amendments 1.12.1 and 1.12.2).

## 4. Limits

- One ARMv6 board, one SD card, and one OS build. The ARM1176's behavior in
  UNPREDICTABLE cases is that CPU's, not every ARMv6 CPU's.
- T1 starts the default command only. "Running" means the flagged code did not
  trap during startup, not that the image works. T2 loads one flagged file.
- The static scan cannot see hand-written instructions emitted as data, and
  cannot tell dispatched code from code that always runs.
- T11 is a validation set of 66 images, not a sample of the population, so
  its agreement figures are not prevalence figures.
- Mislabeled images (26 tags) are not testable under emulation on x86-64.
- I wrote the scanner, the protocol, and the predictions, and I maintain one of
  the affected projects. The pre-registration and the kept misses are the
  safeguards. The use of an AI assistant is described in `docs/ai-use.md`.

## 5. What a maintainer can do

- Do not trust CI under QEMU's default CPU for arm/v6: it is an ARMv7 CPU.
- Test arm/v6 images under `QEMU_CPU=arm1176`, and know its two gaps (section
  3.4). With QEMU 10.2.x or earlier, CBZ and IT are not caught. With any
  version, Thumb-2 code that crashes on QEMU may misbehave on the board instead
  of crashing.
- For Python, build from source on arm/v6 (`PIP_NO_BINARY`, as B3 shows), or
  build on the device.
- Or drop `linux/arm/v6` from the platform list if no one tests it.

## References (added here, to merge with docs/related-work.md)

[R1] Arm Ltd., *ARM Architecture Reference Manual*, ARM DDI 0100I, 2005.
Sections A6.8 and A7.1.17.

[R2] P. Maydell, "target/arm: Make CBZ/CBNZ UNDEF before v6T2" and "target/arm:
Make IT insn undef when not present," QEMU commits c05e01a88581 and
50d6757147db, 2026; in releases v11.0.5 and v11.1.2.
