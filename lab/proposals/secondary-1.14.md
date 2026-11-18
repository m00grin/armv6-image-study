# Proposal for protocol 1.14: the secondary QEMU CPUs, and two 16-bit Thumb probes

**Status: approved 2026-11-18 as protocol 1.14** (approval in chat: "Approve 1.14"; draft d1a0c97). Nothing in this proposal has been run on
any secondary CPU. The expected outcomes in section 4 come from QEMU's source
and the results already recorded for P1 to P4, and are written before any run.

## 1. Why

Protocol section 2 lists four secondary emulated CPUs, to run on the control
set after P1 to P4: `arm1136-r2`, `arm1136`, `arm11mpcore`, and `cortex-a7`.
P1 to P4 are now complete, including T11 and 1.13.1. Two findings change what
these runs can show:

- On the real ARM1176, Thumb-2 code does not always trap (C1, C3,
  `thumb2-addw`). QEMU arm1176 traps it.
- On the real ARM1176, the 16-bit `cbz` traps (T11 images 64 and 66, 1.13.1),
  but QEMU arm1176 runs it.

So the question for the secondary CPUs is not only "does another ARMv6 model
behave like arm1176?" but also "is QEMU's handling of these encodings a property
of one CPU model or of QEMU's ARMv6 decoder?". Section 3 answers the second part
from the source. The runs check that reading.

## 2. Source read

QEMU on the workstation: `qemu-user-static 1:8.2.2+ds-0ubuntu1.18`
(`qemu-arm version 8.2.2`). Read from upstream tag `v8.2.2`, files
`target/arm/tcg/cpu32.c`, `target/arm/tcg/translate.c`,
`target/arm/tcg/t16.decode`, and `target/arm/cpu-features.h`. Ubuntu's patches
are not read, which is a limit (section 6).

- **CPU features (`cpu32.c`).** `arm1136-r2` has `V6` only. `arm1136`,
  `arm1176`, and `arm11mpcore` have `V6K`. None has `THUMB2`, `V7`, or NEON.
  All four have the same `MVFR0` (`0x11111111`: VFPv2, 16 double registers)
  and no divide in `ID_ISAR0`. `cortex-a7` has `V7VE`, NEON, `MVFR0`
  `0x10110222` (32 double registers).
- **32-bit Thumb on cores without Thumb-2** (`thumb_insn_is_16bit`,
  `disas_thumb2_insn`). A halfword starting `11110` is joined with the next
  halfword. Unless the second is a BL or BLX suffix (`(insn & 0xf800e800) ==
  0xf000e800`), the pair is UNDEFINED (SIGILL). A halfword starting `11101` or
  `11111` on its own is run as a BLX or BL suffix. This is why P2 gives SIGILL
  where the real CPU runs on (C1, C3), and why QEMU ran `e8bd` as a BLX suffix
  in 1.13.1.
- **16-bit Thumb-2 encodings.** `trans_CBZ` and `trans_IT` have no
  architecture check, so every QEMU ARM model runs CBZ, CBNZ, and IT. ARM DDI
  0100I A6.8 (page A6-21) lists all of them as UNDEFINED in ARMv6 Thumb
  (`1011 0001`, `1011 0x11`, `1011 100x`, `1011 1011`, and `1011 1111`
  patterns).
- **ARMv6K-only gates** (`ENABLE_ARCH_6K`): LDREXB, LDREXH, LDREXD, STREXB,
  STREXH, STREXD, and CLREX in ARM state (plus SMC, not reachable from user
  code). These are the only user-visible differences between `arm1136-r2`
  and the three V6K models in this reading.

## 3. The runs

**3a. Control set (protocol section 9, as P1 to P4):** C1 to C5, T1 and T2, 5
runs each, on each secondary CPU, using the same harness (`run.py --platform
Q-<cpu>`, the platforms already defined in `run.py`).

**3b. Probes:** the 1.5 set (`lab/probes/`) and the 1.13 set
(`lab/probes-1.13/`), 5 runs each, on each secondary CPU. This is new: section
2 named the control set only.

**3c. Two new probes (T5, set 1.14),** built like the 1.13 set (same pinned
tools and flags, Thumb state, exit status = r0):

- `thumb-cbz-r0`: `movs r0, #1`; `movs r1, #0`; `cbz r1, 1f`; `movs r0, #2`;
  `1:` exit. Exit 1: CBZ ran and branched. Exit 2: CBZ ran as something that does
  not branch. SIGILL: CBZ is UNDEFINED.
- `thumb-it-r0`: `movs r0, #1`; `cmp r0, #0`; `it eq`; `moveq r0, #2`; exit.
  The condition is false. Exit 1: IT ran and skipped the move. Exit 2: the move
  ran unconditionally. SIGILL: IT is UNDEFINED.

They run on P1 to P4 and on the secondary CPUs, 5 runs each. P4 and P3 runs go
through `batch.py` as before (board changes: none, only container runs).

**3d. Before the runs:** a static check of C1 to C5's runnable files for the
ARMv6K-only instructions in section 2 (objdump in the pinned tools image), so
the `arm1136-r2` row of section 4 can be made exact. If any are found, the
expected table is amended and committed before any run. If none are found, the
table stands.

## 4. Expected (written before any run)

**Controls (3a):**

| Case | P1, P3 (recorded) | P2, P4 (recorded) | arm1136, arm11mpcore | arm1136-r2 | cortex-a7 |
|---|---|---|---|---|---|
| C1 T1 | running | SIGILL / running | SIGILL | SIGILL | running |
| C1 T2 | exit 0 | SIGILL / SIGSEGV | SIGILL | SIGILL | exit 0 |
| C2 T1 | running | running / running | running | running* | running |
| C2 T2 | exit 0 | exit 0 / exit 0 | exit 0 | exit 0* | exit 0 |
| C3 T1 | exit 1 | SIGILL / SIGSEGV | SIGILL | SIGILL | exit 1 |
| C3 T2 (4 files) | exit 0 | SIGILL / SIGSEGV | SIGILL | SIGILL | exit 0 |
| C4 T1 | running | running / running | running | running* | running |
| C5 T1 | exit 0 | exit 0 / exit 0 | exit 0 | exit 0* | exit 0 |

\* unless 3d finds an ARMv6K-only instruction on the path, in which case the
amended table says so before the runs.

**Probes (3b):** `arm1136` and `arm11mpcore` give exactly P2's outcomes for
every probe. `arm1136-r2` gives P2's outcomes, except `ctl-v6k-clrex` (ARM-state
CLREX): **SIGILL**. `cortex-a7` gives P1's outcomes (every 1.5 probe exit 0;
`ctl-thumb1-r0` and `thumb2-addw-r0` exit 1).

**New probes (3c):**

| Probe | P1 | P2 | P3 | P4 | arm1136-r2, arm1136, arm11mpcore | cortex-a7 |
|---|---|---|---|---|---|---|
| `thumb-cbz-r0` | exit 1 | **exit 1** | exit 1 | **SIGILL** | exit 1 | exit 1 |
| `thumb-it-r0` | exit 1 | **exit 1** | exit 1 | **SIGILL** | exit 1 | exit 1 |

The P2 and P4 cells together are the claim: QEMU runs these 16-bit ARMv6T2
encodings on its ARMv6 models, and the real ARM1176 traps on them. P4's CBZ cell
is already supported by 1.13.1. IT on P4 has not been observed.

## 5. Analysis

Per case, the outcome set on each secondary CPU against the expected cell,
reported one by one (every miss described, none rerun). Then one summary line:
whether the three V6K models are indistinguishable from P2 on everything run
here, and whether QEMU's ARMv6 decoder (not one model) is the source of the P2
versus P4 differences.

## 6. Limits

- Ubuntu's QEMU 8.2.2 patches were not read. If a miss traces to one, it is
  reported as such.
- Each probe tests one encoding. "QEMU runs CBZ and IT" is shown for these
  encodings and this QEMU, not for every 16-bit Thumb-2 form.
- The secondary CPUs run the control set and the probes only, not T7 or T11.
- `arm11mpcore` is multi-core in hardware. QEMU user mode runs the program the
  same way regardless, so that difference is not tested.

## 7. Order

1. This proposal approved and committed, protocol version 1.14.
2. 3d (static check) and, if needed, the amended table, committed.
3. Build the 1.14 probes (`lab/probes-1.14/`), hashes committed.
4. 3c on P1 and P2 (workstation), then P3 and P4 (`batch.py`).
5. 3a and 3b on the four secondary CPUs (workstation).
6. Notebook entry and analysis.

## Amendment after 3d (written before any secondary CPU or 1.14 probe run)

`lab/tools/v6k-scan.py`, result `lab/sweep/v6k-scan-1.14.json`
(2026-11-18T14:56:49Z to 15:02:16Z). Every control image has files with
ARMv6K-only instructions, all in ARM state (no Thumb CLREX found):

- `libcrypto.so.3` (LDREXD/STREXD) in all five images.
- `libpython3.14`/`3.15` and most of its extension modules (LDREXB/STREXB,
  LDREXD/STREXD) in C1, C2, C3.
- `uv` and `uvx` (CLREX, LDREXB, LDREXD, ...) in C3; `njs` and nginx's js
  modules in C4; `libstdc++` in C2, C3, C4; one Rust extension in C3.

A file that contains an instruction does not mean the instruction runs, so the
`arm1136-r2` column is amended only where I have a reason to expect it runs:

| Case | arm1136-r2, amended | Reason |
|---|---|---|
| C1 T1, C1 T2, C3 T1, C3 T2 (cd, md) | SIGILL (unchanged label) | CPython 3.13 and later use one-byte atomic locks (`PyMutex`) during startup; on this build they compile to LDREXB/STREXB. The SIGILL may come from there, not from the flagged code: the label is the same, the cause is not. |
| C3 T2 (uv, uvx) | SIGILL (unchanged label) | Rust atomics in `uv` (LDREXB, CLREX); same note. |
| C2 T1 | **SIGILL** (was running) | as C1, without the flagged file |
| C2 T2 | **SIGILL** (was exit 0) | as C1 |
| C4 T1 | **no firm prediction** (running or SIGILL) | nginx links `libcrypto`, whose LDREXD is in 64-bit atomic helpers; whether startup calls them is not known to me |
| C5 T1 | exit 0 (unchanged) | `/bin/sh` (busybox) loads no file with a hit |

The C2 cells are the test: if C2 runs on `arm1136-r2`, my reading of CPython's
startup is wrong. The other columns of section 4 do not change.
