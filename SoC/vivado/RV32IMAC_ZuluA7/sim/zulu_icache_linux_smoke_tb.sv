`timescale 1ns / 1ps

module zulu_icache_linux_smoke_tb;
    logic clk = 0, capture_clk = 0, reset = 1;
    logic [7:0] memory [0:67108863];
    logic fast_ack = 0;
    logic [31:0] fast_data = 0;
    logic [103:0] uart_history = 0;
    logic [63:0] hits = 0, misses = 0, page_walks = 0, fences = 0;
`ifdef DCACHE_TEST
    localparam integer TEST_DCACHE = 1;
    logic [63:0] data_hits = 0, data_misses = 0;
`else
    localparam integer TEST_DCACHE = 0;
`endif
    reg [2047:0] firmware_path;
    integer fd, count, offset;

    always #10 clk = ~clk;
    initial begin #5; forever #10 capture_clk = ~capture_clk; end
    initial begin
        force dut.sdram_memory_ack = fast_ack;
        force dut.sdram_memory_err = 1'b0;
        force dut.sdram_memory_data = fast_data;
        force dut.linux_platform.uart.bit_cycles = 20'd16;
    end

    zulu_soc #(
        .ENABLE_LINUX(1), .ENABLE_ICACHE(1), .ENABLE_DCACHE(TEST_DCACHE),
        .FIRMWARE_HEX("firmware/linux_fast_firmware.hex"),
        .CYCLES_PER_MS(50000), .CLOCKS_PER_TIME_TICK(50),
        .SDRAM_CLOCK_FREQUENCY_HZ(50_000_000), .SDRAM_POWERUP_DELAY_CYCLES(8),
        .UART_DEFAULT_DIVISOR(16'd27)
    ) dut (
        .clk(clk), .capture_clk(capture_clk), .reset(reset), .led_rgb(),
        .spi_sck(), .spi_mosi(), .spi_miso(1'b1), .spi_cs_n(),
        .uart_tx(), .uart_rx(1'b1),
        .channel_in(30'd0), .channel_out(), .channel_oe(),
        .pmod_in(4'd0), .pmod_out(), .pmod_oe(),
        .sdram_cke(), .sdram_cs_n(), .sdram_ras_n(), .sdram_cas_n(),
        .sdram_we_n(), .sdram_ba(), .sdram_dqm(), .sdram_addr(), .sdram_dq()
    );

    always @(posedge clk) begin
        fast_ack <= 0;
        if (!reset && dut.sdram_memory_valid && !fast_ack) begin
            offset = {6'd0, dut.wb_adr[25:2], 2'b00};
            if (dut.wb_we) begin
                for (integer b = 0; b < 4; b++)
                    if (dut.wb_sel[b]) memory[offset + b] <= dut.wb_dat_w[8*b +: 8];
            end else begin
                fast_data <= {memory[offset + 3], memory[offset + 2],
                              memory[offset + 1], memory[offset]};
            end
            fast_ack <= 1;
        end
        if (!reset) begin
`ifdef DCACHE_TEST
            if (dut.ic_memory_valid && dut.ic_memory_ready && !dut.wb_we && !dut.wb_execute) begin
                if (dut.with_dcache.dcache.cache_hit) data_hits <= data_hits + 1;
                else data_misses <= data_misses + 1;
            end
`endif
            if (dut.with_icache.icache.cache_hit && dut.sdram_ack)
                hits <= hits + 1;
            if (dut.sdram_memory_valid && fast_ack && dut.wb_execute)
                misses <= misses + 1;
            if (dut.cpu.core.mmu.state == 3'd2 || dut.cpu.core.mmu.state == 3'd3 ||
                dut.cpu.core.mmu.state == 3'd4) begin
                if (dut.wb_execute || dut.with_icache.icache.cache_hit)
                    $fatal(1, "Page-table walk was served by the instruction cache");
                if (dut.sdram_memory_valid && fast_ack)
                    page_walks <= page_walks + 1;
            end
            if (dut.instruction_cache_invalidate)
                fences <= fences + 1;
            if (dut.linux_platform.uart.tx_push) begin
                $write("%c", dut.wb_dat_w[7:0]);
                uart_history <= {uart_history[95:0], dut.wb_dat_w[7:0]};
                if ({uart_history[95:0], dut.wb_dat_w[7:0]} == "Linux version") begin
                    if (hits == 0 || misses == 0 || page_walks == 0)
                        $fatal(1, "Incomplete Linux cache test: hits=%0d misses=%0d walks=%0d",
                               hits, misses, page_walks);
`ifdef DCACHE_TEST
                    if (data_hits == 0 || data_misses == 0)
                        $fatal(1, "Missing Linux data-cache activity");
                    $display("\nDCACHE_SMOKE hits=%0d misses=%0d", data_hits, data_misses);
`endif
                    $display("\nCACHE_SMOKE hits=%0d misses=%0d page_walks=%0d fences=%0d",
                             hits, misses, page_walks, fences);
                    $display("PASS: cache-enabled OpenSBI and Linux reached the version banner");
                    $finish;
                end
            end
        end
    end

    initial begin
        if (!$value$plusargs("sbi_fw=%s", firmware_path))
            $fatal(1, "Missing +sbi_fw");
        fd = $fopen(firmware_path, "rb");
        if (fd == 0) $fatal(1, "Cannot open firmware");
        count = $fread(memory, fd);
        $fclose(fd);
        if (count < 4194304 || count > 32'h03e00000)
            $fatal(1, "Unexpected firmware size %0d", count);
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
        $fatal(1, "Linux cache smoke test timed out: pc=%h", dut.cpu.core.pc);
    end
endmodule
