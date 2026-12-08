`timescale 1ns / 1ps

module zulu_clint #(
    parameter integer CLOCKS_PER_TICK = 100
) (
    input wire clk, reset,
    input wire valid, write,
    input wire [15:0] address,
    input wire [31:0] write_data,
    input wire [3:0] select,
    output logic ack, err,
    output logic [31:0] read_data,
    output logic software_irq, timer_irq,
    output logic [63:0] time_value
);
    logic [63:0] time_compare;
    logic [31:0] tick_count;

    function automatic [31:0] merge_bytes(
        input [31:0] old_value, new_value, input [3:0] byte_select
    );
        integer i;
        begin
            merge_bytes = old_value;
            for (i = 0; i < 4; i = i + 1)
                if (byte_select[i])
                    merge_bytes[i*8 +: 8] = new_value[i*8 +: 8];
        end
    endfunction

    always_comb begin
        ack = 1'b0;
        err = 1'b0;
        read_data = 32'd0;
        if (valid) begin
            case (address)
                16'h0000: begin ack = 1'b1; read_data = {31'd0, software_irq}; end
                16'h4000: begin ack = 1'b1; read_data = time_compare[31:0]; end
                16'h4004: begin ack = 1'b1; read_data = time_compare[63:32]; end
                16'hbff8: begin ack = 1'b1; read_data = time_value[31:0]; end
                16'hbffc: begin ack = 1'b1; read_data = time_value[63:32]; end
                default: err = 1'b1;
            endcase
        end
    end

    assign timer_irq = time_value >= time_compare;

    always_ff @(posedge clk) begin
        if (reset) begin
            software_irq <= 1'b0;
            time_value <= 64'd0;
            time_compare <= 64'hffffffffffffffff;
            tick_count <= 0;
        end else begin
            if (tick_count == CLOCKS_PER_TICK - 1) begin
                tick_count <= 0;
                time_value <= time_value + 1'b1;
            end else tick_count <= tick_count + 1'b1;
            if (valid && write && ack) begin
                case (address)
                    16'h0000: if (select[0]) software_irq <= write_data[0];
                    16'h4000: time_compare[31:0] <= merge_bytes(time_compare[31:0], write_data, select);
                    16'h4004: time_compare[63:32] <= merge_bytes(time_compare[63:32], write_data, select);
                    16'hbff8: time_value <= {
                        time_value[63:32], merge_bytes(time_value[31:0], write_data, select)};
                    16'hbffc: time_value <= {
                        merge_bytes(time_value[63:32], write_data, select), time_value[31:0]};
                    default: begin end
                endcase
            end
        end
    end
endmodule
