# DRAFT, not sent: emulating an ARMv6 CPU for linux/arm/v6 builds

Two issues, written 2026-11-19, revised after protocol 1.18
(`lab/emulation/results-1.18.md`). Checked against moby/buildkit `master` at
3b8d1adceb5a and tonistiigi/binfmt `master` at e41434fefad6.

## What I checked first

- **One emulator for every arm variant.** BuildKit's `archutil` lists
  `linux/arm` and `linux/arm/v6` as supported when one `arm` test binary runs
  (`util/archutil/detect.go`, lines 93 to 103), and `getEmulator` picks the
  emulator by architecture only (`solver/llbsolver/ops/exec_binfmt.go`). The
  variant is never used.
- **binfmt chooses the newest CPU on purpose.** Its default patch set is
  `cpu-max-arm` (`docker-bake.hcl`, `Dockerfile`): `get_elf_cpu_model` returns
  `"max"` for 32-bit ARM. So under emulation every arm/v6 `RUN` sees an ARMv7+
  CPU, and `uname -m` prints `armv7l`.
- **This was raised before and closed as expected behavior**, on the reasoning
  that there is one `qemu-arm` and binfmt cannot tell the variant from the ELF
  header: docker/buildx#304 (2020), #329 (2020). #667 (2021, open) is a user
  setting `ENV QEMU_CPU=arm1176` by hand. No issue I found proposes that
  BuildKit, which does know the variant, set the CPU itself.
- **binfmt version.** Latest release `qemu-v10.2.3` (2026-06-08); `master`
  builds QEMU v11.0.2. The CBZ/CBNZ/IT fix is in v11.0.5 and v11.1.2
  (`qemu-cbz-it-status.md`), so neither has it. No open issue asks for it.

## Issue 1: moby/buildkit (feature request form, one field)

**Title:** Emulate an ARMv6 CPU for linux/arm/v6 RUN steps (QEMU_CPU=arm1176)

**Description**

Under QEMU emulation, `RUN` steps for `linux/arm/v6` run on QEMU's newest ARM
CPU, because there is one `qemu-arm` for every arm variant and tonistiigi/binfmt
defaults it to `max` (its `cpu-max-arm` patch). So the build sees `uname -m` =
`armv7l`, and anything that picks binaries by machine type installs ARMv7 code
into the arm/v6 image. The image then crashes on ARMv6 hardware such as the
Raspberry Pi Zero W, and nothing in CI notices, because CI runs it on the same
ARMv7 emulation.

I measured this in a study of `linux/arm/v6` images tested on a real Pi Zero W
(report and data public on 2026-12-18):

- One Dockerfile (`python:3.14-alpine`, `pip install markupsafe==3.0.4`) built
  for `linux/arm/v6` with buildx under emulation: pip installs the
  `musllinux_1_2_armv7l` wheel and the image crashes on the Zero W (SIGSEGV, 5
  of 5). The same build with `QEMU_CPU=arm1176` exported inside the `RUN`:
  `uname -m` is `armv6l`, pip builds from source, and it runs on the Zero W (5
  of 5). That is the only difference between the two builds.
- Across 1,685 arm/v6 tags, 138 crash with SIGILL at startup under QEMU
  `arm1176` and never under the default CPU. On the real board, QEMU `arm1176`
  and the Zero W agreed on a CPU fault for 53 of 55 images in a random sample
  (Cohen's kappa 0.926), so emulating `arm1176` is a good stand in for the real
  chip.

The binfmt layer can't tell v6 from v7, but BuildKit can: the exec op knows
its target platform. QEMU's linux-user mode reads `QEMU_CPU` from the
environment, also when started by binfmt_misc (that is how both results above
were run). So one possible change: when a `RUN` executes under emulation for
`linux/arm/v6`, BuildKit adds `QEMU_CPU=arm1176` to the process environment
(not to the image config), with a way to turn it off.

What I checked for this:

- The `qemu-arm` in `tonistiigi/binfmt` (`qemu-v10.2.3` and `master`, 11.0.2,
  both with `cpu-max-arm`) honors `QEMU_CPU=arm1176`: `uname -m` is `armv6l`
  and a Thumb-2 instruction gives SIGILL, 5 of 5; without it, `armv7l`.
- The same Dockerfile with `ENV QEMU_CPU=arm1176`, so every `RUN` starts with
  it (as BuildKit would set it): `armv6l`, pip builds from source, and the
  image runs on the Zero W, 5 of 5. Build time 54.0 s against 52.7 s with the
  variable exported inside the `RUN`.

What I have not tested: this as a BuildKit patch, the tonistiigi QEMU
registered as the host's binfmt handler (I ran it directly), and
`linux/arm/v5`. Builds that download and run ARMv7 binaries in `RUN` would
start failing under this change; for an arm/v6 target I'd argue that is the
point, but it is your call whether it is a default or opt in. On arm64 hosts
that run arm/v6 natively in AArch32 there is no QEMU, so this would not help
there.

Earlier discussion: #304 and #329 in docker/buildx.

## Issue 2: tonistiigi/binfmt (no template; blank issue)

**Title:** Release with QEMU v11.0.5 or v11.1.2 (CBZ/CBNZ/IT now UNDEF on ARMv6 CPUs)

**Body**

QEMU before v11.0.5 and v11.1.2 runs the Thumb instructions CBZ, CBNZ, and IT
on its ARMv6 CPU models (`arm1176` and the other ARM11 models), where ARMv6
has no such instructions and real ARM1176 chips trap. Fixed upstream in
c05e01a88581 and 50d6757147db (marked for stable), in v11.0.5 and v11.1.2.

The latest release, `qemu-v10.2.3` (also `latest`, the default of
`docker/setup-qemu-action`), and `master` (v11.0.2) don't have the fix. So
anyone testing arm/v6 images with `QEMU_CPU=arm1176` gets code that runs under
emulation and dies with SIGILL on a Raspberry Pi Zero W. I saw this in two real
images, where QEMU ran the CBZ at the start of a library constructor and the
board trapped on it.

I ran one-instruction probes (`cbz` and `it`, 16-bit Thumb, static) with
`QEMU_CPU=arm1176`, 5 times each:

| `qemu-arm` | CBZ | IT |
|---|---|---|
| `tonistiigi/binfmt:qemu-v10.2.3` | runs | runs |
| `tonistiigi/binfmt:master` (11.0.2) | runs | runs |
| upstream v11.1.2, built from the tag | SIGILL | SIGILL |
| real ARM1176 (Pi Zero W) | SIGILL | SIGILL |

Could the next release use v11.0.5 or v11.1.2 or later?

## Before sending

- Re-check both `master` branches and the binfmt releases on the day.
- Issue 1 links nothing that is not public yet; it gives numbers, not image
  names. Send only after the user approves the exact text.
