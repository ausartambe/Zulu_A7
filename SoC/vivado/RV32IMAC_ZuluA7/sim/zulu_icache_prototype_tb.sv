`timescale 1ns / 1ps

module zulu_icache_prototype_tb;
    logic clk = 0, reset = 1, enable = 1, invalidate = 0;
    logic cpu_valid = 0, cpu_write = 0, cpu_execute = 1, allow_ready = 1, fail_read = 0;
    logic [31:0] cpu_address = 0, cpu_write_data = 0;
    logic [3:0] cpu_write_strobe = 0;
    wire cpu_ready, cpu_error, memory_valid, memory_write, cache_hit;
    wire [31:0] cpu_read_data, memory_address, memory_write_data;
    wire [3:0] memory_write_strobe;
    logic [31:0] memory [0:2047];
    wire memory_ready = memory_valid && allow_ready;
    wire memory_error = fail_read && memory_ready;
    wire [31:0] memory_read_data = memory[memory_address[12:2]];

    always #5 clk = ~clk;
    zulu_icache dut (
        .clk(clk), .reset(reset), .enable(enable), .invalidate(invalidate),
        .cpu_valid(cpu_valid), .cpu_write(cpu_write), .cpu_execute(cpu_execute),
        .cpu_address(cpu_address), .cpu_write_data(cpu_write_data),
        .cpu_write_strobe(cpu_write_strobe),
        .cpu_ready(cpu_ready), .cpu_error(cpu_error), .cpu_read_data(cpu_read_data),
        .memory_valid(memory_valid), .memory_write(memory_write),
        .memory_address(memory_address), .memory_write_data(memory_write_data),
        .memory_write_strobe(memory_write_strobe), .memory_ready(memory_ready),
        .memory_error(memory_error), .memory_read_data(memory_read_data),
        .cache_hit(cache_hit)
    );

    always @(posedge clk)
        if (memory_ready && memory_write && !memory_error)
            for (integer b = 0; b < 4; b++)
                if (memory_write_strobe[b])
                    memory[memory_address[12:2]][b*8 +: 8] <= memory_write_data[b*8 +: 8];

    task automatic access(input logic [31:0] address, input bit write,
                          input bit execute, input bit expected_hit,
                          input bit expected_error, input logic [31:0] expected_data);
        @(negedge clk);
        cpu_valid = 1; cpu_address = address; cpu_write = write; cpu_execute = execute;
        #1;
        if (!cpu_ready || cache_hit !== expected_hit || cpu_error !== expected_error ||
            (!write && !expected_error && cpu_read_data !== expected_data) ||
            memory_valid !== !expected_hit)
            $fatal(1, "Access %h: ready=%b hit=%b error=%b data=%h mem_valid=%b",
                   address, cpu_ready, cache_hit, cpu_error, cpu_read_data, memory_valid);
        @(negedge clk);
        cpu_valid = 0;
    endtask

    initial begin
        memory[0] = 32'h11223344;
        memory[1] = 32'h55667788;
        memory[1024] = 32'haabbccdd;
        repeat (2) @(negedge clk);
        reset = 0;
        access(32'h80000000, 0, 1, 0, 0, 32'h11223344);
        access(32'h80000000, 0, 1, 1, 0, 32'h11223344);
        access(32'h80000004, 0, 1, 0, 0, 32'h55667788);
        access(32'h80000004, 0, 1, 1, 0, 32'h55667788);
        access(32'h80000000, 0, 1, 1, 0, 32'h11223344);
        access(32'h80000000, 0, 0, 0, 0, 32'h11223344);
        enable = 0;
        access(32'h80000000, 0, 1, 0, 0, 32'h11223344);
        enable = 1;
        access(32'h10000000, 0, 1, 0, 0, 32'h11223344);
        cpu_write_data = 32'h00aa0000; cpu_write_strobe = 4'b0100;
        access(32'h80000000, 1, 0, 0, 0, 0);
        access(32'h80000004, 0, 1, 0, 0, 32'h55667788);
        access(32'h80000000, 0, 1, 0, 0, 32'h11aa3344);
        access(32'h80001000, 0, 1, 0, 0, 32'haabbccdd);
        access(32'h80000000, 0, 1, 0, 0, 32'h11aa3344);
        fail_read = 1;
        access(32'h80000008, 0, 1, 0, 1, 0);
        fail_read = 0;
        memory[2] = 32'h12345678;
        access(32'h80000008, 0, 1, 0, 0, 32'h12345678);
        access(32'h80000008, 0, 1, 1, 0, 32'h12345678);
        @(negedge clk);
        invalidate = 1;
        @(negedge clk);
        invalidate = 0;
        access(32'h80000008, 0, 1, 0, 0, 32'h12345678);

        @(negedge clk);
        cpu_valid = 1; cpu_address = 32'h8000000c; cpu_write = 0; cpu_execute = 1;
        allow_ready = 0;
        @(negedge clk);
        invalidate = 1;
        @(negedge clk);
        invalidate = 0; memory[3] = 32'h89abcdef; allow_ready = 1;
        #1;
        if (!cpu_ready || cache_hit || cpu_read_data !== 32'h89abcdef)
            $fatal(1, "Pending fetch did not complete as a miss");
        @(negedge clk);
        cpu_valid = 0;
        access(32'h8000000c, 0, 1, 0, 0, 32'h89abcdef);
        access(32'h8000000c, 0, 1, 1, 0, 32'h89abcdef);
        @(negedge clk);
        cpu_valid = 1; cpu_address = 32'h8000000c;
        invalidate = 1;
        #1;
        if (!cpu_ready || cache_hit)
            $fatal(1, "Invalidation must bypass a cached response");
        @(negedge clk);
        cpu_valid = 0; invalidate = 0;
        access(32'h8000000c, 0, 1, 0, 0, 32'h89abcdef);
        access(32'h8000000c, 0, 1, 1, 0, 32'h89abcdef);
        @(negedge clk);
        reset = 1;
        @(negedge clk);
        reset = 0;
        access(32'h8000000c, 0, 1, 0, 0, 32'h89abcdef);
        $display("PASS: fetch reuse, bypass, writes, conflicts, errors and invalidation");
        $finish;
    end
    initial begin
        #100000;
        $fatal(1, "Cache prototype unit test timeout");
    end
endmodule
