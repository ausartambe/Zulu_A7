`timescale 1ns / 1ps

module zulu_sdram_timing_tb;
    logic clk = 0, capture_clk = 0, reset = 1;
    logic wb_cyc = 0, wb_stb = 0, wb_we = 0;
    logic [31:0] wb_adr = 0, wb_dat_w = 0;
    logic [3:0] wb_sel = 0;
    wire wb_ack, wb_err, init_done;
    wire [31:0] wb_dat_r;
    wire sdram_clk = ~clk;
    wire sdram_cke, sdram_cs_n, sdram_ras_n, sdram_cas_n, sdram_we_n;
    wire [1:0] sdram_ba, sdram_dqm;
    wire [12:0] sdram_addr;
    tri [15:0] sdram_dq;
    wire [31:0] refreshes;
    logic [31:0] value;
    logic [31:0] masked_expected, test_address, test_pattern;
    time reset_released_at, continuous_started;
    integer read_min = 99999, read_max = 0, read_count = 0;
    integer write_min = 99999, write_max = 0, write_count = 0;

    always #10 clk = ~clk;
    initial begin
        #5;
        forever #10 capture_clk = ~capture_clk;
    end

    always @(posedge sdram_clk) begin
        if (!reset && sdram_cke && !sdram_cs_n &&
            {sdram_ras_n, sdram_cas_n, sdram_we_n} != 3'b111 &&
            $time - reset_released_at < 200000)
            $fatal(1, "SDRAM command issued before the 200 us power-up delay");
    end

    zulu_sdram_controller #(.CLOCK_FREQUENCY_HZ(50_000_000)) dut (
        .clk(clk), .capture_clk(capture_clk), .reset(reset),
        .wb_cyc(wb_cyc), .wb_stb(wb_stb), .wb_we(wb_we),
        .wb_adr(wb_adr), .wb_dat_w(wb_dat_w), .wb_sel(wb_sel),
        .wb_ack(wb_ack), .wb_err(wb_err), .wb_dat_r(wb_dat_r),
        .init_done(init_done), .sdram_cke(sdram_cke), .sdram_cs_n(sdram_cs_n),
        .sdram_ras_n(sdram_ras_n), .sdram_cas_n(sdram_cas_n), .sdram_we_n(sdram_we_n),
        .sdram_ba(sdram_ba), .sdram_addr(sdram_addr), .sdram_dq(sdram_dq),
        .sdram_dqm(sdram_dqm)
    );
    zulu_sdram_model #(.CLOCK_PERIOD_NS(20.0), .MAX_REFRESH_CYCLES(390)) model (
        .clk(sdram_clk), .cke(sdram_cke), .cs_n(sdram_cs_n),
        .ras_n(sdram_ras_n), .cas_n(sdram_cas_n), .we_n(sdram_we_n),
        .ba(sdram_ba), .dqm(sdram_dqm), .addr(sdram_addr), .dq(sdram_dq),
        .init_done(init_done), .refreshes(refreshes)
    );

    task automatic request(input bit write, input [31:0] address,
                           input [31:0] data, input [3:0] select);
        time started;
        integer latency;
        @(negedge clk);
        wb_cyc = 1; wb_stb = 1; wb_we = write;
        wb_adr = address; wb_dat_w = data; wb_sel = select;
        started = $time;
        while (!wb_ack) @(negedge clk);
        if (wb_err) $fatal(1, "Unexpected SDRAM bus error");
        latency = ($time - started) / 20;
        if (latency < 1) $fatal(1, "Invalid SDRAM request timing");
        if (write) begin
            write_count = write_count + 1;
            if (latency < write_min) write_min = latency;
            if (latency > write_max) write_max = latency;
        end else begin
            read_count = read_count + 1;
            if (latency < read_min) read_min = latency;
            if (latency > read_max) read_max = latency;
        end
        value = wb_dat_r;
        @(negedge clk); wb_cyc = 0; wb_stb = 0;
    endtask

    initial begin
        repeat (4) @(negedge clk);
        reset = 0;
        reset_released_at = $time;
        wait (init_done);
        request(1, 32'h80000100, 32'h11223344, 4'hf);
        request(0, 32'h80000100, 0, 0);
        if (value !== 32'h11223344) $fatal(1, "SDRAM full-word read: %h", value);
        request(1, 32'h80000102, 32'h00aa0000, 4'b0100);
        request(0, 32'h80000102, 0, 0);
        if (value !== 32'h11aa3344) $fatal(1, "SDRAM byte alignment/read: %h", value);
        request(1, 32'h81000000, 32'h55667788, 4'hf);
        request(0, 32'h81000000, 0, 0);
        if (value !== 32'h55667788) $fatal(1, "SDRAM bank read: %h", value);

        for (integer mask = 0; mask < 16; mask = mask + 1) begin
            request(1, 32'h80000180, 32'h11223344, 4'hf);
            request(1, 32'h80000180, 32'ha1b2c3d4, mask[3:0]);
            masked_expected = 32'h11223344;
            for (integer byte_index = 0; byte_index < 4; byte_index = byte_index + 1)
                if (mask & (1 << byte_index))
                    masked_expected[byte_index * 8 +: 8] =
                        (32'ha1b2c3d4 >> (byte_index * 8));
            request(0, 32'h80000180, 0, 0);
            if (value !== masked_expected)
                $fatal(1, "SDRAM mask %h read %h expected %h", mask[3:0], value, masked_expected);
        end

        for (integer i = 0; i < 64; i = i + 1) begin
            request(1, 32'h80000400 + (i * 4), i ^ 32'h5a5a1234, 4'hf);
            request(0, 32'h80000400 + (i * 4), 0, 0);
            if (value !== (i ^ 32'h5a5a1234))
                $fatal(1, "SDRAM latency sample read: %h", value);
        end

        for (integer bank = 0; bank < 4; bank = bank + 1)
            for (integer row = 0; row < 2; row = row + 1)
                for (integer last = 0; last < 2; last = last + 1) begin
                    test_address = 32'h80000000 + (bank << 24) + (row << 11) +
                                   (last ? 2044 : 0);
                    test_pattern = 32'hc0010000 ^ (bank << 16) ^ (row << 8) ^ last;
                    request(1, test_address, test_pattern, 4'hf);
                    request(0, test_address, 0, 0);
                    if (value !== test_pattern)
                        $fatal(1, "SDRAM bank/row boundary %h read %h",
                               test_address, value);
                end

        @(negedge clk);
        wb_cyc = 1; wb_stb = 1; wb_we = 1; wb_sel = 4'hf;
        continuous_started = $time;
        for (integer i = 0; i < 120; i = i + 1) begin
            wb_adr = 32'h80000200 + (i * 4);
            wb_dat_w = i;
            while (!wb_ack) @(negedge clk);
            @(posedge clk); #1;
        end
        wb_cyc = 0; wb_stb = 0;
        if (($time - continuous_started) > 120 * 27 * 20)
            $fatal(1, "Continuous SDRAM writes exceeded baseline throughput");
        repeat (800) @(negedge clk);
        if (refreshes < 3) $fatal(1, "Periodic SDRAM refresh did not run");
        request(0, 32'h800003dc, 0, 0);
        if (value !== 119) $fatal(1, "Back-to-back SDRAM request lost: %h", value);
        if (read_min > 25 || read_max > 33 || write_min > 25 || write_max > 33)
            $fatal(1, "SDRAM request latency regressed: reads=%0d..%0d writes=%0d..%0d",
                   read_min, read_max, write_min, write_max);

        @(negedge clk);
        wb_cyc = 1; wb_stb = 1; wb_we = 1; wb_sel = 4'hf;
        wb_adr = 32'h80000100; wb_dat_w = 32'h12345678;
        wait (dut.dq_tristate == 16'h0000);
        #1 reset = 1;
        #1;
        if (sdram_cke !== 0 || sdram_cs_n !== 1 || sdram_dq !== 16'hzzzz)
            $fatal(1, "SDRAM pins were not parked on reset during a write");
        @(negedge clk);
        wb_cyc = 0; wb_stb = 0;
        repeat (3) @(negedge clk);
        reset = 0;
        reset_released_at = $time;
        wait (init_done);
        request(1, 32'h80000100, 32'hcafebabe, 4'hf);
        request(0, 32'h80000100, 0, 0);
        if (value !== 32'hcafebabe) $fatal(1, "SDRAM access after reset: %h", value);
        $display("SDRAM model request-to-ack cycles: reads=%0d min=%0d max=%0d writes=%0d min=%0d max=%0d",
                 read_count, read_min, read_max, write_count, write_min, write_max);
        $display("PASS: SDRAM power-up, forwarded-clock timing, masked access, continuous requests and refresh");
        $finish;
    end
    initial begin
        #650000;
        $fatal(1, "SDRAM timing test timeout");
    end
endmodule
