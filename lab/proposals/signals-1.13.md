# Proposal for protocol 1.13: how crash signals are compared on real ARMv6 (T11, T5)

**Status: approved 2026-11-18 as protocol 1.13** (approval in chat: "Approve
1.13"). Written (7cdb7f9) after the first P4 batch
(`2026-11-17-P4-1`, `2026-11-18-probes-P4-1`) and before any T11 run on P4.
No T11 image has been run on P4. The P4 control and probe results are known and
are the reason for this proposal.

## 1. Why

Protocol 1.11 compares P2 and P4 by one signal: "2x2: P2 SIGILL against P4
SIGILL". The first P4 batch shows that on the real ARM1176, ARMv7 code does not
always end in SIGILL:

| Run | P2 (QEMU arm1176) | P4 (Zero W) |
|---|---|---|
| C1 T2 (markupsafe, flagged file) | SIGILL 5/5 | SIGSEGV 5/5 |
| C3 T1 and the four C3 T2 files (uv, charset-normalizer) | SIGILL 5/5 each | SIGSEGV 5/5 each |
| T5 `thumb2-addw` (`f100 0001`) | SIGILL 5/5 | exit 0, 5/5 |
| other ARMv7, NEON, and VFPv3 probes (ARM state) | SIGILL | SIGILL |

Under the 1.11 rule, every image like C1 or C3 would count as P4 disagreeing
with P2 about the CPU, although both platforms reject the code. The comparison
has to be fixed before T11 runs on P4, not after.

## 2. What the architecture says

ARM Architecture Reference Manual, ARMv6 edition (ARM DDI 0100I, 2005),
section A7.1.17 "BL, BLX (1)", pages A7-26 to A7-28 [copy read: SHA-256
`c441eb7f981f3beb5ad901716808cd54d86e9b41aa68b42a2ce9701831b0b7ea`, to be cited by ARM's own document number]:

- Before Thumb-2, Thumb BL and BLX are **two separate 16-bit instructions**.
  The first (bits 15 to 11 = `11110`, "H == 10") only sets LR; the second
  (`11111` for BL, `11101` for BLX) branches.
- If the pair is broken, the behavior is UNPREDICTABLE, not UNDEFINED. The
  architecture does not require a trap.

Every 32-bit Thumb-2 instruction starts with a halfword whose top five bits are
`11101`, `11110`, or `11111`: exactly these three BL/BLX forms. So on an ARMv6
CPU without Thumb-2, Thumb-2 code can run as unrelated BL halves and 16-bit
instructions until it reaches a bad address (SIGSEGV), an undefined encoding
(SIGILL), or nothing at all (`thumb2-addw`: `f100` sets LR, `0001` is
`movs r1, r0`, and the probe exits 0 with r0 unchanged). That is my reading of
the records; section 4 tests it. QEMU's arm1176 model traps these encodings
instead, so P2 reports SIGILL where the real CPU may not.

ARM-state ARMv7 instructions (`movw`, `dmb`, `sdiv`, NEON, VFPv3) have no such
overlap, and all of them gave SIGILL on P4, as predicted.

## 3. Change to T11 (proposals/validation-1.11.md, sections 4 and 5)

Nothing about the runs changes: same list, same order, same commands, same
limits. Only the outcome comparison changes, and the 1.11 versions are still
reported, labeled as pre-registered in 1.11.

**Outcome classes for the comparison (new):**

- **CPU fault on P4:** killed by SIGILL (4), SIGTRAP (5), SIGBUS (7), or
  SIGSEGV (11) in T1 or T2, where T7's P1 runs of the same image did not end in
  that signal. (SIGTRAP: a misread Thumb-2 halfword can land on `BKPT`.)
- **CPU fault on P2:** as in 1.11, SIGILL in all 5 runs, none on P1.
- **Other signals** (SIGABRT 6, SIGKILL 9 out of memory, anything else): listed
  one by one, not counted as agreement or disagreement about the CPU.
- **P4 exit 0, error, or running where P2 has a CPU fault:** a disagreement,
  described one by one. The report says it cannot tell "the flagged code never
  ran" from "the flagged code ran as something else" (see `thumb2-addw`).

**Analysis (replaces 1.11 section 5, first bullet):**

1. Primary: 2x2 of P2 CPU fault against P4 CPU fault, with agreement, Cohen's
   kappa, and Wilson intervals (analysis plan section 5).
2. As pre-registered in 1.11: the exact 2x2, P2 SIGILL against P4 SIGILL.
3. A table of exact signals, P2 against P4, every image.
4. Exploratory, labeled as such: among images with a CPU fault on both, P4
   SIGILL against P4 SIGSEGV, split by whether T7's record marks any flagged file
   Thumb-2 (`Tag_THUMB_ISA_use` = 2). The tag says Thumb-2 was allowed, not that
   the faulting code is Thumb-2, so this is a pointer, not a test.

The predictive values (1.11 section 5, second bullet) use the primary classes.

**Predictions (added, 1.11's are kept and scored as written):**

- 1.11's "P4 outcome equals the P2 outcome" is scored on exact outcomes. After
  the controls I expect it to fail for some G1 images.
- New: P4 CPU fault equals P2 CPU fault for every image with a CPU outcome on
  both (except out-of-memory kills, as in 1.11).
- New, weak: P4 SIGSEGV or SIGTRAP occurs only in images with a Thumb-2-marked
  flagged file.

## 4. Two checks before T11 on P4

**4a. Probe `thumb2-addw-r0` (T5, new probe).** Same as `thumb2-addw`, but it
sets r0 to 0, runs `add.w r0, r0, #1`, and exits with r0 as the status. Built
and hashed with `make-probes.py` like the others, 5 runs per platform.

| P1 | P2 | P3 | P4 |
|---|---|---|---|
| exit 1 | SIGILL | exit 1 | **exit 0** (the add did not happen) |

Exit 0 on P4 shows that the instruction ran as something else. Exit 1 would
disprove section 2's reading.

**4b. Fault addresses for the P4 SIGSEGVs.** The Zero W's kernel prints a fatal
signal's registers (PC, LR, CPSR with its Thumb bit) to the kernel log only when
`kernel.print-fatal-signals` is 1. It is 0 now (read-only check). The plan:

1. Set it to 1 on zerow at run time: `sudo sysctl kernel.print-fatal-signals=1`.
   Not written to any file, so a reboot also resets it. **This changes the board
   for the length of the check and needs your yes first; you run the `sudo`.**
2. Run C1 T2 and C3 T1 once each (diagnostic runs, recorded under
   `lab/runs/` but not counted as results), and save the kernel log lines.
3. Set it back to 0 (`sudo sysctl kernel.print-fatal-signals=0`), and check
   that it reads 0 before any other run.
4. Map each PC to its file and offset (the container's memory map is not in
   the log, so this uses the libraries' load addresses from a second diagnostic
   run with `cat /proc/self/maps`, or stays unresolved and is reported as such).
   Expected: CPSR has the Thumb bit set, and the PC is in or just after
   Thumb-2 code in the flagged file.

The same step is used, after T11, for each P4 SIGSEGV or SIGTRAP image that
section 3 counts as a disagreement or lists apart (the P4 side of 1.11's
"T4-style look"). It never runs during T11 itself, so T11 runs on the same
settings as the batch.

## 5. Limits

- The architecture leaves broken BL pairs UNPREDICTABLE. What P4 shows is the
  behavior of this ARM1176 (BCM2835), not of every ARMv6 CPU.
- SIGSEGV also has ordinary causes. The P1 condition removes images that crash
  that way without ARMv6; it cannot remove crashes that happen only on a slow
  512 MB board for other reasons. Section 4b's check is how a SIGSEGV is tied
  to the CPU, and only where it is run.
- The diagnostic in 4b is run once per case, not 5 times: it is for finding the
  address, not for counting.

## 6. Order

1. This proposal approved and committed, protocol version 1.13.
2. 4a on P1 to P4, then 4b on P4 (with your yes for the `sysctl`).
3. T11 on P4 (`batch.py P4:t11`), unchanged from 1.11.
4. T11 analysis as section 3.
