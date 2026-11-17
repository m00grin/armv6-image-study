@ ARMv6T2+: bit-field extract
    .syntax unified
    .text
    .global _start
    .arm
_start:
    ubfx r0, r1, #0, #4
    mov r0, #0
    mov r7, #1
    svc #0
