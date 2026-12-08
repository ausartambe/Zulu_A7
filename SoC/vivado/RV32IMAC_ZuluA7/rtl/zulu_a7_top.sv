`timescale 1ns / 1ps

module zulu_a7_top #(
    parameter FIRMWARE_HEX = "firmware/firmware.hex",
    parameter integer CYCLES_PER_MS = 12000,
    parameter integer SPI_HALF_PERIOD = 16,
    parameter integer UART_BIT_CYCLES = 104
) (
    input wire clk_12m, btn,
    output wire led0_r, led0_g, led0_b,
    output wire sd_clk, sd_cmd, sd_dat3,
    input wire sd_dat0,
    output wire uart_ft_rxd,
    inout wire [29:0] channel,
    inout wire [7:4] ja,
    output wire sdram_clk, sdram_cke, sdram_cs_n,
    output wire sdram_ras_n, sdram_cas_n, sdram_we_n,
    output wire [1:0] sdram_ba, sdram_dqm,
    output wire [12:0] sdram_addr,
    inout wire [15:0] sdram_dq
);
    wire clk;
    logic btn_meta = 0, btn_sync = 0;
    logic [7:0] reset_shift = 8'hff;
    wire reset = |reset_shift;
    wire [2:0] rgb;
    wire [29:0] channel_out, channel_oe;
    wire [3:0] pmod_out, pmod_oe;

    BUFG clock_buffer (.I(clk_12m), .O(clk));
    always_ff @(posedge clk) begin
        btn_meta <= btn;
        btn_sync <= btn_meta;
        if (btn_sync) reset_shift <= 8'hff;
        else reset_shift <= {reset_shift[6:0], 1'b0};
    end

    assign led0_r = ~rgb[0];
    assign led0_g = ~rgb[1];
    assign led0_b = ~rgb[2];
    for (genvar i = 0; i < 4; i = i + 1) begin : pmod_pins
        assign ja[i + 4] = pmod_oe[i] ? pmod_out[i] : 1'bz;
    end
    for (genvar i = 0; i < 30; i = i + 1) begin : channel_pins
        assign channel[i] = channel_oe[i] ? channel_out[i] : 1'bz;
    end

    // Park SDRAM until its controller, board signal integrity and timing are validated.
    assign sdram_clk = 1'b0;
    assign sdram_cke = 1'b0;
    assign sdram_cs_n = 1'b1;
    assign sdram_ras_n = 1'b1;
    assign sdram_cas_n = 1'b1;
    assign sdram_we_n = 1'b1;
    assign sdram_ba = 0;
    assign sdram_addr = 0;
    assign sdram_dqm = 2'b11;
    assign sdram_dq = 16'hzzzz;

    zulu_soc #(
        .FIRMWARE_HEX(FIRMWARE_HEX), .CYCLES_PER_MS(CYCLES_PER_MS),
        .SPI_HALF_PERIOD(SPI_HALF_PERIOD), .UART_BIT_CYCLES(UART_BIT_CYCLES)
    ) soc (
        .clk(clk), .reset(reset), .led_rgb(rgb),
        .spi_sck(sd_clk), .spi_mosi(sd_cmd), .spi_miso(sd_dat0),
        .spi_cs_n(sd_dat3), .uart_tx(uart_ft_rxd),
        .channel_in(channel), .channel_out(channel_out), .channel_oe(channel_oe),
        .pmod_in(ja[7:4]), .pmod_out(pmod_out), .pmod_oe(pmod_oe)
    );
endmodule
