`timescale 1ns / 1ps

module rv32_linux_csr_tb;
    logic clk = 0, reset = 1, halt = 0;
    wire halted, valid, write;
    wire [31:0] address, write_data;
    wire [3:0] select;
    logic [4:0] reg_index = 0;
    wire [31:0] reg_data;
    logic [31:0] memory [0:63];

    always #5 clk = ~clk;
    rv32imac_core dut (
        .clk(clk), .reset(reset), .memory_valid(valid), .memory_write(write),
        .memory_address(address), .memory_write_data(write_data), .memory_write_strobe(select),
        .memory_ready(valid), .memory_read_data(memory[address[7:2]]), .memory_error(1'b0),
        .irq_software_m(1'b0), .irq_timer_m(1'b0), .irq_external_m(1'b0),
        .irq_software_s(1'b0), .irq_timer_s(1'b0), .irq_external_s(1'b0),
        .time_value(64'h1234567887654321),
        .debug_halt_request(halt), .debug_resume_request(1'b0), .debug_step_request(1'b0),
        .debug_halted(halted), .debug_program_counter(), .debug_register_index(reg_index),
        .debug_register_data(reg_data), .debug_register_write(1'b0), .debug_register_write_data(0)
    );
    task automatic check_register(input [4:0] index, input [31:0] expected);
        reg_index = index;
        #1;
        if (reg_data !== expected)
            $fatal(1, "x%0d expected %h got %h", index, expected, reg_data);
    endtask
    initial begin
        for (integer i = 0; i < 64; i = i + 1) memory[i] = 32'h00000013;
        memory[0] = 32'h22200093;
        memory[1] = 32'h34409073;
        memory[2] = 32'h34402173;
        memory[3] = 32'hc81021f3;
        memory[4] = 32'h30309073;
        memory[5] = 32'h14401073;
        memory[6] = 32'h34402273;
        memory[7] = 32'h34401073;
        memory[8] = 32'h344022f3;
        memory[9] = 32'h31009073;  // csrw mstatush,x1
        memory[10] = 32'h31002373; // csrr x6,mstatush
        memory[11] = 32'h3100f073; // csrci mstatush,1
        memory[12] = 32'h310023f3; // csrr x7,mstatush
        memory[13] = 32'h05500413; // addi x8,x0,0x55
        memory[14] = 32'h0000006f;
        repeat (3) @(negedge clk);
        reset = 0;
        repeat (300) @(negedge clk);
        halt = 1;
        wait (halted);
        check_register(2, 32'h00000222);
        check_register(3, 32'h12345678);
        check_register(4, 32'h00000220);
        check_register(5, 0);
        check_register(6, 0);
        check_register(7, 0);
        check_register(8, 32'h55);
        @(negedge clk); reset = 1; halt = 0;
        for (integer i = 0; i < 64; i = i + 1) memory[i] = 32'h00000013;
        memory[0] = 32'h0a000093;
        memory[1] = 32'h10509073;
        memory[2] = 32'h02000093;
        memory[3] = 32'h30309073;
        memory[4] = 32'h30409073;
        memory[5] = 32'h34409073;
        memory[6] = 32'h00700093;
        memory[7] = 32'h30609073;
        memory[8] = 32'h0c000093;
        memory[9] = 32'h34109073;
        memory[10] = 32'h000010b7;
        memory[11] = 32'h80208093;
        memory[12] = 32'h30009073;
        memory[13] = 32'h30200073;
        memory[40] = 32'h142025f3;
        memory[41] = 32'h10401073;
        memory[42] = 32'h10200073;
        memory[48] = 32'hc8102673;
        memory[49] = 32'h06600513;
        memory[50] = 32'h0000006f;
        repeat (3) @(negedge clk);
        reset = 0;
        repeat (500) @(negedge clk);
        halt = 1;
        wait (halted);
        check_register(10, 32'h66);
        check_register(11, 32'h80000005);
        check_register(12, 32'h12345678);
        $display("PASS: mstatush, supervisor pending bits, delegated timer trap and 64-bit time CSR");
        $finish;
    end
    initial begin
        #100000;
        $fatal(1, "Linux CSR test timeout");
    end
endmodule
