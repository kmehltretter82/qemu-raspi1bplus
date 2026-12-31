.syntax unified
.cpu arm1176jzf-s
.arm
.section .text
.global _start
_start:
    ldr sp, =0x8000
    mrc p15, 0, r4, c0, c0, 0
    ldr r0, =midr_name
    bl puts
    mov r0, r4
    bl hex32
    mrc p15, 0, r4, c0, c0, 1
    ldr r0, =ctr_name
    bl puts
    mov r0, r4
    bl hex32
    mrc p15, 0, r4, c0, c0, 2
    ldr r0, =tcmtr_name
    bl puts
    mov r0, r4
    bl hex32
    mrc p15, 0, r4, c0, c0, 3
    ldr r0, =tlbtr_name
    bl puts
    mov r0, r4
    bl hex32
    mrc p15, 0, r4, c0, c1, 0
    ldr r0, =id_pfr0_name
    bl puts
    mov r0, r4
    bl hex32
    mrc p15, 0, r4, c0, c1, 1
    ldr r0, =id_pfr1_name
    bl puts
    mov r0, r4
    bl hex32
    mrc p15, 0, r4, c0, c1, 2
    ldr r0, =id_dfr0_name
    bl puts
    mov r0, r4
    bl hex32
    mrc p15, 0, r4, c0, c1, 3
    ldr r0, =id_afr0_name
    bl puts
    mov r0, r4
    bl hex32
    mrc p15, 0, r4, c0, c1, 4
    ldr r0, =id_mmfr0_name
    bl puts
    mov r0, r4
    bl hex32
    mrc p15, 0, r4, c0, c1, 5
    ldr r0, =id_mmfr1_name
    bl puts
    mov r0, r4
    bl hex32
    mrc p15, 0, r4, c0, c1, 6
    ldr r0, =id_mmfr2_name
    bl puts
    mov r0, r4
    bl hex32
    mrc p15, 0, r4, c0, c1, 7
    ldr r0, =id_mmfr3_name
    bl puts
    mov r0, r4
    bl hex32
    mrc p15, 0, r4, c0, c2, 0
    ldr r0, =id_isar0_name
    bl puts
    mov r0, r4
    bl hex32
    mrc p15, 0, r4, c0, c2, 1
    ldr r0, =id_isar1_name
    bl puts
    mov r0, r4
    bl hex32
    mrc p15, 0, r4, c0, c2, 2
    ldr r0, =id_isar2_name
    bl puts
    mov r0, r4
    bl hex32
    mrc p15, 0, r4, c0, c2, 3
    ldr r0, =id_isar3_name
    bl puts
    mov r0, r4
    bl hex32
    mrc p15, 0, r4, c0, c2, 4
    ldr r0, =id_isar4_name
    bl puts
    mov r0, r4
    bl hex32
    mrc p15, 0, r4, c0, c2, 5
    ldr r0, =id_isar5_name
    bl puts
    mov r0, r4
    bl hex32
    mrc p15, 0, r4, c1, c0, 0
    ldr r0, =sctlr_name
    bl puts
    mov r0, r4
    bl hex32
    mrc p15, 0, r4, c1, c0, 1
    ldr r0, =actlr_name
    bl puts
    mov r0, r4
    bl hex32
    mrc p15, 0, r4, c1, c0, 2
    ldr r0, =cpacr_name
    bl puts
    mov r0, r4
    bl hex32
    ldr r0, =done
    bl puts
1:  b 1b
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
midr_name: .asciz "MIDR=0x"
ctr_name: .asciz "CTR=0x"
tcmtr_name: .asciz "TCMTR=0x"
tlbtr_name: .asciz "TLBTR=0x"
id_pfr0_name: .asciz "ID_PFR0=0x"
id_pfr1_name: .asciz "ID_PFR1=0x"
id_dfr0_name: .asciz "ID_DFR0=0x"
id_afr0_name: .asciz "ID_AFR0=0x"
id_mmfr0_name: .asciz "ID_MMFR0=0x"
id_mmfr1_name: .asciz "ID_MMFR1=0x"
id_mmfr2_name: .asciz "ID_MMFR2=0x"
id_mmfr3_name: .asciz "ID_MMFR3=0x"
id_isar0_name: .asciz "ID_ISAR0=0x"
id_isar1_name: .asciz "ID_ISAR1=0x"
id_isar2_name: .asciz "ID_ISAR2=0x"
id_isar3_name: .asciz "ID_ISAR3=0x"
id_isar4_name: .asciz "ID_ISAR4=0x"
id_isar5_name: .asciz "ID_ISAR5=0x"
sctlr_name: .asciz "SCTLR=0x"
actlr_name: .asciz "ACTLR=0x"
cpacr_name: .asciz "CPACR=0x"
done: .asciz "PROBE_COMPLETE\r\n"
