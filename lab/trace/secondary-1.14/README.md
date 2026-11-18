# Protocol 1.14: look at the one miss (C5 on arm1136-r2)

One run of C5 (`docker.io/library/alpine`, its arm/v6 digest from
`run.CONTROL_SET`), default command, `QEMU_CPU=arm1136-r2`,
`QEMU_LOG=in_asm,nochain,strace`, as the workstation user, started at the time
in `C5-arm1136-r2.started`; exit 132 (SIGILL), as in the 5 counted runs. The
image was not on the workstation before and was removed after.

`C5-arm1136-r2.log.gz`: QEMU's log. The last block ends with `700f1dee`, ARM
`mrc p15, 0, r0, c13, c0, 3` (read TPIDRURO, the user read-only thread ID
register), at `0x4086bb6c`; SIGILL `si_addr=0x4086bb6c`.
