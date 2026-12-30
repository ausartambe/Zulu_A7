`timescale 1ns / 1ps

module zulu_dcache_mmu_tb;
    logic clk = 0, reset = 1, flush = 0, fence_i = 0;
    logic request_valid = 0, request_execute = 0, request_write = 0;
    logic [31:0] virtual_address = 0, request_write_data = 0, satp = 0;
    logic [1:0] privilege = 2'b11;
    wire request_ready, response_valid, response_page_fault, response_access_fault;
    wire [31:0] response_read_data;
    wire physical_valid, physical_write, physical_execute, physical_ready, physical_error;
    wire [31:0] physical_address, physical_write_data, physical_read_data;
    wire [3:0] physical_write_strobe;
    wire ic_memory_valid, ic_memory_write, ic_memory_ready, ic_memory_error, ic_hit;
    wire [31:0] ic_memory_address, ic_memory_write_data, ic_memory_read_data;
    wire [3:0] ic_memory_write_strobe;
    wire memory_valid, memory_write, dcache_hit;
    wire [31:0] memory_address, memory_write_data;
    wire [3:0] memory_write_strobe;
    logic [31:0] memory [0:8191];
    integer walk_hits = 0, mmio_reads = 0;
    wire [31:0] memory_read_data = memory[memory_address[14:2]];

    always #5 clk = ~clk;
    always @(posedge clk) begin
        if (memory_valid && memory_write)
            for (integer b = 0; b < 4; b++)
                if (memory_write_strobe[b])
                    memory[memory_address[14:2]][8*b +: 8] <= memory_write_data[8*b +: 8];
        if (!reset && physical_valid && dcache_hit &&
            (mmu.state == 3'd2 || mmu.state == 3'd3))
            walk_hits <= walk_hits + 1;
        if (!reset && memory_valid && memory_address == 32'h10000000 && !memory_write)
            mmio_reads <= mmio_reads + 1;
    end

    sv32_mmu mmu (
        .clk(clk), .reset(reset), .flush(flush),
        .request_valid(request_valid), .request_ready(request_ready),
        .virtual_address(virtual_address), .request_write(request_write),
        .request_execute(request_execute), .request_write_data(request_write_data),
        .request_write_strobe(request_write ? 4'hf : 4'h0),
        .privilege(privilege), .sum(1'b0), .mxr(1'b0), .satp(satp),
        .response_valid(response_valid), .response_read_data(response_read_data),
        .response_page_fault(response_page_fault), .response_access_fault(response_access_fault),
        .physical_valid(physical_valid), .physical_write(physical_write),
        .physical_execute(physical_execute), .physical_address(physical_address),
        .physical_write_data(physical_write_data), .physical_write_strobe(physical_write_strobe),
        .physical_ready(physical_ready), .physical_read_data(physical_read_data),
        .physical_error(physical_error)
    );
    zulu_icache icache (
        .clk(clk), .reset(reset), .enable(1'b1), .invalidate(fence_i),
        .cpu_valid(physical_valid), .cpu_write(physical_write), .cpu_execute(physical_execute),
        .cpu_address(physical_address), .cpu_write_data(physical_write_data),
        .cpu_write_strobe(physical_write_strobe), .cpu_ready(physical_ready),
        .cpu_error(physical_error), .cpu_read_data(physical_read_data),
        .memory_valid(ic_memory_valid), .memory_write(ic_memory_write),
        .memory_address(ic_memory_address), .memory_write_data(ic_memory_write_data),
        .memory_write_strobe(ic_memory_write_strobe), .memory_ready(ic_memory_ready),
        .memory_error(ic_memory_error), .memory_read_data(ic_memory_read_data),
        .cache_hit(ic_hit)
    );
    zulu_dcache dcache (
        .clk(clk), .reset(reset), .enable(1'b1),
        .cpu_valid(ic_memory_valid), .cpu_write(ic_memory_write), .cpu_execute(physical_execute),
        .cpu_address(ic_memory_address), .cpu_write_data(ic_memory_write_data),
        .cpu_write_strobe(ic_memory_write_strobe), .cpu_ready(ic_memory_ready),
        .cpu_error(ic_memory_error), .cpu_read_data(ic_memory_read_data),
        .memory_valid(memory_valid), .memory_write(memory_write),
        .memory_address(memory_address), .memory_write_data(memory_write_data),
        .memory_write_strobe(memory_write_strobe), .memory_ready(memory_valid),
        .memory_error(1'b0), .memory_read_data(memory_read_data), .cache_hit(dcache_hit)
    );

    task automatic access(input logic [31:0] address, input bit write, input bit execute,
                          input logic [31:0] data, input bit fault, input logic [31:0] expected);
        @(negedge clk);
        virtual_address = address; request_write = write; request_execute = execute;
        request_write_data = data; request_valid = 1;
        while (!request_ready) @(negedge clk);
        @(negedge clk); request_valid = 0;
        while (!response_valid) @(negedge clk);
        if (response_page_fault !== fault || response_access_fault ||
            (!write && !fault && response_read_data !== expected))
            $fatal(1, "MMU access %h: fault=%b access=%b data=%h",
                   address, response_page_fault, response_access_fault, response_read_data);
        @(negedge clk);
    endtask

    task automatic flush_tlb;
        @(negedge clk); flush = 1;
        @(negedge clk); flush = 0;
    endtask

    initial begin
        memory[32'h1004 >> 2] = 32'h20000801;
        memory[32'h200c >> 2] = 32'h20000c07;
        memory[32'h3044 >> 2] = 32'h12345678;
        memory[32'h4044 >> 2] = 32'h87654321;
        memory[0] = 32'hdeadbeef;
        repeat (2) @(negedge clk);
        reset = 0;
        privilege = 2'b01; satp = 32'h80080001;
        access(32'h00403044, 0, 1, 0, 1, 0);
        access(32'h00403044, 0, 0, 0, 0, 32'h12345678);
        privilege = 2'b11;
        access(32'h8000200c, 0, 0, 0, 0, 32'h20000c47);
        access(32'h8000200c, 1, 0, 32'h2000104b, 0, 0);
        flush_tlb();
        privilege = 2'b01;
        access(32'h00403044, 0, 1, 0, 0, 32'h87654321);
        access(32'h00403044, 1, 0, 32'h11111111, 1, 0);
        privilege = 2'b11;
        access(32'h8000200c, 1, 0, 32'h2000100f, 0, 0);
        flush_tlb();
        privilege = 2'b01;
        access(32'h00403044, 1, 0, 32'hcafebabe, 0, 0);
        privilege = 2'b11;
        access(32'h8000200c, 0, 0, 0, 0, 32'h200010cf);
        access(32'h80004044, 0, 0, 0, 0, 32'hcafebabe);
        access(32'h80004044, 0, 1, 0, 0, 32'hcafebabe);
        access(32'h80004044, 1, 0, 32'h55aa55aa, 0, 0);
        access(32'h80004044, 0, 1, 0, 0, 32'h55aa55aa);
        @(negedge clk); fence_i = 1;
        @(negedge clk); fence_i = 0;
        access(32'h80004044, 0, 1, 0, 0, 32'h55aa55aa);
        access(32'h10000000, 0, 0, 0, 0, 32'hdeadbeef);
        access(32'h10000000, 0, 0, 0, 0, 32'hdeadbeef);
        if (walk_hits == 0 || mmio_reads != 2)
            $fatal(1, "Missing cached page walks or MMIO bypass: %0d %0d", walk_hits, mmio_reads);
        $display("PASS: Sv32 permissions, PTE writes, cached walks, instruction coherence and MMIO bypass");
        $finish;
    end
    initial begin
        #200000;
        $fatal(1, "MMU/data-cache test timed out");
    end
endmodule
