`timescale 1ns / 1ps

module zulu_icache_trace_fixture_tb;
    logic clk = 0, capture_clk = 0, reset = 1, collecting = 0, completed = 0;
    logic cache_enabled, memory_waiting = 0;
    integer memory_delay = 0;
    logic [7:0] memory [0:4194303];
    logic [63:0] active_cycles = 0, fetch_hits = 0, fetch_misses = 0;
    logic [63:0] memory_reads = 0, memory_writes = 0, instret_start = 0, retired = 0;
`ifdef DCACHE_TEST
    logic data_cache_enabled;
    logic [63:0] data_hits = 0, data_misses = 0;
`endif
    wire [2:0] led;
    wire cpu_valid = dut.bus_active && dut.sdram_selected;
    wire cpu_execute = dut.cpu.core.mmu.state == 3'd1 && dut.cpu.core.mmu.saved_execute;
    wire fence_i = !dut.cpu.core.debug_halted && dut.cpu.core.state == 5'd4 &&
                   dut.cpu.core.instruction[6:0] == 7'b0001111 &&
                   dut.cpu.core.instruction[14:12] == 3'b001;
    wire cpu_ready, cpu_error, memory_valid, memory_write, cache_hit;
    wire [31:0] cpu_read_data, memory_address, memory_write_data;
    wire [3:0] memory_write_strobe;
    wire ic_memory_valid, ic_memory_write, ic_memory_ready, ic_memory_error;
    wire [31:0] ic_memory_address, ic_memory_write_data, ic_memory_read_data;
    wire [3:0] ic_memory_write_strobe;
    wire memory_ready = memory_waiting && memory_delay == 0;
    wire [31:0] offset = {10'd0, memory_address[21:2], 2'b00};
    wire [31:0] memory_read_data = {memory[offset + 3], memory[offset + 2],
                                    memory[offset + 1], memory[offset]};
    reg [2047:0] firmware_path;
    integer fd, count;

    always #10 clk = ~clk;
    initial begin #5; forever #10 capture_clk = ~capture_clk; end
    always @(negedge clk) begin
        force dut.sdram_ack = cpu_ready && !cpu_error;
        force dut.sdram_data = cpu_read_data;
        force dut.sdram_err = cpu_ready && cpu_error;
    end

    zulu_soc #(
        .ENABLE_LINUX(1), .FIRMWARE_HEX("firmware/linux_firmware.hex"),
        .CYCLES_PER_MS(50000), .CLOCKS_PER_TIME_TICK(50),
        .SDRAM_CLOCK_FREQUENCY_HZ(50_000_000), .SDRAM_POWERUP_DELAY_CYCLES(8)
    ) dut (
        .clk(clk), .capture_clk(capture_clk), .reset(reset), .led_rgb(led),
        .spi_sck(), .spi_mosi(), .spi_miso(1'b1), .spi_cs_n(),
        .uart_tx(), .uart_rx(1'b1), .channel_in(30'd0), .channel_out(),
        .channel_oe(), .pmod_in(4'd0), .pmod_out(), .pmod_oe(),
        .sdram_cke(), .sdram_cs_n(), .sdram_ras_n(), .sdram_cas_n(),
        .sdram_we_n(), .sdram_ba(), .sdram_dqm(), .sdram_addr(), .sdram_dq()
    );

    zulu_icache cache (
        .clk(clk), .reset(reset), .enable(cache_enabled), .invalidate(fence_i),
        .cpu_valid(cpu_valid), .cpu_write(dut.wb_we), .cpu_execute(cpu_execute),
        .cpu_address(dut.wb_adr), .cpu_write_data(dut.wb_dat_w),
        .cpu_write_strobe(dut.wb_sel), .cpu_ready(cpu_ready), .cpu_error(cpu_error),
        .cpu_read_data(cpu_read_data), .memory_valid(ic_memory_valid),
        .memory_write(ic_memory_write), .memory_address(ic_memory_address),
        .memory_write_data(ic_memory_write_data), .memory_write_strobe(ic_memory_write_strobe),
        .memory_ready(ic_memory_ready), .memory_error(ic_memory_error),
        .memory_read_data(ic_memory_read_data), .cache_hit(cache_hit)
    );

`ifdef DCACHE_TEST
    wire data_cache_hit;
    zulu_dcache dcache (
        .clk(clk), .reset(reset), .enable(data_cache_enabled),
        .cpu_valid(ic_memory_valid), .cpu_write(ic_memory_write), .cpu_execute(cpu_execute),
        .cpu_address(ic_memory_address), .cpu_write_data(ic_memory_write_data),
        .cpu_write_strobe(ic_memory_write_strobe), .cpu_ready(ic_memory_ready),
        .cpu_error(ic_memory_error), .cpu_read_data(ic_memory_read_data),
        .memory_valid(memory_valid), .memory_write(memory_write), .memory_address(memory_address),
        .memory_write_data(memory_write_data), .memory_write_strobe(memory_write_strobe),
        .memory_ready(memory_ready), .memory_error(1'b0), .memory_read_data(memory_read_data),
        .cache_hit(data_cache_hit)
    );
`else
    assign memory_valid = ic_memory_valid;
    assign memory_write = ic_memory_write;
    assign memory_address = ic_memory_address;
    assign memory_write_data = ic_memory_write_data;
    assign memory_write_strobe = ic_memory_write_strobe;
    assign ic_memory_ready = memory_ready;
    assign ic_memory_error = 1'b0;
    assign ic_memory_read_data = memory_read_data;
`endif

    always @(posedge clk) begin
        if (reset) begin
            memory_waiting <= 0;
            memory_delay <= 0;
        end else begin
            if (memory_valid && memory_address[25:22] != 0)
                $fatal(1, "Fixture memory access out of range: %h", memory_address);
            if (!memory_waiting && memory_valid) begin
                memory_waiting <= 1;
                memory_delay <= 24;
            end else if (memory_waiting && memory_delay != 0) begin
                memory_delay <= memory_delay - 1;
            end else if (memory_valid && memory_ready) begin
                memory_waiting <= 0;
                if (memory_write)
                    for (integer b = 0; b < 4; b++)
                        if (memory_write_strobe[b])
                            memory[offset + b] <= memory_write_data[8*b +: 8];
            end

            if (led == 1 && !collecting && !completed) begin
                collecting <= 1;
                instret_start <= dut.cpu.core.instret_counter;
            end
            if (collecting && led == 2) begin
                collecting <= 0;
                completed <= 1;
                retired <= dut.cpu.core.instret_counter - instret_start;
            end
            if (collecting) begin
                active_cycles <= active_cycles + 1;
                if (cpu_valid && cpu_ready && cpu_execute) begin
                    if (cache_hit) fetch_hits <= fetch_hits + 1;
                    else fetch_misses <= fetch_misses + 1;
                end
`ifdef DCACHE_TEST
                if (ic_memory_valid && ic_memory_ready && !ic_memory_write && !cpu_execute) begin
                    if (data_cache_hit) data_hits <= data_hits + 1;
                    else data_misses <= data_misses + 1;
                end
`endif
                if (memory_valid && memory_ready) begin
                    if (memory_write) memory_writes <= memory_writes + 1;
                    else memory_reads <= memory_reads + 1;
                end
            end
            if (led == 7)
                $fatal(1, "Fixture output differs from reference");
            if (led == 3) begin
                if (!completed || fetch_hits + fetch_misses == 0 ||
                    (cache_enabled && fetch_hits == 0) ||
                    (!cache_enabled && fetch_hits != 0))
                    $fatal(1, "Incomplete or inconsistent cache sample");
                $display("ICACHE_TRACE enabled=%b active_cycles=%0d retired=%0d",
                         cache_enabled, active_cycles, retired);
                $display("ICACHE_TRACE fetch_hits=%0d fetch_misses=%0d memory_reads=%0d memory_writes=%0d",
                         fetch_hits, fetch_misses, memory_reads, memory_writes);
`ifdef DCACHE_TEST
                if ((data_cache_enabled && data_hits == 0) ||
                    (!data_cache_enabled && data_hits != 0) || data_misses == 0)
                    $fatal(1, "Incomplete data-cache sample");
                $display("DCACHE_TRACE enabled=%b data_hits=%0d data_misses=%0d",
                         data_cache_enabled, data_hits, data_misses);
`endif
                $display("PASS: sample trace format hash and warnings match the host reference");
                $finish;
            end
        end
    end

    initial begin
        cache_enabled = !$test$plusargs("disable_cache");
`ifdef DCACHE_TEST
        data_cache_enabled = $test$plusargs("dcache");
`endif
        if (!$value$plusargs("fixture=%s", firmware_path))
            $fatal(1, "Missing +fixture");
        for (integer i = 0; i < 4194304; i++)
            memory[i] = 0;
        fd = $fopen(firmware_path, "rb");
        if (fd == 0) $fatal(1, "Cannot open fixture");
        count = $fread(memory, fd);
        $fclose(fd);
        if (count < 4 || count > 4194304)
            $fatal(1, "Unexpected fixture size %0d", count);
        #1;
        dut.rom[0] = 32'h800002b7;
        dut.rom[1] = 32'h00000513;
        dut.rom[2] = 32'h00000593;
        dut.rom[3] = 32'h00028067;
        repeat (12) @(negedge clk);
        reset = 0;
    end
    initial begin
        #(64'd10000000000);
        $fatal(1, "Trace fixture timed out: pc=%h led=%b", dut.cpu.core.pc, led);
    end
endmodule
