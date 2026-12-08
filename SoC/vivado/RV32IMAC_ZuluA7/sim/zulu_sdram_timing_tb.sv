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
    time reset_released_at;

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
        @(negedge clk);
        wb_cyc = 1; wb_stb = 1; wb_we = write;
        wb_adr = address; wb_dat_w = data; wb_sel = select;
        while (!wb_ack) @(negedge clk);
        if (wb_err) $fatal(1, "Unexpected SDRAM bus error");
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

        @(negedge clk);
        wb_cyc = 1; wb_stb = 1; wb_we = 1; wb_sel = 4'hf;
        for (integer i = 0; i < 120; i = i + 1) begin
            wb_adr = 32'h80000200 + (i * 4);
            wb_dat_w = i;
            while (!wb_ack) @(negedge clk);
            @(posedge clk); #1;
        end
        wb_cyc = 0; wb_stb = 0;
        repeat (800) @(negedge clk);
        if (refreshes < 3) $fatal(1, "Periodic SDRAM refresh did not run");
        request(0, 32'h800003dc, 0, 0);
        if (value !== 119) $fatal(1, "Back-to-back SDRAM request lost: %h", value);
        $display("PASS: SDRAM power-up, forwarded-clock timing, masked access, continuous requests and refresh");
        $finish;
    end
    initial begin
        #600000;
        $fatal(1, "SDRAM timing test timeout");
    end
endmodule
