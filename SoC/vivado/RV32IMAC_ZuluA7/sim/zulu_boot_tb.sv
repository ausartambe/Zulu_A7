`timescale 1ns / 1ps

module BUFG(input wire I, output wire O);
    assign O = I;
endmodule

module zulu_boot_tb;
    logic clk = 0, button = 1;
    wire [2:0] led;
    wire sck, mosi, miso, cs_n;
    wire led_r, led_g, led_b, sdram_clk, sdram_cke, sdram_cs_n;
    tri [7:4] ja;
    tri [29:0] channel;
    tri [15:0] sdram_dq;
    logic timing_clk = 0, timing_reset = 1, timing_done = 0, spi_timing_done = 0;
    realtime tick_time, tick_interval, spi_time, spi_interval;
    integer commands;
    integer start_ms, elapsed;
    integer initial_clocks = 0;
    reg initialization_selected = 0;
    reg bad_card, missing_file;

    always #5 clk = ~clk;
    initial begin
        while (!timing_done) #41.667 timing_clk = ~timing_clk;
    end
    zulu_soc timing_dut (
        .clk(timing_clk), .reset(timing_reset), .led_rgb(),
        .spi_sck(), .spi_mosi(), .spi_miso(1'b1), .spi_cs_n(),
        .uart_tx(), .channel_in(30'd0), .channel_out(), .channel_oe(),
        .pmod_in(4'd0), .pmod_out(), .pmod_oe()
    );
    initial begin
        repeat (4) @(negedge timing_clk);
        timing_reset = 0;
        wait (timing_dut.milliseconds == 1);
        tick_time = $realtime;
        wait (timing_dut.milliseconds == 2);
        tick_interval = $realtime - tick_time;
        if (tick_interval < 999990.0 || tick_interval > 1000010.0)
            $fatal(1, "12 MHz millisecond period was %0.3f ns", tick_interval);
        timing_done = 1;
    end
    initial begin
        @(negedge timing_dut.spi_cs_n);
        @(posedge timing_dut.spi_sck);
        spi_time = $realtime;
        @(posedge timing_dut.spi_sck);
        spi_interval = $realtime - spi_time;
        if (spi_interval < 2666.0 || spi_interval > 2667.5)
            $fatal(1, "12 MHz SD SPI period was %0.3f ns", spi_interval);
        spi_timing_done = 1;
    end
    assign led = ~{led_b, led_g, led_r};
    always @(posedge sck) if (cs_n === 1'b1 && !initialization_selected) begin
        if (mosi !== 1'b1) $fatal(1, "SD CMD was not high during startup clocks");
        initial_clocks = initial_clocks + 1;
    end
    always @(negedge cs_n) if (cs_n === 1'b0 && !initialization_selected) begin
        if (initial_clocks < 74)
            $fatal(1, "SD selected after only %0d startup clocks", initial_clocks);
        initialization_selected = 1;
    end
    zulu_a7_top #(
        .FIRMWARE_HEX("firmware/firmware.hex"),
        .CYCLES_PER_MS(100), .SPI_HALF_PERIOD(1), .UART_BIT_CYCLES(1)
    ) dut (
        .clk_12m(clk), .btn(button), .led0_r(led_r), .led0_g(led_g), .led0_b(led_b),
        .sd_clk(sck), .sd_cmd(mosi), .sd_dat0(miso), .sd_dat3(cs_n),
        .uart_ft_rxd(), .channel(channel), .ja(ja),
        .sdram_clk(sdram_clk), .sdram_cke(sdram_cke), .sdram_cs_n(sdram_cs_n),
        .sdram_ras_n(), .sdram_cas_n(), .sdram_we_n(),
        .sdram_ba(), .sdram_dqm(), .sdram_addr(), .sdram_dq(sdram_dq)
    );
    sdhc_card card (
        .cs_n(cs_n), .sck(sck), .mosi(mosi), .miso(miso),
        .bad_card(bad_card), .missing_file(missing_file), .command_count(commands)
    );

    initial begin
        bad_card = $test$plusargs("bad_card");
        missing_file = $test$plusargs("missing_file");
        repeat (12) @(negedge clk);
        if (sdram_clk !== 0 || sdram_cke !== 0 || sdram_cs_n !== 1 || sdram_dq !== 16'hzzzz)
            $fatal(1, "SDRAM was not parked");
        if (ja !== 4'bzzzz) $fatal(1, "JA7..JA10 were not high-impedance on reset");
        button = 0;
        if (bad_card) begin
            wait (led == 3'b100);
            if (dut.soc.cpu.core.pc >= 32'h4000 && dut.soc.cpu.core.pc < 32'hb000)
                $fatal(1, "Invalid SDHC card reached the application");
            $display("PASS: non-SDHC card rejected");
        end else if (missing_file) begin
            wait (led == 3'b110);
            if (dut.soc.cpu.core.pc >= 32'h4000 && dut.soc.cpu.core.pc < 32'hb000)
                $fatal(1, "Missing BOOT.BIN reached the application");
            $display("PASS: missing BOOT.BIN reported");
        end else begin
            wait (dut.soc.cpu.core.pc >= 32'h4000 && dut.soc.cpu.core.pc < 32'hb000);
            wait (led == 3'b100);
            @(negedge clk);
            dut.soc.milliseconds = 32'hfffffe00;
            start_ms = dut.soc.milliseconds;
            wait (led == 3'b001);
            elapsed = dut.soc.milliseconds - start_ms;
            if (elapsed < 1000 || elapsed > 1250)
                $fatal(1, "Blue delay was %0d ms", elapsed);
            start_ms = dut.soc.milliseconds;
            wait (led == 3'b010);
            elapsed = dut.soc.milliseconds - start_ms;
            if (elapsed < 1000 || elapsed > 1250)
                $fatal(1, "Red delay was %0d ms", elapsed);
            start_ms = dut.soc.milliseconds;
            wait (led == 3'b100);
            elapsed = dut.soc.milliseconds - start_ms;
            if (elapsed < 1000 || elapsed > 1250)
                $fatal(1, "Green delay was %0d ms", elapsed);
            if (commands < 9) $fatal(1, "Too few SD commands: %0d", commands);
            if (!timing_done || !spi_timing_done)
                $fatal(1, "12 MHz timer or SPI check did not finish");
            force dut.soc.wb_cyc = 1'b1;
            force dut.soc.wb_stb = 1'b1;
            force dut.soc.wb_we = 1'b1;
            force dut.soc.wb_adr = 32'h80000000;
            #1;
            if (!dut.soc.wb_err || dut.soc.wb_ack) $fatal(1, "Disabled SDRAM access was not rejected");
            force dut.soc.wb_adr = 32'h00000000;
            #1;
            if (!dut.soc.wb_err || dut.soc.wb_ack) $fatal(1, "ROM write was not rejected");
            force dut.soc.wb_adr = 32'hf0000108;
            #1;
            if (!dut.soc.wb_err || dut.soc.wb_ack) $fatal(1, "SPI status write was not rejected");
            force dut.soc.wb_adr = 32'hf000010c;
            #1;
            if (!dut.soc.wb_err || dut.soc.wb_ack) $fatal(1, "Bare-metal SPI clock register was not rejected");
            force dut.soc.wb_adr = 32'hf0000104;
            force dut.soc.spi_busy = 1'b1;
            #1;
            if (!dut.soc.wb_err || dut.soc.wb_ack) $fatal(1, "Busy SPI write was not rejected");
            release dut.soc.spi_busy;
            release dut.soc.wb_adr;
            release dut.soc.wb_we;
            release dut.soc.wb_stb;
            release dut.soc.wb_cyc;
            button = 1;
            repeat (20) @(negedge clk);
            if (led !== 0 || cs_n !== 1 || sck !== 0)
                $fatal(1, "Button reset did not reset LEDs and SPI");
            $display("PASS: X3 SD startup, FAT32 boot, RGB delays including timer wrap, reset and bus faults; SD commands=%0d", commands);
        end
        $finish;
    end

    initial begin
        #200000000;
        $fatal(1, "Boot/LED timeout pc=%h led=%b commands=%0d", dut.soc.cpu.core.pc, led, commands);
    end
endmodule

module sdhc_card (
    input wire cs_n, sck, mosi, bad_card, missing_file,
    output reg miso,
    output integer command_count
);
    reg [7:0] sector [0:31][0:511];
    reg [7:0] payload [0:511];
    reg [7:0] linux_payload [0:4095];
    reg [4095:0] linux_image;
    reg [7:0] transmit [0:519];
    reg [47:0] command_shift, next_shift;
    integer command_bits, command_started, transmit_count, transmit_byte, transmit_bit;
    integer card_ready, application_command, index, fd, payload_size, linux_size, sector_count;

    initial begin
        miso = 1;
        command_bits = 0; command_started = 0; transmit_count = 0;
        transmit_byte = 0; transmit_bit = 0; card_ready = 0;
        application_command = 0; command_count = 0;
        for (index = 0; index < 512; index = index + 1) begin
            for (integer s = 0; s < 32; s = s + 1) sector[s][index] = 0;
            for (integer s = 0; s < 8; s = s + 1) linux_payload[index + s * 512] = 0;
            payload[index] = 0;
        end
        fd = $fopen("firmware/blink_sd.bin", "rb");
        if (!fd) $fatal(1, "Cannot open actual blink_sd.bin");
        payload_size = $fread(payload, fd);
        $fclose(fd);
        if (payload_size < 1 || payload_size > 512) $fatal(1, "Test payload exceeds one sector");
        for (index = 0; index < payload_size; index = index + 1)
            sector[4][index] = payload[index];
        sector[0][450] = 8'h0c; sector[0][454] = 1;
        sector[0][510] = 8'h55; sector[0][511] = 8'haa;
        sector[1][11] = 0; sector[1][12] = 2;
        sector[1][13] = 1; sector[1][14] = 1; sector[1][16] = 1;
        sector[1][36] = 1; sector[1][44] = 2;
        sector[1][510] = 8'h55; sector[1][511] = 8'haa;
        sector[2][0] = 8'hf8; sector[2][1] = 8'hff;
        sector[2][2] = 8'hff; sector[2][3] = 8'h0f;
        sector[2][8] = 8'hff; sector[2][9] = 8'hff;
        sector[2][10] = 8'hff; sector[2][11] = 8'h0f;
        sector[2][12] = 8'hff; sector[2][13] = 8'hff;
        sector[2][14] = 8'hff; sector[2][15] = 8'h0f;
        sector[2][16] = 8'hff; sector[2][17] = 8'hff;
        sector[2][18] = 8'hff; sector[2][19] = 8'h0f;
        sector[2][24] = 8'hff; sector[2][25] = 8'hff;
        sector[2][26] = 8'hff; sector[2][27] = 8'h0f;
        sector[3][0] = "B"; sector[3][1] = "O"; sector[3][2] = "O";
        sector[3][3] = "T"; sector[3][4] = " "; sector[3][5] = " ";
        sector[3][6] = " "; sector[3][7] = " "; sector[3][8] = "B";
        sector[3][9] = "I"; sector[3][10] = "N"; sector[3][11] = 8'h20;
        sector[3][26] = 3;
        sector[3][28] = payload_size & 255;
        sector[3][29] = (payload_size >> 8) & 255;
        if ($test$plusargs("linux_file")) begin
            if (!$value$plusargs("linux_image=%s", linux_image))
                $fatal(1, "Missing Linux stub path");
            fd = $fopen(linux_image, "rb");
            if (!fd) $fatal(1, "Cannot open Linux stub");
            linux_size = $fread(linux_payload, fd);
            $fclose(fd);
            if (linux_size <= 512 || linux_size > 4096) $fatal(1, "Linux stub size is invalid");
            for (index = 0; index < linux_size; index = index + 1)
                sector[5 + 2 * (index / 512)][index % 512] = linux_payload[index];
            if (!$test$plusargs("truncated_linux")) begin
                sector_count = (linux_size + 511) / 512;
                for (index = 0; index < sector_count - 1; index = index + 1) begin
                    sector[2][4 * (4 + 2 * index)] = 6 + 2 * index;
                    sector[2][4 * (4 + 2 * index) + 1] = 0;
                    sector[2][4 * (4 + 2 * index) + 2] = 0;
                    sector[2][4 * (4 + 2 * index) + 3] = 0;
                end
                sector[2][4 * (4 + 2 * (sector_count - 1))] = 8'hff;
                sector[2][4 * (4 + 2 * (sector_count - 1)) + 1] = 8'hff;
                sector[2][4 * (4 + 2 * (sector_count - 1)) + 2] = 8'hff;
                sector[2][4 * (4 + 2 * (sector_count - 1)) + 3] = 8'h0f;
            end
            sector[3][32] = "L"; sector[3][33] = "I"; sector[3][34] = "N";
            sector[3][35] = "U"; sector[3][36] = "X"; sector[3][37] = " ";
            sector[3][38] = " "; sector[3][39] = " "; sector[3][40] = "B";
            sector[3][41] = "I"; sector[3][42] = "N"; sector[3][43] = 8'h20;
            sector[3][58] = 4;
            if ($test$plusargs("invalid_linux")) linux_size = 32'h03e00001;
            if ($test$plusargs("empty_linux")) linux_size = 0;
            sector[3][60] = linux_size & 255;
            sector[3][61] = (linux_size >> 8) & 255;
            sector[3][62] = (linux_size >> 16) & 255;
            sector[3][63] = (linux_size >> 24) & 255;
        end
        if ($test$plusargs("sparse_file")) begin
            if (!$value$plusargs("sparse_image=%s", linux_image))
                $fatal(1, "Missing sparse image path");
            fd = $fopen(linux_image, "rb");
            if (!fd) $fatal(1, "Cannot open sparse image");
            linux_size = $fread(linux_payload, fd);
            $fclose(fd);
            if (linux_size < 512 || linux_size > 4096 || linux_size % 512)
                $fatal(1, "Sparse test image size is invalid");
            sector_count = linux_size / 512;
            for (index = 0; index < linux_size; index = index + 1)
                sector[5 + 2 * (index / 512)][index % 512] = linux_payload[index];
            for (index = 0; index < sector_count - 1; index = index + 1) begin
                sector[2][4 * (4 + 2 * index)] = 6 + 2 * index;
                sector[2][4 * (4 + 2 * index) + 1] = 0;
                sector[2][4 * (4 + 2 * index) + 2] = 0;
                sector[2][4 * (4 + 2 * index) + 3] = 0;
            end
            sector[2][4 * (4 + 2 * (sector_count - 1))] = 8'hff;
            sector[2][4 * (4 + 2 * (sector_count - 1)) + 1] = 8'hff;
            sector[2][4 * (4 + 2 * (sector_count - 1)) + 2] = 8'hff;
            sector[2][4 * (4 + 2 * (sector_count - 1)) + 3] = 8'h0f;
            sector[3][32] = "L"; sector[3][33] = "I"; sector[3][34] = "N";
            sector[3][35] = "U"; sector[3][36] = "X"; sector[3][37] = "S";
            sector[3][38] = "P"; sector[3][39] = " "; sector[3][40] = "B";
            sector[3][41] = "I"; sector[3][42] = "N"; sector[3][43] = 8'h20;
            sector[3][58] = 4;
            sector[3][60] = linux_size & 255;
            sector[3][61] = (linux_size >> 8) & 255;
            sector[3][62] = (linux_size >> 16) & 255;
            sector[3][63] = (linux_size >> 24) & 255;
            sector[3][64] = "L"; sector[3][65] = "I"; sector[3][66] = "N";
            sector[3][67] = "U"; sector[3][68] = "X"; sector[3][69] = " ";
            sector[3][70] = " "; sector[3][71] = " "; sector[3][72] = "B";
            sector[3][73] = "I"; sector[3][74] = "N"; sector[3][75] = 8'h20;
            sector[3][90] = 3; sector[3][92] = payload_size & 255;
            sector[3][93] = (payload_size >> 8) & 255;
            if ($test$plusargs("sparse_bad_header")) sector[5][0] ^= 8'h01;
            if ($test$plusargs("sparse_bad_data")) sector[9][40] ^= 8'h01;
            if ($test$plusargs("sparse_truncated")) begin
                sector[2][24] = 8'hff; sector[2][25] = 8'hff;
                sector[2][26] = 8'hff; sector[2][27] = 8'h0f;
            end
        end
    end

    task queue_byte(input [7:0] value);
        begin transmit[transmit_count] = value; transmit_count = transmit_count + 1; end
    endtask
    task queue_sector(input integer lba);
        integer i;
        begin
            queue_byte(8'h00); queue_byte(8'hfe);
            for (i = 0; i < 512; i = i + 1) begin
                if (missing_file && lba == 3 && i == 0) queue_byte("X");
                else queue_byte(sector[lba][i]);
            end
            queue_byte(8'hff); queue_byte(8'hff);
        end
    endtask
    task respond(input [5:0] number, input [31:0] argument);
        begin
            transmit_count = 0; transmit_byte = 0; transmit_bit = 0;
            command_count = command_count + 1;
            case (number)
                0: queue_byte($test$plusargs("cmd0_fail") ? 8'hff : 8'h01);
                8: begin queue_byte(8'h01); queue_byte(0); queue_byte(0); queue_byte(1); queue_byte(8'haa); end
                55: begin application_command = 1; queue_byte(card_ready ? 0 : 1); end
                41: begin if (application_command) card_ready = 1; application_command = 0; queue_byte(0); end
                58: begin queue_byte(0); queue_byte(bad_card ? 8'h80 : 8'hc0); queue_byte(8'hff); queue_byte(8'h80); queue_byte(0); end
                17: begin queue_byte(0); if (argument < 32) queue_sector(argument); end
                default: queue_byte(8'h04);
            endcase
        end
    endtask
    always @(negedge cs_n) begin
        command_bits = 0; command_started = 0; command_shift = 0;
        transmit_count = 0; transmit_byte = 0; transmit_bit = 0; miso = 1;
    end
    always @(posedge sck) if (!cs_n) begin
        next_shift = {command_shift[46:0], mosi};
        command_shift = next_shift;
        command_bits = command_bits + 1;
        if (!command_started && command_bits == 8) begin
            if (next_shift[7:6] == 2'b01) begin
                command_started = 1; command_shift = next_shift[7:0]; command_bits = 8;
            end else begin command_shift = 0; command_bits = 0; end
        end else if (command_started && command_bits == 48) begin
            command_bits = 0; command_started = 0;
            if (next_shift[47:46] == 2'b01) respond(next_shift[45:40], next_shift[39:8]);
        end
    end
    always @(negedge sck) if (!cs_n) begin
        if (transmit_byte < transmit_count) begin
            miso = transmit[transmit_byte][7-transmit_bit];
            transmit_bit = transmit_bit + 1;
            if (transmit_bit == 8) begin transmit_bit = 0; transmit_byte = transmit_byte + 1; end
        end else miso = 1;
    end
    always @(posedge cs_n) begin
        miso = 1; command_bits = 0; command_started = 0; transmit_count = 0;
    end
endmodule
