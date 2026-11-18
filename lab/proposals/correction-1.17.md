# Proposal for protocol 1.17: a validation extension, so the corrected prevalence can be computed

**Status: approved 2026-11-18 as protocol 1.17** (approval in chat: "Approve 1.17"; draft 0ba2e0c, 3259336). Nothing in this proposal has been drawn or run.

## 1. Why

The headline number, 541 of 1,685 arm/v6 tags (32.1%) with a runnable ARMv7
file, is an upper bound: many flagged files are libraries that check the CPU
and never run their ARMv7 code. The analysis plan (section 5) corrects it with
the validation set's predictive values, but only when that set has at least 30
on each side. T11's clean side has 20 images (16 compared), so the corrected
estimate was not computed (notebook, T11 analysis). This proposal adds the
images needed, drawn at random, so the estimate can be computed by the plan's
own rule.

## 2. Sample (drawn from T7's records, none of them in T11)

Pools today (each arm/v6 manifest digest once, as in T11; calibration images
and mislabeled images left out):

| Pool | Images |
|---|---|
| Flagged, with a T2 command (a file that can be loaded directly) | 126 |
| Flagged, without a T2 command (213 of them mainly system-library files) | 268 |
| Clean controls | 92 |

- **A, flagged:** 30 images at random from the 126 with a T2 command.
- **B, clean:** 30 images at random from the 92.
- Seed 20261120. Images over 300 MiB compressed are skipped and the next drawn
  (as in T11). The list is committed before any run.

## 3. Runs

As T11, unchanged (`t11.py`, a second list file): on P2, then on P4: T1 (the
image's own command, 60 s, 5 runs) and, for A, T2 (load the flagged file,
120 s, 5 runs). Outcome classes as protocol 1.13 (CPU fault on P4: SIGILL,
SIGTRAP, SIGBUS, or SIGSEGV not seen on P1).

## 4. Analysis (analysis plan section 5, made concrete)

- **PPV (A):** share of the 30 whose flagged file gives a CPU fault on P4 when
  loaded (T2), Wilson 95% interval.
- **NPV (B, with T11's G3):** share of clean images with no CPU fault on P4 in
  T1, Wilson 95% interval (B's 30 plus T11's 16 compared clean images).
- **Corrected estimate, model-based, labeled as such:** static share times PPV,
  plus the unflagged share times (1 minus NPV). Because A covers only files that
  can be loaded directly, it is given as a range:
  - **lower:** PPV applied to the T2-able flagged tags only, and 0 for the rest;
  - **upper:** PPV applied to all flagged tags.
  The width of that range is itself a result: how much of the 32% is code that
  cannot be tested by loading one file.
- **P2 against P4** on these runs: the 1.13 2x2, agreement, and kappa, reported
  next to T11's.

## 5. Expected (written before any draw)

- Per image: the P4 CPU-fault class equals the P2 CPU-fault class (1.13 rule).
  Misses are described one by one.
- No numeric prediction for PPV or NPV: the point is to measure them.

## 6. Limits

- Units are images and the flagged files they load, not every flagged file.
- T2 loads one file (import or `--version`), which runs its initialization,
  not all its code. A file that loads fine can still crash later.
- One board, as T11.

## 7. Cost and order

About 60 images: P2 in roughly an hour; P4 overnight (T11 took about 8 minutes
per image). Order: approve, draw and commit the list, P2, P4, analysis.
