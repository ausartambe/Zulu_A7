# Zulu A7 Fab B Rev 7: the routing redrawn on a clean 45-degree grid (2026-12-23) and the finishing pass (2026-12-24)

**Status: files for PCBWay made on 2026-12-30 (`docs/release_2026-12-30.md`), DRC 0 violations / 0 warnings with all rules. Not ordered
yet, and nothing has been tried on hardware.**

**Folder names since 2026-12-30:** this board, Rev 7 in all documents and PCBWay file names, is in the folder `Rev_2`. The old folders Rev_2 to
Rev_6 are now `Rev_1_1` to `Rev_1_5`. The design rule report of 2026-12-30 names the old folder, so `tools/check_export.py` refuses this export until
the check is run again in Altium; the board file is the same byte for byte.

Rev 7 is the Rev 6 board (PcbDoc md5 5109fff4) with new tracks and vias, and since 2026-12-24 with ground fill, supply areas, 15 moved
small parts, more printed names and six fiducials. Outline, connectors, nets and FPGA pins are the same (the schematic sheets were redrawn on 2026-12-24 with the
same netlist, `docs/sheet_redraw.md`), so the pin file
`vivado/zulu_a7_fab_b_rev5_pins.xdc` is still valid. The routing comparison is in `docs/rev7_vs_rev6_routing.pdf` (made on 2026-12-23,
before the finishing pass; pictures in `docs/rev7_compare/`).

Board: `Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc`
- md5 09d078eeb815895f5f555b70fc6203a3, 5997056 bytes, 2026-12-30 14:53
- SHA-256 A3E2DE9FE9709B2EED893E08733D972F1668ED80EE2D93B135136923ACA19CD6
- Only the Bottom label changed on 2026-12-30, from REV 3.0 to REV 2.0 (`tools/route/rev_label/`); the title blocks of the schematic follow. The board before that, of 2026-12-27, is fee381b0.
- Only the part number of C165 was corrected on 2026-12-27 (`tools/route/c165_mpn/`). The board before that, saved 2026-12-24 13:42, is
  15fb8c95; the copper is the same.
- Earlier saves: 8ed499fe (re-route), ba1105bc (dimensions), 7d0f58e7 (Bottom label REV 3.0), all 2026-12-23;
  286c6e34 (finishing pass before the corrections of the review), 2026-12-24 08:16; e47da770 (finishing pass), 2026-12-24 09:02.
- Library `zulu_a7.PcbLib`: made from the board of the finishing pass; the fiducials are free pads and not in it, md5 bb4101724def0175d7c58ab669c2a9f6.

## What changed against Rev 6

| | Rev 6 | Rev 7 re-route | Rev 7 now |
|---|---|---|---|
| Track pieces off the 0 / 45 / 90 degree grid | 1292 | 0 | 0 |
| Tiny track pieces | 1025 | 0 | 9 |
| Side steps under 0.25 mm | 864 | 22 | 24 |
| Bends | 3536 | 1389 | 1327 |
| Tracks | 5523 | 2679 | 2550 |
| Track length | 5378 mm | 4553 mm | 4308 mm |
| Vias: laser / buried / through | 1334 / 408 / 309 | 584 / 98 / 331 | 611 / 97 / 376 |
| Places where signal nets change layer | 849 | 313 | not counted again |
| Bottom label | REV 2.9 | **REV 3.0** (`tools/FabB7_Rev30.pas`) | **REV 2.0** (`tools/route/rev_label/`) |

- **Supplies:** of 448 checked copper paths the re-route left 153 with more than 10 % less resistance than Rev 6 and none with more than 10 %
  more. With the areas and fill of the finishing pass it is 217 better and 5 worse, all short paths of a few milliohms more: VCC1V8 at R113-1 2.5 -> 4.7 mOhm, VU at U7-3
  15.8 -> 18.9, R108-1 12.5 -> 14.0 and U8-5 8.0 -> 8.8, GND at C139-1 2.7 -> 3.1. The FPGA core path went from 106 to 59 mOhm in the
  re-route and to about 25 mOhm in the finishing pass. Computed from the layout, not measured.
- **USB:** 12.329 and 12.094 mm. The 0.235 mm difference is about 1.5 ps, far below what USB 2.0 cares about; the pair enters the
  connector straight now, without the length bumps.
- **Seven dead vias of Rev 6 are gone:** VCC3V3 (33.65, 19.525), USB5V0 (25.875, 21.725), GND (25.375, 21.5) and (52.475, 21.125),
  FT-VPHY (25.175, 15.4), VBATT (12.7, 1.86) and (12.7, 2.3).

## The finishing pass (2026-12-24)

![Top side before and after](rev7_compare/finish_top.png)

![Bottom side before and after](rev7_compare/finish_bottom.png)

| What | Why |
|---|---|
| Lands of the 0603 capacitors in the two-row bank 1.00 -> 0.85 mm high, board and library | Rev 2 to Rev 6 have no solder mask between a 3.3 V and a 1.0 V row. The web is 0.15 mm now |
| C41, C152, C153, C154 of U2 to the Top beside their pins, C40 to 3.1 mm from pin 4, C139 on Bottom to 1.5 mm from pin 49; C4, C38, C133, C137 and C138 re-seated to make room | The core, PLL and PHY pins of the USB chip had their capacitors 9 to 15 mm away. Core pin 64 is still 6.6 mm from its nearest one. At the 3.3 V pins nothing changed (1.8 to 6.2 mm); C137 stands 2.2 mm farther from U2 |
| C119, C121, C122 of the SDRAM moved; core supply VCC1V0 as areas on Bottom and Top | L3-2 to the FPGA core balls 58.5 -> about 25 mOhm: at 1.04 A about 0.974 V at the balls instead of 0.939 V, for a regulator at exactly 1.00 V and without the ground side |
| Power corner: VBATT, VU and three switch nodes as short shapes on Bottom, the layer hops of three nodes gone; second vias at U8-12, U7-2 and VBATT | X4 to the charger 50.5 -> 31 mOhm; smaller radiating loops; no supply hangs on one via there |
| R24 beside the oscillator Q1 | A series resistor works at the source. CLK-12M-FT 52 -> 18 mm behind it. R25 has no free place there and stays |
| USB pair entry straight, USB5V0 widened at the connector | |
| Teardrops on pads and vias (770 pieces) | Less risk of a break-out where a small drill meets a thin track |
| Ground fill on Top and Bottom, 0.20 mm gap, no piece under 0.80 mm2, 78 stitching vias | Return path beside the outer signals, even copper for plating and soldering. No fill inside the FPGA ball field, within 0.30 mm of the USB pair or in the microSD keep-outs |
| Print: JTAG, BAT with + and -, I2C, PMOD, GND and 3V3 at J1, a GND name at X2-1, corner marks at U1; CLK, C20 and GND turned to read like the others; ZULU A7 moved to (17.93, 4.50); label R1 hidden | The board can be wired without the schematic |
| Layer stack in the file = the stack agreed with PCBWay | The file still held the JLCPCB values. Copper 0.035 / 0.018 / 0.015 / 0.015 / 0.018 / 0.035, L1-L2 and L5-L6 0.1015, L2-L3 0.0713, L4-L5 0.0711, core 1.065 mm. These thicknesses are PCBWay's. Dk: 4.32 for the 3313 prepreg (L1-L2, L5-L6) from its stack-up sheet, 4.21 for the 1080 prepreg (L2-L3, L4-L5) from its impedance calculator, 4.6 for the core is the library value, not theirs |
| Rule of the SDRAM clock (0.20 mm on L3 and L4) first in the clearance list | The new area rules had gone in above it. No copper was closer than it allows |
| Drawing layers named, 13 dead links out of the project file | |

Left alone on purpose: fill on L3 and L4 or in the ball field, rounded tracks, the SDRAM length bumps, wider signal tracks, names for X2 pins 4 to 9 (no room beside X1).

The review of the saved board (four automated review passes, every finding checked again) found no blocker. Six points were corrected on the board the same
morning: an 11 mm long, thin ground finger on Bottom went to the core supply area, four ground vias were added where the fill hung on one end, two
stitching vias went 0.055 mm further from X2-18, the six JTAG names went 0.23 mm up, and the rule order and the Dk values above were set.

**The library has changed with the board.** Land 1X03-NOSILK is 1.30 mm on Bottom in both now, so the Rev 4 warning about "Update From PCB
Libraries" does not hold for its size here. Two footprints without a part on the board are gone from the library.

## Fiducials (2026-12-24)

![Top and Bottom with the fiducials](rev7_compare/fiducials.png)

Three per side, so that the placement machine measures this board and not only the panel frame. U1 and U2 on Top and U8 on Bottom have
0.5 mm pitch, and Bottom carries 155 parts.

| | Side | X | Y | Copper pulled back to |
|---|---|---|---|---|
| FD1 | Top | 17.20 | 7.65 | 0.55 mm from the dot |
| FD2 | Top | 62.10 | 1.50 | 0.55 |
| FD3 | Top | 37.55 | 22.30 | 0.55 |
| FD4 | Bottom | 2.05 | 3.20 | 0.55 |
| FD5 | Bottom | 62.15 | 1.50 | 0.55 |
| FD6 | Bottom | 66.40 | 23.00 | 0.55 |

Millimetres from the lower-left corner, Bottom seen through the board.

- Round 1.0 mm copper dot, 2.0 mm mask opening, no paste, no hole, no net. They are free pads, not parts: nothing in the schematic, parts list or
  placement file, and an ECO does not see them.
- New rule Clearance_FIDUCIAL, 0.55 mm to all copper, first in the clearance list. It keeps the ground fill out of the openings.
- The name C7 on Top went 1.31 mm west to make room for FD3. No track, via or part moved.
- FD2 and FD5 are 1.5 mm from the south edge, so a machine that clamps the bare board covers them. In a panel with rails they are free. The
  assembly notes ask for global fiducials on the rails as well.
- On Bottom, FD4 and FD6 alone almost match a board turned by 180 degrees (0.81 mm off); FD5 is 21 mm off then. The assembly notes ask for all three.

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

After the fiducials (2026-12-24, board 15fb8c95):
- Altium DRC 13:41: 0 violations, 0 warnings, 40 rules (`docs/drc_rev7.drc`). Unrouted nets 0. No via changed, so all 611 laser vias are still
  marked.
- `tools/fiducial_check.py --before` (the board e47da770): six dots at their places; nearest copper 0.55 mm, nearest other mask opening 0.11 mm
  (FD3 to a ground via, counted as open though it is tented; to a pad 0.15 mm), nearest print 0.16 mm from the opening. Everything else is the same but the ground fill and the name C7.
- `check_saved.py`, `silk/saved.py`, body gate (0 fail, 17 warnings), mating gate, parameter sync: PASS. KiCad reads a free pad as a part without a
  name; `comps_from_board.py`, `mating_gate.py` and `check_saved.py` skip these six now and still stop at any other nameless part.
- Independent review of the saved file (two reviewers, findings checked again): no fault on the board. No ground pad lost a spoke, no return path was cut.
  Three small text and picture points were corrected.

After the finishing pass (2026-12-24, board e47da770):
- Altium DRC 09:01: 0 violations, 0 warnings, 39 rules (report in commit 6c484b1). Unrouted nets 0. All 611 laser vias are marked as microvias.
- `tools/route/expert/check_saved.py`: 2550 tracks, 1084 vias and 916 pads equal the plan; every area keeps its gap to foreign copper; both
  planes are one piece; no open net and no loose ground piece.
- `tools/route/expert/silk/saved.py`: every printed name and mark is clear of pads, parts and board edge; no mask openings of two parts touch.
- Body gate 0 fail (17 warnings), mating gate PASS, parameter sync PASS (211 parts, 2494 parameters), dimensions PASS.
- The part files start from `tools/route/human_route/saved_model.json`, the board before the finishing pass (ba1105bc). `silk/check.py`, `silk/boxes.py`
  and `silk/draw.py` were for the planning: they need the board from before the names were printed. `tools/route/model.json` is still the Rev 6 routing.
- `tools/route/human_route/judge.py` belongs to the re-route. It knows the old part places and no areas, so on this board only its style
  table counts.

After the re-route (2026-12-23):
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

- Accepted as they are after the review: the ground fill is 0.344 mm wide at the FT-REF via; the fill piece at MH2 and a few narrow fill ends hang on one
  side; C84 and C147 sit in solid copper on one land (even heating is worse, tombstoning is possible: ask the assembler to look at them); the minus
  sign of BAT lies over a tented via.
- For the release notes: gaps below 0.09 mm inside ONE net (six pinholes in the ground fill, two hairlines in VCC3V3 at C100-1 and C104-1) may be
  filled by the fab. L2 and L5 have about 70 copper webs under 0.09 mm between via openings (smallest 0.003 mm; Rev 6 has about 110) and the
  fab may open them: with every web under 0.10 mm gone both planes stay in one piece and no GND or VCC3V3 contact is cut off.
- ANALOG-IO0 on L4 keeps a small bump under X2-27 / X2-28 (x 41.43 to 44.87). Straight, it would run 1.8 mm more over CHAN21.
- About 0.1 to 0.25 mm side steps remain in the FPGA escape rows, because fixed vias leave no straight lane.
- At four places less than 0.03 mm of solder mask is left between a pad opening and copper of another net (Rev 6 had 13): X4-MP2, U3-18, U3-54,
  R84-1. Smallest 0.022 mm, nothing exposed.
- Wider core copper takes some damping away from the U7 loop, which already sees more bulk capacitance than its data sheet advises. Look at start-up
  and at a load step on the first board.
- R25 stays far from the oscillator.
- 40 sites have lasers on both sides of a buried via (Rev 6: 55).
- The release points of `docs/rev6_layout.md` are closed by the release (`docs/release_2026-12-30.md`).
- The printed revisions are not in order of time: this board says REV 2.0 on the Bottom, Rev 4 to Rev 6 say 2.7 to 2.9, and Rev 1 says
  ZULU A7 2.0 on Top.

## How it was applied

**Re-route, 2026-12-23**

Backup of the Rev 6 state: `backups/pre-reroute_2026-12-23/` (not in git). In Altium, on this board only:
`tools/FabB7_Copper` (CopperRev7: 5267 tracks and 1283 vias out, 2423 and 245 in), Repour All, `tools/FabB7_Conn` (ConnRev7: 0 open),
`tools/FabB7_D9` (D9Rev7), DRC, save and close, `tools/mark_microvias.py --laser 0.30/0.15 --expect 584` (158 marked), open, DRC 0 / 0, save.
`FabB7_Copper.pas` was written again afterwards with D9 at 0.125 mm, so a repeat does not need `FabB7_D9`.

**Finishing pass, 2026-12-24**

Backup of the state before: `backups/pre-expert_2026-12-23/` (not in git; the scripts exactly as they ran are in `scripts_as_run/` there).
The plan is in `tools/route/expert/parts/*.json`; `xp.py` and `fill.py` check it, `emit_expert.py` writes the Altium scripts. Files closed:
`prep_offline.py` (lands, library) and `prj_clean.py`. In Altium: `FabB7X_Place`, `_Copper`, `_Areas` (AreaRules, SupplyAreas), `_Silk`, `_Layers`,
Tools > Teardrops, GroundFill of `_Areas`, Repour All, ConnRev7, stack values in the Layer Stack Manager, save and close;
`mark_microvias.py`; open, DRC, save. Corrections of the review: one script (vias, core area, JTAG names), Repour All, ConnRev7, the Dk values, save and
close; `rule_order.py --apply` and `mark_microvias.py --expect 611`; open, Repour All, DRC, save. The scripts in `tools/` were written again afterwards with every correction made on the way, and have not
been run in that form. Three teardrops less than 0.40 mm from the board edge (y 0.38) were deleted after the teardrop run.

**Fiducials, 2026-12-24**

Backup of the state before: `backups/pre-fiducials_2026-12-24/` (not in git). In Altium: `FabB7_Fid` (Fiducials), `FabB7_FidRule` (FidRule), Repour All,
`FabB7_Conn` (ConnRev7: 0 open), DRC 0 / 0, save. `FabB7_Fid` held the rule too when it ran and stopped there, because a rule must be on the board
before its scope can be tested; the rule part is `FabB7_FidRule` since then.
