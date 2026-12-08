# Zulu A7 microSD RGB LED demonstration

This bare-metal RV32IMAC demonstration targets the Zulu A7
`XC7A35T-2CPG236I` (Vivado part `xc7a35tcpg236-2`). The FPGA bitstream
contains a small bootloader; the RGB application is loaded from `BOOT.BIN`
on the onboard X3 microSD socket. No Pmod SD card module is needed.

LD0 cycles **blue, red, green**, with a one-second delay after each color.
UART status messages add a small amount of time between colors. BTN resets
the processor and restarts the boot. LD0 is active-low at the FPGA pins.

## X3 connections

| microSD signal | SPI function | FPGA ball |
|---|---|---|
| SD-CLK | clock | U8 |
| SD-CMD | controller-to-card (MOSI) | U7 |
| SD-DAT0 | card-to-controller (MISO) | C15 |
| SD-DAT3 | card select, active low | A16 |

SD-DAT1 (B15) and SD-DAT2 (L3) are unused by SPI. The board design provides
4.7 kOhm pull-ups on CMD and DAT0..DAT3. Card detection is not used. JA1..JA4
are unused; JA7..JA10 and CHAN0..CHAN28 plus CHAN-CLK remain available as
bidirectional GPIO and reset to high impedance. Use 3.3 V-compatible signals.
UART transmit goes to `UART_FT_RXD` (G19), nominally 115200 baud, 8-N-1.

## Prepare the card and run

1. Use an SDHC microSD card with a FAT32 volume and 512-byte sectors. The
   bootloader accepts an unpartitioned FAT32 volume or the first MBR
   partition of type `0x0b`/`0x0c`; it does not support GPT, exFAT, SDXC,
   or byte-addressed SDSC cards.
2. Copy `firmware\blink_sd.bin` to the root of that volume as `BOOT.BIN`.
   For example, in PowerShell, replacing `E:` with the actual card drive:

   ```powershell
   cd C:\Users\tambe\Documents\Electronics\Zulu_A7\SoC\vivado\microSD_RGB_LED
   Copy-Item -LiteralPath .\firmware\blink_sd.bin -Destination E:\BOOT.BIN
   ```

3. Safely eject the card and insert it in X3 with the board powered off.
   Configure the FPGA using this project's bitstream and press BTN to restart
   if needed. The JTAG programming safety warning below must be addressed
   before connecting/programming the board.

The bootloader loads a file of up to 28 KiB. Error masks on LD0 are: 1
CMD0, 2 CMD8 or incomplete load, 4 SD initialization/card type, 3 sector
command, 5 data token or SPI timeout, and 6 FAT/BOOT.BIN error. Bit 0 is red,
bit 1 green, and bit 2 blue. Dim green/blue can make errors hard to distinguish.

## Build on Windows

With GNU Make, the xPack RISC-V GCC toolchain and Vivado 2026.1:

```powershell
cd C:\Users\tambe\Documents\Electronics\Zulu_A7\SoC\vivado\microSD_RGB_LED
$env:PATH = 'C:\Users\tambe\xPacks\xpack-riscv-none-elf-gcc-15.2.0-1\bin;' + $env:PATH
make -C firmware
```

Open `microSD_RGB_LED.xpr` in Vivado. The project references the source files
and generated `firmware\firmware.hex`; its `FIRMWARE_HEX` generic uses an
absolute path. Update that generic if the project moves. After rebuilding
the bootloader, rerun synthesis and implementation so the bitstream contains
the updated ROM. Generate Bitstream in Vivado produces
`microSD_RGB_LED.runs\impl_1\zulu_a7_top.bit`.

To create the project in a copy without an existing XPR, first build the
firmware and then run:

```powershell
vivado -mode batch -nojournal -nolog -source scripts\create_vivado_project.tcl
```

The script refuses to overwrite an existing project. Alternatively,
`vivado -mode batch -nojournal -nolog -source scripts\build.tcl` creates
`build\zulu_a7.bit`, a routed checkpoint, utilization, timing and DRC reports,
and rejects negative internal setup or hold slack. The GUI flow does not
enforce that gate: inspect its timing and DRC reports before using a bitstream.

## Simulation

With OSS CAD Suite installed:

```powershell
$env:PATH = 'C:\oss-cad-suite\bin;C:\oss-cad-suite\lib;' + $env:PATH
.\scripts\test.ps1
```

Keep the OSS CAD Suite paths ahead of the RISC-V toolchain on `PATH` when
running simulation; their runtime DLLs can otherwise conflict.

The test runs the compiled bootloader and LED binary against an SDHC/FAT32
model connected to the X3 ports. It checks startup clocks, color order and
delays, timer wrap, reset, bus faults, 12 MHz timer and 375 kHz SPI timing,
non-SDHC rejection, and a missing `BOOT.BIN`. Hardware has not been tested.

The Vivado 2026.1 project-mode build had 0 DRC violations and met internal
timing at 12 MHz: setup slack +60.692 ns and hold slack +0.054 ns. The
timing report lists 36 inputs and 41 outputs without external I/O delay
constraints, so it does not establish timing for the external interfaces.

## Limitations and safety

This is a 12 MHz bare-metal demo, not a Linux-ready SoC. The external
AS4C32M16SB-7TCN SDRAM is parked and SDRAM accesses fault. FPGA block RAM
holds the bootloader, application, sector buffer and stack. This design
does not provide Linux peripherals or JTAG CPU debug.

LD0 green and blue may be dim or dark because of board LED forward-voltage
headroom. Verify power rails and actual behavior on the board. Internal timing
closure does not validate external I/O timing or signal integrity.

The board connects FT2232H ADBUS5 to FPGA DONE through 100 ohms. Some JTAG
profiles may drive ADBUS5 and create contention; Vivado's behavior on this
board has not been verified. Resolve this electrical safety concern before
programming. This project does not program the EEPROM or configuration flash.
