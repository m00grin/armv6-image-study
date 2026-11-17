@ ARMv6T2+: bit reverse
    .syntax unified
    .text
    .global _start
    .arm
_start:
    rbit r0, r1
    mov r0, #0
    mov r7, #1
    svc #0
