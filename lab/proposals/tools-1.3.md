# Proposal for protocol 1.3: disassembly and benchmark tools

**Status: approved 2026-11-17, as protocol 1.3, with the two limits in section 6.
Nothing here has been built or run yet.**

Protocol sections 7 and 8 say the disassembler and the benchmark tools are chosen,
pinned, and approved before use. This proposes them. Exact package versions and
image digests are filled in only after they are checked, never assumed.

## 1. One tools image, built once, used everywhere

- A small `Dockerfile` in the repo, `FROM` Alpine pinned by digest, installing pinned
  versions of the tools below with `apk`.
- Built once on the workstation for `linux/arm/v6` (under QEMU). Alpine's `armhf`
  packages target ARMv6, so the same image runs on every platform.
- Copied to each board with `docker save | ssh <board> docker load`, so every
  machine runs byte-identical tools with no network access needed on the board.
- The image digest and the full package list inside it are recorded in the repo.
- Nothing is installed on the workstation or the boards themselves.

## 2. Disassembly (protocol section 7)

- **Tool:** GNU `objdump` for 32-bit ARM, from a separate x86_64 tools image on the
  workstation only (disassembly does not need to run on the boards).
- **Method:** for each flagged file, disassemble every executable section and count
  instructions that ARMv6KZ does not have, grouped by kind: `movw`/`movt`, barrier
  instructions (`dmb`, `dsb`, `isb`), bit-field instructions (`ubfx`, `sbfx`,
  `bfi`, `bfc`), hardware divide (`sdiv`, `udiv`), Thumb-2 encodings, and NEON.
- **Output:** per file, the count per kind and the first few addresses of each, so
  every claim can be checked by hand.
- **Control:** the same count for a file known to be clean (Alpine's `busybox`),
  which should show none.

## 3. Benchmarks (protocol section 8)

All benchmarks run 10 times per machine (protocol 1.0), inside the tools image,
with `--rm --init --network none`.

**CPU:**
- `sysbench cpu` with a fixed workload, once single-threaded and once with all
  cores. Reports events per second.

**Storage (boot card):**
- `fio` against a test file on a named Docker volume, so it measures the SD card
  through the normal filesystem:
  - sequential read and write, 1 MiB blocks
  - random read and write, 4 KiB blocks (the A1 card rating covers this)
- Test file size larger than the board's free memory, so the page cache cannot hide
  the card's real speed; direct I/O where the filesystem allows it.
- The volume is deleted afterward.

**Memory:**
- `sysbench memory` with a fixed block size and total.

**Emulation:**
- The same CPU benchmark under P1, P2, and the secondary QEMU CPUs, to measure how
  much slower emulation is than each board.

## 4. Before and after

Every benchmark batch takes the same before and after snapshots as the tests
(temperature, clocks, throttling flags), and stops if a board reports throttling.

## 5. What needs a decision

1. Approve this approach (one tools image, built on the workstation, copied to the
   boards).
2. Approve writing to each board's SD card during the storage benchmark. It writes
   and then deletes a test file of up to about 1 GB. It does not change any
   installed software, but it does wear the card very slightly.

## 6. Known limits (added at approval)

1. `objdump` tells ARM code from Thumb code using mapping symbols (`$a`, `$t`),
   which stripping can remove. In a stripped file, Thumb code may be decoded as ARM,
   so instruction counts are strong evidence, not proof. Real hardware remains the
   ground truth.
2. The storage benchmark runs on the boards only. The workstation has far more
   memory than any test file, so it would measure its page cache; it runs the CPU
   and emulation benchmarks only.
