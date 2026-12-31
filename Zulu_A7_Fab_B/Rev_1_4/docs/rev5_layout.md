# Zulu A7 Fab B Rev 5: STEMMA QT connector north-east, Pmod moved south (applied 2026-12-16)

**Status: applied in Altium and saved, DRC 0 violations / 0 warnings with all 32 rules, Component Clearance included
(`docs/drc_rev5_c6.drc`). Not released:** Gerbers, drills, BOM, CPL, notes and the schematic PDF are still to be made, and
nothing has been tried on hardware.

Rev 5 started as a copy of the Rev 4 board released on 2026-12-11 (PcbDoc md5 4ab7ce28). It first carried plan D, the same
connector in the south-east corner with J1 moved north. The owner then chose the mirrored layout described here. Why, and what
it costs, is in `docs/stemma_ne_study.md`; plan D is in `docs/stemma_study.md`.

![Rev 5, Top layer in Altium](rev5_layout_top.jpg)

![East end: X5 above J1, the I2C pair between R4 and J1](rev5_layout_east.jpg)

Board: `Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc`
- md5 5884f3b7868dd16df83f893d12807ba2, 5127680 bytes, saved 2026-12-16 11:07
- SHA-256 476E99BFEB14137B916E78CEE3D23C38F0DA0B8407A94F4E3F2E059F33FD2AB3
- before the C6 fix: md5 ae71de29, the north-east layout as reviewed; before the move: md5 a904386f, plan D with the TCK fix
- 68.58 x 25.40 mm as Rev 4; 211 components, 914 pads, 200 nets, 5592 tracks, 2007 vias

## What changed against Rev 4

Positions are in mm from the south-west corner.

| Part | Side | Rev 4 | Rev 5 |
|---|---|---|---|
| J1, 2x6 Pmod socket (pin-1 dot rides along) | Top | (65.13, 12.70) r90 | (65.13, 10.16) r90 |
| X5, STEMMA QT, JST SM04B-SRSS-TB(LF)(SN) | Top | - | (65.80, 21.60) r90, mouth east |
| R137, 4.7K 0201, SDA pull-up | Top | - | (61.52, 21.80) r90 |
| R138, 4.7K 0201, SCL pull-up | Top | - | (61.95, 23.40) r90 |
| C169, 100 nF 0201 at X5-2 | Top | - | (62.10, 21.25) r90 |
| R29, 200 ohm 0201, PMOD-4 | Bottom | (61.10, 9.85) r180 | (54.45, 9.55) r0 |
| R33, 200 ohm 0201, PMOD-10 | Bottom | (59.05, 14.17) r0 | (56.05, 9.80) r180 |

R26 is back at its Rev 4 place.

| Pad | Rev 4 net | Rev 5 net |
|---|---|---|
| U1-P19 | FT-PWREN# | I2C-SDA |
| U1-M19 | LED2 | I2C-SCL |
| U1-M18 | UART_FT_DTR# | LED2 |
| U2-60, U2-43 | FT-PWREN#, UART_FT_DTR# | open (No-ERC) |

- X5 pin 1 (south end) to 4: GND, VCC3V3, I2C-SDA, I2C-SCL. Both tabs go to GND.
- **I2C runs on the Top layer only, with no via:** SDA 26.9 mm, SCL 26.8 mm. Plan D needed 12 via objects for it.
- The button stays on N19, and J1 keeps its pin order and its 12 nets.
- Copper against plan D: 153 tracks and 42 vias out, 128 tracks and 23 vias in. Vias now: laser 1296, buried 387, through 324,
  2007 in all (Rev 4: 2055). No new via type, and no new via in a pad.
- Bottom label REV 2.7 is now **REV 2.8**, in the same place. ZULU A7 on Top is unchanged.
- The names of the new parts are hidden. X5 has its pin-1 dot but no printed pin names.
- Schematic sheets 2, 4 and 5 changed. The hidden JP3 / JP4 notes now describe the Rev 4 position (Rev 4 finding netlist-1).
- The project library gained the footprint JST-SM04B-SRSS-TB with its 3D body.
- Pin file for this board: `vivado/zulu_a7_fab_b_rev5_pins.xdc`, with a matching IO harness `zulu_a7_fab_b_rev5_top.v`. The
  shared `vivado/` files at the top of the repository describe the other boards and were not touched.

### TCK joint at JTAG hole JP3-1 (fixed 2026-12-16)

On Rev 4, and on Rev 5 until this fix, the one L3 track that reaches this hole ended at (9.600, 20.875), only 0.011 mm inside
the edge of the 1.408 mm inner land. The copper neck was about 0.05 mm wide, thinner than the 0.076 mm minimum track, yet the
DRC counts it as connected. `FabB5_TckFix` adds two 0.0762 mm tracks on L3, through (9.005, 20.875) to the pad centre
(8.880, 21.000). Both lie inside the land, so no clearance changes. The other three JTAG signal tracks already enter their
lands at full width. **The released Rev 4 board still has the weak joint.** Only the TCK hole of JP3 is at risk there; JTAG
over USB does not use it.

### VCC3V3 joint at capacitor C6-2 (fixed 2026-12-16)

From Rev 2 on, the 0.20 mm Bottom track beside C6 only clipped the corner of pad 2 at (33.50, 3.50): 0.012 mm deep, neck 0.043 mm.
The DRC counts that as connected. `FabB5_C6Fix` adds one 0.20 mm Bottom track from that track's centre line at (33.267, 3.050) to the
pad centre (33.850, 3.050), so the pad is now joined at the full 0.20 mm. The nearest other net is C6-1 (GND), 0.267 mm away.
**Rev 2, Rev 3 and the released Rev 4 still have the weak joint.** If it opens there, one 100 nF decoupling capacitor is lost and
nothing else; C38, C5 and C7 are close by.

## Checks on the saved board

The first two rows and the three gates were run on the board after the C6 fix, the other rows on ae71de29 just before it.

| Check | Result |
|---|---|
| Altium DRC, 32 rules, the same list as before | 0 violations, 0 warnings |
| Saved board against ae71de29 | one added VCC3V3 track; every other track, via, pad, part, pour, text, rule and net the same |
| `compare_ne.py --stage final --marked` (saved board against the plan; everything else against the board before) | MATCH (now reports the C6 track as one extra) |
| `CheckRev5NE` in Altium (parts, pads, nets, dots, every added and removed object) | PASS |
| Open connections after the rebuild in Altium | 0 |
| `param_sync_gate.py` (schematic against board parameters) | PASS, 211 parts |
| `release_body_gate.py` | 0 fail, 18 warnings (Rev 4: 18) |
| `mating_gate.py` | 0 fail, 0 warnings; X5 mates east, its face 0.60 mm inside the edge |

## Use

- **3.3 V only.** The FPGA pins are not 5 V tolerant, so no module may pull SDA or SCL to 5 V.
- **Supply.** X5 pin 2 is VCC3V3 without a fuse. On USB alone allow about 100 mA in total for X5, J1 and X2-18. This is an
  estimate, not a measurement.
- **LED2 is on M18 now.** A design that still drives LED2 on M19 would drive SCL. Change it before plugging in a module.
- **Plug in the I2C cable before a Pmod module:** finger room between the two is tight.

## Open points for the release

1. East edge: ask PCBWay to rout it, or to confirm a V-cut cutter that clears X5 (2.95 mm high, 0.60 mm inside the edge).
2. Retarget the release tools copied from Rev 4, and add X5 to the FAB and assembly notes.
3. Export a new schematic PDF. The last one is Rev 4's.
4. Tight spots, all inside the rules: 0.0947 mm copper gap at BTN to CHAN-CLK and on JA10 (rule 0.09), both Rev 4 copper. No
   newly drawn route is below 0.10 mm. The smallest new hole gap is 0.251 mm, between two GND vias (rule 0.24).
5. Closed 2026-12-16: the weak joint at C6-2, see above. Fix it and the TCK joint on Rev 4 too if Rev 4 is ordered again.
6. Optional: the two SDA chamfers at C143-1 and C144-1 leave 0.033 mm to the mask opening, as the Rev 4 track did. If the panel
   gets break-away tabs, none on the north edge east of x = 61.
7. Optional: 26 vias from earlier revisions touch copper on one layer only. They are harmless. The block diagram on sheet 0
   does not show the STEMMA QT port.

## Independent check of the saved board (2026-12-16)

Three reviewers read the saved file (md5 ae71de29) with their own code: copper, netlist and scope, engineering. A second
reader then tried to refute what they reported. **No defect comes from this change.**

- **Copper:** all 200 nets are one island each, no shorts, no pair under 0.09 mm. Both planes were really repoured, with no old
  voids, and J1's GND and 3V3 pins keep four spokes each.
- **Netlist:** all 912 schematic pins agree with the board in both directions. X5's and J1's pin orders are right and not
  mirrored. Only the planned parts, copper, pours and X5's NOTE differ from the board before.
- **I2C:** both lines run over an unbroken ground plane; 0.18 mm (SDA) and 0.52 mm (SCL) cross via antipads.
- **Found, older than this change:** the C6 joint, fixed after the review.

## Files

- `tools/route/rev5/ne/final2/`: the plan and its gate. `tools/route/rev5/apply_ne/`: emitter, comparison and proof.
- `tools/FabB5N_{Remove,Place,Conn,Check}` and `tools/FabBCopper_Rev5NE`: the Altium scripts, each run once in that order
  (copper after the placement, then repour). `tools/stemma5_ne_text.py`: the corner name in two notes and X5's NOTE.
- `tools/FabB5_C6Fix`: the C6 joint. The board before it is `backups/zulu_a7_fab_b.PcbDoc.pre-c6-rev5` (not in git).
- Plan D, applied first: `tools/route/rev5/stemma/D/`, `tools/route/rev5/apply/`, `tools/FabB5_*`, `tools/FabBCopper_Rev5D`.
- `tools/stemma5_sch.py`, `stemma5_lib.py`, `stemma5_pins_check.py`: schematic and library edits and their check.
- Rollback: `backups/*.pre-ne` (not in git) holds the plan D board and files, the older backups the Rev 4 board.
- The study gates and `stemma5_{sch,lib}.py` also read no-PMOD Rev 3 / Rev 4 files that are on branch `zulu-a7-no-pmod`, not on
  master: check that branch out beside this one (for example as a worktree) before running them again.
