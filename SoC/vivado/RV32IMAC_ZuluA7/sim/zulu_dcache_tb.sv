`timescale 1ns / 1ps

module zulu_dcache_tb;
    logic clk = 0, reset = 1, enable = 1, allow_ready = 1, fail_access = 0;
    logic cpu_valid = 0, cpu_write = 0, cpu_execute = 0;
    logic [31:0] cpu_address = 0, cpu_write_data = 0;
    logic [3:0] cpu_write_strobe = 0;
    wire cpu_ready, cpu_error, memory_valid, memory_write, cache_hit;
    wire [31:0] cpu_read_data, memory_address, memory_write_data;
    wire [3:0] memory_write_strobe;
    logic [31:0] memory [0:4095];
    logic [31:0] expected, pattern;
    wire memory_ready = memory_valid && allow_ready;
    wire memory_error = memory_ready && fail_access;
    wire [31:0] memory_read_data = memory[memory_address[13:2]];

    always #5 clk = ~clk;
    zulu_dcache dut (
        .clk(clk), .reset(reset), .enable(enable),
        .cpu_valid(cpu_valid), .cpu_write(cpu_write), .cpu_execute(cpu_execute),
        .cpu_address(cpu_address), .cpu_write_data(cpu_write_data),
        .cpu_write_strobe(cpu_write_strobe), .cpu_ready(cpu_ready), .cpu_error(cpu_error),
        .cpu_read_data(cpu_read_data), .memory_valid(memory_valid),
        .memory_write(memory_write), .memory_address(memory_address),
        .memory_write_data(memory_write_data), .memory_write_strobe(memory_write_strobe),
        .memory_ready(memory_ready), .memory_error(memory_error),
        .memory_read_data(memory_read_data), .cache_hit(cache_hit)
    );

    always @(posedge clk)
        if (memory_ready && memory_write && !memory_error)
            for (integer b = 0; b < 4; b++)
                if (memory_write_strobe[b])
                    memory[memory_address[13:2]][8*b +: 8] <= memory_write_data[8*b +: 8];

    task automatic access(input logic [31:0] address, input bit write,
                          input bit execute, input bit hit, input bit error,
                          input logic [31:0] expected_data);
        @(negedge clk);
        cpu_valid = 1; cpu_address = address; cpu_write = write; cpu_execute = execute;
        #1;
        if (!cpu_ready || cache_hit !== hit || cpu_error !== error ||
            memory_valid !== !hit ||
            (!write && !error && cpu_read_data !== expected_data))
            $fatal(1, "Access %h: ready=%b hit=%b error=%b data=%h mem_valid=%b",
                   address, cpu_ready, cache_hit, cpu_error, cpu_read_data, memory_valid);
        @(posedge clk); #1;
        @(negedge clk); cpu_valid = 0;
    endtask

    initial begin
        memory[0] = 32'h11223344;
        memory[1] = 32'h55667788;
        memory[2] = 32'h12345678;
        memory[2048] = 32'haabbccdd;
        repeat (2) @(negedge clk);
        reset = 0;
        access(32'h80000000, 0, 0, 0, 0, 32'h11223344);
        access(32'h80000000, 0, 0, 1, 0, 32'h11223344);
        access(32'h80000004, 0, 0, 0, 0, 32'h55667788);
        access(32'h80000004, 0, 0, 1, 0, 32'h55667788);
        access(32'h80000000, 0, 1, 0, 0, 32'h11223344);
        access(32'h10000000, 0, 0, 0, 0, 32'h11223344);
        access(32'h10000000, 0, 0, 0, 0, 32'h11223344);

        expected = 32'h11223344;
        for (integer mask = 0; mask < 16; mask++) begin
            pattern = 32'ha1b2c3d4 ^ (mask * 32'h01010101);
            cpu_write_data = pattern;
            cpu_write_strobe = mask[3:0];
            access(32'h80000000, 1, 0, 0, 0, 0);
            for (integer b = 0; b < 4; b++)
                if (mask & (1 << b)) expected[8*b +: 8] = pattern[8*b +: 8];
            access(32'h80000000, 0, 0, 1, 0, expected);
            if (memory[0] !== expected) $fatal(1, "Write-through mask %h", mask[3:0]);
        end

        access(32'h80002000, 0, 0, 0, 0, 32'haabbccdd);
        access(32'h80002000, 0, 0, 1, 0, 32'haabbccdd);
        access(32'h80000000, 0, 0, 0, 0, expected);
        fail_access = 1;
        access(32'h80000008, 0, 0, 0, 1, 0);
        fail_access = 0;
        access(32'h80000008, 0, 0, 0, 0, 32'h12345678);
        access(32'h80000008, 0, 0, 1, 0, 32'h12345678);
        cpu_write_data = 32'hffffffff; cpu_write_strobe = 4'hf;
        fail_access = 1;
        access(32'h80000008, 1, 0, 0, 1, 0);
        fail_access = 0;
        access(32'h80000008, 0, 0, 0, 0, 32'h12345678);
        access(32'h80000008, 0, 0, 1, 0, 32'h12345678);

        enable = 0;
        access(32'h80000008, 0, 0, 0, 0, 32'h12345678);
        cpu_write_data = 32'h87654321; cpu_write_strobe = 4'hf;
        access(32'h80000008, 1, 0, 0, 0, 0);
        enable = 1;
        access(32'h80000008, 0, 0, 0, 0, 32'h87654321);
        access(32'h80000008, 0, 0, 1, 0, 32'h87654321);

        @(negedge clk);
        cpu_valid = 1; cpu_write = 0; cpu_address = 32'h8000000c; allow_ready = 0;
        repeat (3) begin
            #1;
            if (cpu_ready || !memory_valid || cache_hit) $fatal(1, "Miss did not wait");
            @(negedge clk);
        end
        memory[3] = 32'h89abcdef;
        allow_ready = 1;
        #1;
        if (!cpu_ready || cpu_read_data !== 32'h89abcdef) $fatal(1, "Delayed read failed");
        @(posedge clk); #1;
        @(negedge clk); cpu_valid = 0;
        access(32'h8000000c, 0, 0, 1, 0, 32'h89abcdef);
        @(negedge clk); reset = 1;
        @(negedge clk); reset = 0;
        access(32'h8000000c, 0, 0, 0, 0, 32'h89abcdef);
        $display("PASS: 8 KiB data cache hits, conflicts, masks, bypass, errors and reset");
        $finish;
    end
    initial begin
        #100000;
        $fatal(1, "Data-cache unit test timeout");
    end
endmodule
