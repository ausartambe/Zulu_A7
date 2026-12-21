`timescale 1ns / 1ps

module zulu_a7_linux_rev4_top #(
    parameter FIRMWARE_HEX = "firmware/linux_firmware.hex"
) (
    input wire clk_12m, btn,
    output wire led0_r, led0_g, led0_b,
    output wire sd_clk, sd_cmd, sd_dat3,
    input wire sd_dat0,
    output wire uart_ft_rxd,
    input wire uart_ft_txd,
    inout wire [29:0] channel,
    output wire sdram_clk, sdram_cke, sdram_cs_n,
    output wire sdram_ras_n, sdram_cas_n, sdram_we_n,
    output wire [1:0] sdram_ba, sdram_dqm,
    output wire [12:0] sdram_addr,
    inout wire [15:0] sdram_dq
);
    zulu_a7_linux_top #(
        .FIRMWARE_HEX(FIRMWARE_HEX), .ENABLE_JA(0), .ENABLE_BUTTON_RESET(1)
    ) shared_top (
        .clk_12m(clk_12m), .btn(btn), .led0_r(led0_r), .led0_g(led0_g), .led0_b(led0_b),
        .sd_clk(sd_clk), .sd_cmd(sd_cmd), .sd_dat0(sd_dat0), .sd_dat3(sd_dat3),
        .uart_ft_rxd(uart_ft_rxd), .uart_ft_txd(uart_ft_txd), .channel(channel), .ja(),
        .sdram_clk(sdram_clk), .sdram_cke(sdram_cke), .sdram_cs_n(sdram_cs_n),
        .sdram_ras_n(sdram_ras_n), .sdram_cas_n(sdram_cas_n), .sdram_we_n(sdram_we_n),
        .sdram_ba(sdram_ba), .sdram_dqm(sdram_dqm), .sdram_addr(sdram_addr), .sdram_dq(sdram_dq)
    );
endmodule
