`timescale 1ns / 1ps

module zulu_icache_mmu_tb;
    logic clk = 0, reset = 1, flush = 0;
    logic request_valid = 0, request_execute = 0, request_write = 0;
    logic [31:0] virtual_address = 0, satp = 0;
    logic [1:0] privilege = 2'b11;
    logic executable = 0;
    wire request_ready, response_valid, response_page_fault, response_access_fault;
    wire [31:0] response_read_data;
    wire physical_valid, physical_write, physical_execute, physical_ready, physical_error;
    wire [31:0] physical_address, physical_write_data, physical_read_data;
    wire [3:0] physical_write_strobe;
    wire memory_valid, memory_write, cache_hit;
    wire [31:0] memory_address, memory_write_data;
    wire [3:0] memory_write_strobe;
    logic [31:0] memory_read_data;
    integer hits = 0, walks = 0;

    always #5 clk = ~clk;
    always_comb begin
        case (memory_address)
            32'h80001004: memory_read_data = 32'h20000801;
            32'h8000200c: memory_read_data = executable ? 32'h20000c4b : 32'h20000c43;
            32'h80003044: memory_read_data = 32'h12345678;
            default: memory_read_data = 32'hdeadbeef;
        endcase
    end
    always @(posedge clk) if (!reset && physical_valid) begin
        if (cache_hit) hits <= hits + 1;
        if (physical_address == 32'h80001004 || physical_address == 32'h8000200c) begin
            if (physical_execute || cache_hit || !memory_valid)
                $fatal(1, "Page-table walk did not bypass the instruction cache");
            walks <= walks + 1;
        end
    end

    sv32_mmu mmu (
        .clk(clk), .reset(reset), .flush(flush),
        .request_valid(request_valid), .request_ready(request_ready),
        .virtual_address(virtual_address), .request_write(request_write),
        .request_execute(request_execute), .request_write_data(32'd0),
        .request_write_strobe(4'd0), .privilege(privilege), .sum(1'b0), .mxr(1'b0),
        .satp(satp), .response_valid(response_valid), .response_read_data(response_read_data),
        .response_page_fault(response_page_fault), .response_access_fault(response_access_fault),
        .physical_valid(physical_valid), .physical_write(physical_write),
        .physical_execute(physical_execute), .physical_address(physical_address),
        .physical_write_data(physical_write_data), .physical_write_strobe(physical_write_strobe),
        .physical_ready(physical_ready), .physical_read_data(physical_read_data),
        .physical_error(physical_error)
    );
    zulu_icache cache (
        .clk(clk), .reset(reset), .enable(1'b1), .invalidate(1'b0),
        .cpu_valid(physical_valid), .cpu_write(physical_write),
        .cpu_execute(physical_execute), .cpu_address(physical_address),
        .cpu_write_data(physical_write_data), .cpu_write_strobe(physical_write_strobe),
        .cpu_ready(physical_ready), .cpu_error(physical_error), .cpu_read_data(physical_read_data),
        .memory_valid(memory_valid), .memory_write(memory_write),
        .memory_address(memory_address), .memory_write_data(memory_write_data),
        .memory_write_strobe(memory_write_strobe), .memory_ready(memory_valid),
        .memory_error(1'b0), .memory_read_data(memory_read_data), .cache_hit(cache_hit)
    );

    task automatic access(input logic [31:0] address, input bit execute,
                          input bit expect_fault);
        @(negedge clk);
        virtual_address = address;
        request_execute = execute;
        request_valid = 1;
        while (!request_ready) @(negedge clk);
        @(negedge clk);
        request_valid = 0;
        while (!response_valid) @(negedge clk);
        if (response_page_fault !== expect_fault || response_access_fault ||
            (!expect_fault && response_read_data !== 32'h12345678))
            $fatal(1, "Unexpected MMU response: fault=%b access=%b data=%h",
                   response_page_fault, response_access_fault, response_read_data);
        @(negedge clk);
    endtask

    initial begin
        repeat (2) @(negedge clk);
        reset = 0;
        access(32'h80003044, 1, 0);
        access(32'h80003044, 1, 0);
        if (hits != 1) $fatal(1, "Expected cached physical instruction");

        privilege = 2'b01;
        satp = 32'h80080001;
        access(32'h00403044, 1, 1);
        if (hits != 1 || walks != 2)
            $fatal(1, "Non-executable mapping bypassed permissions");

        executable = 1;
        access(32'h00403044, 1, 0);
        if (hits != 2 || walks != 4)
            $fatal(1, "Executable translation did not use the physical cache");

        @(negedge clk);
        flush = 1;
        @(negedge clk);
        flush = 0;
        executable = 0;
        access(32'h00403044, 1, 1);
        if (hits != 2 || walks != 6)
            $fatal(1, "Cached instruction bypassed changed permissions");
        access(32'h00403044, 0, 0);
        if (hits != 2) $fatal(1, "Data read used the instruction cache");
        $display("PASS: cached fetches obey Sv32 permissions and page walks bypass the cache");
        $finish;
    end
    initial begin
        #100000;
        $fatal(1, "MMU/cache test timed out");
    end
endmodule
