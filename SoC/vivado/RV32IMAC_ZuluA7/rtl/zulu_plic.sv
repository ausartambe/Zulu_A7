`timescale 1ns / 1ps

module zulu_plic (
    input wire clk, reset,
    input wire valid, write,
    input wire [21:0] address,
    input wire [31:0] write_data,
    input wire [3:0] select,
    input wire source_irq,
    output logic ack, err,
    output logic [31:0] read_data,
    output wire machine_irq, supervisor_irq
);
    logic [2:0] priority_value, machine_threshold, supervisor_threshold;
    logic machine_enable, supervisor_enable, pending, in_service, owner;
    wire machine_claimable = pending && machine_enable && priority_value > machine_threshold;
    wire supervisor_claimable = pending && supervisor_enable && priority_value > supervisor_threshold;
    wire machine_claim = valid && !write && address == 22'h200004 && machine_claimable;
    wire supervisor_claim = valid && !write && address == 22'h201004 && supervisor_claimable;

    assign machine_irq = machine_claimable;
    assign supervisor_irq = supervisor_claimable;

    always_comb begin
        ack = 1'b0;
        err = 1'b0;
        read_data = 32'd0;
        if (valid) begin
            case (address)
                22'h000004: begin ack = 1; read_data = {29'd0, priority_value}; end
                22'h001000: begin ack = 1; read_data = {30'd0, pending, 1'b0}; end
                22'h002000: begin ack = 1; read_data = {30'd0, machine_enable, 1'b0}; end
                22'h002080: begin ack = 1; read_data = {30'd0, supervisor_enable, 1'b0}; end
                22'h200000: begin ack = 1; read_data = {29'd0, machine_threshold}; end
                22'h200004: begin ack = 1; read_data = {31'd0, machine_claimable}; end
                22'h201000: begin ack = 1; read_data = {29'd0, supervisor_threshold}; end
                22'h201004: begin ack = 1; read_data = {31'd0, supervisor_claimable}; end
                default: err = 1'b1;
            endcase
            if (write && address == 22'h001000) begin
                ack = 1'b0;
                err = 1'b1;
            end
        end
    end

    always_ff @(posedge clk) begin
        if (reset) begin
            priority_value <= 0;
            machine_threshold <= 0;
            supervisor_threshold <= 0;
            machine_enable <= 0;
            supervisor_enable <= 0;
            pending <= 0;
            in_service <= 0;
            owner <= 0;
        end else begin
            if (source_irq && !pending && !in_service) pending <= 1'b1;
            if (machine_claim || supervisor_claim) begin
                pending <= 1'b0;
                in_service <= 1'b1;
                owner <= supervisor_claim;
            end
            if (valid && write && ack && select[0]) begin
                case (address)
                    22'h000004: priority_value <= write_data[2:0];
                    22'h002000: machine_enable <= write_data[1];
                    22'h002080: supervisor_enable <= write_data[1];
                    22'h200000: machine_threshold <= write_data[2:0];
                    22'h201000: supervisor_threshold <= write_data[2:0];
                    22'h200004: if (write_data == 1 && in_service && !owner) in_service <= 1'b0;
                    22'h201004: if (write_data == 1 && in_service && owner) in_service <= 1'b0;
                    default: begin end
                endcase
            end
        end
    end
endmodule
