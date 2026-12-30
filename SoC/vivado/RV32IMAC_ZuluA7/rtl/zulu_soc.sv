`timescale 1ns / 1ps

module zulu_soc #(
    parameter FIRMWARE_HEX = "firmware/firmware.hex",
    parameter integer CYCLES_PER_MS = 12000,
    parameter integer SPI_HALF_PERIOD = 16,
    parameter integer UART_BIT_CYCLES = 104,
    parameter integer ENABLE_LINUX = 0,
    parameter integer CLOCKS_PER_TIME_TICK = 100,
    parameter integer SDRAM_CLOCK_FREQUENCY_HZ = 100_000_000,
    parameter integer SDRAM_POWERUP_DELAY_CYCLES = SDRAM_CLOCK_FREQUENCY_HZ / 5_000,
    parameter logic [15:0] UART_DEFAULT_DIVISOR = 16'd54,
    parameter integer ENABLE_ICACHE = 0,
    parameter integer ENABLE_DCACHE = 0
) (
    input  wire clk,
    input  wire capture_clk,
    input  wire reset,
    output wire [2:0] led_rgb,
    output wire spi_sck,
    output wire spi_mosi,
    input  wire spi_miso,
    output wire spi_cs_n,
    output wire uart_tx,
    input  wire uart_rx,
    input  wire [29:0] channel_in,
    output wire [29:0] channel_out,
    output wire [29:0] channel_oe,
    input  wire [3:0] pmod_in,
    output wire [3:0] pmod_out,
    output wire [3:0] pmod_oe,
    output wire sdram_cke, sdram_cs_n, sdram_ras_n, sdram_cas_n, sdram_we_n,
    output wire [1:0] sdram_ba, sdram_dqm,
    output wire [12:0] sdram_addr,
    inout wire [15:0] sdram_dq
);
    wire wb_cyc, wb_stb, wb_we, wb_execute, instruction_cache_invalidate;
    logic wb_ack, wb_err;
    wire [31:0] wb_adr, wb_dat_w;
    logic [31:0] wb_dat_r;
    wire [3:0] wb_sel;
    logic [31:0] rom [0:4095];
    (* ram_style = "block" *) logic [31:0] ram [0:16383];
    logic mem_pending, pending_rom;
    logic [31:0] rom_read_data, ram_read_data;
    logic [2:0] rgb;
    logic [29:0] channels, channels_oe;
    logic [3:0] pmod_data, pmod_dir;
    logic [31:0] milliseconds;
    integer ms_counter;
    wire spi_busy, spi_fast_mode, uart_busy;
    wire [7:0] spi_data;
    wire bus_active = wb_cyc && wb_stb;
    wire rom_selected = wb_adr < 32'h00004000;
    wire ram_selected = wb_adr >= 32'h00004000 && wb_adr < 32'h00014000;
    wire gpio_selected = wb_adr[31:8] == 24'hf00000;
    wire spi_selected = wb_adr[31:4] == 28'hf000010;
    wire uart_selected = wb_adr[31:4] == 28'hf000020;
    wire clint_selected = ENABLE_LINUX && wb_adr[31:16] == 16'h0200;
    wire plic_selected = ENABLE_LINUX && wb_adr[31:22] == 10'h030;
    wire linux_uart_selected = ENABLE_LINUX && wb_adr[31:12] == 20'h10000;
    wire sdram_selected = ENABLE_LINUX && wb_adr[31:26] == 6'b100000;
    wire clint_ack, clint_err, plic_ack, plic_err, uart_linux_ack, uart_linux_err;
    wire sdram_ack, sdram_err, software_irq, timer_irq, machine_irq, supervisor_irq;
    wire [31:0] clint_data, plic_data, uart_linux_data, sdram_data;
    wire ic_memory_valid, ic_memory_ready, ic_memory_error;
    wire [31:0] ic_memory_data;
    wire sdram_memory_valid, sdram_memory_ack, sdram_memory_err;
    wire [31:0] sdram_memory_data;
    wire [63:0] time_value;
    wire [13:0] ram_index = (wb_adr - 32'h00004000) >> 2;
    wire memory_request = bus_active && !mem_pending &&
                          ((rom_selected && !wb_we) || ram_selected);

    initial $readmemh(FIRMWARE_HEX, rom);

    rv32imac_wb cpu (
        .clk(clk), .reset(reset), .wb_cyc(wb_cyc), .wb_stb(wb_stb),
        .wb_we(wb_we), .wb_execute(wb_execute),
        .instruction_cache_invalidate(instruction_cache_invalidate),
        .wb_adr(wb_adr), .wb_dat_w(wb_dat_w),
        .wb_sel(wb_sel), .wb_ack(wb_ack), .wb_err(wb_err),
        .wb_dat_r(wb_dat_r),
        .irq_software_m(software_irq), .irq_timer_m(timer_irq), .irq_external_m(machine_irq),
        .irq_software_s(1'b0), .irq_timer_s(1'b0), .irq_external_s(supervisor_irq),
        .time_value(time_value), .debug_halt_request(1'b0),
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
        .write_fast_mode(ENABLE_LINUX && bus_active && wb_we && spi_selected &&
                         wb_adr[3:2] == 3 && wb_sel == 4'hf && wb_dat_w[31:1] == 0),
        .data_in(wb_dat_w[7:0]), .data_out(spi_data), .busy(spi_busy),
        .sck(spi_sck), .mosi(spi_mosi), .miso(spi_miso), .cs_n(spi_cs_n),
        .fast_mode(spi_fast_mode)
    );

    generate if (ENABLE_LINUX != 0 && ENABLE_ICACHE != 0) begin : with_icache
        wire cache_ready, cache_error;
        zulu_icache icache (
            .clk(clk), .reset(reset), .enable(1'b1),
            .invalidate(instruction_cache_invalidate),
            .cpu_valid(bus_active && sdram_selected), .cpu_write(wb_we),
            .cpu_execute(wb_execute), .cpu_address(wb_adr),
            .cpu_write_data(wb_dat_w), .cpu_write_strobe(wb_sel),
            .cpu_ready(cache_ready), .cpu_error(cache_error), .cpu_read_data(sdram_data),
            .memory_valid(ic_memory_valid), .memory_write(), .memory_address(),
            .memory_write_data(), .memory_write_strobe(),
            .memory_ready(ic_memory_ready),
            .memory_error(ic_memory_error), .memory_read_data(ic_memory_data),
            .cache_hit()
        );
        assign sdram_ack = cache_ready && !cache_error;
        assign sdram_err = cache_ready && cache_error;
    end else begin : without_icache
        assign ic_memory_valid = bus_active && sdram_selected;
        assign sdram_ack = ic_memory_ready && !ic_memory_error;
        assign sdram_err = ic_memory_ready && ic_memory_error;
        assign sdram_data = ic_memory_data;
    end endgenerate

    generate if (ENABLE_LINUX != 0 && ENABLE_DCACHE != 0) begin : with_dcache
        zulu_dcache dcache (
            .clk(clk), .reset(reset), .enable(1'b1),
            .cpu_valid(ic_memory_valid), .cpu_write(wb_we),
            .cpu_execute(wb_execute), .cpu_address(wb_adr),
            .cpu_write_data(wb_dat_w), .cpu_write_strobe(wb_sel),
            .cpu_ready(ic_memory_ready), .cpu_error(ic_memory_error),
            .cpu_read_data(ic_memory_data),
            .memory_valid(sdram_memory_valid), .memory_write(), .memory_address(),
            .memory_write_data(), .memory_write_strobe(),
            .memory_ready(sdram_memory_ack || sdram_memory_err),
            .memory_error(sdram_memory_err), .memory_read_data(sdram_memory_data),
            .cache_hit()
        );
    end else begin : without_dcache
        assign sdram_memory_valid = ic_memory_valid;
        assign ic_memory_ready = sdram_memory_ack || sdram_memory_err;
        assign ic_memory_error = sdram_memory_err;
        assign ic_memory_data = sdram_memory_data;
    end endgenerate

    generate if (ENABLE_LINUX) begin : linux_platform
        wire uart_irq;
        zulu_clint #(.CLOCKS_PER_TICK(CLOCKS_PER_TIME_TICK)) clint (
            .clk(clk), .reset(reset), .valid(bus_active && clint_selected),
            .write(wb_we), .address({wb_adr[15:2], 2'b00}), .write_data(wb_dat_w),
            .select(wb_sel), .ack(clint_ack), .err(clint_err), .read_data(clint_data),
            .software_irq(software_irq), .timer_irq(timer_irq), .time_value(time_value)
        );
        zulu_plic plic (
            .clk(clk), .reset(reset), .valid(bus_active && plic_selected),
            .write(wb_we), .address({wb_adr[21:2], 2'b00}), .write_data(wb_dat_w),
            .select(wb_sel), .source_irq(uart_irq), .ack(plic_ack), .err(plic_err),
            .read_data(plic_data), .machine_irq(machine_irq), .supervisor_irq(supervisor_irq)
        );
        zulu_uart_16550 #(.DEFAULT_DIVISOR(UART_DEFAULT_DIVISOR)) uart (
            .clk(clk), .reset(reset),
            .valid(bus_active && ((linux_uart_selected && wb_adr[11:5] == 0) ||
                (uart_selected && wb_we && wb_adr[3:2] == 0 && !uart_busy))),
            .write(wb_we), .address(linux_uart_selected ? wb_adr[4:2] : 3'd0),
            .write_data(wb_dat_w), .select(wb_sel), .ack(uart_linux_ack),
            .err(uart_linux_err), .read_data(uart_linux_data),
            .rx(uart_rx), .tx(uart_tx), .irq(uart_irq), .tx_full_or_busy(uart_busy)
        );
        zulu_sdram_controller #(
            .CLOCK_FREQUENCY_HZ(SDRAM_CLOCK_FREQUENCY_HZ),
            .POWERUP_DELAY_CYCLES(SDRAM_POWERUP_DELAY_CYCLES)
        ) sdram (
            .clk(clk), .capture_clk(capture_clk), .reset(reset),
            .wb_cyc(sdram_memory_valid), .wb_stb(sdram_memory_valid),
            .wb_we(wb_we), .wb_adr(wb_adr), .wb_dat_w(wb_dat_w), .wb_sel(wb_sel),
            .wb_ack(sdram_memory_ack), .wb_err(sdram_memory_err),
            .wb_dat_r(sdram_memory_data), .init_done(),
            .sdram_cke(sdram_cke), .sdram_cs_n(sdram_cs_n), .sdram_ras_n(sdram_ras_n),
            .sdram_cas_n(sdram_cas_n), .sdram_we_n(sdram_we_n), .sdram_ba(sdram_ba),
            .sdram_addr(sdram_addr), .sdram_dq(sdram_dq), .sdram_dqm(sdram_dqm)
        );
    end else begin : bare_metal_platform
        zulu_uart_tx #(.BIT_CYCLES(UART_BIT_CYCLES)) uart (
            .clk(clk), .reset(reset),
            .write_data(bus_active && wb_we && uart_selected && wb_adr[3:2] == 0 && wb_sel[0]),
            .data_in(wb_dat_w[7:0]), .busy(uart_busy), .tx(uart_tx)
        );
        assign software_irq = 0;
        assign timer_irq = 0;
        assign machine_irq = 0;
        assign supervisor_irq = 0;
        assign time_value = 0;
        assign clint_ack = 0; assign clint_err = 0; assign clint_data = 0;
        assign plic_ack = 0; assign plic_err = 0; assign plic_data = 0;
        assign uart_linux_ack = 0; assign uart_linux_err = 0; assign uart_linux_data = 0;
        assign sdram_memory_ack = 0; assign sdram_memory_err = 0; assign sdram_memory_data = 0;
        assign sdram_cke = 0; assign sdram_cs_n = 1; assign sdram_ras_n = 1;
        assign sdram_cas_n = 1; assign sdram_we_n = 1;
        assign sdram_ba = 0; assign sdram_dqm = 2'b11; assign sdram_addr = 0;
        assign sdram_dq = 16'hzzzz;
    end endgenerate

    always_comb begin
        wb_ack = 1'b0;
        wb_err = 1'b0;
        wb_dat_r = 0;
        if (bus_active) begin
            if (rom_selected && wb_we) wb_err = 1'b1;
            else if (rom_selected || ram_selected) begin
                wb_ack = mem_pending;
                wb_dat_r = pending_rom ? rom_read_data : ram_read_data;
            end else if (clint_selected) begin
                wb_ack = clint_ack; wb_err = clint_err; wb_dat_r = clint_data;
            end else if (plic_selected) begin
                wb_ack = plic_ack; wb_err = plic_err; wb_dat_r = plic_data;
            end else if (linux_uart_selected) begin
                if (wb_adr[11:5] != 0) wb_err = 1;
                else begin wb_ack = uart_linux_ack; wb_err = uart_linux_err; wb_dat_r = uart_linux_data; end
            end else if (sdram_selected) begin
                wb_ack = sdram_ack; wb_err = sdram_err; wb_dat_r = sdram_data;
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
                    2'd3: begin
                        wb_dat_r = {31'd0, spi_fast_mode};
                        if (!ENABLE_LINUX || (wb_we && (spi_busy || !spi_cs_n ||
                            wb_sel != 4'hf || wb_dat_w[31:1] != 0))) wb_err = 1;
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
