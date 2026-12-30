`timescale 1ns / 1ps

module zulu_linux_boot_tb;
`ifdef ICACHE_TEST
    localparam integer TEST_ICACHE = 1;
    integer cache_hits = 0, cache_fills = 0, cache_store_invalidations = 0, cache_fences = 0;
    integer cache_fences_checked = 0;
`else
    localparam integer TEST_ICACHE = 0;
`endif
`ifdef DCACHE_TEST
    localparam integer TEST_DCACHE = 1;
    integer data_hits = 0, data_misses = 0, data_cached_stores = 0;
`else
    localparam integer TEST_DCACHE = 0;
`endif
`ifdef SPARSE_SD_TEST
    localparam FIRMWARE_FILE = "build/linux_sparse_sd/linux_sparse_firmware.hex";
    localparam integer INITIAL_SPI_HALF_PERIOD = 63;
    integer slow_periods = 0, fast_periods = 0;
    reg fast_clock_seen = 0;
    realtime previous_rising_edge;
`elsif FAST_SD_TEST
    localparam FIRMWARE_FILE = "firmware/linux_fast_firmware.hex";
    localparam integer INITIAL_SPI_HALF_PERIOD = 63;
    integer slow_periods = 0, fast_periods = 0;
    reg fast_clock_seen = 0;
    realtime previous_rising_edge;
`else
    localparam FIRMWARE_FILE = "firmware/linux_firmware.hex";
    localparam integer INITIAL_SPI_HALF_PERIOD = 1;
`endif
    logic clk = 0, capture_clk = 0, reset = 1;
    wire [2:0] led;
    wire sck, mosi, miso, cs_n, uart_tx;
    wire sdram_cke, sdram_cs_n, sdram_ras_n, sdram_cas_n, sdram_we_n;
    wire [1:0] sdram_ba, sdram_dqm;
    wire [12:0] sdram_addr;
    tri [15:0] sdram_dq;
    wire [31:0] refreshes;
    integer commands;
    reg [7:0] uart_log [0:4095];
    integer uart_length = 0;
    reg [7:0] uart_byte;
    wire bad_card = $test$plusargs("bad_card");

`ifdef SPARSE_SD_TEST
    reg [7:0] expected_image [0:4095];
    reg [4095:0] expected_path;
    integer expected_fd, expected_size, checked_image = 0;
    initial if ($test$plusargs("sparse_file")) begin
        if (!$value$plusargs("expected_image=%s", expected_path))
            $fatal(1, "Missing sparse expected image");
        expected_fd = $fopen(expected_path, "rb");
        if (!expected_fd) $fatal(1, "Cannot open sparse expected image");
        expected_size = $fread(expected_image, expected_fd);
        $fclose(expected_fd);
        #1;
        for (integer i = 0; i < 8192; i = i + 1) memory.memory[i] = 16'ha5a5;
    end
    always @(posedge clk) if (!reset && $test$plusargs("sparse_file")) begin
        if (dut.sdram_ack && dut.wb_we && dut.cpu.core.pc < 32'h4000 &&
            dut.wb_sel !== 4'hf)
            $fatal(1, "Sparse loader used a partial SDRAM write");
        if (!checked_image && dut.cpu.core.pc == 32'h80000000) begin
            for (integer i = 0; i < expected_size; i = i + 1)
                if ((i % 2 ? memory.memory[i / 2][15:8] : memory.memory[i / 2][7:0])
                    !== expected_image[i])
                    $fatal(1, "Sparse reconstruction mismatch at byte %0d", i);
            checked_image = 1;
        end
    end
`endif

`ifdef FAST_SD_TEST
    always @(posedge sck) if (!reset) begin
        if (dut.spi.bit_count != 0) begin
            if ($realtime - previous_rising_edge !=
                (dut.spi_fast_mode ? 13.0 : 63.0) * 40.0)
                $fatal(1, "Incorrect SD SPI clock period");
            if (dut.spi_fast_mode) fast_periods = fast_periods + 1;
            else slow_periods = slow_periods + 1;
        end
        previous_rising_edge = $realtime;
    end
    always @(posedge clk) if (!reset && dut.spi_fast_mode && !fast_clock_seen) begin
        if (commands != 5 || !card.card_ready || !cs_n || dut.spi_busy)
            $fatal(1, "Fast SPI was selected before SDHC initialization completed");
        fast_clock_seen = 1;
    end

    task automatic check_fast_spi_bus;
        begin
            @(negedge clk);
            force dut.wb_cyc = 1; force dut.wb_stb = 1; force dut.wb_we = 1;
            force dut.wb_adr = 32'hf000010c; force dut.wb_sel = 4'hf;
            force dut.wb_dat_w = 32'd2;
            #1;
            if (!dut.wb_err || dut.wb_ack) $fatal(1, "Invalid SPI clock value accepted");
            @(posedge clk); #1;
            if (!dut.spi_fast_mode) $fatal(1, "Invalid clock write changed mode");
            force dut.wb_dat_w = 0; force dut.wb_sel = 4'h1;
            #1;
            if (!dut.wb_err || dut.wb_ack) $fatal(1, "Partial SPI clock write accepted");
            force dut.wb_sel = 4'hf; force dut.spi_busy = 1;
            #1;
            if (!dut.wb_err || dut.wb_ack) $fatal(1, "Busy SPI clock write accepted");
            @(posedge clk); #1;
            if (!dut.spi_fast_mode) $fatal(1, "Busy clock write changed mode");
            release dut.spi_busy;
            force dut.spi_cs_n = 0;
            #1;
            if (!dut.wb_err || dut.wb_ack) $fatal(1, "Selected SPI clock write accepted");
            @(posedge clk); #1;
            if (!dut.spi_fast_mode) $fatal(1, "Selected clock write changed mode");
            release dut.spi_cs_n;
            #1;
            if (!dut.wb_ack || dut.wb_err) $fatal(1, "Idle SPI clock write rejected");
            @(posedge clk); #1;
            if (dut.spi_fast_mode) $fatal(1, "Slow SPI clock was not restored");
            force dut.wb_we = 0;
            #1;
            if (!dut.wb_ack || dut.wb_err || dut.wb_dat_r != 0)
                $fatal(1, "SPI clock readback failed");
            force dut.wb_we = 1; force dut.wb_dat_w = 1;
            @(posedge clk); #1;
            if (!dut.spi_fast_mode) $fatal(1, "Fast SPI clock was not restored");
            release dut.wb_dat_w; release dut.wb_sel; release dut.wb_adr;
            release dut.wb_we; release dut.wb_stb; release dut.wb_cyc;
            @(negedge clk); reset = 1;
            repeat (2) @(negedge clk);
            if (dut.spi_fast_mode || sck || !cs_n)
                $fatal(1, "SPI reset did not restore slow idle");
        end
    endtask
`endif

    function automatic integer uart_find(input string text);
        integer i, j, match_found;
        begin
            uart_find = -1;
            for (i = 0; i + text.len() <= uart_length; i = i + 1) begin
                match_found = 1;
                for (j = 0; j < text.len(); j = j + 1)
                    if (uart_log[i + j] != text[j]) match_found = 0;
                if (match_found && uart_find < 0) uart_find = i;
            end
        end
    endfunction

    task automatic wait_uart(input string text);
        begin
            while (uart_find(text) < 0) @(uart_length);
        end
    endtask

    initial begin
        forever begin
            @(negedge uart_tx);
            #480;
            for (integer bit_index = 0; bit_index < 8; bit_index = bit_index + 1) begin
                uart_byte[bit_index] = uart_tx;
                #320;
            end
            if (uart_tx !== 1'b1) $fatal(1, "Invalid UART stop bit");
            if (uart_length >= 4096) $fatal(1, "UART output exceeded test buffer");
            uart_log[uart_length] = uart_byte;
            uart_length = uart_length + 1;
        end
    end

    always #10 clk = ~clk;
    initial begin #5; forever #10 capture_clk = ~capture_clk; end
    zulu_soc #(
        .ENABLE_LINUX(1), .FIRMWARE_HEX(FIRMWARE_FILE),
        .ENABLE_ICACHE(TEST_ICACHE), .ENABLE_DCACHE(TEST_DCACHE),
        .CYCLES_PER_MS(100), .SPI_HALF_PERIOD(INITIAL_SPI_HALF_PERIOD), .CLOCKS_PER_TIME_TICK(50),
        .SDRAM_CLOCK_FREQUENCY_HZ(50_000_000), .SDRAM_POWERUP_DELAY_CYCLES(8),
        .UART_DEFAULT_DIVISOR(16'd1)
    ) dut (
        .clk(clk), .capture_clk(capture_clk), .reset(reset), .led_rgb(led),
        .spi_sck(sck), .spi_mosi(mosi), .spi_miso(miso), .spi_cs_n(cs_n),
        .uart_tx(uart_tx), .uart_rx(1'b1),
        .channel_in(30'd0), .channel_out(), .channel_oe(),
        .pmod_in(4'd0), .pmod_out(), .pmod_oe(),
        .sdram_cke(sdram_cke), .sdram_cs_n(sdram_cs_n),
        .sdram_ras_n(sdram_ras_n), .sdram_cas_n(sdram_cas_n),
        .sdram_we_n(sdram_we_n), .sdram_ba(sdram_ba), .sdram_dqm(sdram_dqm),
        .sdram_addr(sdram_addr), .sdram_dq(sdram_dq)
    );
    zulu_sdram_model #(.CLOCK_PERIOD_NS(20.0), .MAX_REFRESH_CYCLES(390)) memory (
        .clk(~clk), .cke(sdram_cke), .cs_n(sdram_cs_n),
        .ras_n(sdram_ras_n), .cas_n(sdram_cas_n), .we_n(sdram_we_n),
        .ba(sdram_ba), .dqm(sdram_dqm), .addr(sdram_addr), .dq(sdram_dq),
        .init_done(dut.linux_platform.sdram.init_done), .refreshes(refreshes)
    );
    sdhc_card card (
        .cs_n(cs_n), .sck(sck), .mosi(mosi), .miso(miso),
        .bad_card(bad_card), .missing_file(1'b0), .command_count(commands)
    );
`ifdef ICACHE_TEST
    always @(posedge clk) if (!reset) begin
        if (dut.with_icache.icache.cache_hit && dut.sdram_ack)
            cache_hits <= cache_hits + 1;
        if (dut.sdram_memory_valid && dut.sdram_memory_ack && dut.wb_execute)
            cache_fills <= cache_fills + 1;
        if (dut.sdram_ack && dut.wb_we && dut.with_icache.icache.same_block)
            cache_store_invalidations <= cache_store_invalidations + 1;
        if (dut.instruction_cache_invalidate)
            cache_fences <= cache_fences + 1;
        if (dut.wb_execute && dut.cpu.core.mmu.state != 3'd1)
            $fatal(1, "Page-table walk was marked as an instruction fetch");
    end
    always @(negedge clk) if (!reset && cache_fences_checked < cache_fences) begin
        for (integer line = 0; line < 256; line++)
            if (dut.with_icache.icache.valid[line] !== 4'b0000)
                $fatal(1, "FENCE.I did not invalidate cache line %0d", line);
        cache_fences_checked = cache_fences;
    end
`endif
`ifdef DCACHE_TEST
    always @(posedge clk) if (!reset && dut.ic_memory_valid && dut.ic_memory_ready) begin
        if (!dut.wb_we && !dut.wb_execute) begin
            if (dut.with_dcache.dcache.cache_hit) data_hits <= data_hits + 1;
            else data_misses <= data_misses + 1;
        end else if (dut.wb_we && dut.with_dcache.dcache.same_block &&
                     dut.with_dcache.dcache.valid[dut.with_dcache.dcache.index]
                         [dut.with_dcache.dcache.word_index]) begin
            data_cached_stores <= data_cached_stores + 1;
        end
    end
    task automatic check_data_cache;
        if (data_hits == 0 || data_misses == 0 || data_cached_stores == 0)
            $fatal(1, "Missing SoC data-cache activity: hits=%0d misses=%0d stores=%0d",
                   data_hits, data_misses, data_cached_stores);
        $display("PASS: SoC data cache hits, misses and cached stores");
    endtask
`endif
    initial begin
        repeat (12) @(negedge clk);
        reset = 0;
        if ($test$plusargs("cmd0_fail")) begin
            wait (led == 1);
            wait_uart("Boot error 1: SD CMD0 failed or application returned");
            if (uart_find("Loading ") >= 0)
                $fatal(1, "SD initialization failure started a progress bar");
            $display("PASS: SD initialization failure reported over UART");
        end else if (bad_card) begin
            wait (led == 4);
            wait_uart("Boot error 4: SDHC initialization failed");
            $display("PASS: non-SDHC card rejected");
        end else if ($test$plusargs("truncated_linux")) begin
            wait (led == 2);
            wait_uart("Boot error 2: SD CMD8 failed or file truncated");
            if (uart_find("95%") < 0 || uart_find("100%") >= 0)
                $fatal(1, "Truncated Linux image reported incorrect progress");
            if (dut.cpu.core.pc >= 32'h4000 && dut.cpu.core.pc < 32'hb000)
                $fatal(1, "Truncated LINUX.BIN fell back to BOOT.BIN");
            $display("PASS: truncated LINUX.BIN reported over UART without false completion or fallback");
        end else if ($test$plusargs("invalid_linux") || $test$plusargs("empty_linux")) begin
            wait (led == 6);
            wait_uart("Boot error 6: invalid FAT32 volume or boot file");
            if (uart_find("Loading LINUX.BIN") >= 0)
                $fatal(1, "Invalid Linux image started a progress bar");
            if (dut.cpu.core.pc >= 32'h4000 && dut.cpu.core.pc < 32'hb000)
                $fatal(1, "Invalid LINUX.BIN fell back to BOOT.BIN");
            $display("PASS: invalid LINUX.BIN reported over UART without fallback");
`ifdef SPARSE_SD_TEST
        end else if ($test$plusargs("sparse_file")) begin
            if ($test$plusargs("sparse_bad_header") || $test$plusargs("sparse_bad_data") ||
                $test$plusargs("sparse_truncated")) begin
                wait_uart("Boot error 7: invalid or corrupt sparse Linux image");
                if (checked_image || uart_find("Loading complete; starting OpenSBI") >= 0)
                    $fatal(1, "Invalid sparse image reached Linux");
                $display("PASS: corrupt or truncated sparse image rejected without fallback");
            end else begin
                wait_uart("Loading complete; starting OpenSBI...");
                wait (led == 7);
                if (!checked_image || uart_find("Loading LINUXSP.BIN") < 0 ||
                    uart_find("Loading LINUXSP.BIN [####################] 100%") < 0)
                    $fatal(1, "Sparse load, verification, or progress failed");
`ifdef DCACHE_TEST
                check_data_cache();
`endif
                $display("PASS: fragmented sparse image reconstructed exactly with word writes");
            end
`endif
        end else if ($test$plusargs("linux_file")) begin
            wait (led == 7);
            if (dut.cpu.core.pc < 32'h80000000 || dut.cpu.core.pc >= 32'h80000200)
                $fatal(1, "Linux stub did not execute from SDRAM");
            if (uart_find("Zulu boot: initializing microSD...") < 0 ||
                uart_find("Reading FAT32 volume...") < 0 ||
                uart_find("Loading LINUX.BIN [                    ]   0%") < 0 ||
                uart_find("Loading LINUX.BIN [################### ]  95%") < 0 ||
                uart_find("Loading LINUX.BIN [####################] 100%") < 0 ||
                uart_find("Loading complete; starting OpenSBI...") < 0)
                $fatal(1, "Linux load progress or handoff message missing");
`ifdef ICACHE_TEST
            if (cache_hits == 0 || cache_fills == 0 ||
                cache_store_invalidations == 0 || cache_fences == 0 ||
                cache_fences_checked != cache_fences)
                $fatal(1, "Cache activity missing: hits=%0d fills=%0d stores=%0d fences=%0d",
                       cache_hits, cache_fills, cache_store_invalidations, cache_fences);
            $display("PASS: SDRAM instruction-cache hits, misses, store invalidation and FENCE.I");
`endif
`ifdef DCACHE_TEST
            check_data_cache();
`endif
            $display("PASS: fragmented LINUX.BIN loads into SDRAM with UART progress and boot arguments");
        end else begin
            wait (dut.cpu.core.pc >= 32'h4000 && dut.cpu.core.pc < 32'hb000);
            wait (led == 4);
            if (uart_find("Loading BOOT.BIN [                    ]   0%") < 0 ||
                uart_find("Loading BOOT.BIN [####################] 100%") < 0 ||
                uart_find("Loading complete; starting BOOT.BIN...") < 0)
                $fatal(1, "Fallback load progress or handoff message missing");
            $display("PASS: missing LINUX.BIN falls back to BOOT.BIN with UART progress");
        end
        if (refreshes == 0) $fatal(1, "No periodic SDRAM refresh during boot");
`ifdef FAST_SD_TEST
        if ($test$plusargs("cmd0_fail") || bad_card) begin
            if (fast_clock_seen || dut.spi_fast_mode || fast_periods != 0)
                $fatal(1, "Fast SPI enabled after failed initialization");
        end else begin
            if (!fast_clock_seen || slow_periods == 0 || fast_periods == 0 ||
                uart_find("microSD: fast SPI enabled.") < 0)
                $fatal(1, "Fast SPI transition or status message missing");
            if ($test$plusargs("linux_file") && !$test$plusargs("invalid_linux") &&
                !$test$plusargs("empty_linux") && !$test$plusargs("truncated_linux") &&
                !$test$plusargs("skip_forced_bus_checks")) begin
                check_fast_spi_bus();
                $display("PASS: slow initialization, fast SD reads, and clock-mode safety");
            end else
                $display("PASS: slow initialization and fast SD reads; forced bus checks not run");
        end
`endif
        $display("Simulated elapsed time: %0t ps", $time);
        $finish;
    end
    initial begin
        #200000000;
        $fatal(1, "Linux boot test timeout pc=%h led=%b commands=%0d", dut.cpu.core.pc, led, commands);
    end
endmodule
