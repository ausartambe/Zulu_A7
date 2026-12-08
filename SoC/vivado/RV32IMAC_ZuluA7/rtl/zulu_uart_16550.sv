`timescale 1ns / 1ps

module zulu_uart_16550 #(
    parameter logic [15:0] DEFAULT_DIVISOR = 16'd54
) (
    input wire clk, reset,
    input wire valid, write,
    input wire [2:0] address,
    input wire [31:0] write_data,
    input wire [3:0] select,
    output logic ack, err,
    output logic [31:0] read_data,
    input wire rx,
    output logic tx,
    output wire irq,
    output wire tx_full_or_busy
);
    logic [7:0] divisor_low, divisor_high, ier, lcr, mcr, scratch;
    logic fifo_enabled;
    logic [1:0] rx_trigger;
    logic [7:0] tx_fifo [0:15], rx_fifo [0:15];
    logic [3:0] tx_head, tx_tail, rx_head, rx_tail;
    logic [4:0] tx_count, rx_count;
    logic thre_pending, overrun, framing_error;
    logic rx_meta, rx_sync;
    logic tx_active;
    logic [9:0] tx_shift;
    logic [3:0] tx_bits;
    logic [19:0] tx_counter, rx_counter;
    logic [2:0] rx_state;
    logic [3:0] rx_bit;
    logic [7:0] rx_shift;
    logic [25:0] rx_idle_count;

    wire dlab = lcr[7];
    wire [15:0] divisor = {divisor_high, divisor_low};
    wire [19:0] bit_cycles = divisor == 0 ? 20'd16 : {divisor, 4'b0000};
    wire [4:0] fifo_limit = fifo_enabled ? 5'd16 : 5'd1;
    wire [4:0] trigger_level = !fifo_enabled ? 5'd1 :
        rx_trigger == 0 ? 5'd1 : rx_trigger == 1 ? 5'd4 :
        rx_trigger == 2 ? 5'd8 : 5'd14;
    wire [25:0] timeout_cycles = ({6'd0, bit_cycles} << 5) +
                                 ({6'd0, bit_cycles} << 3);
    wire rx_timeout = rx_count != 0 && rx_idle_count >= timeout_cycles;
    wire line_interrupt = ier[2] && (overrun || framing_error);
    wire rx_interrupt = ier[0] && (rx_count >= trigger_level || rx_timeout);
    wire tx_interrupt = ier[1] && thre_pending;
    wire [3:0] interrupt_id = line_interrupt ? 4'h6 :
                              rx_interrupt ? (rx_count >= trigger_level ? 4'h4 : 4'hc) :
                              tx_interrupt ? 4'h2 : 4'h1;
    wire bus_write = valid && write && select[0];
    wire bus_read = valid && !write;
    wire tx_push = bus_write && address == 0 && !dlab && tx_count < fifo_limit;
    wire tx_pop = !tx_active && tx_count != 0;
    wire rx_pop = bus_read && address == 0 && !dlab && rx_count != 0;
    wire rx_push = rx_state == 3 && rx_counter == 0 &&
                   (rx_count < fifo_limit || rx_pop);
    wire reset_rx_fifo = bus_write && address == 2 && write_data[1];
    wire reset_tx_fifo = bus_write && address == 2 && write_data[2];

    assign irq = interrupt_id[0] == 1'b0;
    assign tx_full_or_busy = tx_count != 0 || tx_active;

    always_comb begin
        ack = valid && (!write || (select[0] &&
              !(address == 0 && !dlab && tx_count >= fifo_limit)));
        err = valid && !ack;
        read_data = 0;
        case (address)
            0: read_data = {24'd0, dlab ? divisor_low : (rx_count != 0 ? rx_fifo[rx_head] : 8'd0)};
            1: read_data = {24'd0, dlab ? divisor_high : ier};
            2: read_data = {24'd0, fifo_enabled ? 2'b11 : 2'b00, 2'b00, interrupt_id};
            3: read_data = {24'd0, lcr};
            4: read_data = {24'd0, mcr};
            5: read_data = {24'd0, 1'b0, (tx_count == 0 && !tx_active), (tx_count == 0),
                            1'b0, framing_error, 1'b0, overrun, (rx_count != 0)};
            6: read_data = 0;
            7: read_data = {24'd0, scratch};
            default: read_data = 0;
        endcase
    end

    always_ff @(posedge clk) begin
        if (reset) begin
            divisor_low <= DEFAULT_DIVISOR[7:0];
            divisor_high <= DEFAULT_DIVISOR[15:8];
            ier <= 0; lcr <= 8'h03; mcr <= 0; scratch <= 0;
            fifo_enabled <= 0; rx_trigger <= 0;
            tx_head <= 0; tx_tail <= 0; tx_count <= 0;
            rx_head <= 0; rx_tail <= 0; rx_count <= 0;
            thre_pending <= 1; overrun <= 0; framing_error <= 0;
            rx_meta <= 1; rx_sync <= 1;
            tx <= 1; tx_active <= 0; tx_shift <= 10'h3ff;
            tx_bits <= 0; tx_counter <= 0;
            rx_state <= 0; rx_counter <= 0; rx_bit <= 0; rx_shift <= 0;
            rx_idle_count <= 0;
        end else begin
            rx_meta <= rx;
            rx_sync <= rx_meta;

            if (bus_write) begin
                case (address)
                    0: if (dlab) divisor_low <= write_data[7:0];
                    1: if (dlab) divisor_high <= write_data[7:0];
                       else begin
                           ier <= {4'd0, write_data[3:0]};
                           if (!ier[1] && write_data[1] && tx_count == 0)
                               thre_pending <= 1'b1;
                       end
                    2: begin fifo_enabled <= write_data[0]; rx_trigger <= write_data[7:6]; end
                    3: lcr <= write_data[7:0];
                    4: mcr <= write_data[7:0];
                    7: scratch <= write_data[7:0];
                    default: begin end
                endcase
            end
            if (bus_read && address == 2 && interrupt_id == 4'h2) thre_pending <= 1'b0;
            if (bus_read && address == 5) begin overrun <= 0; framing_error <= 0; end

            if (reset_tx_fifo) begin
                tx_head <= 0; tx_tail <= 0; tx_count <= 0;
                thre_pending <= 1;
            end else begin
                if (tx_push) begin
                    tx_fifo[tx_tail] <= write_data[7:0];
                    tx_tail <= tx_tail + 1'b1;
                    thre_pending <= 0;
                end
                if (tx_pop) begin
                    tx_head <= tx_head + 1'b1;
                    if (tx_count == 1 && !tx_push) thre_pending <= 1;
                end
                case ({tx_push, tx_pop})
                    2'b10: tx_count <= tx_count + 1'b1;
                    2'b01: tx_count <= tx_count - 1'b1;
                    default: begin end
                endcase
            end

            if (tx_pop) begin
                tx_shift <= {1'b1, tx_fifo[tx_head], 1'b0};
                tx <= 0; tx_active <= 1; tx_bits <= 10;
                tx_counter <= bit_cycles - 1'b1;
            end else if (tx_active) begin
                if (tx_counter == 0) begin
                    tx_counter <= bit_cycles - 1'b1;
                    tx <= tx_shift[1];
                    tx_shift <= {1'b1, tx_shift[9:1]};
                    tx_bits <= tx_bits - 1'b1;
                    if (tx_bits == 1) begin tx_active <= 0; tx <= 1; end
                end else tx_counter <= tx_counter - 1'b1;
            end

            if (rx_count == 0 || rx_push || rx_pop) rx_idle_count <= 0;
            else if (!rx_timeout) rx_idle_count <= rx_idle_count + 1'b1;
            if (reset_rx_fifo) begin
                rx_head <= 0; rx_tail <= 0; rx_count <= 0; rx_idle_count <= 0;
            end else begin
                if (rx_pop) rx_head <= rx_head + 1'b1;
                if (rx_push) begin
                    rx_fifo[rx_tail] <= rx_shift;
                    rx_tail <= rx_tail + 1'b1;
                end else if (rx_state == 3 && rx_counter == 0) overrun <= 1;
                case ({rx_push, rx_pop})
                    2'b10: rx_count <= rx_count + 1'b1;
                    2'b01: rx_count <= rx_count - 1'b1;
                    default: begin end
                endcase
            end

            case (rx_state)
                0: if (!rx_sync) begin
                    rx_state <= 1; rx_counter <= (bit_cycles >> 1) - 1'b1;
                end
                1: if (rx_counter == 0) begin
                    if (!rx_sync) begin rx_state <= 2; rx_bit <= 0; rx_counter <= bit_cycles - 1'b1; end
                    else rx_state <= 0;
                end else rx_counter <= rx_counter - 1'b1;
                2: if (rx_counter == 0) begin
                    rx_shift[rx_bit] <= rx_sync;
                    rx_counter <= bit_cycles - 1'b1;
                    if (rx_bit == 7) rx_state <= 3;
                    else rx_bit <= rx_bit + 1'b1;
                end else rx_counter <= rx_counter - 1'b1;
                3: if (rx_counter == 0) begin
                    if (!rx_sync) framing_error <= 1;
                    rx_state <= 0;
                end else rx_counter <= rx_counter - 1'b1;
                default: rx_state <= 0;
            endcase
        end
    end
endmodule
