`timescale 1ns / 1ps

module MMCME2_BASE #(
    parameter CLKIN1_PERIOD = 0, DIVCLK_DIVIDE = 1, CLKFBOUT_MULT_F = 1.0,
    CLKOUT0_DIVIDE_F = 1.0, CLKOUT1_DIVIDE = 1, CLKOUT1_PHASE = 0.0
) (
    input wire CLKIN1, CLKFBIN, RST, PWRDWN,
    output wire CLKFBOUT, CLKOUT0, CLKOUT1, LOCKED,
    output wire CLKFBOUTB, CLKOUT0B, CLKOUT1B, CLKOUT2, CLKOUT2B,
    output wire CLKOUT3, CLKOUT3B, CLKOUT4, CLKOUT5, CLKOUT6
);
    assign LOCKED = 1'b0;
endmodule

module BUFG(input wire I, output wire O);
    assign O = I;
endmodule

module ODDR #(parameter DDR_CLK_EDGE = "", SRTYPE = "") (
    input wire C, CE, D1, D2, R, S, output wire Q
);
    assign Q = 1'b0;
endmodule

module zulu_linux_board_tb;
    tri [7:4] ja;
    reg [3:0] external_ja = 4'bzzzz;
    assign ja = external_ja;

    zulu_a7_linux_top original (
        .clk_12m(1'b0), .btn(1'b0), .sd_dat0(1'b1), .uart_ft_txd(1'b1), .ja(ja)
    );
    zulu_a7_linux_rev4_top rev4 (
        .clk_12m(1'b0), .btn(1'b0), .sd_dat0(1'b1), .uart_ft_txd(1'b1)
    );

    initial begin
        force original.pmod_out = 4'b1100;
        force original.pmod_oe = 4'b1010;
        force rev4.shared_top.pmod_out = 4'b1010;
        force rev4.shared_top.pmod_oe = 4'b1111;
        #1;
        if (ja !== 4'b1z0z) $fatal(1, "Original JA output or tri-state incorrect: %b", ja);
        external_ja = 4'bz1z1;
        #1;
        if (ja !== 4'b1101 || original.soc.pmod_in !== 4'b1101)
            $fatal(1, "Original JA input incorrect: %b", original.soc.pmod_in);
        if (rev4.shared_top.ja !== 4'bzzzz || rev4.shared_top.soc.pmod_in !== 4'b0000)
            $fatal(1, "Rev 4 JA must be disconnected and read as zero");
        $display("PASS: original JA GPIO and Rev 4 no-Pmod isolation");
        $finish;
    end
endmodule
