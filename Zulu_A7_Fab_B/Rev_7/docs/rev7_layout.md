# Zulu A7 Fab B Rev 7: the routing redrawn on a clean 45-degree grid (applied 2026-12-23)

**Status: applied in Altium and saved, DRC 0 violations / 0 warnings with all 32 rules (`docs/drc_rev7.drc`). Not released:** Gerbers,
drills, BOM, CPL and notes are still to be made, and nothing has been tried on hardware.

Rev 7 is the Rev 6 board (PcbDoc md5 5109fff4) with new tracks and vias. Parts, pads, outline, planes, nets, FPGA pins and schematics
are the same, so the pin file `vivado/zulu_a7_fab_b_rev5_pins.xdc` is still valid. The comparison is in `docs/rev7_vs_rev6_routing.pdf`
(pictures in `docs/rev7_compare/`).

Board: `Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc`
- md5 ba1105bc9312955b9760c121be307e7a, 4389888 bytes, saved 2026-12-23 20:39
- SHA-256 0E58BA48F6EE55D93441DE9556118D55BEA6B536892D7E1023E63AED0E8CE5A0
- The re-route was saved at 20:16 as md5 8ed499feb1dc2ebed1c0177dd267163a; after that only the dimensions below were added.

## What changed against Rev 6

| | Rev 6 | Rev 7 |
|---|---|---|
| Track pieces off the 0 / 45 / 90 degree grid | 1292 | 0 |
| Tiny track pieces | 1025 | 0 |
| Side steps under 0.25 mm | 864 | 22 |
| Bends | 3536 | 1389 |
| Tracks | 5523 | 2679 |
| Track length | 5378 mm | 4553 mm |
| Vias: laser / buried / through | 1334 / 408 / 309 | 584 / 98 / 331 |
| Places where signal nets change layer | 849 | 313 |

- **Supplies:** of 448 checked copper paths 153 have more than 10 % less resistance and none has more than 10 % more. The FPGA core
  path went from 111 to 59 mOhm. This is computed from the layout, not measured.
- **USB:** both lines are 12.135 mm.
- **Seven dead vias of Rev 6 are gone:** VCC3V3 (33.65, 19.525), USB5V0 (25.875, 21.725), GND (25.375, 21.5) and (52.475, 21.125),
  FT-VPHY (25.175, 15.4), VBATT (12.7, 1.86) and (12.7, 2.3).

## Dimensions on the layout

![Rev 7 in Altium with the dimensions](rev7_dimensions.jpg)

The mechanical layer 5, now named **Dimensions**, shows the board size and the connector places in inches: outline 2.70 x 1.00, X2 pin
pitch 0.10, groups, gap and rows, and the places of X1, X3, X4, X5 and J1. X1, X3, X4 and X5 are measured to their centres, J1 to its pin
12. They are plain lines and texts, not live Altium dimensions: they do not follow a part that moves.

- `tools/route/dimensions/dims.json` says what is measured, by pad name or board edge; no value is typed in.
- After a part moves: extract the board to `tools/route/human_route/model_base.json`, run `emit_dims.py` in `tools/route/dimensions`,
  then DimsDraw of `tools/FabB7_Dims` in Altium. It clears the layer and draws it again. `check_dims.py` compares the saved board with
  the table.
- Drawing only. Against the board before it, vias, pads, fills, regions, polygons, rules, nets and parts are byte for byte the same, and
  no track or text of another layer changed (`check_dims.py --before`). DRC 0 / 0 again at 20:38.
- The release script packs a fixed list of layers, and Dimensions is not on it. Do not plot this layer for the fab.

## Checks on the saved file

- The saved board, read back, equals the plan `tools/route/human_route/FINAL.json` object for object (`compare_saved.py`: 2679 tracks,
  1013 vias, 916 pads, largest shift 0.0004 mm).
- Altium DRC 0 / 0, unrouted nets 0. All 584 laser vias are marked as microvias.
- `judge.py` PASS. A second clearance program with zero tolerance: 0 violations. Body gate 0 fail (18 warnings), mating gate PASS,
  parameter sync PASS.
- Independent review of the plan: 17 findings, all real. 14 were fixed, one partly, one kept on purpose, and one was a blind spot of
  `judge.py`: it passed clearances up to 0.0001 mm short and ignored the 0.09 mm to the X3 keep-out fills. It tests both now.
- The first DRC found net D9 on Bottom at 0.076 mm where the SDRAM rule asks for 0.10 mm. It is 0.125 mm now, and `judge.py` checks the
  minimum width per layer.

## Open points

- ANALOG-IO0 on L4 keeps a small bump under X2-27 / X2-28 (x 41.43 to 44.87). Straight, it would run 1.8 mm more over CHAN21.
- About 0.1 to 0.25 mm side steps remain in the FPGA escape rows, because fixed vias leave no straight lane.
- Six solder-mask webs under 0.03 mm remain (Rev 6 had 13).
- Inherited limits: at the 1.04 A worst case the FPGA core sees about 0.939 V at the balls, and U8-12, U7-2 and VBATT each hang on one via.
- The Bottom label still reads REV 2.9, the Rev 6 label.
- Every drill count changed, so all release documents must be made again before an order. 41 sites now have lasers on both sides of a
  buried via (Rev 6: 55).
- The release points of `docs/rev6_layout.md` still apply: the assembly texts still describe the 3M socket at X3 and the release names
  still say Rev 4.

## How it was applied

Backup of the Rev 6 state: `backups/pre-reroute_2026-12-23/` (not in git). In Altium, on this board only:
`tools/FabB7_Copper` (CopperRev7: 5267 tracks and 1283 vias out, 2423 and 245 in), Repour All, `tools/FabB7_Conn` (ConnRev7: 0 open),
`tools/FabB7_D9` (D9Rev7), DRC, save and close, `tools/mark_microvias.py --laser 0.30/0.15 --expect 584` (158 marked), open, DRC 0 / 0, save.
`FabB7_Copper.pas` was written again afterwards with D9 at 0.125 mm, so a repeat does not need `FabB7_D9`.
