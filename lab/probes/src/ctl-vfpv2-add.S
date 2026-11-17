@ control: VFPv2 single-precision add
    .syntax unified
    .text
    .global _start
    .arm
_start:
    vadd.f32 s0, s0, s1
    mov r0, #0
    mov r7, #1
    svc #0
