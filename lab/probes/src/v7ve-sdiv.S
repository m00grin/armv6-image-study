@ ARMv7 with divide extension: SDIV
    .syntax unified
    .text
    .global _start
    .arm
_start:
    mov r1, #6
    mov r2, #3
    sdiv r0, r1, r2
    mov r0, #0
    mov r7, #1
    svc #0
