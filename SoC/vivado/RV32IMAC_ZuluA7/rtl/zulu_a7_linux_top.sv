`timescale 1ns / 1ps

module zulu_a7_linux_top #(
    parameter FIRMWARE_HEX = "firmware/linux_firmware.hex",
    parameter ENABLE_JA = 1,
    parameter ENABLE_BUTTON_RESET = 1,
    parameter ENABLE_ICACHE = 0,
    parameter ENABLE_DCACHE = 0
) (
    input wire clk_12m, btn,
    output wire led0_r, led0_g, led0_b,
    output wire sd_clk, sd_cmd, sd_dat3,
    input wire sd_dat0,
    output wire uart_ft_rxd,
    input wire uart_ft_txd,
    inout wire [29:0] channel,
    inout wire [7:4] ja,
    output wire sdram_clk, sdram_cke, sdram_cs_n,
    output wire sdram_ras_n, sdram_cas_n, sdram_we_n,
    output wire [1:0] sdram_ba, sdram_dqm,
    output wire [12:0] sdram_addr,
    inout wire [15:0] sdram_dq
);
    wire clock_feedback, clock_feedback_buf, clock_50_raw, capture_raw;
    wire clk, capture_clk, locked;
    wire button_reset = ENABLE_BUTTON_RESET ? btn : 1'b0;
    logic btn_meta = 0, btn_sync = 0;
    logic [7:0] reset_shift = 8'hff;
    wire reset = !locked || |reset_shift;
    wire [2:0] rgb;
    wire [29:0] channel_out, channel_oe;
    wire [3:0] pmod_out, pmod_oe;
    wire [3:0] pmod_in;

    MMCME2_BASE #(
        .CLKIN1_PERIOD(83.333), .DIVCLK_DIVIDE(1), .CLKFBOUT_MULT_F(50.0),
        .CLKOUT0_DIVIDE_F(12.0), .CLKOUT1_DIVIDE(12), .CLKOUT1_PHASE(90.0)
    ) clock_manager (
        .CLKIN1(clk_12m), .CLKFBIN(clock_feedback_buf), .RST(button_reset), .PWRDWN(1'b0),
        .CLKFBOUT(clock_feedback), .CLKOUT0(clock_50_raw), .CLKOUT1(capture_raw),
        .LOCKED(locked), .CLKFBOUTB(), .CLKOUT0B(), .CLKOUT1B(),
        .CLKOUT2(), .CLKOUT2B(), .CLKOUT3(), .CLKOUT3B(), .CLKOUT4(),
        .CLKOUT5(), .CLKOUT6()
    );
    BUFG feedback_buffer (.I(clock_feedback), .O(clock_feedback_buf));
    BUFG clock_buffer (.I(clock_50_raw), .O(clk));
    BUFG capture_buffer (.I(capture_raw), .O(capture_clk));
    ODDR #(.DDR_CLK_EDGE("SAME_EDGE"), .SRTYPE("ASYNC")) sdram_clock_output (
        .C(clk), .CE(1'b1), .D1(1'b0), .D2(1'b1), .R(!locked), .S(1'b0), .Q(sdram_clk)
    );

    always_ff @(posedge clk or negedge locked) begin
        if (!locked) begin
            btn_meta <= 0;
            btn_sync <= 0;
            reset_shift <= 8'hff;
        end else begin
            btn_meta <= button_reset;
            btn_sync <= btn_meta;
            if (btn_sync) reset_shift <= 8'hff;
            else reset_shift <= {reset_shift[6:0], 1'b0};
        end
    end
    assign led0_r = ~rgb[0];
    assign led0_g = ~rgb[1];
    assign led0_b = ~rgb[2];
    if (ENABLE_JA) begin : with_ja
        assign pmod_in = ja;
        for (genvar i = 0; i < 4; i = i + 1) begin : pmod_pins
            assign ja[i + 4] = pmod_oe[i] ? pmod_out[i] : 1'bz;
        end
    end else begin : without_ja
        assign pmod_in = 4'b0;
    end
    for (genvar i = 0; i < 30; i = i + 1) begin : channel_pins
        assign channel[i] = channel_oe[i] ? channel_out[i] : 1'bz;
    end
    zulu_soc #(
        .ENABLE_LINUX(1), .FIRMWARE_HEX(FIRMWARE_HEX), .CYCLES_PER_MS(50000),
        .SPI_HALF_PERIOD(63), .CLOCKS_PER_TIME_TICK(50),
        .SDRAM_CLOCK_FREQUENCY_HZ(50_000_000), .UART_DEFAULT_DIVISOR(16'd27),
        .ENABLE_ICACHE(ENABLE_ICACHE), .ENABLE_DCACHE(ENABLE_DCACHE)
    ) soc (
        .clk(clk), .capture_clk(capture_clk), .reset(reset), .led_rgb(rgb),
        .spi_sck(sd_clk), .spi_mosi(sd_cmd), .spi_miso(sd_dat0), .spi_cs_n(sd_dat3),
        .uart_tx(uart_ft_rxd), .uart_rx(uart_ft_txd),
        .channel_in(channel), .channel_out(channel_out), .channel_oe(channel_oe),
        .pmod_in(pmod_in), .pmod_out(pmod_out), .pmod_oe(pmod_oe),
        .sdram_cke(sdram_cke), .sdram_cs_n(sdram_cs_n),
        .sdram_ras_n(sdram_ras_n), .sdram_cas_n(sdram_cas_n), .sdram_we_n(sdram_we_n),
        .sdram_ba(sdram_ba), .sdram_dqm(sdram_dqm), .sdram_addr(sdram_addr), .sdram_dq(sdram_dq)
    );
endmodule
