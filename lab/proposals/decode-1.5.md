# Proposal for protocol 1.5: more decode coverage, and where libdav1d's MOVW/MOVT are

**Status: approved 2026-11-17, as protocol 1.5, together with gap review items C1
(instruction probes, T5) and C3 (build experiment, T6).**

T3 (protocol 1.4) showed that C4's libdav1d decodes two clips correctly with no
NEON (P2). Two things are still open: code behind AV1 features the clips did not
use, and whether the 273 MOVW/MOVT instructions found by disassembly are ever
executed.

## 1. More clips (extends T3)

New clips, same generator, encoder image, and committed-file rule as clips A and B:

| Clip | Format | Why |
|---|---|---|
| C | 8-bit 4:2:0, `aomenc --film-grain-test=1` | film grain synthesis (8-bit) |
| D | 10-bit 4:2:0, `--film-grain-test=10` | film grain synthesis (high bit depth, chroma grain) |
| E | 8-bit 4:4:4, `--profile=1` | no chroma subsampling: different prediction and filter paths |
| F | 12-bit 4:2:0, `--profile=2 --bit-depth=12` | 12-bit |

- Checked so far: `aomenc 3.14.1` lists `--film-grain-test` (0 to 16),
  `--film-grain-table`, and `--denoise-noise-level`. dav1d skips film grain by
  default when the output is an MD5, so grain clips run with `--filmgrain 1`.
- Still to check, never assumed: that Alpine's `aom` encodes 12-bit and 4:4:4
  (profile 1 and 2), the exact option names for those, and that the x86_64
  reference MD5 is the same with and without assembly for every new clip. AV1
  film grain synthesis is specified bit-exactly, so it should be; if a clip's two
  references differ, that clip is dropped and the reason logged.
- `make-y4m.py` gains 12-bit and 4:4:4 output.
- Same modes, repeats, and limit as T3; run on every platform.

## 2. Coverage trace under emulation (new, T4)

QEMU can log every block of guest code it translates. A quick check on the
workstation (07:23 UTC, `QEMU_LOG=in_asm,nochain` and `QEMU_LOG_FILENAME` passed
as environment variables to a P2 container) wrote 8,364 block addresses with their
raw bytes for one decode of clip A. That makes it possible to say exactly which
instructions of a file ran, not just whether the program crashed.

**Method:**
1. Run each T3 decode once more under P2 and P1 with
   `QEMU_LOG=in_asm,nochain,strace`, output to a mounted directory, container run
   as my user so the log is not owned by root.
2. Find where `libdav1d.so.7.0.0` is mapped, from the `openat` and `mmap` lines in
   the strace log.
3. Turn every logged block into a file offset range inside the library.
4. Compare with the addresses of every ARMv7-only instruction from
   `lab/tools/disasm.py` (extended to list all addresses, not only 5 examples).
5. Report, per clip and mode: blocks run inside the library, ARMv7-only
   instructions run by kind (expected 0 under P2), and how many of the 273
   MOVW/MOVT fall inside blocks that ran under P1 (where NEON is used).

**What it settles:** if under P1 the MOVW/MOVT run only in blocks that also
contain NEON, and under P2 none run, they belong to the NEON code and are
unreachable on a Pi Zero for these inputs. If any run under P2, QEMU would have to
have accepted an instruction the real CPU lacks, which P4 then checks.

**Limits:** QEMU logs a block when it translates it, so a block cut short by a
fault is counted as if it ran to the end; the trace is emulation only, and the
boards cannot produce it.

**Also for the control set:** the same trace on C1 and C3 under P2 shows the exact
instruction each crash happens on. Cheap, and it makes the SIGILL results
explainable instruction by instruction.

## 3. Considered and not proposed

- **Debug symbols:** Alpine has no `-dbg` package for dav1d (checked in the v3.24
  `main` and `community` indexes, `armhf` and `x86_64`).
- **Rebuilding the package with symbols:** Alpine builds are not guaranteed
  byte-reproducible, so a rebuilt file would first have to be shown identical to
  C4's; more work than the trace, for less certainty.

## 4. Order

After approval: build clips C to F and the trace tooling on the workstation; run
T3 on the new clips on P1 to P3 and T4 on P1 and P2; P4 and the secondary CPUs
follow their normal order.
