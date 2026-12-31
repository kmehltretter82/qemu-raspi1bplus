.syntax unified
.cpu arm1176jzf-s
.fpu vfp
.arm
.section .text.start
.global _start
_start:
 ldr sp, =0x8000
 @ Normal emulated-only VFP access/enable setup.
 mrc p15,0,r0,c1,c0,2
 orr r0,r0,#0x00f00000
 mcr p15,0,r0,c1,c0,2
 mcr p15,0,r0,c7,c5,4
 mov r0,#0x40000000
 mcr p10,7,r0,c8,c0,0
 mov r0,#0
 mcr p10,7,r0,c1,c0,0
 bl main
1: b 1b
