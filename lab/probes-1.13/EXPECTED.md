# Protocol 1.13 probes: expected outcomes, written before any run

From proposals/signals-1.13.md, section 4a. Each probe sets r0 to 0, runs one
instruction that adds 1, and exits with r0 as its status. `exit-1`: the add ran
as written. `sigill`: killed by SIGILL.

| Probe | P1 default QEMU | P2 QEMU arm1176 | P3 Zero 2 W | P4 Zero W |
|---|---|---|---|---|
| ctl-thumb1-r0 | exit-1 | exit-1 | exit-1 | exit-1 |
| thumb2-addw-r0 | exit-1 | sigill | exit-1 | **exit-0** |

P4 `thumb2-addw-r0`: from my reading of ARM DDI 0100I, A7.1.17 (proposal section
2): `f100` runs as the first half of a Thumb BL (sets LR only) and `0001` as
`movs r1, r0`, so r0 stays 0. `exit-1` on P4 would disprove that reading.
`ctl-thumb1-r0` checks that the exit-status mechanism itself works on every
platform.
