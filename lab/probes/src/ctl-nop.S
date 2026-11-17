@ control: ARMv4 move
    .syntax unified
    .text
    .global _start
    .arm
_start:
    mov r0, r0
    mov r0, #0
    mov r7, #1
    svc #0
