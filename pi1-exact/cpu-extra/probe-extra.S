.syntax unified
.cpu arm1176jzf-s
.arm
.section .text
.global _start
_start:
    ldr sp, =0x8000
    mrc p15, 0, r4, c0, c1, 7
    ldr r0, =id_mmfr3_name
    bl puts
    mov r0, r4
    bl hex32
    mrc p15, 0, r4, c0, c2, 5
    ldr r0, =id_isar5_name
    bl puts
    mov r0, r4
    bl hex32
    mrc p14, 0, r4, c0, c0, 0
    ldr r0, =dbgdidr_name
    bl puts
    mov r0, r4
    bl hex32
    mrc p15, 0, r4, c15, c12, 0
    ldr r0, =pmnc_name
    bl puts
    mov r0, r4
    bl hex32
    mrc p15, 0, r4, c15, c12, 1
    ldr r0, =ccnt_name
    bl puts
    mov r0, r4
    bl hex32
    mrc p15, 0, r4, c15, c12, 2
    ldr r0, =pmn0_name
    bl puts
    mov r0, r4
    bl hex32
    mrc p15, 0, r4, c15, c12, 3
    ldr r0, =pmn1_name
    bl puts
    mov r0, r4
    bl hex32
    @ Emulated CPU only: allow VFP ID register reads. No FPEXC write.
    mrc p15, 0, r4, c1, c0, 2
    orr r4, r4, #0x00f00000
    mcr p15, 0, r4, c1, c0, 2
    mrc p10, 7, r4, c0, c0, 0
    ldr r0, =fpsid_name
    bl puts
    mov r0, r4
    bl hex32
    mrc p10, 7, r4, c7, c0, 0
    ldr r0, =mvfr0_name
    bl puts
    mov r0, r4
    bl hex32
    mrc p10, 7, r4, c6, c0, 0
    ldr r0, =mvfr1_name
    bl puts
    mov r0, r4
    bl hex32
    mrc p10, 7, r4, c8, c0, 0
    ldr r0, =fpexc_name
    bl puts
    mov r0, r4
    bl hex32
    ldr r0, =done
    bl puts
1: b 1b
putc:
    ldr r2, =0x20201000
2:  ldr r3, [r2, #0x18]
    tst r3, #0x20
    bne 2b
    str r0, [r2]
    bx lr
puts:
    push {r1, lr}
    mov r1, r0
3:  ldrb r0, [r1], #1
    cmp r0, #0
    beq 4f
    bl putc
    b 3b
4:  pop {r1, pc}
hex32:
    push {r4-r6, lr}
    mov r4, r0
    mov r5, #8
5:  mov r0, r4, lsr #28
    cmp r0, #10
    addlt r0, r0, #48
    addge r0, r0, #87
    bl putc
    mov r4, r4, lsl #4
    subs r5, r5, #1
    bne 5b
    mov r0, #13
    bl putc
    mov r0, #10
    bl putc
    pop {r4-r6, pc}
.section .rodata
id_mmfr3_name: .asciz "ID_MMFR3=0x"
id_isar5_name: .asciz "ID_ISAR5=0x"
dbgdidr_name: .asciz "DBGDIDR=0x"
pmnc_name: .asciz "PMNC=0x"
ccnt_name: .asciz "CCNT=0x"
pmn0_name: .asciz "PMN0=0x"
pmn1_name: .asciz "PMN1=0x"
fpsid_name: .asciz "FPSID=0x"
mvfr0_name: .asciz "MVFR0=0x"
mvfr1_name: .asciz "MVFR1=0x"
fpexc_name: .asciz "FPEXC=0x"
done: .asciz "EXTRA_PROBE_COMPLETE\r\n"
