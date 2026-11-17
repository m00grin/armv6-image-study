@ ARMv7: instruction barrier
    .syntax unified
    .text
    .global _start
    .arm
_start:
    isb sy
    mov r0, #0
    mov r7, #1
    svc #0
