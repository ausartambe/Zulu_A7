`timescale 1ns / 1ps

module zulu_uart_16550_tb;
    logic clk = 0, reset = 1, valid = 0, write = 0, rx = 1;
    logic [2:0] address = 0;
    logic [31:0] write_data = 0;
    wire ack, err, tx, irq, busy;
    wire [31:0] read_data;

    always #5 clk = ~clk;
    zulu_uart_16550 #(.DEFAULT_DIVISOR(16'd27)) dut (
        .clk(clk), .reset(reset), .valid(valid), .write(write), .address(address),
        .write_data(write_data), .select(4'hf), .ack(ack), .err(err),
        .read_data(read_data), .rx(rx), .tx(tx), .irq(irq), .tx_full_or_busy(busy)
    );
    task automatic store(input [2:0] reg_address, input [7:0] data);
        @(negedge clk);
        valid = 1; write = 1; address = reg_address; write_data = data;
        #1; if (!ack || err) $fatal(1, "UART write error at %0d", reg_address);
        @(negedge clk); valid = 0; write = 0;
    endtask
    task automatic load(input [2:0] reg_address, input [7:0] data, input [7:0] mask);
        @(negedge clk);
        valid = 1; write = 0; address = reg_address;
        #1; if (!ack || err || (read_data[7:0] & mask) !== data)
            $fatal(1, "UART read %0d: got %02h expected %02h mask %02h",
                   reg_address, read_data[7:0], data, mask);
        @(negedge clk); valid = 0;
    endtask
    task automatic send_byte(input [7:0] data);
        @(negedge clk); rx = 0;
        repeat (16) @(negedge clk);
        for (integer i = 0; i < 8; i = i + 1) begin
            rx = data[i]; repeat (16) @(negedge clk);
        end
        rx = 1; repeat (20) @(negedge clk);
    endtask
    task automatic check_transmit(input [7:0] data);
        @(negedge tx);
        repeat (8) @(negedge clk);
        if (tx !== 0) $fatal(1, "UART start bit missing");
        for (integer i = 0; i < 8; i = i + 1) begin
            repeat (16) @(negedge clk);
            if (tx !== data[i]) $fatal(1, "UART TX bit %0d incorrect", i);
        end
        repeat (16) @(negedge clk);
        if (tx !== 1) $fatal(1, "UART stop bit missing");
    endtask

    initial begin
        repeat (3) @(negedge clk);
        reset = 0;
        store(3, 8'h83);
        load(0, 27, 8'hff);
        load(1, 0, 8'hff);
        store(0, 1);
        store(1, 0);
        load(0, 1, 8'hff);
        store(3, 8'h03);
        store(2, 8'h07);
        store(1, 8'h03);
        if (!irq) $fatal(1, "UART THRE interrupt missing");
        load(2, 8'hc2, 8'hcf);
        if (irq) $fatal(1, "UART IIR read did not clear THRE");
        fork
            store(0, 8'ha5);
            check_transmit(8'ha5);
        join
        wait (!busy);
        load(5, 8'h60, 8'h60);
        load(2, 8'hc2, 8'hcf);
        send_byte(8'h3c);
        if (!irq) $fatal(1, "UART receive interrupt missing");
        load(2, 8'hc4, 8'hcf);
        load(5, 8'h01, 8'h01);
        load(0, 8'h3c, 8'hff);
        if (irq) $fatal(1, "UART receive interrupt did not clear");
        $display("PASS: UART divisor, FIFO, TX/RX and interrupts");
        $finish;
    end
    initial begin
        #100000;
        $fatal(1, "UART test timeout");
    end
endmodule
