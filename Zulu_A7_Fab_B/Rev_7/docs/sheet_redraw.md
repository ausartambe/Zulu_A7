# Schematic: all seven sheets redrawn (Rev 7, 2026-12-24)

**Drawing only. Status: installed, opened and validated in Altium, 0 errors.** No part, value, footprint, pin number or net changed, and the
board file was not touched (md5 e47da770; the six fiducials came later the same day, `rev7_layout.md`). Before and after, page by page: `rev7_schematic_before_after.pdf`.

## What a reader will notice

- One house style on all sheets: 11 x 17 in landscape, Arial, black symbols, blue wires and net names, maroon supplies, headings over a thin rule,
  a title block with name, revision (2.0 since 2026-12-30, 3.0 before), date and sheet number. The old pages were portrait, in a small typewriter font.
- One function per area, power and signals from left to right. Capacitors stand in rows beside the pins they serve.
- Sheet 1 is a block diagram with all supplies and buses, a table of sheets and a legend. Sheet 2 opens with a table of the supply rails.
- X2 is drawn as it looks from the top, with X1 and X4 in its gaps. J1 shows both rows of the Pmod.
- The FPGA signals are grouped by what they connect to; each row gives net, ball, signal name and package pin name.
- The notes tell what a user or a tester needs (limits, start-up order, LED meanings, tool settings). Dated change notes went out; that history is in `docs/`.

| Sheet | File | Title | md5 before | md5 now |
|---|---|---|---|---|
| 1 | `zulu_a7_0` | BLOCK DIAGRAM | 9cfe2613 | 7dc857fa |
| 2 | `zulu_a7_1` | POWER SUPPLIES | ef3c8127 | 44351b44 |
| 3 | `zulu_a7_2` | USER I/O | ea41abfc | e0a9ddf2 |
| 4 | `zulu_a7_3` | MEMORY | b417aa5f | 17f3bc56 |
| 5 | `zulu_a7_4` | USB, JTAG AND CLOCK | e73a3654 | 691738f7 |
| 6 | `zulu_a7_5` | FPGA SIGNALS AND CONFIGURATION | 53433a6e | 7f188946 |
| 7 | `zulu_a7_6` | FPGA POWER | 04a620f2 | 66227fcf |

Schematic PDF: `Imported zulu_a7.PrjPcb/zulu_a7_fab_b_schematic.pdf`, md5 fcf5e798, seven pages of 11 x 17 in (before the redraw: 904f10b7, Letter).

Later corrections, one character each; the drawing is the same:

- 2026-12-27: part number of C165 on sheet 2 (`tools/route/c165_mpn/`).
- 2026-12-30: revision 3.0 became 2.0 in the title block of every sheet, in the PDF and in `symbols.py`, to match the label REV 2.0 on the
  board (`tools/route/rev_label/title_blocks.py`). The sheets before that: 66927dd9, e1715ccd, 150e0fd0, 6f811684, 3d58fcfb, 4ad8f607, 1bcbfcb3;
  PDF 59f90144. Netlist and parameters are the same.

## Changed beside the drawing

- **Pin types**, so that Altium's rule check says something: X1, the X3 contacts and the U10 NC pins passive; U3 address, control, clock and mask
  inputs, pin 40 passive; U4 data pins I/O; U2 pins 3, 36, 60, 62 outputs; U10 CS, CLK, DI inputs and DO output; U1 user balls I/O, TDO and MGTPTX outputs, VCCADC
  and GNDADC power, DXP and DXN passive, INIT_B and DONE I/O.
- Four more No-ERC crosses on pins that are open on purpose: U3-40, U2-3, U10-6, U10-7.
- The licence notice on sheet 3 names XESS Corp. (2012, XuLA2, the original design) beside Christian Tambe (2026, the Zulu A7 changes), and the
  licence with its version, 3.0. The old notice did not name XESS and gave the version only in the link; `LICENSE` in the repository root explains it.
- The seven title-block parts FRAME1 to FRAME7 are gone (218 to 211 designators). They were never on the board or in the parts list.

## Checks

- Netlist: three programs written apart from each other give 237 nets and 914 pins, the same before and after.
- Parts: 211 designators with the same library name, footprint, pins and parameters. `param_sync_gate.py`: PASS against the board (2494 parameters).
- FPGA pin file: `stemma5_pins_check.py` PASS, same output as before.
- Altium Validate: **0 errors, 7 warnings** (36 before). The seven are "no driving source" on CFG-M0, CFG-M1, CFG-M2, FPGA-TCK, FPGA-TDI, FPGA-TMS and
  RST#: they are driven through a resistor. Harmless.
- Altium's comparison with the board (looked at, not executed): no part, net or pin change. It lists 36 rows. 35 were known: design-item names, net
  classes that exist only on the board, the USB pair, five class members and four supply rules. One is new: a Supply Nets rule for VU, because VU
  now has a supply symbol. **Do not execute it.**
- Print: all seven pages looked at; no text touches another text or a line; Arial only.

## Making the PDF again

Smart PDF always prints on Letter, whatever the project's page setup says. For 11 x 17: File > New > Output Job, Documentation Outputs > Schematic Prints (all
sheets), right-click > Configure: a virtual printer, page size Tabloid, Landscape, Fit On Page, Color; connect it to the PDF container and
Generate content. The PDF title was set afterwards. Close the project without saving, so that the project file stays as it is.

## Drawing the sheets again

`tools/route/sheet_redraw/`: `sheet0.py` to `sheet6.py` hold the drawing of each sheet, `symbols.py` the symbols, `kit.py` writes the files, `check.py` compares
the netlist and looks for overlaps, `render.py` makes pictures. `bash build.sh <originals> <work folder>` does all seven; the originals are the sheets of
commit 6c484b1. The originals hold the old part number of C165: change it to GRM0335C1H331JE01D on sheet 2 afterwards (as
`tools/route/c165_mpn/` did). Close the project in Altium before copying sheets in.

Undo: `backups/pre-sheet-redraw_2026-12-24/` (not in git) holds the old sheets, the project file and the old PDF; they are also in commit 6c484b1.

## Found while drawing (nothing changed)

- VCC1V0 carries about 165 uF, its regulator U7 advises 30 uF at most. Measure start-up on the first board; if it stalls, see the
  operating limits in `docs/ltc3556.md` (removing C141 to C143 alone does not cure it).
- VCC3V3 carries about 167 uF in all, the 22 uF of C80 included; the U8 compensation was worked out for 22 uF. The extra capacitance
  raises the phase margin. A load-step test on the first board is enough.
- LD3 shows VCC1V8 and VCC3V3 only, not VCC1V0.
- There is no ESD or surge part on the USB port, and U2 cannot sense whether USB is plugged in.
- U3 pins 43 and 49 have no capacitor of their own and U3 has no bulk capacitor near it. C11 is about 46 mm from U4, C38 about 19 mm from Q1, C133 about 13 mm from U10.
- FT-VPHY and FT-VPLL have 100 nF each and no bulk.
- U3 is a 0 to 70 C part, U1 an industrial one.
- With a blank EEPROM, opening the serial port of channel A can clear the FPGA (ADBUS4 is DTR#, which drives PROGRAM_B).
- Hidden fields still hold old wording: R103, R115, R4, X1, Q1, U1, U3, C152 to C154, LD3.
