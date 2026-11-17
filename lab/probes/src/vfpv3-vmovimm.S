@ VFPv3: floating-point move immediate
    .syntax unified
    .text
    .global _start
    .arm
_start:
    vmov.f32 s0, #1.0
    mov r0, #0
    mov r7, #1
    svc #0
