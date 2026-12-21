`timescale 1ns / 1ps

module zulu_spi_clock_tb;
    logic clk = 0, reset = 1, write_cs = 0, write_data = 0, write_fast_mode = 0;
    logic [7:0] data_in = 0;
    wire [7:0] data_out;
    wire busy, sck, mosi, cs_n, fast_mode;
    realtime edge_time;

    always #10 clk = ~clk;
    zulu_spi #(.HALF_PERIOD(63), .FAST_HALF_PERIOD(13)) dut (
        .clk(clk), .reset(reset), .write_cs(write_cs), .write_data(write_data),
        .write_fast_mode(write_fast_mode), .data_in(data_in), .data_out(data_out),
        .busy(busy), .sck(sck), .mosi(mosi), .cs_n(cs_n), .fast_mode(fast_mode),
        .miso(mosi)
    );

    task automatic set_cs(input bit value);
        begin
            @(negedge clk); data_in = value; write_cs = 1;
            @(negedge clk); write_cs = 0;
        end
    endtask

    task automatic set_mode(input bit value);
        begin
            @(negedge clk); data_in = value; write_fast_mode = 1;
            @(negedge clk); write_fast_mode = 0;
        end
    endtask

    task automatic transfer(input [7:0] value, input integer half_period);
        begin
            @(negedge clk); data_in = value; write_data = 1;
            @(negedge clk); write_data = 0;
            if (!busy) $fatal(1, "SPI transfer did not start");
            for (integer bit_index = 0; bit_index < 8; bit_index = bit_index + 1) begin
                @(posedge sck);
                if (bit_index != 0 && $realtime - edge_time != half_period * 20.0)
                    $fatal(1, "SPI low half-period was %0.1f ns, expected %0d clocks",
                           $realtime - edge_time, half_period);
                edge_time = $realtime;
                @(negedge sck);
                if ($realtime - edge_time != half_period * 20.0)
                    $fatal(1, "SPI high half-period was %0.1f ns, expected %0d clocks",
                           $realtime - edge_time, half_period);
                edge_time = $realtime;
            end
            @(negedge clk);
            if (busy || data_out != value)
                $fatal(1, "SPI loopback failed: busy=%b received=%h", busy, data_out);
        end
    endtask

    initial begin
        repeat (3) @(negedge clk);
        reset = 0;
        fork
            transfer(8'ha5, 63);
            begin
                wait (busy);
                set_mode(1);
                if (fast_mode) $fatal(1, "Clock mode changed during a transfer");
            end
        join
        set_cs(0);
        set_mode(1);
        if (fast_mode) $fatal(1, "Clock mode changed with chip select active");
        set_cs(1);
        set_mode(1);
        if (!fast_mode) $fatal(1, "Fast clock was not enabled");
        transfer(8'h3c, 13);
        @(negedge clk); reset = 1;
        @(negedge clk);
        if (fast_mode || busy || sck || !cs_n)
            $fatal(1, "SPI reset did not restore the slow idle state");
        $display("PASS: SPI 63/13-cycle half-periods, loopback, deselected switching, and reset");
        $finish;
    end
    initial begin
        #200000;
        $fatal(1, "SPI clock test timeout");
    end
endmodule
