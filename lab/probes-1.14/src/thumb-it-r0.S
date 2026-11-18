@ IT (ARMv6T2, 16-bit): the condition is false, so the move is skipped; exit 1 if it ran as written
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
    cmp r0, #0
    it eq
    moveq r0, #2
    movs r7, #1
    svc #0
