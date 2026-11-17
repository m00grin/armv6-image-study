# T5 expected outcomes, written before any recorded run

Written 2026-11-17, before the first T5 batch. Only two tooling checks had run
(`ctl-nop` and `v6t2-movw` under P2, to confirm the image works; logged in the
notebook, not results). `ok` = exit 0, `sigill` = killed by SIGILL, `?` = no
prediction, because I could not find a source I trust for it.

| Probe | P1 default QEMU | P2 QEMU arm1176 | P3 Zero 2 W | P4 Zero W |
|---|---|---|---|---|
| ctl-nop | ok | ok | ok | ok |
| ctl-v6-rev | ok | ok | ok | ok |
| ctl-v6-ldrex | ok | ok | ok | ok |
| ctl-v6k-clrex | ok | ok | ok | ok |
| ctl-vfpv2-add | ok | ok | ok | ok |
| ctl-thumb1 | ok | ok | ok | ok |
| v6t2-movw | ok | sigill | ok | sigill |
| v6t2-movt | ok | sigill | ok | sigill |
| v6t2-ubfx | ok | sigill | ok | sigill |
| v6t2-rbit | ok | sigill | ok | sigill |
| v7-dmb | ok | sigill | ok | sigill |
| v7-isb | ok | sigill | ok | sigill |
| v7ve-sdiv | ok | sigill | ok | sigill |
| thumb2-addw | ok | sigill | ok | sigill |
| neon-vadd | ok | sigill | ok | sigill |
| vfpv3-vmovimm | ok | sigill | ok | sigill |
| vfpd32-d16 | ok | sigill | ok | sigill |
| dep-swp | ? | ok | ? | ok |

Notes:
- P4 for the two VFP probes: the Pi Zero's VFP11 hands some instructions to the
  kernel's VFP support code. I expect it to reject VFPv3 encodings with SIGILL, but
  that is the least certain prediction in the table.
- `dep-swp`: ARMv8 dropped SWP from AArch32; whether QEMU's `max` CPU and the
  Zero 2 W's 32-bit kernel still run it (by emulation) is what the probe finds out.
- The secondary QEMU CPUs get their own expected table, written before their run
  after P4.
