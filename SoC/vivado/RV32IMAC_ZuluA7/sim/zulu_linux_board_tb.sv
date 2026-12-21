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
    reg [2:0] lock_count = 0;
    reg locked = 0;
    assign CLKFBOUT = CLKIN1;
    assign CLKOUT0 = CLKIN1;
    assign CLKOUT1 = CLKIN1;
    assign LOCKED = locked;
    always @(posedge CLKIN1 or posedge RST) begin
        if (RST) begin
            lock_count <= 0;
            locked <= 0;
        end else if (!locked) begin
            if (lock_count == 3) locked <= 1;
            else lock_count <= lock_count + 1'b1;
        end
    end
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
    reg clock = 0, original_button = 1'bz, rev4_button = 0;
    always #10 clock = ~clock;
    tri [7:4] ja;
    reg [3:0] external_ja = 4'bzzzz;
    assign ja = external_ja;

    zulu_a7_linux_top #(.ENABLE_BUTTON_RESET(0)) original (
        .clk_12m(clock), .btn(original_button), .sd_dat0(1'b1), .uart_ft_txd(1'b1), .ja(ja)
    );
    zulu_a7_linux_rev4_top rev4 (
        .clk_12m(clock), .btn(rev4_button), .sd_dat0(1'b1), .uart_ft_txd(1'b1)
    );

    initial begin
        force original.pmod_out = 4'b1100;
        force original.pmod_oe = 4'b1010;
        force rev4.shared_top.pmod_out = 4'b1010;
        force rev4.shared_top.pmod_oe = 4'b1111;
        #1;
        if (original.clock_manager.RST !== 1'b0)
            $fatal(1, "Removed BTN must not reset the original clock manager");
        if (ja !== 4'b1z0z) $fatal(1, "Original JA output or tri-state incorrect: %b", ja);
        external_ja = 4'bz1z1;
        #1;
        if (ja !== 4'b1101 || original.soc.pmod_in !== 4'b1101)
            $fatal(1, "Original JA input incorrect: %b", original.soc.pmod_in);
        if (rev4.shared_top.ja !== 4'bzzzz || rev4.shared_top.soc.pmod_in !== 4'b0000)
            $fatal(1, "Rev 4 JA must be disconnected and read as zero");
        original_button = 1'b1;
        #1;
        if (original.clock_manager.RST !== 1'b0)
            $fatal(1, "Original clock manager reset depends on BTN");
        wait (original.locked === 1'b1 && rev4.shared_top.locked === 1'b1);
        for (integer i = 0; i < 7; i = i + 1) begin
            @(posedge clock); #1;
            if (original.reset !== 1'b1 || rev4.shared_top.reset !== 1'b1)
                $fatal(1, "Startup reset released too early");
        end
        @(posedge clock); #1;
        if (original.reset !== 1'b0 || rev4.shared_top.reset !== 1'b0)
            $fatal(1, "Startup reset did not release after clock lock");
        original_button = 1'bz;
        repeat (4) @(negedge clock);
        original_button = 1'bx;
        repeat (4) @(negedge clock);
        if (original.reset !== 1'b0 || original.clock_manager.RST !== 1'b0)
            $fatal(1, "Floating original BTN affected reset");
        original_button = 1'b1;
        rev4_button = 1;
        #1;
        if (rev4.shared_top.reset !== 1'b1 || original.reset !== 1'b0)
            $fatal(1, "Rev 4 button reset was not preserved");
        rev4_button = 0;
        wait (rev4.shared_top.reset === 1'b0);
        wait (original.soc.cpu.core.pc != 0 && original.soc.cpu.core.pc < 32'h4000);
        @(posedge original.sd_clk);
        if (original.reset !== 1'b0)
            $fatal(1, "Original SoC reset while starting SD boot");
        $display("PASS: original automatic startup and JA GPIO; Rev 4 button reset and no-Pmod isolation");
        $finish;
    end
    initial begin
        #2000000;
        $fatal(1, "Board reset/startup test timed out");
    end
endmodule
