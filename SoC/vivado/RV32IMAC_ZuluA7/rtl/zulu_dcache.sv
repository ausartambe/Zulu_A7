`timescale 1ns / 1ps

module zulu_dcache (
    input wire clk, reset, enable,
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
    localparam integer LINES = 512;
    logic [27:0] tags [0:LINES-1];
    logic [3:0] valid [0:LINES-1];
    (* ram_style = "distributed" *) logic [31:0] words [0:LINES*4-1];
    wire [8:0] index = cpu_address[12:4];
    wire [1:0] word_index = cpu_address[3:2];
    wire [10:0] word_address = {index, word_index};
    wire [27:0] block = cpu_address[31:4];
    wire cacheable = cpu_address[31:26] == 6'b100000;
    wire same_block = (|valid[index]) && tags[index] == block;

    always_comb begin
        cache_hit = cpu_valid && enable && !cpu_write && !cpu_execute &&
                    cacheable && same_block && valid[index][word_index];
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
            for (integer i = 0; i < LINES; i++)
                valid[i] <= 0;
        end else if (cpu_valid && cpu_ready && cpu_write && cacheable && same_block) begin
            if (!enable || memory_error) begin
                valid[index] <= 0;
            end else if (valid[index][word_index]) begin
                for (integer b = 0; b < 4; b++)
                    if (cpu_write_strobe[b])
                        words[word_address][8*b +: 8] <= cpu_write_data[8*b +: 8];
            end
        end else if (cpu_valid && cpu_ready && enable && !cpu_write &&
                     !cpu_execute && cacheable && !cache_hit && !memory_error) begin
            tags[index] <= block;
            words[word_address] <= memory_read_data;
            if (same_block)
                valid[index][word_index] <= 1;
            else
                valid[index] <= 4'b0001 << word_index;
        end
    end
endmodule
