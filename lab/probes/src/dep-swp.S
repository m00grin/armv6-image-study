@ ARMv6 has SWP; ARMv8 removed it from AArch32 (kernels may emulate it)
    .syntax unified
    .text
    .global _start
    .arm
_start:
    sub sp, sp, #8
    mov r1, #1
    swp r0, r1, [sp]
    mov r0, #0
    mov r7, #1
    svc #0
