@ ARMv6K: clear exclusive (Pi Zero is ARMv6KZ, so it has it)
    .syntax unified
    .text
    .global _start
    .arm
_start:
    clrex
    mov r0, #0
    mov r7, #1
    svc #0
