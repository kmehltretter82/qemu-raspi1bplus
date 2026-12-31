.syntax unified
.cpu arm1176jzf-s
.arm
.section .text.start
.global _start
_start:
 ldr sp, =0x8000
 bl main
1: b 1b
