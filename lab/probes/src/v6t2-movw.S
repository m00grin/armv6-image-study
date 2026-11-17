@ ARMv6T2+: MOVW
    .syntax unified
    .text
    .global _start
    .arm
_start:
    movw r0, #0x1234
    mov r0, #0
    mov r7, #1
    svc #0
