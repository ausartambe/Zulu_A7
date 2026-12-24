# Text overlaps on the schematic sheets (Rev 6, 2026-12-18)

**Drawing only.** Net labels, designators and values were printed over wires, symbols and each other, worst around the
FT2232HQ's EEPROM, where `EE-DATA-DO` ran across R101. The same two sheets of Asar Feather Rev 2 were cleaned up on
2026-12-01; Rev 6 now has the same clean-up. A second pass the same evening did the other five sheets. No part, pin,
value or net changed, and the board file was not touched.

First pass:

| Sheet | Before | After | Edits |
|---|---|---|---|
| `zulu_a7_1` Power Supplies | 4c79e9fd | ef3c8127 | 25 moved or re-wrapped |
| `zulu_a7_4` FT2232HQ, JTAG, CLOCK | 0c14b405 | e73a3654 | 66 moved, 2 label stubs added, 7 objects deleted |

![EEPROM corner before and after](sheet_tidy_eeprom.png)

(The picture is drawn by a script from the sheet records, not an Altium print.)

## What moved

Every edit and its reason is one entry in `tools/route/sheet_tidy/sheet_tidy_ops.json`. The ones a reader will notice:

- **EEPROM**: EE-CS, EE-CLK and EE-DATA sit on the clear run next to U2; EE-DATA-DO has its own stub below U10 pin 4;
  R96, R97 and R98 carry designator and value in one column.
- **R90-R94**: designator left and value right of each body instead of across its leads.
- **Q1**: CLK-12M-SHARED has its own stub above R24, and the VCC3V3 port is clear of C38.
- **LD5, LD6, R136**: GND, FT-RXTX-LED and VCC3V3 clear of the wires and the R136 designator.
- **Power sheet**: VBATT and PWR_FB3 step 10 units down where a GND text stood on them; the LTC3556 note is re-wrapped with
  the same words, because its last line ran out of the frame.
- **U2's GND bus**: the right-hand GND port stood on its own bus; it now hangs below it. Asar Rev 3 drops its
  port altogether, because the bus already has one at the left end.
- **Deleted**: a wire overshoot, a redundant FT-VCORE label on the short riser from U2 pin 37, whose bus is already labelled,
  and five junction dots where nothing branches.

Not taken from Asar: its X1 note edit (another text here) and three junction-dot deletions. On this board X1's shell pins
end at (260,1072) and (260,1082), and U2's exposed pad makes (512,552) a real three-way joint.

## Second pass: the other five sheets

| Sheet | Before | After | Edits |
|---|---|---|---|
| `zulu_a7_0` Block Diagram | 3e9db238 | 9cfe2613 | 1 moved |
| `zulu_a7_2` General IO | dea008f3 | ba2b5b39 | 67 moved or lengthened, 2 doubled GND labels deleted |
| `zulu_a7_3` Memory | c457c63e | b417aa5f | 8 moved |
| `zulu_a7_5` FPGA Connections | c3fc05b4 | 53433a6e | 12 moved |
| `zulu_a7_6` FPGA Power | 59736165 | cfab44cf | 11 moved, 2 wires added, 1 stub deleted |

![LD0 resistors and Pmod before and after](sheet_tidy_io.png)

(Script rendering again.) Each edit and its reason: `tools/route/sheet_tidy/sheet_tidy2_ops.json`, applied by
`sheet_tidy2.py` with the guards of the first pass. The ones a reader will notice:

- **LD0 resistors R80, R81, R82**: 33, 330 and 33 stand next to their own designators. They floated between the rows, so
  330 could be read as R80 and the second 33 as R81.
- **Pmod J1**: R26-R33 have designator and value beside each body, the PMOD-n labels are off the pin circles, and the JA
  wires are 10 units longer to make the room.
- **XADC dividers, R86, R20-R23, R34, R35, C12, C13, C92, C123, L6**: values and designators off the bodies and wires.
- **FPGA Power**: the GND ports of BANK 16 and BANK 34 printed GND on the supply wire of the row below. They now hang at
  the right end of their own rows, on a short extra piece of ground wire.

## Capacitor notes on FPGA Power (2026-12-19)

Owner's request. Five notes on `zulu_a7_6` quoted the bulk parts of Xilinx UG483 Table 2-2 (1x47uF, VCCINT 1x100uF), but 22 uF parts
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

`tools/route/sheet_tidy/power_notes.py`, MD5 cfab44cf -> 04a620f2. The script checks every count against the part values and nets;
netlist identical (237 nets, 914 pins), also with a second program; parameters PASS; four reviewers, no fault in the files,
their wording points are taken. Backup `backups/zulu_a7_6.SchDoc.pre-notes`.

## X2 note on General IO (2026-12-19)

The frame of the X2 note on `zulu_a7_2` was 80 units high, its 14 lines need about 112, and Altium cuts what does not fit. The last
four lines were in the file but never printed: the landing distance, the three grounds and the only 3.3 V pin, what feeds VU, the
four header strips. The frame now runs from Y 1181 to 1295 and the ZULU-CONN label sits 8 units lower. The text is the same; its
pin numbers agree with the netlist, and its row, landing and pad distances with the board file.

`tools/route/sheet_tidy/x2_note.py`, MD5 ba2b5b39 -> ea41abfc, three records; netlist identical (237 nets, 914 pins), parameters
PASS. Backup `backups/zulu_a7_2.SchDoc.pre-x2note`. Rev 1, 2, 4 and 5 still have the short frame.

## Checks of the clean-up

- Netlist of the whole project before and after: identical, 237 nets and 914 pins.
- Two independent reviews with their own netlist code, one of the first pass and one of these final files: no net, pin,
  value or hidden parameter changed, no new contact between wires, files well-formed. Their small findings are fixed here: the U2 GND port, the hand-placed flag on U7's
  designator, and stricter guards in the script (13 deliberately bad edits were tried on a copy and all refused).
- The second pass was reviewed the same way before it was written, with no finding on nets or records; its one drawing point
  (the 845 of R13) is fixed. The final form of the two BANK ground ports and the U1B designator came after that review and
  was checked with the reviewer's netlist code: same 237 nets and 914 pins.
- Altium opens all sheets, and its own PDF print shows every moved text where it was meant to be.
- ERC (Altium, Project > Validate, 2026-12-19 09:12, on these sheets): **0 errors, 36 warnings, all harmless.** 34 are "no driving
  source": the U1 symbol types user I/O balls as inputs, and the straps, pull-ups, dividers and ferrites that feed the others are
  passive parts. Two are an output on an I/O pin (FLASH-D01, UART_FT_CTS#), as drawn.
- The ERC settings do not report an open supply pin, so that was checked from the files: every supply and ground pin is connected.
  All open pins are spare, no-connect or unused pins.
- `tools/param_sync_gate.py`: PASS, 211 designators and 2494 parameters against the board.
- Board `zulu_a7_fab_b.PcbDoc`: still md5 5109fff4.
- Text-overlap scan on a renderer checked against Asar's Altium PDF (within about 2 sheet units): 10 texts on sheet 1 and
  35 on sheet 4 before, none after, leaving out the title-block fields that are stacked on purpose.
- The same scan on Altium's own PDF of all seven sheets finds only those title-block fields and the pin numbers A10 and B10,
  which Altium itself prints against their no-connect crosses.

## Undo and follow-up

Originals: `backups/zulu_a7_<n>.SchDoc.pre-tidy` (local, not in git), or git commit 377b5d3. Rev 1 to Rev 5 keep the old drawing.

## Schematic PDF

`Imported zulu_a7.PrjPcb/zulu_a7_fab_b_schematic.pdf`, exported with Smart PDF on 2026-12-19 at 08:17, md5 904f10b7: the
seven schematic sheets, without the PCB print that Rev 4's PDF has as page 8. Its words differ from Rev 4's PDF only by the
Rev 5 and Rev 6 changes, by this clean-up, by the capacitor notes and by the last four lines of the X2 note. Every visible text
of the seven SchDocs is on its page, the text frames checked line by line.
