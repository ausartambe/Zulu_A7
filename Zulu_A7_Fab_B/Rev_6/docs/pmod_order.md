# J1 Pmod pin order (Fab B Rev 2, 2026-12-07)

Owner request (2026-12-07): the Pmod header's pins on the layout must run in the schematic's order. Left (inner)
column top to bottom 1, 2, 3, 4, 5, 6; right (edge) column top to bottom 7, 8, 9, 10, 11, 12.

## Verdict

The old J1 was the mirror image of the schematic, not a rotation of it. Pin 1 sat at the bottom (south) of the inner
column and both columns counted upwards. A mirrored 2 x 6 cannot be fixed by turning the module round. A Pmod module
has a fixed handedness, so on a mirrored host one of two things happens:

- **Power correct, signals swapped.** The module stands over the board (its PCB west of the header, roughly x 61-64)
  with its VCC/GND at the north (JP3) end. Its 5/11 and 6/12 land on GND and VCC3V3, but module pins 1-4 meet host
  PMOD-7..10 and module pins 7-10 meet host PMOD-1..4.
- **Power and signals both wrong.** The module stands outboard of the east edge, as on a correct host. Module I/O 1
  and 7 meet VCC3V3 and I/O 2 and 8 meet GND. The module's own GND (5, 11) meets PMOD-2 and PMOD-8 and its VCC (6, 12)
  meets PMOD-1 and PMOD-7. Only 3, 4, 9 and 10 reach signals, crossed: 3 -> PMOD-4, 4 -> PMOD-3, 9 -> PMOD-10,
  10 -> PMOD-9. The module back-powers through its I/O clamps, and an FPGA pin driving high into the module's GND is a
  short. Either can damage the module or the FPGA bank.

Fixed by mirroring the footprint: pin 1 is now the square pad at the north end of the inner column. Pins 1-6 run south
down that column and 7-12 down the edge column, exactly as asked. This is the Digilent host layout (Pmod Interface
Specification, Fig. 2: host top view, board edge on the right).

On this board a 12-pin module (right-angle header) stands upright at the east edge. Its PCB is just outboard of the
board edge, its components face west toward U1, and its VCC/GND are at the south (JP4) end. Leave the space past the
east edge free in any enclosure: the mating gate clips the envelope to the outline and does not check it.

The twelve hole positions did not move, so the mechanics (mating gate, body gate, panel distances) are unchanged.
The eight Pmod I/O nets were re-routed to their new pads. Pad nets did not change, so the schematic, the netlist and
the XDC are untouched.

## Board change

| Pin | Net | Old (x, y) mm | New (x, y) mm |
|---|---|---|---|
| 1-4 | PMOD-1..4 | 65.13, 6.35 / 8.89 / 11.43 / 13.97 | 65.13, 19.05 / 16.51 / 13.97 / 11.43 |
| 5 | GND | 65.13, 16.51 | 65.13, 8.89 |
| 6 | VCC3V3 | 65.13, 19.05 | 65.13, 6.35 |
| 7-10 | PMOD-7..10 | 67.67, 6.35 / 8.89 / 11.43 / 13.97 | 67.67, 19.05 / 16.51 / 13.97 / 11.43 |
| 11 | GND | 67.67, 16.51 | 67.67, 8.89 |
| 12 | VCC3V3 | 67.67, 19.05 | 67.67, 6.35 |

On the board, pad 1 keeps its square land and the others their octagons. The square land and its solder-mask opening
moved from (65.13, 6.35) to (65.13, 19.05) on both sides.

After the review a 0.40 mm Top Overlay dot at (63.40, 19.05) was added to mark pin 1 (see "J1 pin-1 dot").

## Method

1. **Library.** `tools/route/pmod_order/lib_mirror_2x06.py` negated the pad X of the 2X06 footprint in
   `Imported zulu_a7.PrjPcb/zulu_a7.PcbLib`.
   - It does an in-place `olefile` stream write of the same length and proves only the 48 X bytes changed.
   - It refuses a second run.
   - The PcbLib md5 went from `18e13970` to `3142a51e`. The backup is `backups/zulu_a7.PcbLib.pre-pmod-order`.
   - Read through KiCad, pad 1 is square at local (6.35, 1.27).
2. **Plan.** `tools/route/pmod_order/prep.py` builds the mirrored-J1 model and rips all PMOD-1..4 and 7..10 copper.
   `plan.py` writes `plan.json`.
   - The plan removes 21 tracks and 1 through via (PMOD-4 at 63.5, 9.9) and adds 52 tracks and 8 vias, all 0.0762 mm.
   - The router (`r1.json`, `r1.log`) left PMOD-10 open and stair-stepped the rest, so the plan is a hand route.
   - Layers: Bottom PMOD-4/9, L3 PMOD-3/7/8, L4 PMOD-2 and PMOD-1. PMOD-1 runs up the channel between the two J1
     columns at x 66.40, which no edge-pad lane uses on L4. Top carries PMOD-10.
   - Old stubs and stacks kept: PMOD-2, -7, -8 and -10.
3. **Altium**, on the running X2.EXE:
   - `tools/FabB_J1Mirror.PrjScr` (J1Mirror). It guards the file name, checks the 12 old pad positions, mirrors each
     pad in y about 12.70, and reports the new positions.
   - `tools/FabBCopper_PmodOrder.PrjScr` (PlacePmodOrder, from `emit_delta.py`). Result: "Removed 21 tracks and
     1 vias, placed 8 vias and 52 tracks. Missing nets:."
   - Repour All, then `FabB_RebuildConnR2` ("removed 0 connection objects; 0 remain").
   - Saved the PCB only, 08:21:54, and closed it.
   - `mark_microvias.py --laser 0.30/0.15 --expect 1323`: 6 newly marked, `--verify` 1323.
   - Board md5 `2e0c3b6382dbfcf4e28e424b1ac660c9`, SHA-256 `0D1C5C2F...0BE8A87`. The 2026-12-03 microvia backup moved to
     `backups/zulu_a7_fab_b.PcbDoc.pre-microvia-2026-12-03`; this run's is
     `Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc.pre-microvia-pmod`.
   - The board backup is `backups/zulu_a7_fab_b.PcbDoc.pre-pmod-order` (md5 `4731c5d2`).

## Gates

| Check | Result |
|---|---|
| `widthcheck.py` on the plan | 0 of 52 tracks |
| `route/rev2/judge/judge.py` (exact DRC, model) | new vs unmoved base 0 (34 -> 34), opens 0, emit problems none, no through via in an SMD pad, no new microvia in an SMD pad |
| `prune_stubs.py` | 0 dead tracks or vias |
| Altium DRC after reopening | 0 violations, 0 warnings, the same 32 rules as 2026-12-03, Component Clearance included (`docs/drc_pmod_order.drc`, 08:23:19) |
| Saved board vs plan (`led_port/compare_saved.py` on a `route_model.py` extract) | MATCH: 902 pads, 5691 tracks, 2059 vias |
| `mating_gate.py` with `tools/mating.json` J1 anchors mirrored | PASS. With the old anchors it FAILS, so the table now pins the pin order. Since the review the gate says so directly: "pin order mirrored vs tools/mating.json: the anchor pads 1, 6, 7, 12 fit only as a Bottom part, but the footprint is on Top". Before, the failure came only indirectly from X2's breadboard rule, so a board without X2 would have passed a mirrored J1. |
| `release_body_gate.py` | PASS, 0 fail, the same 15 warnings |
| `fab_facts.py` vs 2026-12-03 (`tools/fab_facts_rev2_2026-12-03.json`) | see below |

`fab_facts.py` against 2026-12-03:

- Vias: through 328 -> 327, Top-L2 355 -> 356, L2-L3 313 -> 314, L3-L4 407 -> 409, L4-L5 316 -> 318, L5-B 333 -> 335.
- Drill files equal the board. Via-in-pad 141 -> 141 sites, unchanged.
- `through_vias_in_smd_pads` is empty.
- 0.0762 mm tracks 4099 -> 4130.
- Different-net mask cover under 0.05 mm: 74 -> 73.

Gerbers against the 2026-12-03 package:

- Changed: all six copper layers, GTS and GBS, the six round-hole drill files and the DRR.
- In GTS and GBS the same 486 / 478 openings remain; only J1's square pin-1 opening moved.
- Unchanged: GTO, GBO, GTP, GBP, GM, SlotHoles.TXT and the LDP. This was the first build; the J1 dot later
  changed the GTO.

## Release (2026-12-07)

The 2026-12-07 packages were built twice: first at 08:30 from the pin-order board (md5 `2e0c3b63`), then at 10:07
with the J1 pin-1 dot (md5 `e7c1957d`, see "J1 pin-1 dot" below). The current packages are the second build. The
first build is in `backups/*_2026-12-07_pre-j1-dot.zip`: fabrication SHA-256 `F98E3F6E...2C0C74C`, assembly
`9C1A1AC4...6672274`.

**Exports (first build).** Gerbers 08:25:55. NC drill 08:26:39; the G85 tick had reset again and was ticked by hand.

**Fabrication.** `fabrication/Zulu_A7_Fab_B_Rev_2_PCBWay_Fabrication_2026-12-07.zip`:
`FAB_B_REV_2_PCBWAY_FABRICATION_RELEASE PASS`, 23 entries, SHA-256 `3B2DD240...B76F046C` (second build).

The FAB NOTES gain:

- a THIS ISSUE paragraph, computed from the board, `plan.json` and the 2026-12-03 facts;
- a "Pmod header (2026-12-07)" line;
- the ORDER AND CAM GATE supersede list (adds 2026-11-28 and 2026-12-03);
- in CHANGES, "the J1 and X2 hole positions are unchanged".

**Assembly.** `assembly/Zulu_A7_Fab_B_Rev_2_PCBWay_Assembly_2026-12-07.zip`: `ASSEMBLY_RELEASE PASS`, SHA-256
`652B00C0...3D309AF` (second build).

- BOM and CPL are byte-identical to 2026-12-03, because J1 ships loose.
- The notes differ only in the date, the board hash and the fabrication ZIP name.

**Superseded zips.** The 2026-12-03 zips are in `backups/*_2026-12-03_pmod-order_superseded.zip`.

**Tools:**

- `package_fabrication_release.py`: date, hashes, drill table, microvias 1323.
- `fab_notes.py`:
  - date, SUPERSEDED_FACTS / PACKAGE / ZIPS, EXPECTED_CHANGED, PMOD_PLAN;
  - a new refusal: J1's 12 pads must sit in the order and nets this note states.
- `generate_jlcpcb_assembly.py`: both dates.
- Pre-edit copies are in `backups/*.pre_pmod_order`.

## Other boards: still mirrored

The same read (`sync_altium_read`, pin-1 -> 6 against pin-1 -> 7 handedness) finds the old mirrored J1 on:

- Fab B Rev 1;
- `Zulu_Altium_VS_Code` (production);
- `Zulu_Altium_VS_Code_cost_down_pcb_rev`;
- `Zulu_Altium_VS_Code_HDI_Optimized`, the design of the HDI boards already received;
- `Zulu_Altrium`;
- `Altium_backup`.

The KiCad conversion came from the same library. It was not read here, but expect the same.

**On boards already built:**

- **One rule for every board, old or new:** VCC/GND are at the end of each column opposite the square pad (pin 1),
  which is visible on the underside. The square pad is at the south end on old boards and at the north end on Rev 2
  from 2026-12-07, so old and new boards take the module in OPPOSITE orientations. Plugging it "the way it went last
  time" across board generations reverses power. Mark the VCC end of old boards (a paint-pen dot).
- **12-pin modules:** plug the module so that its pins 5/11 meet the GND holes and 6/12 the VCC3V3 holes. On old
  boards the module then stands over the board (PCB at roughly x 61-64), with VCC/GND at the north (JP3) end. The
  envelope above the 8.51 mm insulator is clear. In the XDC, give the module's signal on pin k (k = 1..4) the FPGA ball
  of net PMOD-(k+6), and its pin k+6 the ball of net PMOD-k.
- **6-pin modules** (1 x 6), plugged power-correct: in the inner column, module pin k meets PMOD-k, so no swap; in the
  edge column, module pin k meets PMOD-(k+6). The k <-> k+6 swap above applies to 12-pin modules only.
- **JTAG on old boards:** in the power-correct orientation the module PCB stands directly above JP3-1 (TCK) and JP4-1
  (TDI) at x 61.76. Flying leads or pogo pins from the top cannot reach them with a module fitted.
- Never plug it the other way (module outboard): VCC3V3 and GND land on I/O; see the verdict.
- `SoC/vivado/PmodCLP_microSD_HelloWorld/constraints/zulu_hdi.xdc` (untracked) assigns `ja[4..7]` to R19, W19, V19,
  U17. The schematic review found that this does not apply the swap the mirrored HDI boards need; it expects U18, U19,
  W18, C17. That expectation was not re-derived here. The file is outside Fab B and was not changed.

## Review (2026-12-07)

Four reviewers (fabrication, schematic/pin map, board layout, assembly/mechanics) read the released board and
packages independently. **No blocker.** All four confirm that J1 now matches the Digilent host layout, that the
board, sheets, netlist and XDC agree, and that the packaged Gerbers and drills are byte-identical to Project Outputs.

**Fixed after the review (no package change):**

- This document: the "power and signals both wrong" case, the module orientation on Rev 2, and the old-board rules
  (one orientation rule for all boards, 6-pin modules, the JTAG clash, the PmodCLP XDC).
- `tools/mating_gate.py`: a land pattern whose anchors fit only mirrored against the footprint's own layer now
  FAILS with "pin order mirrored vs tools/mating.json". Before, a mirrored J1 failed only through X2's breadboard
  rule, so a board without X2 would have passed it. Tested: the old J1 anchors FAIL with the new message; the
  released board still PASSES (0 fail, 0 warn).
- `tools/fab_notes.py`: the J1 refusal also requires pad 1, and only pad 1, to be square (shape 2). Re-run: the notes
  are byte-identical to the ones in the 2026-12-07 zip (md5 `85e7c067`), so the package stands.

**Should-fix: J1 had no silkscreen. DONE the same day on the owner's yes (see "J1 pin-1 dot" below).**

- There is no outline, pin-1 mark or designator: 0 silk pixels on GTO or GBO over x 62-69.85, y 3.5-22.5.
- Once the socket is soldered, the square pad 1 is hidden under it on the top side.
- A module plugged the wrong way puts VCC3V3 and GND on I/O (see the verdict).
- `pin1_silk_dots.md` left J1 out as "keyed or hand-placed". That covers soldering, not mating.
- **Proposed fix:** a 0.40 mm dot (full-circle arc r 0.10, width 0.20, Top Overlay) at **(63.40, 19.05)**, just
  west of pin 1 and 0.26 mm outside the socket body (63.86-68.94 x 5.08-20.32), so it stays visible with a module
  fitted.
  - Measured against the 2026-12-07 Gerbers: 0.59 mm to pad-1 copper, 0.54 mm to its mask opening, 3.6 mm to other
    silk.
  - Not north of pin 1: pad 1 to JP3 pad 2 is only 0.93 mm.
- It is a GTO-only re-issue: the copper, masks and drills are unchanged.

**Notes, not acted on:**

- *Pre-existing, rules that check nothing.* L2/L5 are signal layers carrying the GND/VCC3V3 pours; there are no
  negative planes. So the two "Power Plane Connect" lines in the DRC report and PlaneClearance / PlaneClearance_uVia
  have nothing in scope.
  - The rule that shapes J1's reliefs is PolygonConnect (4 spokes, 0.15 mm wide, 0.20 mm gap). It is not in the DRC
    report, but the Gerbers meet it: spokes 0.139-0.150, gap 0.207, all 16 spokes reach the pour.
  - The real microvia-to-pour gap is 0.090 mm, not 0.165.
- *Pre-existing, buried rings.* Buried vias (0.27/0.15) have a 0.060 mm ring, below PCBWay's 0.075 practice. The FAB
  NOTES state it, but no EQ question asks about it.
- *Pre-existing, V-cut copper.* Plane copper is 0.25 mm from every edge, including the V-cut short ends (the usual
  guide is 0.4 mm). It is in FAB NOTES PANEL; EQ 5 could confirm it explicitly.
- *This change, stacked vias.* PMOD-2 takes a Bottom-to-Top 5-stack plus a Top-to-L4 3-stack, because TDI on L4 and
  TDO/PMOD-7 on L3 block the direct path.
  - 3-high sites 129 -> 131, 2-high 389 -> 390, 887 sites; the FAB NOTES counts match.
- *Signal integrity, harmless at Pmod speeds.*
  - PMOD-1 grew from 2.0 to 17.9 mm; worst skew 14.6 mm, about 0.1 ns.
  - PMOD-2 and PMOD-8 change reference plane at their vias.
  - PMOD-3 and PMOD-8 run side by side for 2.96 mm at a 0.109 mm gap.
- *Assembly.*
  - The inner-column J1 holes are 0.59 mm from the bottom 0201s R26, R29, R32, R90 and R93. Hand-solder J1 with a
    fine conical tip and inspect those five afterwards.
  - The assembly drawings show all 12 J1 lands as squares. This does not matter: J1 ships loose.
- *Mating gate scope.* J1's envelope is symmetric and clipped to the outline. The gate does not model which side the
  module stands on, nor the module past the east edge.
- *Schematic.*
  - The sheet-3 Pmod note says "top row"; "inner column" plus the plug direction would be clearer.
  - Every title block has an empty REV and a fixed date "9/2/2026 1:29:21 PM".
  - The board title stays ZULU A7 2.2. A bump to 2.3 would collide with no-PMOD Rev 2's title.
- *Reference.* The Digilent Pmod Interface Specification (Fig. 2) is not filed under `Datasheet/`.

## J1 pin-1 dot (2026-12-07, owner's yes after the review)

**Change.** A 0.40 mm dot (full-circle arc r 0.10, width 0.20) on the Top Overlay at (63.40, 19.05), owned by J1:
1.73 mm west of the pin-1 hole and 0.26 mm outside the socket body, so it stays visible with the socket soldered and a
module fitted. It follows the 14 dots of `docs/pin1_silk_dots.md`. Nothing else changed.

**Method.**

1. `tools/FabBJ1Dot.PrjScr` (AddJ1Dot) on the running X2.EXE. It guards the file name and checks that J1-1 is at
   (65.13, 19.05); RemoveJ1Dot takes it off again. The board was closed and reopened first, so the dot went onto the
   saved, microvia-marked file.
2. DRC 10:00:05: 0 violations, 0 warnings, the same 32 rules, including Silk To Solder Mask and Silk to Silk at
   0.254 mm (`docs/drc_j1_dot.drc`). Saved 10:00:35: md5 `e7c1957dae58028baa9ffde699cb468b`, SHA-256
   `6BAD3DE0...3A3A49B9`. Backup: `backups/zulu_a7_fab_b.PcbDoc.pre-j1-dot` (`2e0c3b63`).
3. `mark_microvias.py --verify`: 1323 marks survived the save. A `route_model.py` extract matches the `2e0c3b63` one:
   902 pads, 5691 tracks and 2059 vias, all identical.
4. **Library.** Design > Make PCB Library, then the generated library was saved, excluded from the project (not
   deleted) and closed.
   - It drops DM3D-SF, the old X3 footprint the board no longer uses. So only the 2X06 storage was copied into the
     project library (`tools/route/j1_dot/merge_2x06.py`, pythoncom STGMOVE_COPY, then compacted).
   - The script checks that every 2X06 stream equals the generated one and every other stream equals the old
     library.
   - KiCad's reader: the old library plus one F.Silkscreen dot in 2X06, 33 footprints. md5 `3142a51e` ->
     `1fa0adcc`; backup `backups/zulu_a7.PcbLib.pre-j1-dot`. The generated library is in
     `backups/zulu_a7_fab_b.PcbLib.make-pcb-library-2026-12-07`.
5. Gerbers 10:03:58; NC drill 10:04:50, with G85 already ticked.

**CAM proof (`tools/cam_semantic_diff.py`).** Altium renumbered the D-codes and re-ordered the drill paths, so a text
diff flags almost every file. The semantic diff keys Gerber apertures by shape and drill hits by size and XY. Against
the first 2026-12-07 export, every layer and drill file is identical except the GTO, which gains exactly one
operation: a full-circle draw of r 0.10 with a 0.20 mm round aperture at (63.40, 19.05).

**Release tools.**

- `fab_notes.py`:
  - `changed_since_superseded()` now compares Gerbers and drills semantically. The text compare had flagged the
    unchanged GBO, GTP and GBP.
  - EXPECTED_CHANGED adds the GTO.
  - New refusal: the GTO delta against 2026-12-03 must be exactly one full-circle dot, 0.30-0.50 mm, on J1 pin 1's
    row and 1.0-2.5 mm west of it.
  - THIS ISSUE and the "Pmod header" line now describe the dot, with its position and size read from the GTO.
- `package_fabrication_release.py`: board hashes and a docstring paragraph.
- `board_illustration.py`: RELEASED_MD5 updated. It draws silk text, not dots, so the pictures did not change; the
  top render is byte-identical.
- `fab_facts.json` is identical apart from the source hash.
- Pre-edit copies are in `backups/*.pre_j1_dot`.

**Packages.**

- Fabrication: PASS, 23 entries, SHA-256 `3B2DD240...B76F046C`.
- Assembly: PASS, SHA-256 `652B00C0...3D309AF`.
  - BOM, CPL and both drawings (render and text) are identical to the first build.
  - The notes differ only in the PCB SHA-256.

**Schematic PDF.** Re-exported 10:11:58. Pages 1-7 are pixel-identical to the 09:05 export; page 8 (the PCB print)
gains the dot. The 09:05 copy is in `backups/zulu_a7_fab_b_schematic.pdf.2026-12-07-0905`.

## Not done / open

- **Nothing is committed.** Fab B Rev 2 is tracked on `master`; this checkout is on `zulu-a7-no-pmod`, where Rev_2
  shows as untracked.
- **Schematic PDF.** `Imported zulu_a7.PrjPcb/zulu_a7_fab_b_schematic.pdf` is the 10:11:58 export from md5
  `e7c1957d` (8 pages: 7 sheets plus the PCB print). Earlier copies are in `backups/`: the 2026-11-20 one and the
  2026-12-07 09:05 one.
- **Board illustrations.** `docs/board_illustration_top.png` / `_bottom.png` were rendered from the pin-order copper,
  in which only the traces near J1 changed. The dot board has the same copper and silk text, so they are unchanged.
- **Altium** still has the Fab B project marked modified: the excluded generated library. The project file on disk
  is unchanged and lists only `zulu_a7.PcbLib`. If Altium asks to save the project, either answer gives the same
  file.
- **Owner's call:**
  - the sheet-3 note and title-block REV/date;
  - fixing the mirrored J1 on the other copies;
  - the PmodCLP `zulu_hdi.xdc`.
