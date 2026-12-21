`timescale 1ns / 1ps

module zulu_cache_reuse_counter #(
    parameter integer LINES = 256
) (
    input wire clk, reset, enable, request,
    input wire [31:0] address,
    output logic [63:0] hits, misses
);
    localparam integer INDEX_BITS = $clog2(LINES);
    logic [LINES-1:0] valid;
    logic [27:0] tags [0:LINES-1];
    wire [INDEX_BITS-1:0] index = address[4 +: INDEX_BITS];
    wire [27:0] block = address[31:4];

    always_ff @(posedge clk) begin
        if (reset) begin
            hits <= 0;
            misses <= 0;
            valid <= '0;
        end else if (enable && request) begin
            if (valid[index] && tags[index] == block)
                hits <= hits + 1;
            else begin
                misses <= misses + 1;
                valid[index] <= 1;
                tags[index] <= block;
            end
        end
    end
endmodule
