`timescale 1ns / 1ps

module zulu_sdram_model #(
    parameter real CLOCK_PERIOD_NS = 10.0,
    parameter integer MAX_REFRESH_CYCLES = 780
) (
    input wire clk, cke, cs_n, ras_n, cas_n, we_n, init_done,
    input wire [1:0] ba, dqm,
    input wire [12:0] addr,
    inout wire [15:0] dq,
    output integer refreshes
);
    logic [15:0] model_dq = 0;
    logic [1:0] model_oe = 0;
    logic [15:0] memory [0:8191];
    logic [12:0] row [0:3];
    integer active_cycle [0:3], available_cycle [0:3];
    integer cycle = 0, refresh_cycle = 0, last_refresh = -100;
    integer index, due, bank;
    assign dq[7:0] = model_oe[0] ? model_dq[7:0] : 8'hzz;
    assign dq[15:8] = model_oe[1] ? model_dq[15:8] : 8'hzz;
    initial begin
        refreshes = 0;
        for (integer i = 0; i < 8192; i = i + 1) memory[i] = 0;
        for (integer b = 0; b < 4; b = b + 1) begin
            row[b] = 0; active_cycle[b] = -100; available_cycle[b] = 0;
        end
    end
    always @(posedge clk) begin
        cycle = cycle + 1;
        if (cke && !cs_n) begin
            bank = ba;
            case ({ras_n, cas_n, we_n})
                3'b011: begin
                    if (cycle < available_cycle[bank])
                        $fatal(1, "ACTIVATE before tRC/tRP for bank %0d", bank);
                    if (cycle - last_refresh < 7)
                        $fatal(1, "ACTIVATE before tRFC");
                    active_cycle[bank] = cycle;
                    row[bank] = addr;
                end
                3'b101, 3'b100: begin
                    if (cycle - active_cycle[bank] < 3)
                        $fatal(1, "READ/WRITE before tRCD");
                    if (!addr[10]) $fatal(1, "Expected auto-precharge");
                    index = bank * 2048 + row[bank][0] * 1024 + addr[9:0];
                    if (!we_n) begin
                        if (!dqm[0]) memory[index][7:0] = dq[7:0];
                        if (!dqm[1]) memory[index][15:8] = dq[15:8];
                        due = cycle + 2;
                    end else begin
                        // CAS 3, burst length 1: the data window starts at
                        // the second SDRAM edge after READ. Do not assume
                        // tOH guarantees data after the output starts disabling.
                        model_dq <= #(2 * CLOCK_PERIOD_NS) 16'hxxxx;
                        model_oe <= #(2 * CLOCK_PERIOD_NS) ~dqm;
                        model_dq <= #(2 * CLOCK_PERIOD_NS + 5.4) memory[index];
                        model_dq <= #(3 * CLOCK_PERIOD_NS) 16'hxxxx;
                        model_oe <= #(3 * CLOCK_PERIOD_NS + 5.4) 2'b00;
                        due = cycle + 1;
                    end
                    if (due < active_cycle[bank] + 5) due = active_cycle[bank] + 5;
                    available_cycle[bank] = due + 3;
                end
                3'b001: begin
                    if (cycle - last_refresh < 7) $fatal(1, "REFRESH before tRFC");
                    last_refresh = cycle;
                    if (init_done) begin
                    for (integer b = 0; b < 4; b = b + 1)
                        if (cycle < available_cycle[b])
                            $fatal(1, "REFRESH while bank %0d is active", b);
                    if (refresh_cycle && cycle - refresh_cycle > MAX_REFRESH_CYCLES)
                        $fatal(1, "Refresh spacing was %0d cycles", cycle - refresh_cycle);
                    refresh_cycle = cycle;
                    refreshes = refreshes + 1;
                    end
                end
                default: begin end
            endcase
        end
    end
endmodule
