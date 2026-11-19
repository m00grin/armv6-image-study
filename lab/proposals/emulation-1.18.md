# Proposal for protocol 1.18: checks behind the BuildKit and binfmt issues

**Status: approved 2026-11-19 as protocol 1.18** (approval in chat: "Approve 1.18"; draft 5bb8f06).

Before filing the two issues drafted in `lab/outreach/buildkit-qemu-cpu-draft.md`
(not sent), I test the claims they rest on that the study has not tested yet.
The Zero W is used only in one conditional step (section 4). Everything else
runs on the workstation in containers, and nothing
on the host changes (no binfmt registration, no packages).

## 1. Claims to test

- **C-a.** The QEMU that CI uses (`tonistiigi/binfmt`, built with its
  `cpu-max-arm` patch) honors `QEMU_CPU`: with `QEMU_CPU=arm1176` it reports
  `armv6l` and traps Thumb-2. Until now `QEMU_CPU` was tested only with
  Ubuntu's QEMU 8.2.2, which has no such patch.
- **C-b.** binfmt's release (`qemu-v10.2.3`) and its `master` image still run
  CBZ and IT under `arm1176`, and QEMU v11.1.2 traps them. Until now this was
  read from QEMU's history, not run.
- **C-c.** `QEMU_CPU` set for the whole build step from its start, the way
  BuildKit would set it, gives the same result as B2 (where it was exported
  inside one `RUN`).

## 2. Facts the predictions rest on (read 2026-11-19, before any run)

- `tonistiigi/binfmt:qemu-v10.2.3` = `:latest`, index
  `sha256:400a4873b838d1b89194d982c45e5fb3cda4593fbfd7e08a02e76b03b21166f0`.
  `:master`, index
  `sha256:de293ee92375004d4b785bf906f563ea0e122354f7c2366aebfee55766093d69`,
  created 2026-09-07; its `docker-bake.hcl` (`master` e41434fefad6) sets
  `QEMU_VERSION` v11.0.2 and `QEMU_PATCHES` `cpu-max-arm`.
- `cpu-max-arm` changes only `get_elf_cpu_model` (the default CPU when none is
  given). In QEMU's `linux-user/main.c` (v10.2.3, line 490) `QEMU_CPU` is read
  as the `-cpu` option, and the default is used only when none is set.
- `cpu_to_uname_machine` (v10.2.3 and v11.1.2, `linux-user/uname.c`): `armv7l`
  if the CPU has V7, `armv6l` if V6.
- QEMU v11.1.2: tag object `ceaea6cb3e2a`, commit
  `4fc49f46dc95d4a27de2509e7fceb2931e91faeb`, 2026-09-28. The CBZ/CBNZ/IT fix
  is in it (`lab/outreach/qemu-cbz-it-status.md`).
- Probes: `lab/probes-1.13/bin` (`ctl-thumb1-r0`, `thumb2-addw-r0`) and
  `lab/probes-1.14/bin` (`thumb-cbz-r0`, `thumb-it-r0`), static ARM binaries
  that exit with r0, checked against their `SHA256SUMS` before the run.

## 3. E: three QEMUs, run directly

| | QEMU | How |
|---|---|---|
| E1 | `tonistiigi/binfmt@sha256:400a4873...` (10.2.3, `cpu-max-arm`) | pulled by digest |
| E2 | `tonistiigi/binfmt@sha256:de293ee9...` (`master`) | pulled by digest |
| E3 | QEMU v11.1.2, no patches, `arm-linux-user` only | built from the tag in `lab/emulation/Dockerfile.qemu` (Debian 13 by digest), commit checked against the one above |

The `qemu-arm` path in E1 and E2 is read from the image's file list, and each
QEMU's `--version` is recorded. Each runs, in a container with `--init
--network none`, every probe and `uname -m` (busybox from the T6 base image's
arm/v6 root, read through `-L`), with no `QEMU_CPU` and with
`QEMU_CPU=arm1176`. 5 runs each. Outcome: `exit-<n>`, or `sigill` (status
132). Harness: `lab/harness/emulation.py`; records
`lab/runs/<date>-emulation-E<n>-<cpu>-1/`.

## 4. B5: `QEMU_CPU` for the whole build

`lab/build/Dockerfile.b5`: the T6 Dockerfile with `ENV QEMU_CPU=arm1176` right
after `FROM`, so every `RUN` starts with it, no build args. Built like B2
(`t6.py build --build B5`, workstation, default builder, host QEMU 8.2.2).
Recorded as B1 to B4 were. No T2 on P1 or P2: the `ENV` stays in the image,
so P1 would not be the default CPU.

**Zero W, only if needed.** If B5's `_speedups` SHA-256 differs from B2's, T2
runs on P4 as for B1 to B4 (`t6.py t2 --build B5 --platform P4`, 5 runs, 120 s
limit; `QEMU_CPU` has no effect without QEMU). The image is loaded onto the
board for this and removed after (`t6.py cleanup`). If the bytes are equal, B2's
P4 runs already cover that file, and the board is not used.

## 5. Expected (written before any run)

| | No `QEMU_CPU`: uname, ctl, addw, cbz, it | `QEMU_CPU=arm1176`: uname, ctl, addw, cbz, it |
|---|---|---|
| E1 | `armv7l`, exit-1, exit-1, exit-1, exit-1 | `armv6l`, exit-1, **sigill**, **exit-1**, **exit-1** |
| E2 | `armv7l`, exit-1, exit-1, exit-1, exit-1 | `armv6l`, exit-1, **sigill**, **exit-1**, **exit-1** |
| E3 | `armv7l`, exit-1, exit-1, exit-1, exit-1 | `armv6l`, exit-1, **sigill**, **sigill**, **sigill** |

- If E2's `--version` is not 11.0.2, I predict from the version it shows:
  below 11.0.5 or 11.1.2, as E1; otherwise as E3.
- No mixed outcomes within 5 runs.
- **B5:** `uname -m` `armv6l`; pip installs the sdist and builds it;
  `_speedups` v6KZ (or v6K), Thumb-1, VFPv2, as B2. If `apk.txt` matches B2's,
  the module's SHA-256 equals B2's (`cc4c9e05...`); if not, no prediction on
  the bytes, and T2 on P4 is ok 5 of 5 (exit 0 and `&lt;a&gt;`). Wall time against B2's 52.7 s is recorded as a description, not a
  benchmark.

**What the result would show:** E1 and E2 under `arm1176` test C-a and the
"not fixed" half of C-b; E3 the "fixed" half. B5 tests C-c. Any miss changes
the issue texts before they are sent.

## 6. Limits

- Not tested: a BuildKit patch, a `docker-container` builder, BuildKit's own
  bundled emulator (used only when the host has no binfmt entry), or the
  tonistiigi QEMU registered as the host's binfmt handler (a host change). B5
  uses the host's QEMU 8.2.2; E1 and E2 test the tonistiigi QEMU directly.
- Downloads: the two binfmt images, Debian 13, and the QEMU source and
  build dependencies (network only during the E3 build).
- One package for B5, as in T6.

## 7. Order

Commit this proposal, `Dockerfile.qemu`, `Dockerfile.b5`, and the harness
changes; get approval; then E1, E2, E3 build, E3, B5, and B5 on P4 only if
its bytes differ from B2's; analysis; then revise the issue drafts.
