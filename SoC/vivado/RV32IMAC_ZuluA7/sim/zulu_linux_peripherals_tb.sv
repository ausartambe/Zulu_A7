`timescale 1ns / 1ps

module zulu_linux_peripherals_tb;
    logic clk = 0, reset = 1;
    logic clint_valid = 0, clint_write = 0;
    logic [15:0] clint_address = 0;
    logic [31:0] clint_wdata = 0;
    logic [3:0] clint_sel = 4'hf;
    wire clint_ack, clint_err, software_irq, timer_irq;
    wire [31:0] clint_rdata;
    wire [63:0] time_value;
    logic plic_valid = 0, plic_write = 0, source_irq = 0;
    logic [21:0] plic_address = 0;
    logic [31:0] plic_wdata = 0;
    wire plic_ack, plic_err, machine_irq, supervisor_irq;
    wire [31:0] plic_rdata;

    always #5 clk = ~clk;
    zulu_clint #(.CLOCKS_PER_TICK(4)) clint (
        .clk(clk), .reset(reset), .valid(clint_valid), .write(clint_write),
        .address(clint_address), .write_data(clint_wdata), .select(clint_sel),
        .ack(clint_ack), .err(clint_err), .read_data(clint_rdata),
        .software_irq(software_irq), .timer_irq(timer_irq), .time_value(time_value)
    );
    zulu_plic plic (
        .clk(clk), .reset(reset), .valid(plic_valid), .write(plic_write),
        .address(plic_address), .write_data(plic_wdata), .select(4'hf),
        .source_irq(source_irq), .ack(plic_ack), .err(plic_err), .read_data(plic_rdata),
        .machine_irq(machine_irq), .supervisor_irq(supervisor_irq)
    );

    task automatic clint_store(input [15:0] address, input [31:0] value);
        @(negedge clk);
        clint_valid = 1; clint_write = 1; clint_address = address; clint_wdata = value;
        #1; if (!clint_ack || clint_err) $fatal(1, "CLINT store error %h", address);
        @(negedge clk);
        clint_valid = 0; clint_write = 0;
    endtask

    task automatic plic_store(input [21:0] address, input [31:0] value);
        @(negedge clk);
        plic_valid = 1; plic_write = 1; plic_address = address; plic_wdata = value;
        #1; if (!plic_ack || plic_err) $fatal(1, "PLIC store error %h", address);
        @(negedge clk);
        plic_valid = 0; plic_write = 0;
    endtask

    task automatic plic_load(input [21:0] address, input [31:0] expected);
        @(negedge clk);
        plic_valid = 1; plic_write = 0; plic_address = address;
        #1; if (!plic_ack || plic_err || plic_rdata !== expected)
            $fatal(1, "PLIC read %h: got %h expected %h", address, plic_rdata, expected);
        @(negedge clk);
        plic_valid = 0;
    endtask

    initial begin
        repeat (3) @(negedge clk);
        reset = 0;
        repeat (8) @(negedge clk);
        if (time_value != 2 || timer_irq || software_irq)
            $fatal(1, "CLINT reset or timebase mismatch");
        clint_store(16'h0000, 1);
        if (!software_irq) $fatal(1, "CLINT software interrupt did not assert");
        clint_store(16'h0000, 0);
        if (software_irq) $fatal(1, "CLINT software interrupt did not clear");
        clint_store(16'h4000, 20);
        clint_store(16'h4004, 0);
        if (timer_irq) $fatal(1, "CLINT timer asserted prematurely");
        wait (timer_irq);
        clint_store(16'h4004, 32'hffffffff);
        if (timer_irq) $fatal(1, "CLINT timer failed to clear");

        plic_store(22'h000004, 3);
        plic_store(22'h002000, 2);
        plic_store(22'h002080, 2);
        plic_store(22'h201000, 3);
        @(negedge clk); source_irq = 1;
        repeat (2) @(negedge clk);
        if (!machine_irq || supervisor_irq) $fatal(1, "PLIC enable/threshold mismatch");
        plic_load(22'h200004, 1);
        if (machine_irq) $fatal(1, "PLIC claim did not clear pending");
        plic_store(22'h201004, 1);
        repeat (2) @(negedge clk);
        if (machine_irq) $fatal(1, "Wrong PLIC context completed interrupt");
        plic_store(22'h200004, 1);
        repeat (2) @(negedge clk);
        if (!machine_irq) $fatal(1, "PLIC did not re-pend asserted level");
        plic_store(22'h002000, 0);
        plic_store(22'h201000, 0);
        if (!supervisor_irq || machine_irq) $fatal(1, "PLIC supervisor interrupt mismatch");
        plic_load(22'h201004, 1);
        @(negedge clk); source_irq = 0;
        plic_store(22'h201004, 1);
        repeat (2) @(negedge clk);
        if (machine_irq || supervisor_irq) $fatal(1, "PLIC interrupt remained asserted");
        $display("PASS: CLINT time/interrupts and PLIC priority/claim/complete");
        $finish;
    end
    initial begin
        #100000;
        $fatal(1, "Peripheral test timeout");
    end
endmodule
