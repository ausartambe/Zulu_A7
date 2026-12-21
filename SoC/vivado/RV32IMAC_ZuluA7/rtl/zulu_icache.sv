`timescale 1ns / 1ps

module zulu_icache #(
    parameter integer LINES = 256
) (
    input wire clk, reset, enable, invalidate,
    input wire cpu_valid, cpu_write, cpu_execute,
    input wire [31:0] cpu_address, cpu_write_data,
    input wire [3:0] cpu_write_strobe,
    output logic cpu_ready, cpu_error,
    output logic [31:0] cpu_read_data,
    output logic memory_valid, memory_write,
    output logic [31:0] memory_address, memory_write_data,
    output logic [3:0] memory_write_strobe,
    input wire memory_ready, memory_error,
    input wire [31:0] memory_read_data,
    output logic cache_hit
);
    localparam integer INDEX_BITS = $clog2(LINES);
    logic [27:0] tags [0:LINES-1];
    logic [3:0] valid [0:LINES-1];
    (* ram_style = "distributed" *) logic [31:0] words [0:LINES*4-1];
    logic inhibit_fill;
    wire [INDEX_BITS-1:0] index = cpu_address[4 +: INDEX_BITS];
    wire [1:0] word_index = cpu_address[3:2];
    wire [INDEX_BITS+1:0] word_address = {index, word_index};
    wire [27:0] block = cpu_address[31:4];
    wire cacheable = cpu_address[31:26] == 6'b100000;
    wire same_block = (|valid[index]) && tags[index] == block;

    always_comb begin
        cache_hit = cpu_valid && enable && !invalidate && !cpu_write &&
                    cpu_execute && cacheable && same_block && valid[index][word_index];
        memory_valid = cpu_valid && !cache_hit;
        memory_write = cpu_write;
        memory_address = cpu_address;
        memory_write_data = cpu_write_data;
        memory_write_strobe = cpu_write_strobe;
        cpu_ready = cpu_valid && (cache_hit || memory_ready);
        cpu_error = memory_valid && memory_ready && memory_error;
        cpu_read_data = cache_hit ? words[word_address] : memory_read_data;
    end

    always_ff @(posedge clk) begin
        if (reset) begin
            inhibit_fill <= 0;
            for (integer i = 0; i < LINES; i++)
                valid[i] <= 0;
        end else begin
            if (invalidate && cpu_valid && !cpu_ready)
                inhibit_fill <= 1;
            else if (!cpu_valid || cpu_ready)
                inhibit_fill <= 0;

            if (invalidate) begin
                for (integer i = 0; i < LINES; i++)
                    valid[i] <= 0;
            end else if (cpu_valid && cpu_ready && cpu_write && cacheable && same_block) begin
                valid[index] <= 0;
            end else if (cpu_valid && cpu_ready && enable && cpu_execute &&
                         !cpu_write && cacheable && !cache_hit && !memory_error &&
                         !inhibit_fill) begin
                tags[index] <= block;
                words[word_address] <= memory_read_data;
                if (same_block)
                    valid[index][word_index] <= 1;
                else
                    valid[index] <= 4'b0001 << word_index;
            end
        end
    end
endmodule
