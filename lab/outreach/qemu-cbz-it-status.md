# QEMU: CBZ, CBNZ, and IT on ARMv6 CPU models (status, checked 2026-11-18)

**Fixed upstream; reported to binfmt** (tonistiigi/binfmt#372, 2026-11-19),
whose `latest` image, the QEMU most CI uses, is older than the fix.

## What this study found (protocol 1.13.1 and 1.14)

QEMU 8.2.2 (Ubuntu 24.04's `qemu-user-static 1:8.2.2+ds-0ubuntu1.18`) runs the
16-bit Thumb instructions CBZ, CBNZ, and IT on its ARMv6 CPU models (`arm1176`,
`arm1136`, `arm1136-r2`, `arm11mpcore`), where ARMv6 has no such instructions
(ARM DDI 0100I, A6.8: these encodings are UNDEFINED). The real ARM1176 (Pi Zero
W) traps on them: probes `thumb-cbz-r0` and `thumb-it-r0` give SIGILL on P4 and
exit 1 under QEMU arm1176 (`lab/runs/2026-11-18-probes114-*`). In real images,
two T11 disagreements (images 64 and 66) come from this: QEMU arm1176 runs the
`cbz` at the start of a library constructor and crashes later with SIGSEGV, while
the Zero W gives SIGILL at the `cbz` (fault registers,
`lab/runs/2026-11-18-faultdiag-P4-3` and `-2`).

## Upstream status (read from github.com/qemu/qemu, 2026-11-18)

- Fixed on `master` by Peter Maydell, three commits dated 2026-09-01:
  `c05e01a88581` "target/arm: Make CBZ/CBNZ UNDEF before v6T2",
  `50d6757147db` "target/arm: Make IT insn undef when not present", and a third,
  "target/arm: Make Thumb T1 hint space UNDEF before v6T2", all marked for stable.
- **In releases:** v11.0.5 and v11.1.2 (both 2026-09-28; on 11.1 the backports
  are `2a9d29d76a12`, `1c6befcc91d6`, `e9fd4f6b8e5f`). **Not** in v11.0.0 to
  v11.0.4, v11.1.0, v11.1.1, or any v10.2.x (latest v10.2.4, 2026-06-25, checked
  with a compare against v10.2.3).
- `tonistiigi/binfmt:latest` (the default image of `docker/setup-qemu-action`)
  has the same digest as its tag `qemu-v10.2.3` (`sha256:400a4873b838...`, last
  updated 2026-06-08): **not fixed**.
- Ubuntu 24.04 LTS: QEMU 8.2.2, **not fixed** (this workstation).

## What the fix does not change

The other gap (QEMU traps a Thumb-2 pair where the real ARM1176 runs the halves
as Thumb-1 BL pieces, C1, C3, `thumb2-addw`) is the architecture's UNPREDICTABLE
case (A7.1.17). Trapping is an allowed choice, so it is not a QEMU bug. QEMU and
the real CPU still differ there after the fix.

## Follow-up (done 2026-11-19, protocol 1.18)

Run without a host change, by running each `qemu-arm` directly in a container
(`lab/emulation/results-1.18.md`): under `arm1176`, binfmt's 10.2.3 and 11.0.2
run CBZ and IT, and upstream 11.1.2 traps them, as the Zero W does. binfmt's
own Dockerfile with 11.0.5, or with 10.2.3 plus the three commits, traps them
too (`lab/outreach/buildkit-qemu-cpu-draft.md`, background).
