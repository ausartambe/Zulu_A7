module blinking_led1 (
    input  logic clk_12m,
    output logic led1 = 1'b0,
    output wire  sdram_clk,
    output wire  sdram_cke,
    output wire  sdram_cs_n
);
    logic [23:0] counter = 24'd0;

    assign sdram_clk  = 1'b0;
    assign sdram_cke  = 1'b0;
    assign sdram_cs_n = 1'b1;

    always_ff @(posedge clk_12m) begin
        if (counter == 24'd11_999_999) begin
            counter <= 24'd0;
            led1 <= ~led1;
        end else begin
            counter <= counter + 24'd1;
        end
    end
endmodule
