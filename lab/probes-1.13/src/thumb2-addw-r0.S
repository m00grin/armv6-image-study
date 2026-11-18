@ Thumb-2: 32-bit Thumb add, exit status = r0
    .syntax unified
    .text
    .global _start
    .arm
_start:
    adr r12, 1f + 1
    bx r12
    .thumb
1:
    movs r0, #0
    add.w r0, r0, #1
    movs r7, #1
    svc #0
