.section .text
.option norvc
.globl _start
_start:
    bnez a0, fail
    bnez a1, fail
    li t0, 0x80000700
    lw t1, 0(t0)
    bnez t1, fail
    li t0, 0x80000800
    lw t1, 0(t0)
    li t2, 0x1234abcd
    bne t1, t2, fail
    lw t1, 0(t0)
    bne t1, t2, fail
    li t2, 0x76543210
    sw t2, 0(t0)
    lw t1, 0(t0)
    bne t1, t2, fail
    li s0, 0x80000100
    jalr ra, 0(s0)
    li t1, 1
    bne a0, t1, fail
    jalr ra, 0(s0)
    bne a0, t1, fail
    li t1, 0x00200513
    sw t1, 0(s0)
    fence.i
    jalr ra, 0(s0)
    li t1, 2
    bne a0, t1, fail
    li t0, 0xf0000000
    li t1, 7
    sw t1, 0(t0)
1:  j 1b
fail:
    li t0, 0xf0000000
    li t1, 1
    sw t1, 0(t0)
2:  j 2b

.org 256
    addi a0, zero, 1
    ret
.org 2048
.word 0x1234abcd
