`timescale 1ns / 1ps

module zulu_dcache_cpu_tb;
    logic clk = 0, capture_clk = 0, reset = 1, dcache_enabled;
    wire wb_cyc, wb_stb, wb_we, wb_execute, fence_i;
    wire [31:0] wb_adr, wb_dat_w, wb_dat_r;
    wire [3:0] wb_sel;
    wire wb_ack, wb_err;
    wire cache_ready, cache_error, icache_hit, dcache_hit;
    wire [31:0] cache_data;
    wire ic_memory_valid, ic_memory_write, ic_memory_ready, ic_memory_error;
    wire [31:0] ic_memory_address, ic_memory_write_data, ic_memory_read_data;
    wire [3:0] ic_memory_write_strobe;
    wire memory_valid, memory_write, memory_ack, memory_err;
    wire [31:0] memory_address, memory_write_data, memory_data;
    wire [3:0] memory_write_strobe;
    wire init_done, sdram_cke, sdram_cs_n, sdram_ras_n, sdram_cas_n, sdram_we_n;
    wire [1:0] sdram_ba, sdram_dqm;
    wire [12:0] sdram_addr;
    tri [15:0] sdram_dq;
    wire [31:0] refreshes;
    wire selected = wb_adr[31:26] == 6'b100000;
    wire gpio = wb_adr == 32'hf0000000;
    logic [63:0] cycles = 0, data_hits = 0, data_misses = 0, fetch_hits = 0;
    logic [63:0] memory_reads = 0, memory_writes = 0;
    reg [7:0] image [0:4095];
    reg [2047:0] image_path;
    integer fd, count;

    always #10 clk = ~clk;
    initial begin #5; forever #10 capture_clk = ~capture_clk; end
    assign wb_ack = wb_cyc && wb_stb && (selected ? (cache_ready && !cache_error) : gpio);
    assign wb_err = wb_cyc && wb_stb && (selected ? (cache_ready && cache_error) : !gpio);
    assign wb_dat_r = selected ? cache_data : 32'd0;

    rv32imac_wb #(.RESET_VECTOR(32'h80000000)) cpu (
        .clk(clk), .reset(reset), .wb_cyc(wb_cyc), .wb_stb(wb_stb),
        .wb_we(wb_we), .wb_execute(wb_execute), .instruction_cache_invalidate(fence_i),
        .wb_adr(wb_adr), .wb_dat_w(wb_dat_w), .wb_sel(wb_sel),
        .wb_ack(wb_ack), .wb_err(wb_err), .wb_dat_r(wb_dat_r),
        .irq_software_m(1'b0), .irq_timer_m(1'b0), .irq_external_m(1'b0),
        .irq_software_s(1'b0), .irq_timer_s(1'b0), .irq_external_s(1'b0),
        .time_value(64'd0), .debug_halt_request(1'b0), .debug_resume_request(1'b0),
        .debug_step_request(1'b0), .debug_halted(), .debug_program_counter(),
        .debug_register_index(5'd0), .debug_register_data(), .debug_register_write(1'b0),
        .debug_register_write_data(32'd0)
    );
    zulu_icache icache (
        .clk(clk), .reset(reset), .enable(1'b1), .invalidate(fence_i),
        .cpu_valid(wb_cyc && wb_stb && selected), .cpu_write(wb_we),
        .cpu_execute(wb_execute), .cpu_address(wb_adr), .cpu_write_data(wb_dat_w),
        .cpu_write_strobe(wb_sel), .cpu_ready(cache_ready), .cpu_error(cache_error),
        .cpu_read_data(cache_data), .memory_valid(ic_memory_valid),
        .memory_write(ic_memory_write), .memory_address(ic_memory_address),
        .memory_write_data(ic_memory_write_data), .memory_write_strobe(ic_memory_write_strobe),
        .memory_ready(ic_memory_ready), .memory_error(ic_memory_error),
        .memory_read_data(ic_memory_read_data), .cache_hit(icache_hit)
    );
    zulu_dcache dcache (
        .clk(clk), .reset(reset), .enable(dcache_enabled),
        .cpu_valid(ic_memory_valid), .cpu_write(ic_memory_write), .cpu_execute(wb_execute),
        .cpu_address(ic_memory_address), .cpu_write_data(ic_memory_write_data),
        .cpu_write_strobe(ic_memory_write_strobe), .cpu_ready(ic_memory_ready),
        .cpu_error(ic_memory_error), .cpu_read_data(ic_memory_read_data),
        .memory_valid(memory_valid), .memory_write(memory_write), .memory_address(memory_address),
        .memory_write_data(memory_write_data), .memory_write_strobe(memory_write_strobe),
        .memory_ready(memory_ack || memory_err), .memory_error(memory_err),
        .memory_read_data(memory_data), .cache_hit(dcache_hit)
    );
    zulu_sdram_controller #(.CLOCK_FREQUENCY_HZ(50_000_000), .POWERUP_DELAY_CYCLES(8)) sdram (
        .clk(clk), .capture_clk(capture_clk), .reset(reset),
        .wb_cyc(memory_valid), .wb_stb(memory_valid), .wb_we(memory_write),
        .wb_adr(memory_address), .wb_dat_w(memory_write_data), .wb_sel(memory_write_strobe),
        .wb_ack(memory_ack), .wb_err(memory_err), .wb_dat_r(memory_data), .init_done(init_done),
        .sdram_cke(sdram_cke), .sdram_cs_n(sdram_cs_n), .sdram_ras_n(sdram_ras_n),
        .sdram_cas_n(sdram_cas_n), .sdram_we_n(sdram_we_n), .sdram_ba(sdram_ba),
        .sdram_dqm(sdram_dqm), .sdram_addr(sdram_addr), .sdram_dq(sdram_dq)
    );
    zulu_sdram_model #(.CLOCK_PERIOD_NS(20.0), .MAX_REFRESH_CYCLES(390)) model (
        .clk(~clk), .cke(sdram_cke), .cs_n(sdram_cs_n), .ras_n(sdram_ras_n),
        .cas_n(sdram_cas_n), .we_n(sdram_we_n), .ba(sdram_ba), .dqm(sdram_dqm),
        .addr(sdram_addr), .dq(sdram_dq), .init_done(init_done), .refreshes(refreshes)
    );

    always @(posedge clk) if (!reset) begin
        cycles <= cycles + 1;
        if (icache_hit && cache_ready) fetch_hits <= fetch_hits + 1;
        if (ic_memory_valid && ic_memory_ready && !ic_memory_write && !wb_execute) begin
            if (dcache_hit) data_hits <= data_hits + 1;
            else data_misses <= data_misses + 1;
        end
        if (memory_valid && memory_ack) begin
            if (memory_write) memory_writes <= memory_writes + 1;
            else memory_reads <= memory_reads + 1;
        end
        if (wb_cyc && wb_stb && wb_we && gpio) begin
            if (wb_dat_w != 7 || fetch_hits == 0 || data_misses == 0 ||
                (dcache_enabled && data_hits == 0) || (!dcache_enabled && data_hits != 0))
                $fatal(1, "CPU/cache test failed: result=%h pc=%h hits=%0d misses=%0d",
                       wb_dat_w, cpu.core.pc, data_hits, data_misses);
            $display("DCACHE_CPU enabled=%b cycles=%0d retired=%0d data_hits=%0d data_misses=%0d memory_reads=%0d memory_writes=%0d",
                     dcache_enabled, cycles, cpu.core.instret_counter, data_hits, data_misses,
                     memory_reads, memory_writes);
            $display("PASS: real CPU, SDRAM model, partial stores, LR/SC, AMO and FENCE.I");
            $finish;
        end
    end

    initial begin
        dcache_enabled = $test$plusargs("dcache");
        if (!$value$plusargs("image=%s", image_path)) $fatal(1, "Missing +image");
        fd = $fopen(image_path, "rb");
        if (!fd) $fatal(1, "Cannot open CPU test image");
        count = $fread(image, fd);
        $fclose(fd);
        if (count < 520 || count > 4096) $fatal(1, "Invalid CPU test image size %0d", count);
        #1;
        for (integer i = 0; i < count; i++)
            if (i % 2) model.memory[i / 2][15:8] = image[i];
            else model.memory[i / 2][7:0] = image[i];
        repeat (12) @(negedge clk);
        reset = 0;
    end
    initial begin
        #10000000;
        $fatal(1, "CPU/data-cache test timed out: pc=%h", cpu.core.pc);
    end
endmodule
