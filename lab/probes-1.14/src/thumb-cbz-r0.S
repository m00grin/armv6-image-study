@ CBZ (ARMv6T2, 16-bit): r1 is 0, so it branches over the move; exit 1 if it ran as written
    .syntax unified
    .text
    .global _start
    .arm
_start:
    adr r12, 1f + 1
    bx r12
    .thumb
1:
    movs r0, #1
    movs r1, #0
    cbz r1, 2f
    movs r0, #2
2:
    movs r7, #1
    svc #0
