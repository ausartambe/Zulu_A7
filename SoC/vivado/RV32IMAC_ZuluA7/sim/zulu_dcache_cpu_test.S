.section .text
.option norvc
.globl _start
_start:
    li s0, 0x80000400
    li t0, 0x11223344
    sw t0, 0(s0)
    lw t1, 0(s0)
    bne t1, t0, fail
    lw t1, 0(s0)
    bne t1, t0, fail

    li t0, 0xaa
    sb t0, 1(s0)
    li t0, 0xbbcc
    sh t0, 2(s0)
    lw t1, 0(s0)
    li t0, 0xbbccaa44
    bne t1, t0, fail

    li t0, 5
    sw t0, 0(s0)
    lr.w t1, (s0)
    addi t1, t1, 1
    sc.w t2, t1, (s0)
    bnez t2, fail
    lw t1, 0(s0)
    li t0, 6
    bne t1, t0, fail
    li t0, 4
    amoadd.w t2, t0, (s0)
    li t0, 6
    bne t2, t0, fail
    lw t1, 0(s0)
    li t0, 10
    bne t1, t0, fail

    li s1, 0x80000200
    jalr ra, 0(s1)
    li t0, 1
    bne a0, t0, fail
    jalr ra, 0(s1)
    bne a0, t0, fail
    li t0, 0x00200513
    sw t0, 0(s1)
    fence.i
    jalr ra, 0(s1)
    li t0, 2
    bne a0, t0, fail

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
    addi a0, zero, 1
    ret
