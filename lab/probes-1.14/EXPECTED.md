# Protocol 1.14 probes: expected outcomes, written before any run

From proposals/secondary-1.14.md, sections 3c and 4. Each probe runs one 16-bit
ARMv6T2 encoding in Thumb state and exits with r0. `exit-1`: the instruction ran
as written. `exit-2`: it ran as something else. `sigill`: killed by SIGILL.

| Probe | Encoding | P1 | P2 | P3 | P4 | arm1136-r2, arm1136, arm11mpcore | cortex-a7 |
|---|---|---|---|---|---|---|---|
| thumb-cbz-r0 | `b101` | exit-1 | **exit-1** | exit-1 | **sigill** | exit-1 | exit-1 |
| thumb-it-r0 | `bf08` | exit-1 | **exit-1** | exit-1 | **sigill** | exit-1 | exit-1 |

P2 and the ARMv6 QEMU models: QEMU 8.2.2's `trans_CBZ` and `trans_IT` have no
architecture check (proposal section 2). P4: ARM DDI 0100I A6.8, page A6-21, lists
`1011 0001 xxxx xxxx` and `1011 1111 xxxx xxxx` as UNDEFINED in ARMv6 Thumb.
