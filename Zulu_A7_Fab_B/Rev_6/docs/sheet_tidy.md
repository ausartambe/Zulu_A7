# Text overlaps on sheets 1 and 4 (Rev 6, 2026-12-18)

**Drawing only.** Net labels, designators and values were printed over wires, symbols and each other, worst around the
FT2232HQ's EEPROM, where `EE-DATA-DO` ran across R101. The same two sheets of Asar Feather Rev 2 were cleaned up on
2026-12-01; Rev 6 now has the same clean-up. No part, pin, value or net changed, and the board file was not touched.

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
- **U2's GND bus**: the right-hand GND port stood on its own bus; it now hangs below it. Asar still has the old picture.
- **Deleted**: a wire overshoot, a redundant FT-VCORE label on the short riser from U2 pin 37, whose bus is already labelled,
  and five junction dots where nothing branches.

Not taken from Asar: its X1 note edit (another text here) and three junction-dot deletions. On this board X1's shell pins
end at (260,1072) and (260,1082), and U2's exposed pad makes (512,552) a real three-way joint.

## Checks

- Netlist of the whole project before and after: identical, 237 nets and 914 pins.
- Two independent reviews with their own netlist code, one of the first pass and one of these final files: no net, pin,
  value or hidden parameter changed, no new contact between wires, files well-formed. Their small findings are fixed here: the U2 GND port, the hand-placed flag on U7's
  designator, and stricter guards in the script (13 deliberately bad edits were tried on a copy and all refused).
- Not opened in Altium yet, so no ERC and no Altium print of the new sheets.
- `tools/param_sync_gate.py`: PASS, 211 designators and 2494 parameters against the board.
- Board `zulu_a7_fab_b.PcbDoc`: still md5 5109fff4.
- Text-overlap scan on a renderer checked against Asar's Altium PDF (within about 2 sheet units): 10 texts on sheet 1 and
  35 on sheet 4 before, none after, leaving out the title-block fields that are stacked on purpose.

## Undo and follow-up

Originals: `backups/zulu_a7_1.SchDoc.pre-tidy` and `backups/zulu_a7_4.SchDoc.pre-tidy` (local, not in git), or git
commit 377b5d3. Rev 1 to Rev 5 keep the old drawing. The schematic PDF for the Rev 6 release still has to be exported.
