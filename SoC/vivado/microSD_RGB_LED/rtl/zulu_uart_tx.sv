`timescale 1ns / 1ps

module zulu_uart_tx #(
    parameter integer BIT_CYCLES = 104
) (
    input wire clk, reset, write_data,
    input wire [7:0] data_in,
    output logic busy, tx
);
    logic [9:0] shift;
    logic [3:0] bits_left;
    integer counter;

    always_ff @(posedge clk) begin
        if (reset) begin
            shift <= 10'h3ff;
            bits_left <= 0;
            counter <= 0;
            busy <= 0;
            tx <= 1;
        end else if (write_data && !busy) begin
            shift <= {1'b1, data_in, 1'b0};
            bits_left <= 10;
            counter <= BIT_CYCLES - 1;
            busy <= 1;
            tx <= 0;
        end else if (busy) begin
            if (counter == 0) begin
                counter <= BIT_CYCLES - 1;
                shift <= {1'b1, shift[9:1]};
                tx <= shift[1];
                bits_left <= bits_left - 1'b1;
                if (bits_left == 1) busy <= 0;
            end else counter <= counter - 1;
        end
    end
endmodule
