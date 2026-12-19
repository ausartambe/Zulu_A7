# Schematic clean-up (Asar Rev 3, 2026-12-18 and 19)

**Drawing only.** No part, pin, value or net changed, and the board file was not touched, so the PCBWay packages of
2026-12-16 stay valid. Sheets 1 and 4 had their overlaps removed on 2026-12-01 (Rev 2); the other sheets still had values
and labels printed over wires, parts and each other. Fab B Rev 6 was tidied on 2026-12-18, and the same edits are taken over
here where the drawing is the same.

| Sheet | Before | After | Edits |
|---|---|---|---|
| `asar_a7_0` Block Diagram | 8751cc10 | 3c11622a | 1 moved |
| `asar_a7_1` Power Supplies | a289ec28 | fa1b3f35 | 32 texts given an existing font |
| `asar_a7_2` General IO | 39a76248 | 31ad3e0b | 22 moved, 3 spare GND labels deleted |
| `asar_a7_3` Memory | 9f8e1afd | a1cf175d | 8 moved |
| `asar_a7_4` FT2232HQ, JTAG, CLOCK | ce892a8e | 03c78ea6 | 5 moved, GND port and 1 label deleted |
| `asar_a7_5` FPGA Connections | 6ba41efc | 4d60b4eb | 12 moved |
| `asar_a7_6` FPGA Power | de270244 | 6213348a | 11 moved, 2 wires added, 1 stub and 20 idle junction dots deleted |

## GND at U2 pin 51 (FT2232HQ)

![U2 ground bus before and after](sheet_tidy_u2_gnd.png)

Owner's request. The port lay on its side over the exposed-pad pin. It is removed, not turned: pin 51 and the pad end on the
same ground bus as U2's other ground pins, and that bus already has its GND port at the left end. The junction dot moved down
to the bus, where pin 51, the pad and the bus meet.

## Fonts on the Power Supplies sheet

The designators and values of 16 capacitors (C78 to C168) pointed to font 10, but the sheet's table has 9 entries. The number
is left over from the LTC3556 edit of 2026-11-10. Altium used whatever font sat in slot 10 of the running session: until
2026-12-16 that happened to be Courier New 7, in the first export of this clean-up it was about size 19 and the texts covered
the wires. They now name the sheet's own Courier New 7, 90 degrees, and print as in the released PDF. **Rev 1 and Rev 2 still
have the fault.** No other sheet of Asar Rev 1-3, Fab B Rev 1-6 or no-PMOD Rev 2-4 has it.

## Other edits a reader will notice

- LD0's R80, R81, R82: 33, 330 and 33 stand next to their own designators; they floated between the rows.
- RESET: the two GND labels stand upright at the wire ends, like RST#.
- FT2232HQ sheet: FT-VPLL lies along its wire above FT-VPHY; the third FT-VCORE label is gone; the values of L4, C41 and C38
  are beside their parts.
- FPGA Power: the BANK 16 and BANK 34 grounds hang at the right end of their own rows; they printed GND on the supply wire of
  the row below.

Every edit and its reason: `tools/sheet_tidy/sheet_tidy_ops.json` (applied by `asar_sheet_tidy.py`) and
`tools/sheet_tidy/font_index_fix.py`.

## Capacitor notes on FPGA Power (2026-12-19)

Owner's request. Five notes on `asar_a7_6` quoted the bulk parts of Xilinx UG483 Table 2-2 (1x47uF, VCCINT 1x100uF), but 22 uF parts
(GRM21BR61A226ME44L) are fitted, spread over each rail. The parts are right, so the texts changed and nothing else:

- the VCCINT, VCCBRAM, VCCAUX, BANK 0 and BANK 14 notes name the fitted parts; the VCCBRAM note also moves 2 units up, off its wire;
- the groups C141-C143, C144 and C145-C146 have a title;
- one note lists the bulk of each rail beside what UG483 asks:

| Rail | Fitted, nominal | UG483 asks |
|---|---|---|
| VCC1V0 | 6x22 = 132 uF | VCCINT 100 + VCCBRAM 47 = 147 uF |
| VCC1V8 | 2x22 = 44 uF | VCCAUX 47 uF |
| VCC3V3 | 4x22 = 88 uF | bank 0 47 + one 47 for banks 14/16/34/35 = 94 uF |

The 22 uF at each regulator output (C84, C82, C80) comes on top. The table is meant for 80 % of the logic at 245 MHz; this board draws
far less (VCC1V0 about 1 A in a heavy design). **Do not add bulk to VCC1V0**: all capacitors on it already add up to about 165 uF,
and the data sheet of its regulator U7 (SC189, p. 19) advises 30 uF at most for a safe start-up.

`tools/sheet_tidy/power_notes.py`, MD5 6213348a -> dcd1a524. The script checks every count against the part values and nets;
netlist identical (229 nets, 872 pins), also with a second program; parameters PASS; four reviewers, no fault in the files,
their wording points are taken. Backup `backups/asar_a7_6.SchDoc.pre-notes`.

## Checks of the clean-up

- Netlist of the whole project before and after, by two separate programs: identical, 229 nets and 872 pins.
- `tools/param_sync_gate.py`: PASS, 201 designators and 2602 parameters against the board.
- Altium opens all seven sheets. A scan of its own PDF finds no text on a wire, part or other text, apart from title-block
  fields stacked on purpose and 18 ball numbers on `asar_a7_5` that Altium prints against their no-connect crosses.
- Board `asar_feather.PcbDoc` still MD5 cb7d230a.
- ERC (Altium, Project > Validate, 2026-12-19 09:13, on these sheets): **0 errors, 28 warnings, all harmless.** 25 are "no driving
  source": the U1 symbol types user I/O balls as inputs, and the straps, pull-ups, dividers and ferrites that feed the others are
  passive parts. Two are an output on an I/O pin (FLASH-D01, UART_FT_CTS#), as drawn. One says X2 has unused sub-parts: the symbol
  has 40 gates, the Feather header 28 pins.
- The ERC settings do not report an open supply pin, so that was checked from the files: every supply and ground pin is connected
  except X2-3 (AREF), which is open on purpose. All other open pins are spare I/O, no-connect or unused pins.

## Schematic PDF and undo

`Asar_feather.PrjPcb/asar_feather_schematic.pdf` exported again 2026-12-19 08:01 (Smart PDF, the 7 sheets, MD5 87f49262),
with the capacitor notes. Every visible text is on its page; against the 2026-12-16 export only the deleted labels and the old
capacitor notes are missing.

Originals: `backups/asar_a7_<n>.SchDoc.pre-tidy` and `.pre-fontfix` (local, not in git), or git commit e069b13.
