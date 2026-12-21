`timescale 1ns / 1ps

module zulu_cache_reuse_tb;
    logic clk = 0, reset = 1, enable = 1, request = 0;
    logic [31:0] address = 0;
    wire [63:0] hits, misses;

    always #10 clk = ~clk;
    zulu_cache_reuse_counter #(.LINES(256)) dut (
        .clk(clk), .reset(reset), .enable(enable),
        .request(request), .address(address), .hits(hits), .misses(misses)
    );

    task automatic access(input logic [31:0] a);
        @(negedge clk);
        address = a;
        request = 1;
    endtask

    initial begin
        repeat (2) @(negedge clk);
        reset = 0;
        access(32'h80000000);
        access(32'h80000004);
        access(32'h80000010);
        access(32'h80001000);
        access(32'h80000000);
        access(32'h80000004);
        @(negedge clk);
        request = 0;
        #1;
        if (hits != 2 || misses != 4)
            $fatal(1, "Cache reuse counter: hits=%0d misses=%0d", hits, misses);
        enable = 0;
        request = 1;
        repeat (2) @(negedge clk);
        if (hits != 2 || misses != 4)
            $fatal(1, "Disabled counter recorded requests");
        request = 0;
        reset = 1;
        @(negedge clk);
        if (hits != 0 || misses != 0)
            $fatal(1, "Counter reset failed");
        reset = 0;
        enable = 1;
        access(32'h80000004);
        @(negedge clk);
        request = 0;
        if (hits != 0 || misses != 1)
            $fatal(1, "Counter reset retained stale tags");
        $display("PASS: cold misses, line reuse, conflicts, enable and reset");
        $finish;
    end
endmodule
