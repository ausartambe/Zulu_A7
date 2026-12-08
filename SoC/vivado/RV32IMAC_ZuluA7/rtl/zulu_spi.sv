`timescale 1ns / 1ps

module zulu_spi #(
    parameter integer HALF_PERIOD = 16
) (
    input  wire clk, reset, write_cs, write_data,
    input  wire [7:0] data_in,
    output logic [7:0] data_out,
    output logic busy, sck, mosi, cs_n,
    input  wire miso
);
    logic [7:0] shift;
    logic [2:0] bit_count;
    integer divider;

    always_ff @(posedge clk) begin
        if (reset) begin
            data_out <= 0;
            busy <= 0;
            sck <= 0;
            mosi <= 1;
            cs_n <= 1;
            shift <= 0;
            bit_count <= 0;
            divider <= 0;
        end else begin
            if (write_cs && !busy) cs_n <= data_in[0];
            if (write_data && !busy) begin
                shift <= data_in;
                mosi <= data_in[7];
                bit_count <= 0;
                divider <= 0;
                busy <= 1;
            end
            if (busy) begin
                if (divider == HALF_PERIOD - 1) begin
                    divider <= 0;
                    if (!sck) begin
                        sck <= 1;
                        shift <= {shift[6:0], miso};
                    end else begin
                        sck <= 0;
                        if (bit_count == 7) begin
                            busy <= 0;
                            data_out <= shift;
                            mosi <= 1;
                        end else begin
                            bit_count <= bit_count + 1'b1;
                            mosi <= shift[7];
                        end
                    end
                end else divider <= divider + 1;
            end
        end
    end
endmodule
