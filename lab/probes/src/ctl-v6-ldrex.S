@ control: ARMv6 exclusive load/store
    .syntax unified
    .text
    .global _start
    .arm
_start:
    sub sp, sp, #8
    ldrex r0, [sp]
    strex r1, r0, [sp]
    mov r0, #0
    mov r7, #1
    svc #0
