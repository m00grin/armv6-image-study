# Proposal for protocol 1.16: T10's Bookworm and Trixie environments on the real Zero W

**Status: approved 2026-11-18 as protocol 1.16** (approval in chat: "Approve 1.16"; draft fdc785a). Nothing in this proposal has been run. It
adds runs to T10 (protocol 1.9) and changes none of its results.

## 1. Why

T10's claim has two halves:

- **Trixie's `libwebp7` 1.5.0-0.1 crashes on ARMv6.** Shown on the real Zero W:
  natively on its own Trixie install, SIGILL 5 of 5 for both files
  (`2026-11-18-webp-P4-1`).
- **Bookworm's `libwebp7` 1.2.4-0.2+deb12u1 does not.** Shown only under
  emulation (E-bookworm on P1 and P2, `2026-11-17-webp-E-1`) and by reading the
  binary (T9: its `armCPUInfo` reads `/proc/cpuinfo`).

The second half has no real-hardware run. A re-flash is not needed: T9 and
T10 already made each release's root file system into an arm/v6 image, and
the Zero W can run those as containers. A container brings its own userland,
so this runs Bookworm's own libwebp on the real ARM1176.

## 2. The runs

- **Images:** `armv6study-webp-bookworm:1.9` and `armv6study-webp-trixie:1.9`,
  exactly the images T10 ran on the workstation (image IDs
  `sha256:04c17edd50f9...` and `sha256:53dff6cc54a0...`, as recorded in
  `2026-11-17-webp-E-1`). Saved with `docker save | gzip -n` to
  `lab/tools/images/` (not committed, SHA-256 recorded), loaded on the Zero W
  over SSH, the ID checked after loading (any of the image's own digests, as in
  T6), and removed after the runs.
- **Per image, on P4:** `decode.py` on W1 and W2, 5 runs each, as T10's E
  matrix. For E-trixie, also the override run (`--force-c`, each file once).
- **Container settings:** T10's (`--rm --init --network none`, 60 s limit, one
  at a time), **without** T10's memory caps (`--memory 2g` and swap): the
  boards' kernel disables the memory cgroup, as in T11. The ready state is
  checked before each image (protocol section 4).
- **Harness:** `webp.py` gains a board mode for these images (`--platform P4
  --ssh <zerow> --environments`), which does the load, check, runs, and
  removal. Committed before any run.
- Not on P3: the Zero 2 W has NEON, so both releases decode there by T10's
  logic, and this check is about the ARMv6 side only.

## 3. Expected (written before any run)

| Image on P4 | W1 (lossy) | W2 (lossless) |
|---|---|---|
| E-bookworm | **ok** x5 (reference MD5) | **ok** x5 |
| E-trixie | crash-sigill x5 | crash-sigill x5 |
| E-trixie `--force-c` | ok x1 | ok x1 |

- E-bookworm ok: its library checks `/proc/cpuinfo`, which on the Zero W lists
  no `neon`, so it takes the C path. SIGILL would mean Bookworm is affected too,
  and the report would say so.
- E-trixie the same as the native Trixie run (`2026-11-18-webp-P4-1`). A
  difference would mean the container does not match the native system, and
  the Bookworm result would then also be in doubt.

## 4. Limits

- The container uses the board's Trixie kernel (6.18.60+rpt-rpi-v6), not
  Bookworm's. libwebp's check reads `/proc/cpuinfo`, which the kernel writes.
  Any ARMv6 kernel reports no NEON for the ARM1176, so I expect no
  difference, but this is not the full Bookworm system.
- One board and one build date per release, as in T10.

## 5. Order

1. This proposal approved and committed, protocol version 1.16.
2. The `webp.py` change committed; the two images saved and hashed.
3. After the disclosure batch is sent (decision in chat): the runs on P4.
4. Notebook entry, and T10's section in the report updated.
