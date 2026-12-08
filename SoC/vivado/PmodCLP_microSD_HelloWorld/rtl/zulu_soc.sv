`timescale 1ns / 1ps

module zulu_soc #(
    parameter FIRMWARE_HEX = "firmware/firmware.hex",
    parameter integer CYCLES_PER_MS = 12000,
    parameter integer SPI_HALF_PERIOD = 16,
    parameter integer UART_BIT_CYCLES = 104
) (
    input  wire clk,
    input  wire reset,
    output wire [2:0] led_rgb,
    output wire spi_sck,
    output wire spi_mosi,
    input  wire spi_miso,
    output wire spi_cs_n,
    output wire uart_tx,
    input  wire [29:0] channel_in,
    output wire [29:0] channel_out,
    output wire [29:0] channel_oe,
    input  wire [3:0] pmod_in,
    output wire [3:0] pmod_out,
    output wire [3:0] pmod_oe
);
    logic wb_cyc, wb_stb, wb_we, wb_ack, wb_err;
    logic [31:0] wb_adr, wb_dat_w, wb_dat_r;
    logic [3:0] wb_sel;
    logic [31:0] rom [0:4095];
    (* ram_style = "block" *) logic [31:0] ram [0:16383];
    logic mem_pending, pending_rom;
    logic [31:0] rom_read_data, ram_read_data;
    logic [2:0] rgb;
    logic [29:0] channels, channels_oe;
    logic [3:0] pmod_data, pmod_dir;
    logic [31:0] milliseconds;
    integer ms_counter;
    logic spi_busy, uart_busy;
    logic [7:0] spi_data;
    wire bus_active = wb_cyc && wb_stb;
    wire rom_selected = wb_adr < 32'h00004000;
    wire ram_selected = wb_adr >= 32'h00004000 && wb_adr < 32'h00014000;
    wire gpio_selected = wb_adr[31:8] == 24'hf00000;
    wire spi_selected = wb_adr[31:4] == 28'hf000010;
    wire uart_selected = wb_adr[31:4] == 28'hf000020;
    wire [13:0] ram_index = (wb_adr - 32'h00004000) >> 2;
    wire memory_request = bus_active && !mem_pending &&
                          ((rom_selected && !wb_we) || ram_selected);

    initial $readmemh(FIRMWARE_HEX, rom);

    rv32imac_wb cpu (
        .clk(clk), .reset(reset), .wb_cyc(wb_cyc), .wb_stb(wb_stb),
        .wb_we(wb_we), .wb_adr(wb_adr), .wb_dat_w(wb_dat_w),
        .wb_sel(wb_sel), .wb_ack(wb_ack), .wb_err(wb_err),
        .wb_dat_r(wb_dat_r),
        .irq_software_m(1'b0), .irq_timer_m(1'b0), .irq_external_m(1'b0),
        .irq_software_s(1'b0), .irq_timer_s(1'b0), .irq_external_s(1'b0),
        .time_value(64'd0), .debug_halt_request(1'b0),
        .debug_resume_request(1'b0), .debug_step_request(1'b0),
        .debug_halted(), .debug_program_counter(), .debug_register_index(5'd0),
        .debug_register_data(), .debug_register_write(1'b0),
        .debug_register_write_data(32'd0)
    );

    always_ff @(posedge clk) begin
        if (reset) begin
            mem_pending <= 1'b0;
        end else begin
            mem_pending <= memory_request;
            if (memory_request) pending_rom <= rom_selected;
        end
    end
    always_ff @(posedge clk) begin
        if (memory_request && rom_selected)
            rom_read_data <= rom[wb_adr[13:2]];
        if (memory_request && ram_selected) begin
            ram_read_data <= ram[ram_index];
            if (wb_we) begin
                if (wb_sel[0]) ram[ram_index][7:0] <= wb_dat_w[7:0];
                if (wb_sel[1]) ram[ram_index][15:8] <= wb_dat_w[15:8];
                if (wb_sel[2]) ram[ram_index][23:16] <= wb_dat_w[23:16];
                if (wb_sel[3]) ram[ram_index][31:24] <= wb_dat_w[31:24];
            end
        end
    end

    always_ff @(posedge clk) begin
        if (reset) begin
            rgb <= 0;
            channels <= 0;
            channels_oe <= 0;
            pmod_data <= 0;
            pmod_dir <= 0;
            milliseconds <= 0;
            ms_counter <= 0;
        end else begin
            if (ms_counter == CYCLES_PER_MS - 1) begin
                ms_counter <= 0;
                milliseconds <= milliseconds + 1'b1;
            end else
                ms_counter <= ms_counter + 1;
            if (bus_active && wb_we && gpio_selected) begin
                case (wb_adr[7:2])
                    6'h00: if (wb_sel[0]) rgb <= wb_dat_w[2:0];
                    6'h01: begin
                        if (wb_sel[0]) channels[7:0] <= wb_dat_w[7:0];
                        if (wb_sel[1]) channels[15:8] <= wb_dat_w[15:8];
                        if (wb_sel[2]) channels[23:16] <= wb_dat_w[23:16];
                        if (wb_sel[3]) channels[29:24] <= wb_dat_w[29:24];
                    end
                    6'h02: begin
                        if (wb_sel[0]) channels_oe[7:0] <= wb_dat_w[7:0];
                        if (wb_sel[1]) channels_oe[15:8] <= wb_dat_w[15:8];
                        if (wb_sel[2]) channels_oe[23:16] <= wb_dat_w[23:16];
                        if (wb_sel[3]) channels_oe[29:24] <= wb_dat_w[29:24];
                    end
                    6'h04: if (wb_sel[0]) pmod_data <= wb_dat_w[3:0];
                    6'h05: if (wb_sel[0]) pmod_dir <= wb_dat_w[3:0];
                    default: begin end
                endcase
            end
        end
    end

    zulu_spi #(.HALF_PERIOD(SPI_HALF_PERIOD)) spi (
        .clk(clk), .reset(reset),
        .write_cs(bus_active && wb_we && spi_selected && wb_adr[3:2] == 0 && wb_sel[0]),
        .write_data(bus_active && wb_we && spi_selected && wb_adr[3:2] == 1 && wb_sel[0]),
        .data_in(wb_dat_w[7:0]), .data_out(spi_data), .busy(spi_busy),
        .sck(spi_sck), .mosi(spi_mosi), .miso(spi_miso), .cs_n(spi_cs_n)
    );

    zulu_uart_tx #(.BIT_CYCLES(UART_BIT_CYCLES)) uart (
        .clk(clk), .reset(reset),
        .write_data(bus_active && wb_we && uart_selected && wb_adr[3:2] == 0 && wb_sel[0]),
        .data_in(wb_dat_w[7:0]), .busy(uart_busy), .tx(uart_tx)
    );

    always_comb begin
        wb_ack = 1'b0;
        wb_err = 1'b0;
        wb_dat_r = 0;
        if (bus_active) begin
            if (rom_selected && wb_we) wb_err = 1'b1;
            else if (rom_selected || ram_selected) begin
                wb_ack = mem_pending;
                wb_dat_r = pending_rom ? rom_read_data : ram_read_data;
            end else if (gpio_selected) begin
                wb_ack = 1'b1;
                case (wb_adr[7:2])
                    6'h00: begin
                        wb_dat_r = {29'd0, rgb};
                        if (wb_we && !wb_sel[0]) begin wb_ack = 0; wb_err = 1; end
                    end
                    6'h01: wb_dat_r = {2'd0, channels};
                    6'h02: wb_dat_r = {2'd0, channels_oe};
                    6'h03: begin
                        wb_dat_r = {2'd0, channel_in};
                        if (wb_we) begin wb_ack = 0; wb_err = 1; end
                    end
                    6'h04: begin
                        wb_dat_r = {28'd0, pmod_data};
                        if (wb_we && !wb_sel[0]) begin wb_ack = 0; wb_err = 1; end
                    end
                    6'h05: begin
                        wb_dat_r = {28'd0, pmod_dir};
                        if (wb_we && !wb_sel[0]) begin wb_ack = 0; wb_err = 1; end
                    end
                    6'h06: begin
                        wb_dat_r = {28'd0, pmod_in};
                        if (wb_we) begin wb_ack = 0; wb_err = 1; end
                    end
                    6'h08: begin
                        wb_dat_r = milliseconds;
                        if (wb_we) begin wb_ack = 0; wb_err = 1; end
                    end
                    default: begin wb_ack = 1'b0; wb_err = 1'b1; end
                endcase
            end else if (spi_selected) begin
                case (wb_adr[3:2])
                    2'd0: begin
                        wb_dat_r = {31'd0, spi_cs_n};
                        if (wb_we && (spi_busy || !wb_sel[0])) wb_err = 1;
                        else wb_ack = 1;
                    end
                    2'd1: begin
                        wb_dat_r = {24'd0, spi_data};
                        if (wb_we && (spi_busy || !wb_sel[0])) wb_err = 1;
                        else wb_ack = 1;
                    end
                    2'd2: begin
                        wb_dat_r = {31'd0, spi_busy};
                        if (wb_we) wb_err = 1;
                        else wb_ack = 1;
                    end
                    default: wb_err = 1'b1;
                endcase
            end else if (uart_selected) begin
                case (wb_adr[3:2])
                    2'd0: begin
                        if (!wb_we || uart_busy || !wb_sel[0]) wb_err = 1;
                        else wb_ack = 1;
                    end
                    2'd1: begin
                        wb_dat_r = {30'd0, uart_busy, 1'b0};
                        if (wb_we) wb_err = 1;
                        else wb_ack = 1;
                    end
                    default: wb_err = 1'b1;
                endcase
            end else wb_err = 1'b1;
        end
    end

    assign led_rgb = rgb;
    assign channel_out = channels;
    assign channel_oe = channels_oe;
    assign pmod_out = pmod_data;
    assign pmod_oe = pmod_dir;
endmodule
