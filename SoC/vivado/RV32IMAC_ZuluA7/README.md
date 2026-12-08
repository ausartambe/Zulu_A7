# Zulu A7 RV32IMAC SD-boot and experimental Linux platform

This port targets the original **Zulu_Altium_VS_Code_HDI_Optimized** board and
the **Zulu_A7_no_pmod Rev 4** board, FPGA `XC7A35T-2CPG236I` (Vivado part
`xc7a35tcpg236-2`), using the onboard X3 microSD socket. The processor RTL is adapted from the Cmod RV32IMAC core; the
boot firmware is adapted from the Cmod example. The original Cmod tracked
source files are also copied into `reference\RV32IMAC`; Git metadata and
generated build outputs are not copied. Some reference platform files have
local corrections and device-tree updates; the active SDRAM controller is
`rtl\zulu_sdram_controller.sv`.

## Status and important limits

Select the project for the actual board:

- `zulu_a7.xpr`: original HDI board, 12 MHz bare-metal SD-boot demonstration.
  It parks SDRAM and faults on accesses to `0x80000000`.
- `zulu_linux.xpr`: original HDI board, **experimental** 50 MHz Linux design,
  with JA7-JA10 GPIO.
- `zulu_linux_rev4.xpr`: no-Pmod Rev 4 board, **experimental** 50 MHz Linux
  design. It does not expose JA or implement the Rev 4 I2C connector.

The two Linux projects share the CPU, SoC, SDRAM controller, firmware and
common constraints. The original projects additionally include
`constraints\zulu_original_ja.xdc`; the Rev 4 project must not include it.
Both connect SDRAM, CLINT, PLIC, an 8-N-1 16550-style
UART and a Linux-first bootloader. Basic components and boot selection have
been simulated; a complete OpenSBI/Linux boot and the physical boards have
not been verified.

Both Linux projects synthesize in Vivado 2026.1 and pass the I/O-standard and
unconstrained-pin DRC checks. Their 80 shared FPGA pin assignments were
checked against the released Rev 4 PCB; the original JA assignments are
preserved. These are synthesis and pin checks, not routed timing sign-off.

**Neither Linux project is hardware-ready. Do not program either design yet.**
Before programming, validate each board's SDRAM signal integrity and establish complete
input/output timing constraints for the forwarded SDRAM clock, command, write,
and read paths. The XDCs have pin locations and drive settings but no
board-specific SDRAM I/O delay constraints for either board. Simulation and internal FPGA
timing are not substitutes for these checks.

The timing and electrical studies below describe the **original HDI board**,
not the no-Pmod Rev 4 board. At the previous 100 MHz setting, a Vivado route had worst internal
setup slack of -0.423 ns. Additional physical optimization improved it to
-0.007 ns. A further aggressive optimization run reached +0.003 ns and
reported a BUFG connection warning. This near-zero internal margin and the
unconstrained SDRAM I/O do not constitute hardware timing sign-off.

An exploratory 100 MHz SDRAM timing analysis on that earlier optimized route,
using a forwarded-clock constraint and hypothetical 0 to 0.5 ns PCB delays,
found worst read setup slack of -8.395 ns and worst output setup slack of
-8.276 ns. These are not sign-off constraints or final slack values: PCB
delays, receiver thresholds, signal edge rates and device timing adjustments
still need validation. The read capture registers were in fabric, and the
worst output path was the SDRAM data-bus output enable.

The experimental design now targets 50 MHz and places all 16 SDRAM read
capture registers in I/O logic. An exploratory route using the same
unvalidated PCB-delay assumptions had +4.763 ns internal setup slack,
+3.221 ns read setup slack, +1.134 ns output setup slack and +0.079 ns
worst hold slack, with no DRC findings. These provisional I/O constraints
are not in the project XDC and
are not hardware sign-off. Board-specific I/O timing still needs validation;
a lower clock does not eliminate fast-edge undershoot.

An IBIS/ngspice study used an extract of the original HDI board's SDRAM
tracks and vias, the fabrication stack dimensions and 100 MHz data-edge
spacing. At the fast/max model corner, the worst simulated FPGA-ball
undershoot was -1.068 V on D3; 13 of 16 DQ nets exceeded a conservative
ball-side interpretation of the DS181 AC undershoot budget. None exceeded
that budget at the modeled die. Whether the cited limit applies at the
ball or die has not been established, and ideal planes, model and package
uncertainties, and omitted crosstalk and simultaneous-switching noise limit
the result. This is a risk requiring validation, not a measured violation
or evidence of device damage.

Repeating the read-side study at 50 MHz data-edge spacing on the unmodified
board gave a worst fast/max ball undershoot of -0.896 V on D3; 12 of 16 DQ
nets exceeded the same conservative ball-side budget. Slowing the clock
therefore did not remove the modeled electrical concern.

Adding hypothetical ideal 22-ohm resistors at the SDRAM pins in the
100 MHz simulation reduced the worst fast/max ball undershoot to -0.377 V
and all modeled ball-side budgets passed. The target board is unmodified, and
physical rework is not planned. This read-only model does not verify a
practical rework, the write path, or timing with actual resistor placement.
Do not use the Linux SDRAM design on hardware until the electrical and
timing behavior is validated.

Neither board has been hardware-tested with this design. LD0's green and
blue channels may be dim or dark because of their forward-voltage headroom;
that is a board electrical limitation, not a software timing problem. The
boards' power/startup caveats also apply. Check the rails on a first board.

`build\x3_baremetal\zulu_a7.bit` was built for the earlier X3 bare-metal
sources and predates the latest CPU and firmware changes. `build\zulu_a7.bit`
and the saved project run are older Pmod builds. Rebuild before use.

## Connections

| X3 signal | SPI function | FPGA ball |
|---|---|---|
| SD-CLK | clock | U8 |
| SD-CMD | MOSI | U7 |
| SD-DAT0 | MISO | C15 |
| SD-DAT3 | active-low select | A16 |

SD-DAT1 and SD-DAT2 are unused; card detection is not used. BTN is an
active-high SoC reset. LD0 is active-low at the FPGA pins. The UART output goes
to the FT2232H receive net `UART_FT_RXD` (G19), nominally 115200 baud, 8-N-1,
no flow control. The Linux project also receives on `UART_FT_TXD` (K17).

CHAN0..CHAN28 plus CHAN-CLK are available as bidirectional GPIO on both Linux
projects. On the original board, JA1..JA4 are unused and JA7..JA10 are
available as bidirectional GPIO. On no-Pmod Rev 4 there is no JA header:
the JA input register reads zero and output writes do not drive pins. R19 and
U19 are used by the board's X5 I2C connector; they are unused by this design
and configured as unused pins without FPGA pulls. Do not use the original
HDI project on Rev 4: its JA7 GPIO mapping drives R19 when enabled.
GPIO powers up as inputs (high impedance). CHAN-CLK is
GPIO bit 29; no external clock is used. Use only 3.3 V-compatible signals,
and set direction before driving any connected equipment.

The released Rev 4 PCB has one 22-ohm series resistor on each SDRAM DQ line
(R119-R134); the present original board has none. These passive resistors
need no RTL or software setting. The Rev 4 resistor study describes an
earlier board and is not electrical or timing sign-off for the final board.
Confirm the actual assembly and validate its read and write paths separately.

## Build on Windows

Use PowerShell with GNU Make, the xPack RISC-V compiler and Vivado 2026.1
installed. For the tool locations on this computer:

```powershell
cd C:\Users\tambe\Documents\Electronics\Zulu_A7\SoC\vivado\RV32IMAC_ZuluA7
$env:PATH = 'C:\Users\tambe\xPacks\xpack-riscv-none-elf-gcc-15.2.0-1\bin;' + $env:PATH
make -C firmware
vivado -mode batch -nojournal -nolog -source scripts\build.tcl
```

For the Vivado GUI, open `zulu_a7.xpr`. It references the RTL,
constraints and generated `firmware\firmware.hex` rather than copies.
After rebuilding the firmware, rerun synthesis and implementation before
generating a bitstream. The project's boot ROM generic uses this workspace's
absolute path; if the workspace is moved, update the `FIRMWARE_HEX` generic
in the project to the new absolute path. To create a project in a workspace
without one, run `vivado -mode batch -source scripts\create_vivado_project.tcl`
after building the firmware; the script refuses to overwrite an existing project.
The GUI's standard implementation flow does not apply the timing-slack gate
in `scripts\build.tcl`, so inspect timing and DRC reports before using its
bitstream. The saved project run's
`zulu_a7.runs\impl_1\zulu_a7_top.bit` is the old Pmod version; use Generate
Bitstream to refresh it. The saved Hardware Manager session currently
selects the separate `blinking_LED1` bitstream. Select the SD-card project's
bitstream explicitly when programming this design.

The script writes `build\zulu_a7.bit`, a routed checkpoint, utilization,
timing and DRC reports. It refuses to generate the bitstream if a routed
setup or hold path has negative slack. Passing internal timing is not proof
of external I/O timing or signal integrity. Rebuild the bitstream whenever
`firmware\firmware.hex` changes: the bootloader is initialized into FPGA ROM.
The separately built X3 bitstream in `build\x3_baremetal` passed the internal
setup and hold checks, with zero DRC findings. Its timing report also notes
that external input and output delays are not specified.

Copy `firmware\blink_sd.bin` to the **root** of an SDHC card as `BOOT.BIN`
on a FAT32 volume. The bootloader accepts an unpartitioned FAT32 volume or
the first MBR partition of type `0x0b`/`0x0c`; it requires 512-byte sectors
and SDHC block addressing. It loads a file up to 28 KiB. It does not support
exFAT, GPT, SDXC, or legacy byte-addressed SDSC cards. Safely eject the card,
insert it into X3 with the board powered off, configure the FPGA, and press BTN
to restart.

Once running, LD0 cycles blue, red, green with a one-second delay after each
color; UART status messages add a small amount of time between colors.
Boot errors remain displayed as RGB bit masks: 1 CMD0, 2 CMD8 or incomplete
load, 4 SD initialization/card type, 3 sector command, 5 data token or SPI
timeout, and 6 FAT/BOOT.BIN error. Dim green/blue can make those codes hard
to distinguish.

## Bare-metal memory map

| Address | Use |
|---|---|
| `0x00000000`–`0x00003fff` | boot ROM, read-only |
| `0x00004000`–`0x00013fff` | 64 KiB FPGA RAM |
| `0xf0000000` | RGB output bits 0 red, 1 green, 2 blue; 1 means on |
| `0xf0000004`, `08`, `0c` | CHAN output, output-enable, input; 30 bits |
| `0xf0000010`, `14`, `18` | JA7..JA10 output, output-enable, input; 4 bits |
| `0xf0000020` | wrapping millisecond counter, read-only |
| `0xf0000100`, `104`, `108` | SPI CS, data, busy bit 0 |
| `0xf0000200`, `204` | UART TX data, status (busy bit 1) |

SPI runs at 375 kHz, below the 400 kHz SD initialization limit. Poll busy
before starting another byte or changing CS;
busy writes and invalid/unmapped accesses generate a bus error. UART data
is transmit-only; poll busy before writing. The bootloader uses `0x13000`
for a 512-byte sector buffer and a stack ending at `0x13f00`; application
code is linked at `0x4000`.

## Experimental Linux platform

The Linux projects use the same boot ROM, internal RAM and GPIO/SPI addresses
as the bare-metal project, subject to the Rev 4 JA limitation above. They also
provide:

| Address | Use |
|---|---|
| `0x02000000`–`0x0200ffff` | CLINT, with a 1 MHz `mtime` |
| `0x0c000000`–`0x0c3fffff` | PLIC, one UART interrupt source and M/S contexts |
| `0x10000000`–`0x10000fff` | 16550-style UART, registers spaced four bytes apart |
| `0x80000000`–`0x83ffffff` | 64 MiB external SDRAM |

The UART implements the 8-N-1 format used by the console, not all 16550 line
formats or modem-control features. CPU JTAG debug is not connected.

Build the Linux boot ROM with:

```powershell
make -C firmware linux_firmware.hex
```

Both Linux projects use that ROM and share the same 50 MHz payload; choose
the board-specific project, not a different firmware image. The loader looks first for `LINUX.BIN` and
loads it at `0x80000000`; it only searches for `BOOT.BIN` if `LINUX.BIN` is
absent. An empty, oversized or truncated Linux file is an error, not a
fallback; the loader does not validate the contents as an executable. Linux
images are limited to 62 MiB to leave room for the relocated device tree.
The image is the Buildroot OpenSBI `fw_payload.bin` with embedded kernel,
initramfs and device tree. SPI runs at about 397 kHz, so large files take
several minutes to load. Do not treat this boot path as verified Linux boot.

The Rev 4 project can be recreated if it does not already exist:

```powershell
vivado -mode batch -nojournal -nolog -source scripts\create_linux_rev4_project.tcl
```

The script refuses to overwrite an existing project or its generated
directories. The projects reference shared files rather than copied sources;
rerun synthesis after changing RTL, constraints or the ROM. If moving the
workspace, update the absolute `FIRMWARE_HEX` project generic.

For a fresh Linux image build using this computer's WSL distribution:

```powershell
$script = (wsl.exe -d Ubuntu-24.04 -- wslpath -a -u "'C:\Users\tambe\Documents\Electronics\Zulu_A7\SoC\vivado\RV32IMAC_ZuluA7\scripts\build_linux_wsl.sh'").Trim()
wsl.exe -d Ubuntu-24.04 -- bash $script
```

The script stages the external tree outside the Windows Git working tree and
uses `~/buildroot` and `~/build/zulu-a7-rv32imac-zulu-vivado` by default.
`BUILDROOT_ROOT` and `BUILDROOT_OUTPUT` can select other locations. It refuses
to overwrite an output directory not created by this script. An existing
script-owned output resumes with its original staged platform files; choose a
new output directory to pick up later changes to the platform files.
The completed build in the default output produced an RV32 payload of
39,422,232 bytes, below the loader's 62 MiB limit. It contains the earlier
100 MHz device tree and must not be used with the 50 MHz design. A separate
`build\linux_50mhz\fw_payload.bin` repackages the same kernel with the 50 MHz
device tree and has been checked for the expected kernel, embedded device tree
and loader size limit. It has not been validated by a complete Linux boot or
on hardware. To make a fresh Buildroot build, use a new `BUILDROOT_OUTPUT`:
the existing output deliberately retains its original staged platform.

## Simulation

With the OSS CAD Suite available:

```powershell
$env:PATH = 'C:\oss-cad-suite\bin;C:\oss-cad-suite\lib;' + $env:PATH
.\scripts\test.ps1
```

The top-level test runs the compiled bootloader and actual LED binary against
an SDHC/FAT32 card model connected to X3, checks the startup clocks, color order and delays with accelerated
simulation parameters and timer wraparound, checks the 12 MHz millisecond
period and SPI rate, exercises BTN reset and bus faults, rejects a non-SDHC
card and reports a missing `BOOT.BIN`. This is not a substitute for testing
the real board or card.

The copied RV32IMAC unit tests can be run separately:

```powershell
.\reference\RV32IMAC\run_tests.ps1
```

Run the active core tests and the Linux-oriented simulations with:

```powershell
$env:PATH = 'C:\oss-cad-suite\bin;C:\oss-cad-suite\lib;C:\Users\tambe\xPacks\xpack-riscv-none-elf-gcc-15.2.0-1\bin;' + $env:PATH
.\scripts\test_active_core.ps1
.\scripts\test_linux_peripherals.ps1
.\scripts\test_linux_boot.ps1
```

These tests cover original-board JA GPIO behavior and Rev 4 JA isolation,
delegated supervisor timer interrupts, CLINT, PLIC, UART,
the SDRAM power-up delay and modeled timing and refresh at 50 MHz, a fragmented Linux
test image, fallback, and invalid-image handling. The included SDRAM model is
simplified: it does not prove FPGA pin delays, the full device behavior,
signal integrity, or a Linux boot.

The SDRAM test was also run once against the chip-level model from
[SDRAMsim_MiSTer](https://github.com/birdybro/SDRAMsim_MiSTer), revision
`7e1ccf88a8b178212d189ecff5bb0ad7623cbf58`, with selected timing parameters
overridden for the board's -7 speed grade. The power-up, masked access,
continuous request and refresh checks passed in that simulation. This is
not the vendor model, does not include board trace or FPGA pad delays, and
does not replace SDRAM timing or signal-integrity sign-off.

Additional one-off simulations used preloaded functional memory and an
accelerated UART rather than the SD loader and SDRAM controller. OpenSBI 1.9
passed the device tree to a small supervisor payload, which made an SBI call.
Both the earlier 100 MHz image and the repackaged 50 MHz image reached the
kernel's version message in that accelerated setup. A different Linux
6.18.7 build reached timer and PLIC initialization but did not
reach a login prompt within 10 simulated seconds. These tests demonstrate
neither a complete Linux boot nor boot from the SD card or real SDRAM.
