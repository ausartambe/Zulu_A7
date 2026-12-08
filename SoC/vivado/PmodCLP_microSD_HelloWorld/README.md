# Zulu A7: Pmod CLP text from microSD

The FPGA reads `HELLO.TXT` from the onboard X3 microSD card and displays its
first line on the Pmod CLP. The supplied file contains `HELLO WORLD`. The text
is read from the card, not compiled into the FPGA. This is a 12 MHz bare-metal
RV32IMAC design for the original Zulu A7 / HDI-optimized board with an
XC7A35T-2CPG236I, not the no-Pmod board.

## Important: wiring and power

The CLP uses **two** connectors. The 12-pin J1 carries the data bus and power;
the separate six-pin J2 carries the control signals. J2 appears unconnected in
the supplied photograph: the screen cannot be controlled without the
following three connections.

**Power everything off before wiring.** Confirm the CLP's revision from its
markings: Digilent specifies 3.3 V for revision B and 5 V for revision A.
This project and the Zulu Pmod connector assume a **3.3 V revision B**.
Do not connect a revision A module directly; it needs the correct 5 V supply
and an independently verified level-compatible interface. Never connect 5 V to
a Zulu FPGA I/O. Verify connector pin 1 and numbering against the module and
board markings before applying power.

Plug the CLP J1 fully into Zulu J1, matching pin 1 and both rows; verify that
the ground and 3.3 V pins align. J1 supplies the CLP; do not attach a second
power supply to J2.

| CLP connection | Zulu connection | Function |
|---|---|---|
| J1 pin 7, DB4 | J1 JA7, FPGA R19 | Data bit 4 |
| J1 pin 8, DB5 | J1 JA8, FPGA W19 | Data bit 5 |
| J1 pin 9, DB6 | J1 JA9, FPGA V19 | Data bit 6 |
| J1 pin 10, DB7 | J1 JA10, FPGA U17 | Data bit 7 |
| J2 pin 1, RS | X2 pin 3, CHAN0, FPGA B18 | Register select |
| J2 pin 2, R/W | CLP J2 pin 5, GND | Ground for write-only mode |
| J2 pin 3, E | X2 pin 4, CHAN1, FPGA A18 | Enable |

These are **logical connector pin numbers**, not positions guessed from the
photograph. Confirm X2 labels CHAN0 and CHAN1 for your actual board revision.
CLP J1 DB0..DB3 are unused; the LCD is operated in 4-bit mode. R/W must be
grounded even though the firmware never reads the LCD. CLP J2 pin 4 is NC.
Use three short jumper wires; J1 already supplies power and ground.

[Digilent Pmod CLP reference manual](https://digilent.com/reference/_media/reference/pmod/pmodclp/pmodclp_rm.pdf)
and [KS0066 controller datasheet](https://digilent.com/reference/_media/reference/pmod/pmodclp/ks0066.pdf)
describe connector numbering and initialization.

## Prepare the card and run

1. Use an SDHC microSD card with a FAT32 volume and 512-byte sectors. The
   reader supports a superfloppy or the first MBR partition of type `0x0b` or
   `0x0c`; it does not support GPT, exFAT, SDXC, or byte-addressed SDSC cards.
2. Copy the supplied `HELLO.TXT` to the **root** of the card. For example,
   replace `E:` with the actual microSD drive letter:

   ```powershell
   Copy-Item -LiteralPath 'C:\Users\tambe\Documents\Electronics\Zulu_A7\SoC\vivado\PmodCLP_microSD_HelloWorld\HELLO.TXT' -Destination 'E:\HELLO.TXT'
   ```

3. Safely eject the card and insert it into X3 with the board powered off.
   Attach the CLP and the three jumpers as above.
4. Configure the FPGA with `build\zulu_a7.bit` using Vivado Hardware Manager.
   **First resolve the JTAG electrical warning below.** Press BTN to restart
   the read. The LCD should show `HELLO WORLD`.

To change the message, edit `HELLO.TXT` on the card as plain ASCII without a
BOM, safely eject it, then reset or power-cycle the board. Only the first line
and at most its first 16 printable ASCII characters are displayed. The file
must be nonempty and no larger than 512 bytes, including any line ending.
The FPGA reads the file once per reset; it does not monitor card changes.

## Error reporting

The LCD displays `SD ERROR n`; LD0 also shows the same 3-bit error number
(bit 0 red, bit 1 green, bit 2 blue). Green/blue can be dim on this board.

| Code | Meaning |
|---|---|
| 1 | Card did not respond correctly to CMD0 |
| 2 | CMD8 / voltage check failed |
| 3 | Sector-read command failed |
| 4 | Card initialization or SDHC check failed |
| 5 | SPI or sector-data timeout |
| 6 | Unsupported FAT32 volume or missing, empty, or oversized `HELLO.TXT` |
| 7 | First line empty or contains a non-printable/non-ASCII byte |

If the LCD remains blank even for errors, check power, connector orientation,
the J2 wiring and the LCD module's contrast, then verify FPGA configuration.

## Rebuild and simulate on Windows

The project is self-contained. With GNU Make, the installed xPack RISC-V GCC
and Vivado 2026.1:

```powershell
cd C:\Users\tambe\Documents\Electronics\Zulu_A7\SoC\vivado\PmodCLP_microSD_HelloWorld
$env:PATH = 'C:\Users\tambe\xPacks\xpack-riscv-none-elf-gcc-15.2.0-1\bin;' + $env:PATH
make -C firmware
vivado -mode batch -nojournal -nolog -source scripts\build.tcl
```

The batch build writes `build\zulu_a7.bit` and timing/DRC reports, and rejects
negative internal setup or hold slack. Alternatively, open
`PmodCLP_microSD_HelloWorld.xpr` in Vivado, rerun synthesis and implementation
after a firmware change, and generate the bitstream. The project's ROM
generic references the absolute path to `firmware\firmware.hex`; update it
if the project is moved. To create the XPR in a copy without one, build
the firmware and run `vivado -mode batch -nojournal -nolog -source
scripts\create_vivado_project.tcl`; it refuses to overwrite an existing XPR.

With OSS CAD Suite at the front of `PATH`, run:

```powershell
$env:PATH = 'C:\oss-cad-suite\bin;C:\oss-cad-suite\lib;' + $env:PATH
.\scripts\test.ps1
```

The test uses the compiled firmware, models an SDHC/FAT32 card and checks
LCD initialization, enable timing, SD-sourced text, alternate text, and card
and file error cases, and reset. Simulation does not establish real board
behavior or external signal integrity.

The Vivado 2026.1 batch build reported zero DRC checks and met the internal
12 MHz timing constraints: worst setup slack +60.041 ns and hold slack
+0.054 ns. The report lists 36 inputs and 41 outputs without external I/O
delay constraints, so these numbers do not establish SD or LCD interface
timing.

## Hardware and programming cautions

The board schematic connects FT2232H ADBUS5 to FPGA DONE through 100 ohms;
some JTAG profiles may drive ADBUS5 and create contention. Vivado's behavior
on this board has not been verified. Resolve this electrical safety concern
before connecting/programming. This project does not program the EEPROM or
configuration flash.

The external SDRAM is parked, not used. Internal timing reports do not validate
the external SD or LCD interface, power integrity, pin placement, module revision
or signal levels. Hardware operation has not been verified by this project.
