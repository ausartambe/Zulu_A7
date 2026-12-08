`timescale 1ns / 1ps

module BUFG(input wire I, output wire O);
    assign O = I;
endmodule

module lcd_tb;
    logic clk = 0, button = 1;
    wire sck, mosi, miso, cs_n;
    wire led_r, led_g, led_b, sdram_clk, sdram_cke, sdram_cs_n;
    tri [7:4] ja;
    tri [29:0] channel;
    tri [15:0] sdram_dq;
    reg bad_card, missing_file, invalid_text, oversize;
    reg [7:0] expected [0:15];
    reg [79:0] error_text;
    reg [7:0] nibble_high;
    reg nibble_rs;
    reg armed = 0;
    reg [3:0] captured_data;
    reg captured_rs;
    integer pulse_count = 0, data_count = 0, initial_clocks = 0;
    integer commands, expected_count, fd, bytes_read, i;
    reg selected_once = 0;
    reg [1023:0] text_file;
    realtime rise_time, reset_release;
    wire [2:0] led = ~{led_b, led_g, led_r};

    always #5 clk = ~clk;
    always @(posedge clk) if (!dut.reset && dut.soc.cpu.core.trap_entered)
        $fatal(1, "CPU trap cause=%h pc=%h value=%h",
               dut.soc.cpu.core.mcause, dut.soc.cpu.core.mepc, dut.soc.cpu.core.mtval);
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
        .bad_card(bad_card), .missing_file(missing_file),
        .invalid_text(invalid_text), .oversize(oversize), .command_count(commands)
    );

    always @(posedge sck) if (cs_n === 1'b1 && !selected_once) begin
        if (mosi !== 1'b1) $fatal(1, "SD startup clocks require MOSI high");
        initial_clocks = initial_clocks + 1;
    end
    always @(negedge cs_n) if (cs_n === 1'b0 && !selected_once) begin
        if (initial_clocks < 74) $fatal(1, "Only %0d SD startup clocks", initial_clocks);
        selected_once = 1;
        $display("LCD initialized; SD startup clocks=%0d", initial_clocks);
    end

    always @(posedge channel[1]) if (dut.soc.channels_oe[1]) begin
        rise_time = $realtime;
        captured_data = ja;
        captured_rs = channel[0];
        armed = 1;
    end
    always @(negedge channel[1]) if (armed) begin
        armed = 0;
        if ($realtime - rise_time < 900.0)
            $fatal(1, "LCD enable pulse too short: %0.1f ns", $realtime - rise_time);
        if (ja !== captured_data || channel[0] !== captured_rs)
            $fatal(1, "LCD data/RS changed while enable was high");
        if (pulse_count == 0 && $realtime - reset_release < 79000.0)
            $fatal(1, "LCD initial power-on delay too short");
        if (pulse_count < 4) begin
            if (captured_rs !== 0 ||
                captured_data !== ((pulse_count == 3) ? 4'h2 : 4'h3))
                $fatal(1, "Invalid 4-bit initialization nibble %0d: %h", pulse_count, captured_data);
        end else if (!((pulse_count - 4) & 1)) begin
            nibble_high = captured_data;
            nibble_rs = captured_rs;
        end else begin
            if (captured_rs !== nibble_rs) $fatal(1, "LCD RS changed between nibbles");
            if (pulse_count < 14) begin
                if (captured_rs !== 0) $fatal(1, "LCD init command has RS high");
                case ((pulse_count - 5) / 2)
                    0: if ({nibble_high[3:0], captured_data} !== 8'h28) $fatal(1, "Expected 28");
                    1: if ({nibble_high[3:0], captured_data} !== 8'h08) $fatal(1, "Expected 08");
                    2: if ({nibble_high[3:0], captured_data} !== 8'h01) $fatal(1, "Expected 01");
                    3: if ({nibble_high[3:0], captured_data} !== 8'h06) $fatal(1, "Expected 06");
                    4: if ({nibble_high[3:0], captured_data} !== 8'h0c) $fatal(1, "Expected 0c");
                endcase
            end else if (captured_rs) begin
                if (data_count >= expected_count ||
                    {nibble_high[3:0], captured_data} !== expected[data_count])
                    $fatal(1, "LCD character %0d was %h, expected %h",
                           data_count, {nibble_high[3:0], captured_data}, expected[data_count]);
                if (!bad_card && !missing_file && !invalid_text && !oversize && !card.read_text)
                    $fatal(1, "LCD data written before HELLO.TXT was read");
                data_count = data_count + 1;
            end
        end
        pulse_count = pulse_count + 1;
        if (pulse_count == 1) $display("LCD initialization started at %0t", $time);
    end

    initial begin
        $display("Starting LCD/SD simulation");
        bad_card = $test$plusargs("bad_card");
        missing_file = $test$plusargs("missing_file");
        invalid_text = $test$plusargs("invalid_text");
        oversize = $test$plusargs("oversize");
        if (!$value$plusargs("text=%s", text_file)) text_file = "HELLO.TXT";
        if (bad_card || missing_file || invalid_text || oversize) begin
            if (bad_card) error_text = "SD ERROR 4";
            else if (invalid_text) error_text = "SD ERROR 7";
            else error_text = "SD ERROR 6";
            expected_count = 10;
            for (i = 0; i < 10; i = i + 1)
                expected[i] = error_text[(9-i)*8 +: 8];
        end else begin
            fd = $fopen(text_file, "rb");
            if (!fd) $fatal(1, "Cannot open expected text file %0s", text_file);
            expected_count = 0;
            begin : read_expected
                for (i = 0; i < 16; i = i + 1) begin
                    bytes_read = $fgetc(fd);
                    if (bytes_read < 0 || bytes_read == 10 || bytes_read == 13)
                        disable read_expected;
                    expected[expected_count] = bytes_read;
                    expected_count = expected_count + 1;
                end
            end
            $fclose(fd);
            if (!expected_count) $fatal(1, "Empty test message");
        end
        repeat (12) @(negedge clk);
        if (sdram_clk !== 0 || sdram_cke !== 0 || sdram_cs_n !== 1 || sdram_dq !== 16'hzzzz)
            $fatal(1, "SDRAM was not parked");
        if (ja !== 4'bzzzz || channel[1:0] !== 2'bzz)
            $fatal(1, "LCD outputs were not high-impedance in reset");
        button = 0;
        reset_release = $realtime;
        wait (data_count == expected_count);
        repeat (3000) @(negedge clk);
        if (!bad_card && !missing_file && !invalid_text && !oversize && commands < 9)
            $fatal(1, "Too few SD commands: %0d", commands);
        if ((bad_card && led !== 3'b100) ||
            ((missing_file || oversize) && led !== 3'b110) ||
            (invalid_text && led !== 3'b111))
            $fatal(1, "Wrong SD error LED: %b", led);
        button = 1;
        repeat (20) @(negedge clk);
        if (ja !== 4'bzzzz || channel[1:0] !== 2'bzz ||
            led !== 0 || cs_n !== 1 || sck !== 0)
            $fatal(1, "Button reset did not release LCD and reset SD/LED outputs");
        $display("PASS: LCD data matches %0s, error flags %b%b%b%b, commands=%0d",
                 text_file, bad_card, missing_file, invalid_text, oversize, commands);
        $finish;
    end
    initial begin
        #200000000;
        $fatal(1, "Timeout pc=%h LCD pulses=%0d data=%0d commands=%0d",
               dut.soc.cpu.core.pc, pulse_count, data_count, commands);
    end
endmodule

module sdhc_card (
    input wire cs_n, sck, mosi, bad_card, missing_file, invalid_text, oversize,
    output reg miso,
    output integer command_count
);
    reg [7:0] sector [0:4][0:511];
    reg [7:0] payload [0:511];
    reg [7:0] transmit [0:519];
    reg [47:0] command_shift, next_shift;
    reg [1023:0] text_file;
    reg read_text;
    integer command_bits, command_started, transmit_count, transmit_byte, transmit_bit;
    integer card_ready, application_command, index, fd, payload_size;

    initial begin
        miso = 1;
        command_bits = 0; command_started = 0; transmit_count = 0;
        transmit_byte = 0; transmit_bit = 0; card_ready = 0; read_text = 0;
        application_command = 0; command_count = 0;
        for (index = 0; index < 512; index = index + 1) begin
            sector[0][index] = 0; sector[1][index] = 0;
            sector[2][index] = 0; sector[3][index] = 0; sector[4][index] = 0;
            payload[index] = 0;
        end
        if (!$value$plusargs("text=%s", text_file)) text_file = "HELLO.TXT";
        fd = $fopen(text_file, "rb");
        if (!fd) $fatal(1, "Cannot open card text file %0s", text_file);
        payload_size = $fread(payload, fd);
        $fclose(fd);
        if (payload_size < 1 || payload_size > 512) $fatal(1, "Invalid test payload size");
        for (index = 0; index < payload_size; index = index + 1)
            sector[4][index] = payload[index];
        if ($test$plusargs("invalid_text")) sector[4][0] = 8'h1b;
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
        sector[3][0] = "H"; sector[3][1] = "E"; sector[3][2] = "L";
        sector[3][3] = "L"; sector[3][4] = "O"; sector[3][5] = " ";
        sector[3][6] = " "; sector[3][7] = " "; sector[3][8] = "T";
        sector[3][9] = "X"; sector[3][10] = "T"; sector[3][11] = 8'h20;
        sector[3][26] = 3;
        sector[3][28] = $test$plusargs("oversize") ? 1 : payload_size & 255;
        sector[3][29] = $test$plusargs("oversize") ? 2 : (payload_size >> 8) & 255;
    end
    task queue_byte(input [7:0] value);
        begin transmit[transmit_count] = value; transmit_count = transmit_count + 1; end
    endtask
    task queue_sector(input integer lba);
        integer j;
        begin
            if (lba == 4) read_text = 1;
            queue_byte(8'h00); queue_byte(8'hfe);
            for (j = 0; j < 512; j = j + 1) begin
                if (missing_file && lba == 3 && j == 0) queue_byte("X");
                else queue_byte(sector[lba][j]);
            end
            queue_byte(8'hff); queue_byte(8'hff);
        end
    endtask
    task respond(input [5:0] number, input [31:0] argument);
        begin
            transmit_count = 0; transmit_byte = 0; transmit_bit = 0;
            command_count = command_count + 1;
            if (command_count <= 20) $display("SD CMD%0d argument=%h", number, argument);
            case (number)
                0: queue_byte(8'h01);
                8: begin queue_byte(8'h01); queue_byte(0); queue_byte(0); queue_byte(1); queue_byte(8'haa); end
                55: begin application_command = 1; queue_byte(card_ready ? 0 : 1); end
                41: begin if (application_command) card_ready = 1; application_command = 0; queue_byte(0); end
                58: begin queue_byte(0); queue_byte(bad_card ? 8'h80 : 8'hc0); queue_byte(8'hff); queue_byte(8'h80); queue_byte(0); end
                17: begin queue_byte(0); if (argument < 5) queue_sector(argument); end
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
