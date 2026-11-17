@ VFPv3-D32 or NEON: register D16
    .syntax unified
    .text
    .global _start
    .arm
_start:
    vmov.f64 d16, d0
    mov r0, #0
    mov r7, #1
    svc #0
