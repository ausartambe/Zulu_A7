`timescale 1ns / 1ps

module zulu_cache_profile_tb;
    logic clk = 0, capture_clk = 0, reset = 1, collecting = 0;
    wire [2:0] led;
    wire cke, cs_n, ras_n, cas_n, we_n;
    wire [1:0] ba, dqm;
    wire [12:0] addr;
    tri [15:0] dq;
    logic [7:0] memory [0:67108863];
    logic fast_ack = 0;
    logic [31:0] fast_data = 0;
    logic [103:0] linux_history = 0;
    string uart_line = "";
    reg [2047:0] firmware_path;
    integer fd, count, offset, index;
    logic [63:0] walks = 0, data_reads = 0, data_writes = 0;
    logic [63:0] simulation_cycles = 0;
    wire [63:0] i4_hits, i4_misses, i8_hits, i8_misses;
    wire [63:0] d4_hits, d4_misses, d8_hits, d8_misses;
    wire memory_done = dut.bus_active && dut.sdram_selected &&
                       dut.wb_ack && !dut.wb_err;
    wire demand = memory_done && dut.cpu.core.mmu.state == 3'd1;
    wire instruction_request = demand && dut.cpu.core.mmu.saved_execute;
    wire data_request = demand && !dut.cpu.core.mmu.saved_execute;

    always #10 clk = ~clk;
    initial begin #5; forever #10 capture_clk = ~capture_clk; end
    always @(negedge clk) begin
        force dut.sdram_ack = fast_ack;
        force dut.sdram_data = fast_data;
        force dut.sdram_err = 1'b0;
        force dut.linux_platform.uart.bit_cycles = 20'd16;
        #1;
        if (!reset && ((fast_ack &&
            (dut.sdram_ack !== 1'b1 || dut.sdram_data !== fast_data)) ||
            dut.sdram_err !== 1'b0 ||
            dut.linux_platform.uart.bit_cycles !== 20'd16))
            $fatal(1, "Simulator did not apply functional SDRAM forces");
    end

    zulu_soc #(
        .ENABLE_LINUX(1), .FIRMWARE_HEX("firmware/linux_firmware.hex"),
        .CYCLES_PER_MS(50000), .SPI_HALF_PERIOD(63), .CLOCKS_PER_TIME_TICK(50),
        .SDRAM_CLOCK_FREQUENCY_HZ(50_000_000), .SDRAM_POWERUP_DELAY_CYCLES(8),
        .UART_DEFAULT_DIVISOR(16'd27)
    ) dut (
        .clk(clk), .capture_clk(capture_clk), .reset(reset), .led_rgb(led),
        .spi_sck(), .spi_mosi(), .spi_miso(1'b1), .spi_cs_n(),
        .uart_tx(), .uart_rx(1'b1), .channel_in(30'd0), .channel_out(),
        .channel_oe(), .pmod_in(4'd0), .pmod_out(), .pmod_oe(),
        .sdram_cke(cke), .sdram_cs_n(cs_n), .sdram_ras_n(ras_n),
        .sdram_cas_n(cas_n), .sdram_we_n(we_n), .sdram_ba(ba),
        .sdram_dqm(dqm), .sdram_addr(addr), .sdram_dq(dq)
    );

    zulu_cache_reuse_counter #(.LINES(256)) i4 (
        .clk(clk), .reset(reset), .enable(collecting), .request(instruction_request),
        .address(dut.wb_adr), .hits(i4_hits), .misses(i4_misses)
    );
    zulu_cache_reuse_counter #(.LINES(512)) i8 (
        .clk(clk), .reset(reset), .enable(collecting), .request(instruction_request),
        .address(dut.wb_adr), .hits(i8_hits), .misses(i8_misses)
    );
    zulu_cache_reuse_counter #(.LINES(256)) d4 (
        .clk(clk), .reset(reset), .enable(collecting), .request(data_request),
        .address(dut.wb_adr), .hits(d4_hits), .misses(d4_misses)
    );
    zulu_cache_reuse_counter #(.LINES(512)) d8 (
        .clk(clk), .reset(reset), .enable(collecting), .request(data_request),
        .address(dut.wb_adr), .hits(d8_hits), .misses(d8_misses)
    );

    always @(posedge clk) begin
        if (!reset) begin
            simulation_cycles <= simulation_cycles + 1;
            if (simulation_cycles[23:0] == 24'hffffff) begin
                $display("CACHE_PROFILE cycles=%0d pc=%h collecting=%b instruction_requests=%0d",
                         simulation_cycles + 1, dut.cpu.core.pc, collecting,
                         i4_hits + i4_misses);
                $fflush();
            end
        end
        fast_ack <= 0;
        if (!reset && dut.bus_active && dut.sdram_selected && !fast_ack) begin
            offset = {dut.wb_adr[25:2], 2'b00};
            index = offset;
            if (dut.wb_we) begin
                for (integer b = 0; b < 4; b = b + 1)
                    if (dut.wb_sel[b]) memory[index + b] <= dut.wb_dat_w[8*b +: 8];
            end else
                fast_data <= {memory[index + 3], memory[index + 2], memory[index + 1], memory[index]};
            fast_ack <= 1;
        end
        if (collecting && memory_done) begin
            if (dut.cpu.core.mmu.state == 3'd2 || dut.cpu.core.mmu.state == 3'd3 ||
                dut.cpu.core.mmu.state == 3'd4)
                walks <= walks + 1;
            if (data_request) begin
                if (dut.cpu.core.mmu.saved_write) data_writes <= data_writes + 1;
                else data_reads <= data_reads + 1;
            end
        end
        if (!reset && dut.linux_platform.uart.tx_push) begin
            linux_history <= {linux_history[95:0], dut.wb_dat_w[7:0]};
            if (dut.wb_dat_w[7:0] == 8'h0a) begin
                if (uart_line == "[diag] Linux: supervisor entry")
                    collecting <= 1;
                uart_line = "";
            end else if (dut.wb_dat_w[7:0] != 8'h0d)
                uart_line = {uart_line, dut.wb_dat_w[7:0]};
            if ({linux_history[95:0], dut.wb_dat_w[7:0]} == "Linux version") begin
                if (!collecting || i4_hits + i4_misses == 0 || d4_hits + d4_misses == 0 ||
                    i4_hits + i4_misses != i8_hits + i8_misses ||
                    d4_hits + d4_misses != d8_hits + d8_misses ||
                    d4_hits + d4_misses != data_reads + data_writes)
                    $fatal(1, "Incomplete or inconsistent cache-locality sample");
                $display("CACHE_LOCALITY start=supervisor_entry end=Linux_version line_bytes=16");
                $display("CACHE_LOCALITY i4_hits=%0d i4_misses=%0d i8_hits=%0d i8_misses=%0d",
                         i4_hits, i4_misses, i8_hits, i8_misses);
                $display("CACHE_LOCALITY d4_hits=%0d d4_misses=%0d d8_hits=%0d d8_misses=%0d",
                         d4_hits, d4_misses, d8_hits, d8_misses);
                $display("CACHE_LOCALITY data_reads=%0d data_writes=%0d pagewalk_accesses=%0d",
                         data_reads, data_writes, walks);
                $display("PASS: sampled Linux early boot using functional SDRAM");
                $finish;
            end
        end
    end

    initial begin
        if (!$value$plusargs("sbi_fw=%s", firmware_path))
            $fatal(1, "Missing +sbi_fw argument");
        fd = $fopen(firmware_path, "rb");
        if (!fd) $fatal(1, "Cannot open firmware");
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
        $fatal(1, "Linux early-boot simulation timeout");
    end
endmodule
