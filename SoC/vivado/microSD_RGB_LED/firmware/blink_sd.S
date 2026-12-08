.section .text
.globl _start
.equ GPIO, 0xf0000000
.equ MILLIS, 0xf0000020
.equ UART_DATA, 0xf0000200
.equ UART_STATUS, 0xf0000204

_start:
    li s0, GPIO
    la a1, msg_start
    jal ra, uart_puts
loop:
    la a1, msg_before_blue
    jal ra, uart_puts
    li a0, 4                 # Blue: LD0_B
    jal ra, set_color
    la a1, msg_after_blue
    jal ra, uart_puts
    jal ra, delay_one_second
    la a1, msg_before_red
    jal ra, uart_puts
    li a0, 1                 # Red: LD0_R
    jal ra, set_color
    la a1, msg_after_red
    jal ra, uart_puts
    jal ra, delay_one_second
    la a1, msg_before_green
    jal ra, uart_puts
    li a0, 2                 # Green: LD0_G
    jal ra, set_color
    la a1, msg_after_green
    jal ra, uart_puts
    jal ra, delay_one_second
    j loop

set_color:
    sw a0, 0(s0)
    ret

delay_one_second:
    lw t0, 32(s0)
    li t1, 1000
wait_one_second:
    lw t2, 32(s0)
    sub t2, t2, t0
    bltu t2, t1, wait_one_second
    ret

uart_putc:
    li t0, UART_STATUS
wait_uart_ready:
    lw t1, 0(t0)
    andi t1, t1, 2
    bnez t1, wait_uart_ready
    li t0, UART_DATA
    sb a0, 0(t0)
    ret

uart_puts:
    mv t6, ra
next_uart_char:
    lbu a0, 0(a1)
    beqz a0, done_uart_puts
    jal ra, uart_putc
    addi a1, a1, 1
    j next_uart_char
done_uart_puts:
    mv ra, t6
    ret

.section .rodata
msg_start:
    .asciz "\r\nBOOT.BIN started\r\n"
msg_before_blue:
    .asciz "Setting RGB LED blue\r\n"
msg_after_blue:
    .asciz "RGB LED is blue\r\n"
msg_before_red:
    .asciz "Setting RGB LED red\r\n"
msg_after_red:
    .asciz "RGB LED is red\r\n"
msg_before_green:
    .asciz "Setting RGB LED green\r\n"
msg_after_green:
    .asciz "RGB LED is green\r\n"