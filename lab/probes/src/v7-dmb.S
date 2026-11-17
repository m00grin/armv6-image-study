@ ARMv7: data memory barrier
    .syntax unified
    .text
    .global _start
    .arm
_start:
    dmb ish
    mov r0, #0
    mov r7, #1
    svc #0
