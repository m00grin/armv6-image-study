@ NEON: integer vector add
    .syntax unified
    .text
    .global _start
    .arm
_start:
    vadd.i32 d0, d0, d0
    mov r0, #0
    mov r7, #1
    svc #0
