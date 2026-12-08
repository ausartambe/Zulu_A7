.section .text
.globl _start
_start:
    bnez a0, fail
    bnez a1, fail
    li t0, 0x80000200
    lw t1, 0(t0)
    li t2, 0x1234abcd
    bne t1, t2, fail
    li t0, 0xf0000000
    li t1, 7
    sw t1, 0(t0)
1:  j 1b
fail:
    li t0, 0xf0000000
    li t1, 1
    sw t1, 0(t0)
2:  j 2b
.org 512
.word 0x1234abcd
