# Proposal for protocol 1.11: validation set on the Zero W (D2, T11)

**Status: approved 2026-11-17 as protocol 1.11** (approval in chat: "Approve
1.11"). Written (7cf40d6) after T7 and before any run on the Zero W. The list is drawn by a script with a fixed seed and
committed before any P4 run.

## 1. Why

Everything so far that says "this image crashes on a Pi Zero" comes from QEMU
with `QEMU_CPU=arm1176` (P2). The analysis plan (section 5) needs the same runs
on real ARMv6 hardware (P4) to say how far P2 can be trusted: a 2x2 table of P2
against P4 with Cohen's kappa, and the predictive values of the scanner's
verdict, each with a Wilson interval, computed only with at least 30 images on
each side.

## 2. Selection (from T7's records)

Groups, defined from T7 before drawing:

| Group | Definition | In T7 | Drawn |
|---|---|---|---|
| G1 crash on P2 | SIGILL in all 5 P2 runs, none on P1, not mislabeled | 137 | 30, stratified by origin of the flagged files (system, other, python-wheel, local, and mixed origins), in proportion, at least 3 per origin with 3 or more images |
| G2 flagged, no crash | flagged, same outcome on P1 and P2, no SIGILL | 375 | 10 |
| G3 clean | T7 clean controls | 114 | 20 |
| G4 P1 differs from P2, no SIGILL | | 3 | all 3 |
| G5 mislabeled | wrong-arch class `mislabeled` | 26 | 3 |
| Controls | C1 to C5 (protocol section 3) | | all, as run on P1 to P3 |

66 images plus the controls. Seed 20261118. Within each group, images over
300 MiB compressed are skipped and the next one drawn (recorded), to keep pulls
over the Zero W's 2.4 GHz Wi-Fi to a few GB. Estimated download: about 3 GB at
the 1 to 2.4 MiB/s measured on zero2w; unpacking on the ARM11 CPU is likely the
slower part. The Zero W's free disk space is checked first.

## 3. Runs (T11)

- On P4, one image at a time: pull by arm/v6 manifest digest (from mirror.gcr.io
  when it has that digest, as in T7), T1 5 times (`--rm --init --network none
  --dns 192.0.2.1 --dns-search .`, 60 s limit, no memory cap since the board's
  kernel disables the memory cgroup), remove the image, record free space.
- Ready state before each image (protocol section 4); stop rules as section 9.
- G1, G2, and G4 images also get T2 where T7's static record names a flagged
  file that a one-line command can load (a Python module import, or a binary
  with `--version`), 5 runs, on P2 and P4. Commands are written into the list
  before any run.
- The same list is rerun on P2 under protocol 1.10, serially, so P2 and P4 runs
  use the same settings and limits (T7 ran 8 at a time).

## 4. Expected (prediction), written into the list before any run

- P4 outcome equals the P2 outcome, for every image.
- G5 images fail to start on P4 with "exec format error" (`infra`, exit 125 to
  127 or Docker's own error); on P2 they are recorded as not testable.
- Out-of-memory kills (SIGKILL, 137) on the 512 MB board are recorded as
  `crash-other` and listed apart; they are not counted as agreement or
  disagreement about the CPU.

## 5. Analysis

- 2x2: P2 SIGILL against P4 SIGILL, over all images with a CPU outcome on both,
  with agreement and Cohen's kappa (analysis plan section 5).
- Predictive values at image level, labeled as such: of G1 (P2 SIGILL), how many
  SIGILL on P4; of G3 (clean), how many do not. These are about startup only:
  for "broken on use" images the flagged code may never run in T1, which the
  report states.
- Every disagreement gets a T4-style look on P2 and is described one by one.

## 6. Limits

- One board, one SD card, one OS build (Trixie 2026-10-06 plus the updates
  recorded at setup).
- T1 runs the default command only; "running" on P4 means the flagged code did
  not trap during startup, not that the image is ARMv6-clean.
