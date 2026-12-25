# Schematic: all seven sheets redrawn (Rev 4, 2026-12-25)

**Drawing only. Status: installed, opened and validated in Altium, 0 errors.** No part, value, footprint, pin number or net changed,
and the board file was not touched (md5 3e44a511, `finishing_pass.md`). The sheets follow the Fab B Rev 7 redraw
(`../../Zulu_A7_Fab_B/Rev_7/docs/sheet_redraw.md`). Before and after, page by page: `rev4_schematic_before_after.pdf`.

## What a reader will notice

- One house style on all sheets: 11 x 17 in landscape, Arial, black symbols, blue wires and net names, maroon supplies, every ground
  pointing down, headings over a thin rule, and a title block with title, board, revision 4, drawn by, date, file and sheet number. The old
  pages were the EAGLE import: portrait, in a small typewriter font.
- One function per area, power and signals from left to right. Capacitors stand in rows beside the pins they serve, values beside their parts.
- Sheet 1 is a block diagram with the power path, the rails and their start order, the buses with their direction, a table of sheets and a legend.
  Sheet 2 opens with a table of the supply rails and ends with a table of operating limits (USB input, charge current, FPGA core current, ambient).
- X2 is drawn as it looks from the top, to scale, with X1, X4 and X5 in their places and the Feather names on its pins.
- The FPGA signals are grouped by what they connect to; each row gives net, ball, signal name and package pin name.
- The notes tell what a user or a tester needs (limits, start-up order, LED meanings, tool settings). Dated change notes went out; that
  history is in `docs/`.

| Sheet | File | Title | md5 before | md5 now |
|---|---|---|---|---|
| 1 | `asar_a7_0` | BLOCK DIAGRAM | 3c11622a | a54d5586 |
| 2 | `asar_a7_1` | POWER SUPPLIES | fa1b3f35 | e54adfdc |
| 3 | `asar_a7_2` | FEATHER HEADER AND USER I/O | 31ad3e0b | 425fc228 |
| 4 | `asar_a7_3` | MEMORY | a1cf175d | 0f98a9f3 |
| 5 | `asar_a7_4` | USB, JTAG AND CLOCK | 03c78ea6 | 1765fe1c |
| 6 | `asar_a7_5` | FPGA SIGNALS AND CONFIGURATION | 4d60b4eb | 016892be |
| 7 | `asar_a7_6` | FPGA POWER | dcd1a524 | 3408f0f2 |

The project file is unchanged (c67add31). Schematic PDF: `Asar_feather.PrjPcb/asar_feather_schematic.pdf`, md5 294949c3, seven pages of
11 x 17 in (before: 87f49262, Letter).

## Changed beside the drawing

- **Pin types**, so that Altium's rule check says something:
  - X1 passive;
  - X2-3 AREF and X2-18 EN passive (they were power pins on signal nets);
  - U3 address, control, clock and mask pins inputs, U3-E2 (NC) passive;
  - U4 data pins I/O;
  - the X3 contacts passive;
  - U2 pins 3, 36, 60 and 62 outputs;
  - U10 CS, CLK and DI inputs, DO output, NC passive;
  - 35 U1 pins as on Fab B Rev 7: user balls I/O, TDO and MGTPTX outputs, VCCADC and GNDADC power, DXP and DXN passive, INIT_B and DONE I/O.
- **24 more No-ERC crosses** on pins that are open on purpose: U3-E2, U10-6, U10-7 and 21 open U2 pins (3, 23, 24, 26 to 30, 32 to 34,
  36, 44 to 46, 48, 52, 53, 57 to 59). None removed.
- **Licence notice.** The Asar sheets had no XESS line. Sheet 3 now names XESS Corp. (2012, XuLA2, the original design) beside Christian
  Tambe (2026, the Asar A7 changes), and the licence with its version, CC BY-SA 3.0 Unported. `LICENSE` in the repository root names this sheet.
- **Title-block parts.** The seven title-block parts FRAME1 to FRAME7 are gone (208 to 201 designators). They were never on the board or in the parts list.
- **Supply symbols on sheet 2.** VU, VCC1V0, VCC1V8 and VCC3V3 are supply symbols there instead of net labels. The netlist is the same.
- **Shown values.** The values of LD3, LD4, U8, LD5, LD6, C3 to C9, R2, R6, R34, R35 and R119 to R134 are now shown, and the U1A to U1C
  Comment. Only visibility changed, not the values.

## Checks

- Netlist: 229 nets and 872 pins before and after. `check.py` and the independent `tools/sch_netlist.py` agree; the two
  `sch_netlist.py` outputs are byte-identical (md5 930672ba).
- Parts: 201 designators. Library name, design item, sheet, footprint, pins and parameters are the same as before; only FRAME1-7 are gone.
  `param_sync_gate.py`: PASS against the board (2602 parameters).
- Altium Validate: **0 errors, 10 warnings.**
  - X2 has unused gates 11-13, 28-32, 35 and 38-40: the X2 symbol keeps the 41 gates of the old 40-pin header, and the Feather uses 29 of them.
  - FT-PWREN# joins an I/O pin (U1-P19) and an output (U2-60): this is the intended direction.
  - "No driving source" on CFG-M0, CFG-M1, CFG-M2, EN, FPGA-TCK, FPGA-TDI, FPGA-TMS and RST#: these nets are driven through a resistor
    or by a pull-up. Harmless.
- Altium's comparison with the board (looked at, not executed): **no part, net, pin, footprint or value change.**
  - Already there before the redraw:
    - 15 design-item names of LTC3556 passives that differ from the board;
    - 10 net classes and the USB pair, which exist only on the board;
    - 21 component-class members added by earlier board scripts (LD5, LD6, R119 to R136, U7).
  - New: one Supply Nets rule for VU, because VU now has a supply symbol. **Do not execute it.**
- Print: all seven pages looked at. No text touches another text, a wire or a part. Every ground points down, with no redundant ground
  symbols. Arial only; the Courier in the file is Altium's invisible pin and part tags for search.

## Making the PDF again

Smart PDF always prints on Letter. For 11 x 17:

1. File > New > Output Job File, then Documentation Outputs > Schematic Prints > [Project Physical Documents].
2. Select the PDF container and link the output to it. Then right-click the output > Configure: Virtual Printer, Tabloid,
   Landscape, Fit On Page, Color.
3. Click Change on the PDF container. Under Advanced, set **Schematic Page Size and Orientation Source to Page Setup Dialog**:
   the default, Source Document, prints at the sheet size (15 x 9.5 in) whatever the page setup says. Untick "Open PDF file after
   export", or the open viewer locks the file for the next run.
4. Click Generate content. The PDF lands in `Project Outputs for asar_feather/`, which git ignores. Set the title afterwards
   ("ASAR A7 schematic, revision 4") and copy it to `Asar_feather.PrjPcb/asar_feather_schematic.pdf`.
5. Close the project with Save None, so that the project file stays as it is and no OutJob is left behind.

## Drawing the sheets again

`tools/route/sheet_redraw/` contains:

| File | What it does |
|---|---|
| `sheet0.py` to `sheet6.py` | the drawing of each sheet |
| `symbols.py` | the house style and the title block |
| `kit.py` | writes the files |
| `check.py` | compares the netlist and looks for overlaps and the owner's drawing rules (grounds down, no redundant grounds, Arial) |
| `render.py` | makes pictures |
| `inventory.py` | lists the parts, pins, notes and No-ERC marks of the original sheets |

`bash build.sh <originals> <work folder>` does all seven. The originals are the sheets of commit 355b6b0. Close the project in
Altium before copying sheets in.

Undo: `backups/pre-sheet-redraw_2026-12-25/` (not in git) holds the old sheets, the project file and the old PDF. The old sheets and PDF are
also in commit 355b6b0.

## Found while drawing (nothing changed)

Nothing below was changed. Each item is for the first boards, or for the next revision.

- **Core supply start-up.** VCC1V0 carries about 165 uF nominal, while its regulator U7 (SC189) advises 30 uF at most for a safe start;
  UG483 asks for 147 uF. Measure U7 soft-start and inrush on the first board. If it fails, remove C141 to C143 first. Fab B has the same.
- **Buck-boost and buck loading.** VCC3V3 carries about 167 uF and VCC1V8 about 72 uF, beyond the 22 uF (C80, C82) on which the LTC3556
  compensation was worked out. Do a load-step and start-up test on both, and check the buck-boost phase margin.
- **Capacitor derating.** The 0.47 uF 0201 parts are 6.3 V X5R and keep only 25 to 40 % of their value at 3.3 V. The UG483 count is met on
  nominal values only.
- **Rail monitoring.** LD3 (PGOODALL) watches VCC1V8 and VCC3V3 only, not VCC1V0. The start-up order comes from timing, not an interlock, and the
  power-down order is not controlled.
- **USB protection.** There is no ESD or surge part on the USB port, and VBUS hot-plug ringing meets only C150. Fit a low-capacitance TVS array
  at X1 next revision.
- **USB back-drive.** U2 runs from VCC3V3, which stays up on the battery, and nothing senses VBUS. With the cable out, the D+ pull-up stays
  powered (USB back-drive) and drains the cell. FTDI's fix: VBUS into BCBUS7/PWRSAV# (pin 59, open now) through 4.7k with 10k to GND,
  plus the EEPROM option.
- **Blank-EEPROM FPGA clear.** With a blank EEPROM, opening channel A as a serial port can clear the FPGA (ADBUS4 is DTR#, which drives PROGRAM_B
  through R4A). Program U10 at production test. Fab B has the same.
- **DONE pull-up.** It is R4G + R4H = 200 ohm, against 330 ohm in UG470: DONE sinks about 16.5 mA while the FPGA is unconfigured.
  Check it against the DONE output rating; a change must keep LD5 working.
- **ENALL input.** There is no series resistor: a host that drives EN while neither USB nor a battery is present can exceed the ENALL
  rating. `ltc3556.md` suggests 10k.
- **STEMMA QT port X5.** It is a hot-plug cable port wired straight to U1 balls, with no ESD part and no pull-ups. A small ESD array and two
  pull-up footprints (not fitted) would be cheap insurance.
- **microSD socket X3.** X3 VDD has no capacitor near the socket: card inrush can dip the FPGA I/O rail. Add 10 uF + 100 nF within a few mm.
- **SDRAM lines.** Only the data lines have series resistors and a simulation (`sdram_si.md`). Use low drive and slow slew on the SDRAM
  address, control and clock pins in the XDC, or measure the overshoot.
- **FT2232H decoupling.** C134 to C138 sit 12 to 15 mm from the U2 3.3 V pins, C154 11 mm from pin 64. FT-VPHY and FT-VPLL have only
  100 nF each.
- **Configuration speed.** The XDC lacks `BITSTREAM.CONFIG.SPI_BUSWIDTH 4` and `BITSTREAM.CONFIG.CONFIGRATE 33`, so the bitstream loads
  x1 at about 3 MHz. Sheet 4 note 2 says so; the XDC is unchanged.
- **XADC channel names.** The nets AIN15 and AIN16 are XADC channels VAUX4 and VAUX12; sheets 3 and 6 now print the mapping.
- **Old hidden fields.** Some hidden fields still hold old wording:
  - U3 describes the TSOP;
  - U4 NOTE says SOIC-8;
  - the JP3/JP4 NOTE says channel B (it is A);
  - the C152 to C154 NOTE names a C39 that does not exist;
  - the Q1 NOTE;
  - the R115 SPEC says 3.29 V (R116 102K gives 3.34 V);
  - the X2 gate names keep the 40-pin names.

  `ltc3556.md` still calls LD3 and LD4 green and R103 a placeholder (it is 576 ohm, 465 mA).
- **Checked and right:**
  - R102 and R103 give the 248 mA charge current and the 465 mA input limit.
  - R113 and R114 give 1.80 V; R115 and R116 give 3.34 V.
  - The analog divider gives 0.99 V full scale.
  - All SD and configuration balls are in bank 14.
  - The microSD and STEMMA QT pinouts are correct.
