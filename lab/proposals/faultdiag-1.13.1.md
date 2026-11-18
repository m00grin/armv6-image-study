# Proposal for protocol 1.13.1: fault addresses for the two P4 SIGILL disagreements in T11

**Status: approved 2026-11-18 as protocol 1.13.1** (approval in chat: "Sounds good!"; draft 6bcc1bf). Written after the T11 analysis
(`lab/validation/t11-analysis.md`, commit 359f92a). Nothing in this proposal
has been run. It changes no result: T11's tables, kappa, and prediction scores
stay as committed. It only adds a check of one explanation.

## 1. Why

Two T11 disagreements go the other way from C1 and C3: the real CPU traps and
QEMU does not.

| # | Image | P2 (QEMU arm1176) | P4 (Zero W) |
|---|---|---|---|
| 64 | `nriver/trilium-cn:0.63.7` | SIGSEGV 5/5 | SIGILL 5/5 |
| 66 | `bonukai/mediatracker:0.2.5` | SIGSEGV 5/5 | SIGILL 5/5 |

What is shown so far (notebook, "T11 analysis"; `lab/trace/t11-look/`):

- On P2, both crash right after the loader maps
  `/app/node_modules/better-sqlite3/build/Release/better_sqlite3.node`, while
  constructors run.
- The first `.init_array` entry in both files is `frame_dummy` (Thumb). Its
  sixth instruction is `cbz r3` (`b12b`), at file offset `0xa712` (66) and
  `0xa6d2` (64).
- ARM DDI 0100I, section A6.8, page A6-21, lists `1011 0001 xxxx xxxx` as
  UNDEFINED in the ARMv6 Thumb instruction set.

What is not shown: that P4's SIGILL is at that instruction, and where QEMU
faults instead. Protocol 1.13 section 4b collects fault registers only for P4
SIGSEGV and SIGTRAP images, so this needs an amendment.

## 2. Change

Section 4b of `proposals/signals-1.13.md` also covers **P4 SIGILL images that
section 3 counts as a disagreement** (here 64 and 66). There are no other
changes.

## 3. The check

**3a. P4, fault registers (changes the board; needs your yes, and you run the
`sudo`).** The same steps as 4b:

1. `sudo sysctl kernel.print-fatal-signals=1` on zerow. It is not written to any
   file, so a reboot also resets it.
2. T1 of images 64 and 66, once each, with T11's container settings
   (`run.docker_run`, 60 s limit). Pulled by the list's arm/v6 manifest digest,
   as `t11.py` does, and removed afterward. Recorded under
   `lab/runs/<date>-faultdiag-P4-<n>/`, not counted as results.
3. `sudo sysctl kernel.print-fatal-signals=0`, then read it back as 0.

Tool change: `lab/harness/faultdiag.py` gains cases of the form `L64:T1` (T11
list entry 64), next to the control cases (`C1:T2`). Nothing else in the tool
changes.

**3b. P2, where QEMU faults (workstation only, no board change).** One run of
each image with `lab/tools/trace.py` (T4's tool, unchanged), `--platform P2
--lib .../better_sqlite3.node`, with that file's `disasm.py --all` listing. It
gives the address ranges of the blocks QEMU translated in the file. The
limit is T4's: a block counts as translated even if a fault cut it short.

## 4. Expected (written before any run)

**P4 (3a), for each image:**

- Signal 4, and `ISA Thumb` in the kernel's register dump.
- The PC's low 12 bits equal the `cbz` offset's: `0x712` (66) and `0x6d2` (64).
  The file is mapped at a page-aligned address from offset 0, so the page
  offset is kept. This identifies the instruction without the container's
  memory map.
- If the PC ends elsewhere, my explanation is wrong for that image, and the
  report says so.

**P2 (3b), weaker, because this is my reading of QEMU and not something I have
checked in its source:** the blocks translated in the file include
`frame_dummy` past `0xa712` (66) or `0xa6d2` (64). That would mean QEMU's
arm1176 model ran CBZ instead of trapping. If they stop at the `cbz`, this
reading is wrong.

## 5. Limits

- One run per case, for finding the address only, not for counting (as in 4b).
- A PC match ties the SIGILL to the instruction. It does not show why QEMU
  accepts CBZ for arm1176. That would need a T5 probe for CBZ, which is a
  separate proposal if wanted.
- Same board, OS, and kernel as T11.

## 6. Order

1. This proposal approved and committed, protocol version 1.13.1.
2. The `faultdiag.py` change committed, then 3b (workstation).
3. 3a on P4, with your yes for the `sysctl`.
4. A notebook entry, and a note added to the T11 analysis that points to it. The
   T11 numbers do not change.
