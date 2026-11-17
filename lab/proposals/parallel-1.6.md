# Protocol 1.6: parallel outcome-only tests, emulated startup sweep (T7)

**Status: approved 2026-11-17 as protocol 1.6.** Approval in chat: "do everything
you think is useful and doesn't reduce any quality of this research". Written and
committed before any T7 run or any parallel run.

## 1. Why

The emulated startup test (gap review A5) has to cover every flagged image in
tier 1, several hundred of them. One at a time, with pulls, that is many hours of
workstation time for results that do not depend on timing.

## 2. Parallel runs, outcome-only tests only

- On the workstation, T4 (trace), T5 (probes), and T7 (below) may run up to
  **8 containers at once**. The workstation has 16 hardware threads and 31 GiB of
  memory; every container keeps `--rm --init --network none`, and T7 containers
  get the same caps as benchmarks (`--memory 2g --memory-swap 2g --pids-limit
  512`).
- Their outcome (exit code, signal, timeout) is the result. Their wall times are
  recorded but marked `parallel: true` and never compared with serial runs or
  with boards.
- Everything timed stays serial: T1, T2, T3, and benchmarks; and the boards
  always run one container at a time.
- Why this keeps quality: SIGILL from an unsupported instruction does not depend
  on load. The one thing load can change is a startup that takes longer than the
  time limit; any T7 `timeout` is rerun alone (serial) before it is reported.

## 3. T7, emulated startup sweep

- **Images:** every tier 1 tag with `status_v2` `broken-at-start` or
  `broken-on-use` (after enrichment), plus a random 10% of `clean` tags as
  negative controls (seeded, list committed before the run).
- **Runs:** T1 (the image's own entrypoint and command) once on P1 and once on P2,
  with a **60 s limit** instead of 30 s. Under parallel load, a start-up crash
  could come later than it would alone; doubling the limit absorbs that.
  Calibration: C1 and C3 (known start-up crashes, 9.96 s and 4.79 s median under P2
  when run alone) are included in every T7 batch, and their P2 times are reported
  next to their serial times. Any image whose P1 and P2 outcomes differ, or whose P2 outcome is
  not `ok`, gets 4 more runs on each platform (5 in total, as in section 5).
  Any `timeout` is rerun serially. A `running` outcome on P2 for a flagged image
  is a result only if the calibration controls crashed within their limit in the
  same batch.
- **Outcomes:** as section 6. The comparison that matters is P1 against P2, with
  the scanner's static status as a third column.
- **Pulls:** by digest. Each image is pulled once and removed right after its
  runs. A pull may come from `mirror.gcr.io` (Google's public cache of Docker
  Hub) when the mirror has the same digest; Docker checks content against the
  digest on pull, so the bytes are the same. The source of every pull is
  recorded. Otherwise it comes from Docker Hub, after the tier 1 scan, within the
  hourly allowance.
- **Order:** after the tier 1 scan and enrichment; runs on the workstation only.
  The validation set for the boards (gap review D2) is drawn from T7's results.

## 4. Measured before writing this (2026-11-17)

- `mirror.gcr.io` had the identical index digest for 56 of 80 sampled tier 1
  Docker Hub tags (60 random, seed 20261117, plus 20 official images). Amazon ECR
  Public (`public.ecr.aws/docker/library/...`) had 20 of 21 official images.
- Compressing image tars for copying to a board saves nothing: a saved image is
  already compressed inside (28.1 MB gzipped against 28.3 MB raw; both took
  11 s to zero2w).
