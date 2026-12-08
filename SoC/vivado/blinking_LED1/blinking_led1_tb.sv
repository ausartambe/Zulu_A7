`timescale 1ns / 1ps

module blinking_led1_tb;
    logic clk_12m = 1'b0;
    wire led1;
    wire sdram_clk;
    wire sdram_cke;
    wire sdram_cs_n;
    integer cycles = 0;
    integer transitions = 0;

    blinking_led1 dut (
        .clk_12m(clk_12m),
        .led1(led1),
        .sdram_clk(sdram_clk),
        .sdram_cke(sdram_cke),
        .sdram_cs_n(sdram_cs_n)
    );

    always #5 clk_12m = ~clk_12m;
    always @(posedge clk_12m) cycles = cycles + 1;

    always @(led1) begin
        if ($time > 0) begin
            transitions = transitions + 1;
            if ((cycles == 12_000_000 && led1 !== 1'b1) ||
                (cycles == 24_000_000 && led1 !== 1'b0) ||
                (cycles != 12_000_000 && cycles != 24_000_000)) begin
                $fatal(1, "Unexpected LED1 transition at cycle %0d", cycles);
            end
        end
    end

    initial begin
        #1;
        if (led1 !== 1'b0 || sdram_clk !== 1'b0 ||
            sdram_cke !== 1'b0 || sdram_cs_n !== 1'b1) begin
            $fatal(1, "Unexpected initial LED1 or SDRAM state");
        end

        repeat (24_000_000) @(posedge clk_12m);
        #1;
        if (transitions != 2 || led1 !== 1'b0) begin
            $fatal(1, "Expected two LED1 transitions, got %0d", transitions);
        end
        $display("PASS: LED1 toggles every 12,000,000 clock cycles");
        $finish;
    end
endmodule
