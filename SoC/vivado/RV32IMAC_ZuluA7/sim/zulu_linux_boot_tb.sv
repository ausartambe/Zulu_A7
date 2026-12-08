`timescale 1ns / 1ps

module zulu_linux_boot_tb;
    logic clk = 0, capture_clk = 0, reset = 1;
    wire [2:0] led;
    wire sck, mosi, miso, cs_n;
    wire sdram_cke, sdram_cs_n, sdram_ras_n, sdram_cas_n, sdram_we_n;
    wire [1:0] sdram_ba, sdram_dqm;
    wire [12:0] sdram_addr;
    tri [15:0] sdram_dq;
    wire [31:0] refreshes;
    integer commands;

    always #10 clk = ~clk;
    initial begin #5; forever #10 capture_clk = ~capture_clk; end
    zulu_soc #(
        .ENABLE_LINUX(1), .FIRMWARE_HEX("firmware/linux_firmware.hex"),
        .CYCLES_PER_MS(100), .SPI_HALF_PERIOD(1), .CLOCKS_PER_TIME_TICK(50),
        .SDRAM_CLOCK_FREQUENCY_HZ(50_000_000), .SDRAM_POWERUP_DELAY_CYCLES(8),
        .UART_DEFAULT_DIVISOR(16'd27)
    ) dut (
        .clk(clk), .capture_clk(capture_clk), .reset(reset), .led_rgb(led),
        .spi_sck(sck), .spi_mosi(mosi), .spi_miso(miso), .spi_cs_n(cs_n),
        .uart_tx(), .uart_rx(1'b1),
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
        .bad_card(1'b0), .missing_file(1'b0), .command_count(commands)
    );
    initial begin
        repeat (12) @(negedge clk);
        reset = 0;
        if ($test$plusargs("truncated_linux")) begin
            wait (led == 2);
            if (dut.cpu.core.pc >= 32'h4000 && dut.cpu.core.pc < 32'hb000)
                $fatal(1, "Truncated LINUX.BIN fell back to BOOT.BIN");
            $display("PASS: truncated LINUX.BIN rejected without fallback");
        end else if ($test$plusargs("invalid_linux")) begin
            wait (led == 6);
            if (dut.cpu.core.pc >= 32'h4000 && dut.cpu.core.pc < 32'hb000)
                $fatal(1, "Invalid LINUX.BIN fell back to BOOT.BIN");
            $display("PASS: oversized LINUX.BIN rejected without fallback");
        end else if ($test$plusargs("linux_file")) begin
            wait (led == 7);
            if (dut.cpu.core.pc < 32'h80000000 || dut.cpu.core.pc >= 32'h80000200)
                $fatal(1, "Linux stub did not execute from SDRAM");
            $display("PASS: fragmented LINUX.BIN takes priority, loads into SDRAM and receives boot arguments");
        end else begin
            wait (dut.cpu.core.pc >= 32'h4000 && dut.cpu.core.pc < 32'hb000);
            wait (led == 4);
            $display("PASS: missing LINUX.BIN falls back to BOOT.BIN");
        end
        if (refreshes == 0) $fatal(1, "No periodic SDRAM refresh during boot");
        $finish;
    end
    initial begin
        #200000000;
        $fatal(1, "Linux boot test timeout pc=%h led=%b commands=%0d", dut.cpu.core.pc, led, commands);
    end
endmodule
