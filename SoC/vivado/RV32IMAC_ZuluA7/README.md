# Zulu A7 RV32IMAC SD-boot and experimental Linux platform

This port targets the original **Zulu_Altium_VS_Code_HDI_Optimized** board and
the **Zulu_A7_no_pmod Rev 4** board, FPGA `XC7A35T-2CPG236I` (Vivado part
`xc7a35tcpg236-2`), using the onboard X3 microSD socket. The processor RTL is adapted from the Cmod RV32IMAC core; the
boot firmware is adapted from the Cmod example. The original Cmod tracked
source files are also copied into `reference\RV32IMAC`; Git metadata and
generated build outputs are not copied. Some reference platform files have
local corrections and device-tree updates; the active SDRAM controller is
`rtl\zulu_sdram_controller.sv`.

The Vivado projects were relocated to `D:\Documents\Electronics\Zulu_A7`.
Previously generated `.runs` scripts and reports still record the former
`C:` location; do not run those archived scripts directly. For a fresh build,
regenerate the run scripts from the relocated project. Back up any existing
run outputs first: resetting or rerunning a Vivado run can replace them.

![RV32IMAC processor system block diagram](docs/architecture.svg)

## Status and important limits

Select the project for the actual board:

- `zulu_a7.xpr`: original HDI board, 12 MHz bare-metal SD-boot demonstration.
  It parks SDRAM and faults on accesses to `0x80000000`.
- `zulu_linux.xpr`: original HDI board, **experimental** 50 MHz Linux design,
  with JA7-JA10 GPIO. It ignores BTN and starts its loader automatically after
  FPGA configuration and clock lock.
- `zulu_linux_rev4.xpr`: no-Pmod Rev 4 board, **experimental** 50 MHz Linux
  design. It does not expose JA or implement the Rev 4 I2C connector.

The two Linux projects share the CPU, SoC, SDRAM controller, firmware and
common constraints. The original projects additionally include
`constraints\zulu_original_ja.xdc`; the Rev 4 project must not include it.
Both connect SDRAM, CLINT, PLIC, an 8-N-1 16550-style
UART and a Linux-first bootloader. Basic components and boot selection have
been simulated. On the original HDI board, the rootfs-limit diagnostic image
has booted to a root shell once; the reported boot time was about 52 minutes.
Later diagnostic images have also reached the login prompt on that board.
A complete boot on the Rev 4 board has not been verified. These runs are
not SDRAM electrical or timing sign-off for either board.

Earlier versions of both Linux projects synthesized in Vivado 2026.1 and passed the I/O-standard and
unconstrained-pin DRC checks. Their 80 shared FPGA pin assignments were
checked against the released Rev 4 PCB; the original JA assignments are
preserved. These are synthesis and pin checks, not routed timing sign-off.

**Neither Linux project is signed off for general hardware use.** The original
board has been run for bench bring-up only, with the SDRAM undershoot risk
described below still open. The Rev 4 build has not been verified on hardware.
Before any use beyond bench bring-up, validate each board's SDRAM signal integrity and establish complete
input/output timing constraints for the forwarded SDRAM clock, command, write,
and read paths. The original `zulu_linux.xpr` and `zulu_linux_rev4.xpr` have
pin locations and drive settings but no board-specific SDRAM I/O delay
constraints. Simulation and internal FPGA timing are not substitutes for
these checks.

**Older bitstreams contain the previous SDRAM controller.** The existing
bitstreams of `zulu_linux.xpr`, `zulu_linux_fast.xpr`, `build\linux_icache_hw`
and `build\linux_sparse_sd` predate the read-timing correction described
below. They capture read data one clock (20 ns) late, after the data window
the SDRAM data sheet guarantees. The original board has booted Linux with this
controller, probably because the undriven bus held its last level; that has
not been measured. Rebuilding picks up the corrected controller, but
`zulu_linux.xpr`, `zulu_linux_fast.xpr` and `zulu_linux_rev4.xpr` have no SDRAM
timing constraints, so a rebuild does not check this timing.

### Registered SDRAM output experiment

The shared controller now registers SDRAM command, address, data and
tri-state outputs. This moves the READ command by one cycle relative to the
unchanged capture point. The simulation model now places the CAS-3 read
window one clock earlier and models masked bytes and the uncertain output
enable/disable intervals. With that model, the previous controller returned
high-impedance data; the corrected controller passed the SDRAM regression,
including all byte masks, refresh, continuous writes and reset during a write.
Measured request-to-ack latency in this simulation was 25 to 33 cycles for
both reads and writes at 50 MHz; this does not establish full Linux boot time.

The same read with the previous and the corrected controller, in RTL
simulation with the SDRAM data sheet timing. FPGA and board delays are not
included:

![Waveforms of one SDRAM read before and after the fix](docs/sdram_read_before_after.png)

A post-route timing simulation adds the FPGA delays. The previous controller,
in `build\linux_sparse_sd`, captured undefined data on all 128 reads, with
the released bus treated as undefined. The corrected one, in
`build\linux_sdram_io_fast`, captured defined data on all 232 reads and
returned all 104 checked results correctly. The slow and fast corners gave the
same counts:

![Sampling point against the data window in the routed designs](docs/sdram_read_margin_routed.png)

The bars assume no board delay. The read slacks in the table below are
smaller because the constraints are more cautious: setup also subtracts 1 ns
of assumed board delay and a 1 ns reserve, hold takes no credit for the 2.5 ns
output hold time of the SDRAM, and both subtract clock uncertainty. Both
pictures are simulations, not measurements.

The separate original-HDI experimental projects include the assumption-based
SDRAM constraints below. Their project settings now enable both the
instruction cache and the 8 KiB data cache described below:

- `build\linux_sdram_io_fast`: speed grade -2 and the existing fast
  `LINUX.BIN` firmware.
- `build\linux_sdram_io`: speed grade -2 and the experimental sparse-image
  firmware, which also supports raw-image fallback.
- `build\linux_sdram_io_grade1`: speed grade -1 comparison using the sparse
  firmware; this is not the original board's -2 target.

For a fresh project, `scripts\create_linux_icache_project.tcl` and
`scripts\build_linux_icache_project.tcl` accept `sdram_fast`, `sdram` or
`sdram1` as their respective mode. They refuse to overwrite existing project
directories or bitstreams. For these modes, the build script writes a new
`*_dcache_experimental.bit` and a timestamped `dcache_reports_*` directory
rather than replacing the earlier exported bitstream and reports. Each
project selects new `dcache_synth` and `dcache_impl` runs so the old
`synth_1` and `impl_1` results remain available. The old runs and exported
bitstreams do not contain the data cache. The new runs in the three projects
have not yet been started, and no data-cache bitstream has been generated.

Separate routed validation copies using the projects' sources, parts,
generics and constraints produced these results with the data cache enabled:

| Project | SDRAM read setup/hold | SDRAM output setup/hold | Overall setup/hold | Slice LUTs |
| --- | ---: | ---: | ---: | ---: |
| -2 fast loader | +2.221/+5.828 ns | +5.256/+6.253 ns | +1.830/+0.056 ns | 14,891 (71.59%) |
| -2 sparse loader | +2.221/+5.828 ns | +5.256/+6.253 ns | +2.029/+0.083 ns | 14,865 (71.47%) |
| -1 sparse comparison | +1.827/+5.828 ns | +5.245/+6.156 ns | +1.323/+0.074 ns | 14,884 (71.56%) |

All three met their specified constraints, placed 16 read, 16 tri-state and
38 output registers in I/O logic, and had zero findings in the default DRC.
The cache data array was inferred as distributed RAM. Reports are in
`build\dcache_validation_20261230_1117`. These are validation copies, not
results from the new project runs. The SDRAM delays are assumption-based and
other I/O delays remain unconstrained; these results are not electrical or
board timing sign-off.

The following previously reported post-route slack in nanoseconds applies to
the builds **before** the data cache was added, using the exploratory
constraints. It does not describe a rebuilt data-cache design:

| Project | SDRAM read setup/hold | SDRAM output setup/hold | Overall setup/hold |
| --- | ---: | ---: | ---: |
| -2 fast loader | +2.221/+5.828 | +5.256/+6.253 | +2.221/+0.079 |
| -2 sparse loader | +2.221/+5.828 | +5.256/+6.253 | +2.221/+0.067 |
| -1 sparse comparison | +1.827/+5.828 | +5.245/+6.156 | +1.056/+0.048 |

Each route placed 16 read, 16 tri-state and 38 output registers in I/O logic,
and its default DRC reported zero checks. Other I/O delays remain unconstrained;
these figures are not complete board timing sign-off.

Previously built experimental bitstreams and SHA-256; these files do not
include the new data cache:

- `build\linux_sdram_io_fast\zulu_linux_sdram_io_fast_experimental.bit`:
  `54835B9B0BC48C0869A8E97AF544824D29FB9A12E7F861BC71E29B43A2E2812D`
- `build\linux_sdram_io\zulu_linux_sdram_io_experimental.bit`:
  `FE8C704D9D1B7E6E0E2C9A7495897F13CAF7D2DAC511C97EA516B6C2BC209D6C`
- `build\linux_sdram_io_grade1\zulu_linux_sdram_io_grade1_experimental.bit`:
  `94A254126BFFC3F39F355F8910CB36E96596F4019F0551CBC8B4BDC734A01201`

Small raw-loader/cache and sparse-loader/cache tests completed in 24.40612 ms
and 56.67179 ms of simulated time respectively, with both the previous and
corrected controller. The previous-controller runs used the previous timing
model; the corrected runs used the corrected model. These are not full Linux
loading or boot measurements. The board GPIO startup simulation timed out
with both the previous and corrected controller; its cause has not been
diagnosed.

These are not electrical or timing sign-off. The exploratory constraints are
not validated board timing bounds, and the original board's modeled SDRAM
undershoot remains unresolved. The earlier -2 fast- and sparse-loader
bitstreams have been bench-booted; neither includes the new data cache.
Until the board's electrical and timing behavior has been validated, the only
permitted use is this bench test on the original HDI board:

- Load `zulu_linux_sdram_io_fast_experimental.bit` over JTAG only. Do not
  write it to the configuration flash; a power cycle then removes it.
- Use a `LINUX.BIN` that has already reached the login prompt on that board.
- If it fails, `build\linux_icache_hw` may be loaded the same way for
  comparison: it has the instruction cache with the previous controller.
- Do not load `linux_sdram_io_grade1`. It is built for a -1 part, and Vivado
  does not prevent loading it into the board's -2 part.

A successful boot does not prove timing margin: images with the previous
controller also booted. Follow it with a long memory test under Linux.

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
Treat the Linux SDRAM design as bench-only until the electrical and timing
behavior is validated by measurement.

### Original HDI SDRAM exploratory timing and SI (2026-12-24)

The original-board U3 is `AS4C32M16SB-7TCN`, commercial temperature range
0--70 C; this analysis is not applicable to Rev 4. The separately applied
`constraints\zulu_hdi_sdram_exploratory.xdc` was **not part of either
original Linux project** and is not a hardware-release constraint. It was
applied to the existing routed checkpoints without changing those projects or
bitstreams; the separate registered-output projects now include it.

The SDRAM data sheet (Rev. 1.2, tables 16--17) specifies, at CAS latency 3,
`tAC` maximum 5.4 ns, `tLZ` minimum 0 ns, `tIS` minimum 1.5 ns and `tIH`
minimum 0.8 ns. Its AC values have specified load, threshold and 1 ns
transition conditions. The controller's forwarded clock rises at 10 ns,
and its read capture clock rises at 5 ns, in a 20 ns cycle.

The independently checked PCB extraction has 39 connected SDRAM nets, two
vias per net, and nominal calculated copper flight times of 0.060--0.193 ns.
For this exploration only, each board path is assigned an **unverified**
0--0.5 ns envelope and an additional **unverified** 1 ns is reserved for
slew, threshold and loading effects. The resulting delays relative to the
FPGA's forwarded-clock pin are:

| Path | Minimum | Maximum |
| --- | ---: | ---: |
| SDRAM read DQ | 0 ns | `5.4 + 0.5 + 0.5 + 1.0 = 7.4 ns` |
| FPGA output | `-0.8 - 0.5 - 1.0 = -2.3 ns` | `1.5 + 0.5 + 1.0 = 3.0 ns` |

Zero read minimum also covers the earliest output-enable transition from
high impedance; the SDRAM's `tOH` must not be used as a guarantee for that
transition. The 0.5 ns envelope and 1 ns reserve are analysis assumptions,
not measured worst-case bounds or a substitute for the data-sheet test
conditions and receiver-threshold analysis.

Vivado 2026.1 analyzed all 16 DQ inputs and 38 SDRAM outputs, including
DQ output-enable paths, on both existing 50 MHz routes:

| Check | Previous instruction-cache route | Sparse-loader route |
| --- | ---: | ---: |
| Worst read setup / hold | +2.221 / +5.828 ns | +2.221 / +5.828 ns |
| Worst output setup / hold | **-2.625** / +8.140 ns | **-1.848** / +8.232 ns |
| Outputs with setup violations | 7 | 2 |

The sparse route's worst setup path is the DQ15 output-enable path; DQ14
also violates. The previous cache route's worst is DQ14. These results depend
on the stated assumptions. As a sensitivity check, removing the extra 1 ns
reserve while retaining the assumed 0--0.5 ns board delays still gives
-0.848 ns on the sparse route's DQ15 path. These are not measured timing, and they do not
establish that every protocol-dependent enable/turnaround case is covered.
Other interfaces remain unconstrained. Do not waive these paths or infer
hardware sign-off from the positive internal-only slack.

An IBIS/ngspice rerun exercised all 39 nets in the FPGA-to-SDRAM direction
and the 16 DQ nets in the SDRAM-to-FPGA direction, at three model corners:
165 isolated-net cases. The modeled worst read-side FPGA-ball voltage was
-0.896 V on D3; 12 of 16 DQ nets exceeded the existing conservative
ball-side DS181 AC-undershoot screening budget at the max model corner.
That D3 waveform also rang approximately 0.283 V back into the assumed
receiver threshold band; this does not establish a sampling-time failure.
The FPGA-to-SDRAM simulations reached -0.571 V at the SDRAM clock pin and
3.678 V at A4. These are simulated peaks, not measurements or definitive
device-limit violations. The model omits crosstalk, simultaneous switching
noise and nonideal return planes, does not span all supply tolerances, and
does not validate the data-sheet load or actual PCB threshold-crossing
delays. Physical probing and a qualified timing budget remain required.

The routing extract, `signal-integrity-thresholds.json`, detailed timing
reports and per-port coverage are in `build\sdram_hdi_analysis`. The extraction was
checked against PCB SHA-256
`F97D0F4D6FB9439ADDF64BD6DA2620E2BF3D35228E0CC4B053859F38BDB5E64B`.
On this computer, rerun with new output paths from the project directory:

```powershell
$root = (Get-Location).Path
$model = Join-Path $root 'build\sdram_hdi_analysis\board-routing-model.json'
python scripts\analyze_hdi_sdram_si.py $model (Join-Path $root 'build\sdram_hdi_si_repeat.json')
$checkpoint = Join-Path $root 'build\linux_sparse_sd\vivado\zulu_linux_icache_sparse.runs\impl_1\zulu_a7_linux_top_routed.dcp'
& 'C:\AMDDesignTools\2026.1\Vivado\bin\vivado.bat' -mode batch -nojournal -nolog -source scripts\analyze_hdi_sdram_timing.tcl -tclargs $checkpoint (Join-Path $root 'build\sdram_hdi_timing_repeat')
```

The SI runner requires Python with NumPy and SciPy, the existing
`Zulu_A7_no_pmod\Rev_4\si` engine and KiCad 10 `ngspice.dll`. Both runners
refuse to overwrite their outputs. No physical measurement was performed.

The original board has booted Linux to a login prompt in several runs,
including one with the faster SPI mode. These are functional smoke tests: they
do not establish SDRAM signal-integrity or timing margin, SPI signal quality,
or long-term reliability. No complete boot has been verified on the Rev 4 board.
LD0's green and blue channels may be dim or dark because of their forward-voltage headroom;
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

SD-DAT1 and SD-DAT2 are unused; card detection is not used. For the original
Linux project BTN is disabled, including when its pad is floating; restart by
reprogramming the FPGA or power cycling. If the MMCM loses lock, it may require
reprogramming or power cycling to recover. Rev 4 Linux and the original
bare-metal project retain their active-high BTN reset. LD0 is active-low at the FPGA pins. The UART output goes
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
cd D:\Documents\Electronics\Zulu_A7\SoC\vivado\RV32IMAC_ZuluA7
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

Linux builds additionally provide `0xf000010c`, a 32-bit SPI clock mode
register: 0 is the reset/default clock and 1 is the experimental faster
clock. Writes require a full word containing 0 or 1, an idle SPI engine and
deasserted chip select; invalid writes fault. The bare-metal build continues
to reject this address.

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

Open the FTDI serial console at **115200 baud, 8-N-1, no flow control**
before configuring the FPGA. The Linux boot ROM reports SD initialization,
then displays a loading bar for `LINUX.BIN` or the `BOOT.BIN` fallback. Each
`#` represents 5% of the file copied; 100% confirms copying, not a successful
Linux boot. Boot errors are reported on the console as well as on LD0. The
bar updates as complete sectors are copied, so a large image may take time
before the first update.

The bootloader is embedded in the FPGA ROM. After changing or rebuilding
`firmware\linux_firmware.hex`, rerun synthesis and implementation and generate
a fresh bitstream; copying `LINUX.BIN` alone does not update the loader.

The Rev 4 project can be recreated if it does not already exist:

```powershell
vivado -mode batch -nojournal -nolog -source scripts\create_linux_rev4_project.tcl
```

The script refuses to overwrite an existing project or its generated
directories. The projects reference shared files rather than copied sources;
rerun synthesis after changing RTL, constraints or the ROM. If moving the
workspace, update the absolute `FIRMWARE_HEX` project generic.

The original Linux project does not need a BTN press: after configuration the
MMCM locks, the internal reset is released, and the loader starts. Insert the
card before configuring the FPGA. The project sets the `ENABLE_BUTTON_RESET`
top-level parameter to 0; set it to 1 only if an operational
button reset is wanted. The Rev 4 wrapper explicitly enables its button. Any
existing bitstream predates this change and must be rebuilt.

For a fresh Linux image build using this computer's WSL distribution:

```powershell
$script = (wsl.exe -d Ubuntu-24.04 -- wslpath -a -u "'D:\Documents\Electronics\Zulu_A7\SoC\vivado\RV32IMAC_ZuluA7\scripts\build_linux_wsl.sh'").Trim()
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

Older payloads, including `build\linux_50mhz\fw_payload.bin` and the
original `build\linux_diagnostics\fw_payload.bin`, do not specify the UART
clock in the `earlycon` boot argument. Linux consequently assumes a 1.8432 MHz
clock instead of the FPGA's 50 MHz and can change the serial baud rate during
early boot. Updating the device-tree source does not update existing payloads;
build a new image with the corrected device tree.

### Early boot diagnostics

The separate diagnostic payload adds UART milestones immediately before
OpenSBI's supervisor-mode handoff, at Linux supervisor entry, after BSS
clearing and page-table setup, after enabling the MMU, and during
`setup_arch`. These are diagnostic markers, not a Linux boot percentage.
The early kernel markers before the MMU use the physical UART; later ones use
OpenSBI's DBCN console. A missing marker can also mean its output path failed.

On this computer, build it from the previously completed Buildroot output:

```powershell
$script = (wsl.exe -d Ubuntu-24.04 -- wslpath -a -u "'D:\Documents\Electronics\Zulu_A7\SoC\vivado\RV32IMAC_ZuluA7\scripts\build_linux_diagnostics_wsl.sh'").Trim()
wsl.exe -d Ubuntu-24.04 -- bash $script
```

The script copies the Linux 6.18.7 and OpenSBI 1.9 build trees to a separate
WSL work directory, applies the diagnostic patches, rebuilds both and writes
`build\linux_diagnostics\fw_payload.bin` and its SHA-256 checksum. It compiles
the current 50 MHz device tree. It does not change the original Buildroot
output, FPGA bitstream or existing `build\linux_50mhz` payload. It refuses to
overwrite either diagnostic directory; set `DIAGNOSTIC_WORK` and
`DIAGNOSTIC_OUTPUT` to new paths for another build.

The diagnostic image in `build\linux_diagnostics_rootfsfix` reuses the
UART-corrected diagnostic kernel with an updated device tree. It sets
`initramfs_options=size=20M`: the earlier image's default rootfs tmpfs limit
was about 12.4 MiB during boot, while this Buildroot filesystem expands to
about 16 MiB. A hardware log showed 12,664 KiB of shared memory at the
`write error` panic, consistent with hitting that limit; the exact write
error was not reported. The new limit does not reserve 20 MiB in advance,
and a root shell has been reached on the original board. Available memory under
other workloads and SDRAM electrical and timing margins remain unverified.
The earlier `build\linux_diagnostics_uartfix` image does not have this change.

Back up the card's existing `LINUX.BIN`, identify its drive letter carefully,
then run the following from the project directory, replacing `E:\` with the
card's drive. This overwrites the card's `LINUX.BIN`:

```powershell
$ErrorActionPreference = 'Stop'
$card = 'E:\'
$source = (Resolve-Path '.\build\linux_diagnostics_rootfsfix\fw_payload.bin').Path
$target = Join-Path $card 'LINUX.BIN'
Copy-Item -LiteralPath $source -Destination $target -Force
if ((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash -ne
    (Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash) {
    throw 'Card copy SHA-256 mismatch'
}
'Card copy SHA-256 verified'
```

The existing progress-enabled FPGA bitstream can load this image; no Vivado
rebuild is needed. Capture the full 115200 baud serial log and record the
last `[diag]` line if boot stops. An accelerated functional-memory simulation
observed every marker through paging initialization in order. It bypassed
the SD loader and SDRAM controller and did not verify a complete Linux boot.
That simulation also accelerated the UART and captured its transmit bytes
internally, so it did not verify the physical serial baud rate.

### Full-module Linux boot-speed experiment

The original-board log reached `/init` at about 3,356 seconds after the kernel
started. This is separate from loading the image from the card. The
experimental `build\linux_diagnostics_full_speed\fw_payload.bin` preserves
all 203 kernel modules but stores them individually compressed with XZ. The
kernel decompresses a module when it is loaded. The extracted initramfs shrank
from 16,689,152 to 6,811,648 bytes. In one hardware run, Linux reached `/init`
at 2,825 seconds, versus 3,356 seconds for one run of the earlier image.
The images were tested with different SD loaders, and this is not a controlled
benchmark. Both timestamps exclude SD loading. The payload is still 39,422,232
bytes, so this change alone does not shorten SD transfer.

Module names and dependencies remain available to `modprobe`, but direct paths
now end in `.ko.xz` instead of `.ko`, and loading a module requires extra
decompression time and memory. The experimental image reached a login prompt
on the original board, but module loading has not been verified there. The
prior rootfs-limit image remains the hardware-tested fallback; use the copy
and checksum procedure above with the experimental image as `$source` to
test it with the existing bitstream.

To reproduce the experimental build on this computer:

```powershell
$script = (wsl.exe -d Ubuntu-24.04 -- wslpath -a -u "'D:\Documents\Electronics\Zulu_A7\SoC\vivado\RV32IMAC_ZuluA7\scripts\build_linux_full_speed_wsl.sh'").Trim()
wsl.exe -d Ubuntu-24.04 -- bash $script
```

The script requires the existing UART-fixed diagnostic build and Buildroot
output, plus WSL `cpio`, `xz`, and an XZ-enabled system `depmod` and `modprobe`.
It creates separate work and output directories and refuses to overwrite them.
It verifies every module's compression round trip, dependency graph and kernel
symbol table. Set `FULL_SPEED_WORK` and `FULL_SPEED_OUTPUT` to new paths for
another build.

### Boot profiling

The separate `build\linux_diagnostics_boot_profile\fw_payload.bin` retains the
full-module image's filesystem and adds `initcall_debug=1 loglevel=8` plus
begin/end markers for asynchronous initramfs unpacking and trace-event
initialization. It is intended to identify the long silent intervals, not to
improve boot speed. The extra serial output can change measured timings.
Initcall durations may also include time spent running asynchronous work.

Configure PuTTY to save **all session output** to a new log file, then use the
copy and checksum procedure above with this profiling image as `$source`. The
existing bitstream is sufficient. Capture the complete log through the login
prompt; it should include `[boot-profile]` markers and `initcall` timings.
Preserve the previous image as a fallback.

On the original board, one profiling run spent approximately 1,093 seconds
waiting in `trace_eval_sync`, and reached `/init` at approximately 2,855
seconds. Trace evaluation runs asynchronously, so the synchronization
wait is not necessarily its full runtime. Profiling itself affects timing.

To reproduce the profiling image after the full-module image has been built:

```powershell
$script = (wsl.exe -d Ubuntu-24.04 -- wslpath -a -u "'D:\Documents\Electronics\Zulu_A7\SoC\vivado\RV32IMAC_ZuluA7\scripts\build_linux_boot_profile_wsl.sh'").Trim()
wsl.exe -d Ubuntu-24.04 -- bash $script
```

The build uses separate work and output directories and refuses to overwrite
them. Set `BOOT_PROFILE_WORK` and `BOOT_PROFILE_OUTPUT` to new paths for
another build.

### Experimental trace initialization optimization

The separate `build\linux_diagnostics_trace_speed\fw_payload.bin` preserves
the profiling image's kernel configuration, filesystem, modules and boot
markers. It avoids parsing a trace format when the evaluation name is absent;
tracing remains enabled. A differential test compared the original and changed
format processing on the built-in kernel tables and focused edge cases. An
RV32 user-mode emulator showed less time on that workload, but it does not
model the board's SDRAM or establish the total boot-time improvement. Module
loading and tracing behavior on the board are not yet verified. An
accelerated simulation reached the Linux version message; it bypassed the SD
loader and SDRAM controller and did not verify a complete boot.

Back up the current card image and use the copy and SHA-256 procedure above
with this experimental payload as `$source`. The existing progress-enabled
bitstream is sufficient; no Vivado rebuild is required. Capture the full
PuTTY log through login and compare `trace_eval_sync`, the `[boot-profile]`
markers and the `/init` timestamp with the earlier profiling run. Keep the
hardware-tested profiling and full-module images as fallbacks.

In one original-board run, this image reached `/init` at 2,538.594 seconds
and subsequently reached login. The earlier profiling image reached `/init`
at 2,855.228 seconds in one run. These kernel timestamps exclude SD loading
and the single runs do not establish repeatability.

To reproduce the experimental build on this computer:

```powershell
$script = (wsl.exe -d Ubuntu-24.04 -- wslpath -a -u "'D:\Documents\Electronics\Zulu_A7\SoC\vivado\RV32IMAC_ZuluA7\scripts\build_linux_trace_speed_wsl.sh'").Trim()
wsl.exe -d Ubuntu-24.04 -- bash $script
```

The script runs the trace-format differential tests, builds in separate work
and output directories, and checks the kernel configuration, initramfs and
module symbols. Set `TRACE_SPEED_WORK` and `TRACE_SPEED_OUTPUT` to new paths
for a subsequent build; existing directories are never overwritten.

### Trace-detail and memory measurements

The separate `build\linux_diagnostics_trace_detail\fw_payload.bin` adds
measurement to the initial built-in trace-event update. It retains the
trace-speed image's configuration, initramfs, modules and device tree. It is
a diagnostic, not a boot-speed optimization. One original-board run reached
the login prompt and printed all three trace-detail lines; module loading and
tracing functionality have not been verified on hardware. An accelerated
functional-memory simulation reached the Linux version message; it bypassed
the SD loader and SDRAM controller. The source payload and bitstream are not
changed. The published image's SHA-256 is
`593056C636DDBD90259C167EE61CC08473D5071CDF849941D5A9C4B902CD2F34`.
It is the hardware-tested image with one change: the builder's user and
computer name in the kernel version text is replaced with neutral text of the
same length. The board run above used the original image, SHA-256
`E26C2289F9584F82A772215166DBA3CF5B9F2FB24F6D51292A6C0505B9F6F9A4`;
the published copy itself has not been booted.

Back up the card's current image first. Use the copy and SHA-256 procedure
above, replacing `$source` with the trace-detail payload, and keep the
trace-speed image as a fallback. The existing bitstream is sufficient.
Capture the complete 115200 baud PuTTY log through login, including the
three `[trace-detail]` lines. They report the timer frequency, event and
map counts, elapsed ticks for format and field processing, and the total ticks
for 1,024 back-to-back timer-read pairs. Divide ticks by `timer_hz` for
seconds. Times are elapsed, not exclusive CPU time: they can include
interrupts, scheduling and instrumentation overhead. The extra measurements
also affect boot time. The trace worker runs asynchronously, so its elapsed
time must not be added to other overlapping boot durations.

In that board run, Linux reached `/init` at 2,500.693 seconds, excluding SD
loading. Trace-event updating spanned 2,474.039 seconds; accumulated elapsed
intervals were 1,757.582 seconds inside format updates, 174.065 seconds
inside matched field updates, and 1.011 seconds sanitizing unmatched fields.
The remaining 541.382 seconds included map scans, other loop work and
scheduling. There were 1,263 events, 1,226,448 map comparisons and 64,047
matches. These elapsed intervals may include other tasks or interrupts and
are not exclusive CPU times. The 1,024 timer-read pairs totaled 3,676
microseconds; this does not capture all profiling overhead.

The same log shows `pty_init` taking 1,490.121 seconds elapsed, overlapping
both trace initialization and initramfs unpacking. Its long duration does
not by itself show how much CPU time pseudo-terminal setup consumed. The
kernel configuration enables both Unix98 PTYs and 256 legacy PTYs; no PTY
support has been removed. This is another candidate for measurement before
changing functionality. Comparing the trace-detail and trace-speed images'
single runs does not establish a speedup.

#### Trace-format workload investigation

An offline replay of the built-in kernel tables found 64,047 same-system
event/map applications. For 51,834 applications, the evaluation name was
absent from the current format; the existing prefilter still searched those
formats. The ten events requiring the most prefilter search in this replay
were NFSv4 events, each with 213 maps and an initial format of roughly
5.7--10.1 KiB. These counts describe the built-in tables, not module
loading or exclusive CPU time.

A prototype per-format four-character hash summary conservatively rejected
41,733 applications and avoided approximately 39.6 million of 99.0 million
prefilter character inspections in the replay. Replayed formats and warning
counts matched the existing algorithm on all built-in events and on 160,000
randomized sequential map applications. The randomized expressions had
terminating delimiters; this is not proof of correctness for all inputs.
In four RV32 user-mode emulator runs, the prototype took 84--88% of the
reference format workload time. The emulator does not model this board,
kernel scheduling or SDRAM, and its host C library differs from the kernel,
so this is not a predicted boot-time improvement. This is an offline
measurement of the prototype; the separately built candidate is described
below.

#### Experimental trace-format image

The separate `build\linux_diagnostics_trace_format\fw_payload.bin` applies
the four-character summary to the initial built-in trace update and keeps
the trace-detail timing instrumentation. Module updates keep their original
path. It preserves the trace-detail kernel configuration, initramfs, module
symbols and device tree; no FPGA bitstream was changed. The previous images
remain available. Two original-board runs reached the login prompt; neither
trace operation nor module loading has been verified there.
An accelerated functional-memory simulation reached the Linux version
message; it stopped before trace initialization and bypassed the SD loader
and SDRAM controller.

The two board runs reached `/init` at 1,877.109 and 1,878.119 seconds from
Linux start, compared with 2,500.693 seconds for one trace-detail run. These
timestamps exclude SD loading and the later time to login. The new image
still uses diagnostic instrumentation, and these measurements do not
establish the performance of uninstrumented Linux.

Its SHA-256 is
`52E768655FCBEBB6ADFC0C208685A158CDF7DE400FFD2C9E199DCC189A1613B2`.
Differential tests using the actual patched routines compared 1,263 built-in
events and 64,223 map applications, plus 160,000 randomized sequential map
applications with terminated expressions. Separate tests checked field
update order, system pointer matching and module-path behavior. These tests
are not proof for every input. In 16 RV32 user-mode emulator runs using the
actual patched helpers, the median reduction in format-workload time was
14.7%, with individual reductions ranging from 8% to 23%. The earlier
offline prototype measured 12--16% across four runs. Neither measurement
predicts total board boot time or includes the actual SDRAM behavior.

Back up the SD card's existing `LINUX.BIN` before replacing it. In PowerShell,
first verify the card's drive letter and change `$card` below if necessary:

```powershell
$ErrorActionPreference = 'Stop'
$card = 'E:\' # Confirm this is the SD card.
$source = 'D:\Documents\Electronics\Zulu_A7\SoC\vivado\RV32IMAC_ZuluA7\build\linux_diagnostics_trace_format\fw_payload.bin'
$target = Join-Path $card 'LINUX.BIN'
$backup = Join-Path $env:USERPROFILE 'Desktop\Zulu-LINUX-before-trace-format.bin'
if (-not (Test-Path -LiteralPath $target)) { throw 'Existing card image not found' }
if (Test-Path -LiteralPath $backup) { throw 'Backup exists; choose a different backup name' }
if ((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash -ne
    '52E768655FCBEBB6ADFC0C208685A158CDF7DE400FFD2C9E199DCC189A1613B2') {
    throw 'Experimental image SHA-256 mismatch'
}
Copy-Item -LiteralPath $target -Destination $backup
if ((Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash -ne
    (Get-FileHash -LiteralPath $backup -Algorithm SHA256).Hash) {
    throw 'Backup SHA-256 mismatch; card image was not replaced'
}
Copy-Item -LiteralPath $source -Destination $target -Force
if ((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash -ne
    (Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash) {
    throw 'Card copy SHA-256 mismatch'
}
'Backup and card copy SHA-256 verified'
```

Use the existing progress-enabled bitstream and capture the full 115200 baud
serial log through login, including the `[trace-detail]` and `[boot-profile]`
lines. Compare the `/init` timestamp and trace-detail intervals with the
earlier trace-detail image, remembering that those elapsed intervals overlap.
Keep the backup and the known-working trace-detail image for recovery.

To reproduce the build on this computer:

```powershell
$script = (wsl.exe -d Ubuntu-24.04 -- wslpath -a -u "'D:\Documents\Electronics\Zulu_A7\SoC\vivado\RV32IMAC_ZuluA7\scripts\build_linux_trace_format_wsl.sh'").Trim()
wsl.exe -d Ubuntu-24.04 -- bash $script
```

The build requires the existing trace-detail work tree and Buildroot tools.
It refuses to overwrite output directories, runs the differential tests,
checks the configuration, module symbols, initramfs, embedded device tree
and existing image hashes, and validates module dependencies. Set
`TRACE_FORMAT_WORK` and `TRACE_FORMAT_OUTPUT` to new paths to build again.

#### Remaining trace and memory investigation

The second trace-format board run reported 1,851.519 seconds elapsed in the
initial trace update, including 1,138.404 seconds in format processing and
173.189 seconds in matched-field processing. Approximately 538.713 seconds
were outside those and the sanitization intervals. These intervals include
scheduling and other activity; the remainder is not a measurement of map
scanning alone, and overlapping boot intervals must not be added.

An offline replay of this image's 1,263 built-in events and 64,047 matched
maps counted about 59.46 million `strchr` byte inspections after the current
filter. An exploratory filter that tests every eligible four-character
window skipped 9,010 more map applications and avoided about 27.34 million
of those inspections. It matched format outputs and warning counts in this
replay and in 160,000 randomized sequential map applications using
terminated expressions. This is not a proof for every input. In 12 paired
RV32 user-mode emulator runs, its median format-workload time was 14% lower
than the current filter. That exploratory timing does not predict board
boot time. A separate image using the filter is described below.

A separate RTL experiment ran the extracted current trace-format helpers on
three individual NFSv4 formats. Each deliberately selected sample contained
only nine maps: three skipped by the current filter, three present in the
current format, and three absent but allowed through. A passive, cold,
direct-mapped tag counter observed:

| Sample event | Hypothetical 4 KiB instruction reuse | Hypothetical 4 KiB data reuse | Hypothetical 8 KiB data reuse |
| --- | ---: | ---: | ---: |
| 625 | 99.995% | 96.712% | 98.688% |
| 615 | 99.990% | 97.516% | 99.546% |
| 707 | 99.991% | 97.437% | 99.576% |

These locality results are tag hits with 16-byte lines, not measured cache
behavior. The test used
bare-metal code and substitute support routines on functional memory: it
did not boot Linux or model the SDRAM controller, page walks, Linux
scheduling, cache fills, coherence or `FENCE.I`. The selected NFS samples
are not representative of the whole boot, and their reuse percentages do
not predict speedup. They support investigating cache prototypes with
correctness and FPGA resource/timing checks before any
hardware deployment.

#### Experimental all-window trace image

The separate `build\linux_diagnostics_trace_all\fw_payload.bin` applies the
all-window filter to the initial built-in trace update. It retains tracing,
the trace-detail instrumentation, module update path, kernel configuration,
initramfs and device tree. No FPGA bitstream was changed. Its SHA-256 is
`EFC1DB68727B58EABC106C38B9AD5732C339501E97C2B112333675FDB37C672C`.
The known-working trace-format and trace-detail payloads remain unchanged.

The actual patched routines passed differential replay of 1,263 events and
64,223 map applications including synthetic cases, plus 160,000 randomized
sequential maps. Address and undefined-behavior sanitizer tests also passed.
These tests do not prove correctness for all inputs. A functional-memory
simulation reached the Linux version banner, but bypassed the SD loader and
SDRAM controller and stopped before trace initialization. This image has
not yet been tested on the board; its boot time is unknown.

Back up the SD card's current `LINUX.BIN` first. In PowerShell, confirm the
card drive letter and change `$card` as necessary:

```powershell
$ErrorActionPreference = 'Stop'
$card = 'E:\' # Confirm this is the SD card.
$source = 'D:\Documents\Electronics\Zulu_A7\SoC\vivado\RV32IMAC_ZuluA7\build\linux_diagnostics_trace_all\fw_payload.bin'
$target = Join-Path $card 'LINUX.BIN'
$backup = Join-Path $env:USERPROFILE 'Desktop\Zulu-LINUX-before-trace-all.bin'
if (-not (Test-Path -LiteralPath $target)) { throw 'Existing card image not found' }
if (Test-Path -LiteralPath $backup) { throw 'Backup exists; choose a different backup name' }
if ((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash -ne
    'EFC1DB68727B58EABC106C38B9AD5732C339501E97C2B112333675FDB37C672C') {
    throw 'Experimental image SHA-256 mismatch'
}
Copy-Item -LiteralPath $target -Destination $backup
if ((Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash -ne
    (Get-FileHash -LiteralPath $backup -Algorithm SHA256).Hash) {
    throw 'Backup SHA-256 mismatch; card image was not replaced'
}
Copy-Item -LiteralPath $source -Destination $target -Force
if ((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash -ne
    (Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash) {
    throw 'Card copy SHA-256 mismatch'
}
'Backup and card copy SHA-256 verified'
```

Use the existing progress-enabled bitstream and capture the complete serial
log at 115200 baud through login, including `[trace-detail]` and
`[boot-profile]` lines. Compare the Linux-start-to-`/init` and
Linux-start-to-login times against the previous image. Keep the backup for
recovery; if the card copy fails or the new image does not boot, restore
the backup as `LINUX.BIN`.

The build can be reproduced with `scripts\build_linux_trace_all_wsl.sh`;
it requires the existing trace-format work tree and Buildroot tools, runs
the trace tests, checks preserved inputs and refuses to overwrite its work
or output directories. Set `TRACE_ALL_WORK` and `TRACE_ALL_OUTPUT` to new
paths for another build.

#### Experimental instruction cache

`rtl\zulu_icache.sv` implements an optional direct-mapped 4 KiB instruction
cache with 16-byte lines and a valid bit for each fetched 32-bit word. It
does not read other words speculatively. It is connected after the MMU for
SDRAM instruction requests only; data, page-table walks and MMIO bypass it.
Completed stores invalidate the matching line, and `FENCE.I` invalidates
the entire cache. The cache defaults off in the regular design.

The separate `build\linux_icache_hw\zulu_linux_icache.xpr` project enables
the cache for the original Zulu HDI board, targets `xc7a35tcpg236-2`, uses
the existing fast-loader ROM, disables button reset and keeps the 50 MHz
SDRAM clock. The
`scripts\create_linux_icache_project.tcl` script refuses to overwrite an
existing project directory. The `scripts\build_linux_icache_project.tcl`
script builds that project and refuses to overwrite its experimental
bitstream. Both projects use the shared RTL; the pre-existing bitstreams,
loader and Linux images are not replaced.

The experimental bitstream is
`build\linux_icache_hw\zulu_linux_icache_experimental.bit`, SHA-256
`B757AC4F9080170423F53D19B3D599CE157C2FF60C4C575365C6E82BDFA71411`.
Vivado 2026.1 reported +5.341 ns worst setup slack, +0.070 ns worst hold
slack and no DRC findings for the constrained design. Its timing report also
identifies 52 input and 80 output ports without delay constraints. Reports
are in `build\linux_icache_hw`.

With the real CPU RTL and a fixed 25-cycle functional-memory delay, three
selected nine-map NFS fixtures using the previous trace-format filter
produced:

| Event | Bypassed cycles | Cached cycles | Instruction hits | Instruction misses |
| --- | ---: | ---: | ---: | ---: |
| 625 | 40,085,589 | 10,041,389 | 1,201,768 | 235 |
| 615 | 20,701,598 | 5,138,323 | 622,531 | 236 |
| 707 | 24,173,754 | 6,302,379 | 714,855 | 236 |

For each event, both runs retired the same number of instructions during the
measured region and matched the host reference's format hash and warning
count. The approximately 74--75% cycle reductions are for these selected
bare-metal workloads and artificial delay only. They are not Linux boot or
board-speed predictions. The fixtures use substitute support routines and
do not model the SDRAM controller, Linux scheduling or a full Linux boot;
they did not exercise the `FENCE.I` decode in the CPU.

On this computer, run the focused cache test and all three CPU RTL fixtures
from PowerShell with:

```powershell
& 'D:\Documents\Electronics\Zulu_A7\SoC\vivado\RV32IMAC_ZuluA7\scripts\test_icache_prototype.ps1'
```

The test uses OSS CAD Suite at `C:\oss-cad-suite`, Ubuntu-24.04, the
existing trace-format kernel and Buildroot cross-toolchain. It exercises
cache behavior, MMU permissions and page-walk bypass, plus a fast-SD boot
through the SDRAM model with self-modifying code and CPU `FENCE.I`. It also
generates fixtures in a temporary directory, compares cache and bypass runs,
and removes the temporary directory. Add `-Events 707` to run only one
fixture.

A separate simulation with the actual all-window Linux payload reached the
Linux version banner with the cache enabled. It bypassed SD loading and the
SDRAM controller using functional memory; it did not reach trace
initialization or login. The unmodified board-startup regression timed out
while transmitting the UART banner; it passed when the test UART was
accelerated. DMA and external-master coherence have not been verified.

Even when the experimental bitstream meets its constrained internal timing,
the XDC lacks board-specific SDRAM input and output delays. SDRAM electrical
behavior and signal integrity are also not signed off. Apart from the JTAG-only
comparison described under "Registered SDRAM output experiment", do not treat this
experimental build as hardware-ready or program the board until those
requirements are validated.

#### Experimental 8 KiB data cache

`rtl\zulu_dcache.sv` is a direct-mapped data cache, enabled in the three
SDRAM-I/O projects listed above and disabled by default in other designs.
Existing bitstreams have not been changed. It holds 8 KiB of data
in 512 sixteen-byte blocks, with a separate valid bit for each 32-bit word.
Only the requested word is fetched on a miss. Stores are write-through and
do not allocate on a miss; successful stores update matching cached bytes.
Instruction fetches and non-SDRAM addresses bypass the data cache. The
design places it after the existing instruction cache, whose store
invalidation and `FENCE.I` behavior are retained.

The unit and integration tests cover conflicts, byte masks, bus errors,
MMIO bypass, Sv32 page walks and permissions, page-table writes, and
instruction-cache coherence. A separate real-CPU test exercises partial
stores, LR/SC, AMO and `FENCE.I` with the corrected SDRAM controller and
model. The test also exercises the actual SoC and both loader paths using
small test payloads. These are focused simulations, not a Linux boot or
proof of general correctness.

With both caches enabled, a separate simulation of the actual all-window
Linux payload reached the Linux version banner, with 1,726,647 data-cache
hits and 86,137 misses. It used functional memory and an accelerated UART,
bypassed SD loading and the SDRAM controller, and did not reach login. On
this computer it can be repeated with:

```powershell
& 'D:\Documents\Electronics\Zulu_A7\SoC\vivado\RV32IMAC_ZuluA7\scripts\test_dcache_linux_smoke.ps1'
```

With the instruction cache enabled in both cases, the selected trace-format
fixtures yielded the following active cycles:

| Event | Data cache off | Data cache on | Cycle reduction |
| --- | ---: | ---: | ---: |
| 625 | 10,041,389 | 6,411,039 | 36.2% |
| 615 | 5,138,323 | 3,122,898 | 39.2% |
| 707 | 6,302,379 | 3,950,754 | 37.3% |

Both runs for each event retired the same number of instructions, issued
the same number of memory writes, and matched the host reference's format
hash and warning count. The fixtures use the real CPU RTL but a fixed
25-cycle functional-memory delay and substitute support routines; they do
not boot Linux or model the SDRAM controller. These selected-workload
results are not predictions for Linux startup or complete trace processing.

Run the simulations from PowerShell on this computer:

```powershell
& 'D:\Documents\Electronics\Zulu_A7\SoC\vivado\RV32IMAC_ZuluA7\scripts\test_dcache_prototype.ps1'
```

The test uses OSS CAD Suite at `C:\oss-cad-suite`, Ubuntu-24.04, the
existing trace-format kernel and Buildroot cross-toolchain. It generates and
removes its own temporary files. Add `-Events 707` to run only one trace
fixture.

The cache data array is intended for distributed RAM. The design assumes the
current single-master path; DMA and external-master coherence are not
established. Each new FPGA build still requires resource and timing checks.
Full Linux testing and SDRAM timing/electrical validation remain necessary
before hardware use.

#### Experimental sparse SD loader

The separate `build\linux_sparse_sd\vivado\zulu_linux_icache_sparse.xpr`
project combines the instruction cache with an experimental boot ROM. It
searches the FAT32 root for `LINUXSP.BIN` first, then `LINUX.BIN`, and finally
`BOOT.BIN`. A present but invalid, corrupted or truncated sparse file is a
boot error, not a reason to fall back. The previous loader ignores
`LINUXSP.BIN`; the previous project, ROM, image and bitstream are not replaced.

The sparse format stores sector-aligned literal and zero extents. The loader
reads the literals, recreates the zero regions in SDRAM, and uses 32-bit writes
with byte writes only for a final partial word. It supports fragmented files,
limits both packed and expanded sizes to 62 MiB, and checks CRC-32 of the
header and complete packed stream before handoff. This detects accidental
stream corruption but is not authentication, an SD block CRC check, or an
SDRAM readback test.

The generated `build\linux_sparse_sd\LINUXSP.BIN` contains the unchanged
all-window Linux payload, including tracing and modules. Its 39,422,232 bytes
expand from a 20,865,536-byte file; 18,569,216 zero bytes are omitted. The
packed file's SHA-256 is
`2B6FA50E0A2437588BCD880E02F796087EBC80BE84327E2931AEF86B4DA8DE29`.
Packing a different payload requires a new output path; the packer refuses to
overwrite files:

```powershell
python scripts\pack_linux_sparse.py build\linux_diagnostics_trace_all\fw_payload.bin C:\path\to\new\LINUXSP.BIN
```

On this computer, run the focused host and integrated boot tests with:

```powershell
& .\scripts\test_linux_sparse.ps1
```

The tests require OSS CAD Suite, Ubuntu-24.04, GCC and the existing Buildroot
cross-toolchain. They check exact reconstruction, fragmented FAT chains,
corruption and truncation rejection, word writes, and both fallback paths.
Use `-HostOnly` for the decoder tests alone. They do not establish board SDRAM
timing or actual SD loading speed.

In accelerated RTL simulation, adding 1,024 literal bytes to a small
fragmented fixture increased elapsed time by 16.349 ms with sparse loading,
versus 15.554 ms with the raw fallback. This includes the sparse checksum and
word writes; the simulated UART is accelerated. The sparse file is smaller,
but these small-fixture results do not establish the full-image load time or
guarantee a board-level speedup.

To build a new sparse project in a separate project copy where
`build\linux_sparse_sd\vivado` does not already exist:

```powershell
$root = (wsl.exe -d Ubuntu-24.04 -- wslpath -a -u "'$((Get-Location).Path)'").Trim()
$wslHome = (wsl.exe -d Ubuntu-24.04 -- printenv HOME).Trim()
$cross = "$wslHome/build/zulu-a7-rv32imac-zulu-vivado/host/bin/riscv32-buildroot-linux-musl-"
wsl.exe -d Ubuntu-24.04 --cd $root -- make -C firmware ../build/linux_sparse_sd/linux_sparse_firmware.hex "RISCV_PREFIX=$cross"
& 'C:\AMDDesignTools\2026.1\Vivado\bin\vivado.bat' -mode batch -nojournal -nolog -source scripts\create_linux_icache_project.tcl -tclargs sparse
& 'C:\AMDDesignTools\2026.1\Vivado\bin\vivado.bat' -mode batch -nojournal -nolog -source scripts\build_linux_icache_project.tcl -tclargs sparse
```

The project creation and bitstream generation scripts refuse to overwrite
their existing outputs. The resulting bitstream is
`build\linux_sparse_sd\vivado\zulu_linux_icache_sparse_experimental.bit`,
SHA-256 `E1EF76B3BCBB02FCD46E5B4F8AABF10EC9087B549B10CE8A44F8B9C4D9BFB1CD`.
Vivado reported +5.533 ns worst constrained setup slack, +0.072 ns worst
constrained hold slack, and no DRC findings. The timing report also lists
52 input and 80 output ports without delay constraints; the SDRAM I/O delays
and electrical behavior remain unsigned-off.
**Do not program this experimental design until SDRAM timing and electrical
validation are complete.** After sign-off, retain the previous bitstream and
`LINUX.BIN` as recovery options; removing `LINUXSP.BIN` selects the raw
fallback. The full-size loading improvement has not been measured on hardware.

### Trace-detail rebuild and memory locality

To reproduce the diagnostic image on this computer:

```powershell
$script = (wsl.exe -d Ubuntu-24.04 -- wslpath -a -u "'D:\Documents\Electronics\Zulu_A7\SoC\vivado\RV32IMAC_ZuluA7\scripts\build_linux_trace_detail_wsl.sh'").Trim()
wsl.exe -d Ubuntu-24.04 -- bash $script
```

The build first runs a differential operation-order test and then checks the
configuration, initramfs and module symbols. It uses separate directories and
refuses to overwrite them; set `TRACE_DETAIL_WORK` and `TRACE_DETAIL_OUTPUT`
to new paths for another build.

For the existing 50 MHz SDRAM controller, the simplified simulation model
measured 25--33 cycles from request to acknowledgment for 68 reads and 25
cycles for 67 writes, including the test's sampling. The model covers refresh
and verifies the sampled data; it is not a measurement of the board and does
not establish SDRAM timing or signal integrity.

A separate passive locality simulation of the unchanged trace-speed payload
sampled SDRAM requests from the Linux supervisor-entry marker to the `Linux
version` message. For hypothetical cold, direct-mapped caches with 16-byte
lines and write allocation:

| Cache | 4 KiB tag hits | 8 KiB tag hits | Sampled requests |
| --- | ---: | ---: | ---: |
| Instruction | 99.850% | 99.900% | 5,367,670 |
| Data | 95.934% | 96.768% | 1,542,368 |

These are tag-reuse measurements, not an implemented cache or a boot-speed
prediction. The simulation bypasses the SD loader and SDRAM controller;
it does not model cache-fill latency, invalidation, coherence, `FENCE.I` or
MMIO. The 22 page-walk transactions are counted separately and excluded
from the cache rates. This early-boot sample does not cover trace
initialization or the rest of the boot. The counter and its focused tests are
in `sim\zulu_cache_reuse_counter.sv` and `sim\zulu_cache_reuse_tb.sv`;
`scripts\measure_linux_cache_wsl.sh` runs the full locality simulation with
a Linux Verilator installation and refuses to overwrite its work directory.

### Experimental faster SD loading

The existing Linux ROM keeps SPI at approximately 397 kHz. An opt-in ROM
initializes the card at that rate, then switches to approximately 1.92 MHz
only after successful SDHC initialization. It prints
`microSD: fast SPI enabled.` and uses the same `LINUX.BIN` or `BOOT.BIN`
selection. The fast mode is disabled on reset.

The theoretical transfer-only minimum for a 39,422,232-byte image is about
13 minutes 15 seconds at 397 kHz versus 2 minutes 44 seconds at 1.92 MHz.
Actual loading is slower due to commands, FAT32 processing and software
overhead; Linux initialization after OpenSBI is not accelerated.

Build the separate ROM and create a separate original-board project:

```powershell
make -C firmware linux_fast_firmware.hex
vivado -mode batch -nojournal -nolog -source scripts\create_linux_project.tcl -tclargs fast
```

This creates `zulu_linux_fast.xpr` without replacing `zulu_linux.xpr`, its
ROM, the current bitstream, or the Linux image. A new bitstream from the
separate project is required; the fast ROM must not be used with an old
bitstream, which does not implement its clock register. The script refuses
to overwrite an existing fast project or its generated directories; open the
existing `zulu_linux_fast.xpr` instead of rerunning project creation.

One original-board run printed the fast-mode message and reached a Linux login
prompt. This is a functional smoke test, not a measured SPI clock or electrical
sign-off. The loader does not verify SD data-block CRCs or a payload checksum,
so corruption may go undetected; the progress bar is not an integrity check.
Validate the SD link and transferred data before relying on the faster
setting. The existing SDRAM electrical and timing warnings above remain in
force.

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

These tests cover serial progress and error output for Linux and fallback
boot, automatic startup with original-board BTN floating or high,
Rev 4 button reset, original-board JA GPIO behavior and Rev 4 JA isolation,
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
