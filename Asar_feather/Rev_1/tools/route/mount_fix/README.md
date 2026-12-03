# mount_fix: Level 1 mounting-hole keepout, all four corners (Asar Feather Rev 1 port)

2026-12-02. This folder ports the merged Rev 2 mounting-hole fix (`Rev_2/tools/route/mount_fix/`, all four holes) to
the saved Rev 1 board `Rev_1/Asar_feather.PrjPcb/asar_feather.PcbDoc` (md5 f1c7daee, model `model_base.json`
71963043 = `../body_gate/model.json`). It also holds the three Rev 1 Altium scripts that apply it.

**Status: APPLIED on 2026-12-02.** The three scripts ran in Altium, followed by the repour, the connection rebuild,
DRC and `mark_microvias.py --expect 1366` ("Applied 2026-12-02" at the end). The board is now `8a6e6844` (saved
15:16:10; DRC 0 violations before that save, and again at 18:26:24 on the saved board, kept as
`Rev_1/docs/drc_mount_fix.drc`). Its pads, tracks and vias match `model_placed.json` (`compare_saved.py` MATCH,
848 / 4883 / 1789), and its components match `comps_after.json` (`comps_saved_8a6e6844.json`, 185 parts, equal as
data). It was released the same day (`Rev_1/docs/release_2026-12-02.md`). The pre-apply board is
`Rev_1/backups/asar_feather.PcbDoc.pre-mount-fix` (f1c7daee).

The text below, up to "Applied 2026-12-02", was written before the apply: `gates.txt` (14:20) ends with both board
md5s then unchanged (Rev 1 f1c7daee, Rev 2 9909beed). `build.py` now refuses on its md5 pins, because the live board
(8a6e6844) and `../body_gate/comps.json` (bd2a09b4, rewritten at 18:40 by the release body gate) changed, so
`gates.sh` cannot be re-run as it stands; its step 0b would also overwrite the `work/` re-read files from the applied
board. `checks.py` pins its BEFORE inputs to `Rev_1/backups/asar_feather.PcbDoc.pre-mount-fix` (f1c7daee) and
`comps_base.json` (1e66fbc9, a copy of the 14:20 re-read `work/comps_reread.json`), md5 asserted, and still runs: its
re-run after the release review reproduces the 14:20 own-check output in `gates.txt` line for line and rewrote
`keepout.txt`.

It supersedes the hole-B-only Rev 1 data in `Rev_2/tools/route/mount_fix/holeB/rev1/` (that port never produced
scripts). Apply this one, not both.

## Verdict

**Applied** (it was "ready to apply, with the same objects as Rev 2" when written). Inside every region the delta
touches (each grown by 1.0 mm), Rev 1 differs from Rev 2 only on nets the delta does not touch, and those
differences are at least 0.465 mm from any new copper. So `plan.json`, `parts.json` and `silk.json` are
**byte-identical to Rev 2**. The whole-board gate set was re-run on Rev 1 and passes, with numbers equal to Rev 2's.
Only the counts that depend on the board differ: Rev 1 has 150 more tracks, 13 more vias and 12 more laser vias, all
outside the regions.

After the fix, every outer layer is clear of copper (bare or masked) and of the bodies of the parts PCBWay fits (at
nominal and maximum tolerance) inside r 2.50 mm of all four 2.5 mm NPTH holes. The customer-fitted X2 header housings
on the Bottom are the exception at A, C and D (r 2.54 nominal, about 2.34-2.39 at drawing tolerance; see the residual
risks). On the Top, all copper sits at 2.60 mm or more, and the nearest body at maximum tolerance is at 2.545 mm
(hole B).

This matters physically for two reasons:

- An M2.5 screw head, washer or standoff (about 5 mm across) clamps on that annulus. Clamp load plus vibration wears
  through solder mask, so live 3V3 or 5V copper under the fastener is a short waiting to happen.
- An MLCC inside the clamp zone takes the board flex at the hole and cracks.

| Hole | Side | Before: copper / body nom / body max (mm from centre) | After |
|---|---|---|---|
| A (2.54, 2.54) | Top | 1.740 / 2.192 / 2.140 | **2.600 / 3.051 / 3.000** |
| A | Bottom | 2.990 / 2.540 / 2.540 (X2 housing) | unchanged |
| B (2.54, 20.32) | Top | 1.919 / 1.910 / 1.835 | **2.745 / 2.620 / 2.545** |
| B | Bottom | 1.521 / 1.791 / 1.625 | **2.704 / 2.726 / 2.709** |
| C (48.26, 2.54) | Top | 1.532 / 1.934 / 1.905 | **2.800 / 3.032 / 3.004** |
| C | Bottom | 2.516 (X3-B, no net) / 2.540 / 2.540 | unchanged |
| D (48.26, 20.32) | Top | 2.183 / 2.419 / 2.353 | **2.815 / 2.685 / 2.615** |
| D | Bottom | 2.620 (X3-G3 GND) / 2.540 / 2.540 | unchanged |

NPTH clearance on every layer, minimum per hole (rule Clearance_NPTH_Track 0.25):

| | A | B | C | D |
|---|---|---|---|---|
| Before | 0.490 (LD3-A) | 0.271 (C168-1) | 0.282 (N$LD0G track) | 0.933 (GND track) |
| After | 1.350 (LD3-A) | 1.324 (PWR_FB3 L4) | 1.266 (X3-B) | 1.370 (X3-G3) |

## Rev 1 vs Rev 2 inside the regions (compare_r1_r2.py -> compare.txt)

Regions are the Rev 2 delta boxes plus 1.0 mm: A x 0.725-9.365 y 1.455-8.210, B x -0.575-9.450 y 12.625-22.913,
C x 36.400-51.000 y 1.900-7.050, D x 37.637-50.950 y 11.362-19.550. The script compares pads, tracks, vias, comps,
Components6, overlay silk, the silk-op primitives, Rules6 and the effective mask expansion. It finds **54
differences, none touching the delta**:

| Region | Difference | Interaction with the delta |
|---|---|---|
| A, B | USB_D_P / USB_D_N Top tracks are **0.15 mm on Rev 1, 0.10 on Rev 2**. Same geometry; 9 + 9 entries in A, 6 + 6 in B (the Rev 2 USB 0.10 mm change). | Nearest new copper is LD5-A at 0.465 (Rev 2 0.490). USB is not a delta net. |
| C | BTN Top track runs from x 35.50 on Rev 1, 35.95 on Rev 2 (y 6.875). | 2.473 from new copper |
| D | 20 Rev 1-only and 12 Rev 2-only tracks on A2, A3, SD-CMD, CHAN20 and D6 (Rev 1's D6 Bottom jog reaches x 38.45), plus a Rev 1-only A3 via stack (Top-L2 + L2-L3, 0.30/0.15) at (37.975, 13.15). These are Rev 2 routing changes west of U4, on nets outside the delta. | at least 1.950 from new copper (D6 to the FLASH-D02 via at 40.335, 14.331) |
| A-D | Pads, vias (A-C), comps, Components6 and the mech tables of all 50 parts with a pad in a region: identical. | - |
| A-D | Overlay silk: hidden text R83 `330` on Rev 1 only; hidden R119-R134 designators/comments on Rev 2 only. Arcs, tracks and fills are identical; all 9 silk-op primitives are found exactly once on each board. | hidden, not printed |
| board | Rules6: Rev 1 has 71 rules, Rev 2 has 72. The extra rule is SolderMaskExpansion_SeriesR (R130, R133), and it shifts the other mask-rule priorities by one. The Clearance, MinimumSolderMaskSliver, SilkToSolderMask, SilkToSilk, ComponentClearance, HoleToHole, Width, RoutingVias, PlaneClearance and PolygonConnect rules are identical, and so is the effective mask expansion of all 50 parts. | - |

The nets the delta touches (EE-*, FLASH-*, FPGA-CCLK, GND, LD4_A, N$LD0B/G, NetLD5_A, NetLD6_A, PWR_CHRG,
PWR_CLPROG, PWR_FB1, PWR_FB3, PWR_PGOODALL, VCC3V3, VU) have **no differing object** in the regions. Across the whole
board, Rev 1 lacks R119-R134 and differs at R83 and U3, and every pad and via difference lies within x 26.8-38.1.

`work/raw_check.py` makes the same proof against the Rev 1 PcbDoc itself, decoded with olefile and independent of
KiCad. Every one of the 82 track and 42 via removals matches exactly one raw primitive by emit_copper's own criteria.
The guard point is free, no addition already exists, and all 36 FROM pads sit at their plan place, side and net.

## What changes (same as Rev 2)

| Hole | Part | From | To |
|---|---|---|---|
| A | LD3, LD4, LD5 (LED0603) | Top rot 0 | +0.86 mm in x as one column (pitch and rows kept; DONE label now centred on LD5) |
| A | R136 (0201) | Top rot 90, pads (1.98, 5.21)/(1.98, 5.81) | Top rot 180, pad 1 (2.58, 5.85), pad 2 (1.98, 5.85) |
| B | U10 (EEPROM, 8 + EP) | Top rot 0, EP (5.45, 19.00) | Top rot 90, EP (3.60, 16.70) |
| B | C168 (10 uF 0603) | Bottom rot 0 | Bottom rot 0, pads (1.50, 15.95)/(3.1998, 15.95) |
| B | C161 (1 uF 0402) | Bottom rot 0 | Bottom rot 0, pads (2.00, 17.15)/(3.30, 17.15) |
| C | R80 (33R, LD0 blue) | Top rot 180 | **Bottom** rot 90, pad 1 (40.85, 3.25), pad 2 (40.85, 4.55) |
| C | R82 (33R, LD0 green) | Top rot 90 | **Bottom** rot 0, pad 1 (37.75, 3.95), pad 2 (39.05, 3.95) |
| D | U4 (W25Q128 WSON-8) | Top rot 0 | -0.55 mm in x |
| D | C11 (100 nF 0402) | Top rot 180 | Top rot 180, pads (49.25, 17.00)/(47.95, 17.00) |

The copper of each pocket is re-routed by its hole plan, merged in `plan.json` (emit_copper format).

- **VU:** edited by both A (L3/L5/Bottom legs at x 7.5-8.2, y 4-5) and B (west trunk, dangling stub removed). The
  whole-board connectivity check puts VU in one island with 0 opens.
- **Silk:**
  - One scripted operation moves the free Top text `X1` from (2.25, 17.35) to (5.00, 14.00), clear of hole B.
  - Eight component-owned primitives move with their parts and are only checked by the silk script:
    - the LD3, LD4 and LD5 cathode dots, now at x 8.165;
    - the U10 pin-1 tick;
    - three U4 outline tracks and the U4 pin-1 dot, all at -0.55 x.
- **Labels:** all eleven moved parts keep their designator and comment hidden (NameOn/CommentOn False on Rev 1 too).

## Counts (Rev 1)

| | |
|---|---|
| Tracks removed / added | 82 / 52 (board 4913 -> 4883) |
| Vias removed / added | 42 / 37 (board 1794 -> 1789) |
| Parts moved | 11, of which 2 flipped to the Bottom (R80, R82) and 2 turned (R136 to 180, U10 to 90) |
| Silk operations | 1 scripted (free X1 text) + 8 owned primitives checked |
| Laser microvias (mark_microvias classes 0.30/0.15 and 0.25/0.10 on Top-L2, L2-L3, L4-L5, L5-Bot) | 1369 + (A 0, B +1, C -4, D 0) = **1366** |
| Through vias | 110 -> 110 (B -2, C +2) |
| Buried / other | 315 -> 313 (C -2) |

`work/laser_count.py` reads the saved Rev 1 board through mark_microvias.py's own parser, in memory only. It finds
1369 candidates (Top-L2 401, L2-L3 330, L4-L5 306, L5-Bot 332, all already microvia), which equals model_base, and
model_placed gives 1366. So the apply step is **`mark_microvias.py --expect 1366`**.

## Files

| File | What it is |
|---|---|
| `compare_r1_r2.py` -> `compare.txt` | The region comparison above, with the interaction of every differing object with the delta. Exit 0 only if nothing differs on a delta net and nothing comes within the reuse blockers. |
| `build.py` | The port. It asserts the md5 of every Rev 1 and Rev 2 input and checks that: the moved parts' pads, Components6 and comps equal Rev 2; every removal is found exactly once in the Rev 1 base (exact and emit_copper match); no via is kept at a removal site; the Rev 1 delta equals the Rev 2 delta (pads -36/+36, tracks -82/+52, vias -42/+37); the guard via is absent; the silk ops are found exactly once; NameOn/CommentOn are False for all 11 parts; the base laser count is 1369. It writes the six JSON files below and asserts plan/parts/silk are byte-identical to Rev 2. |
| `plan.json`, `parts.json`, `silk.json` | The delta, placement and silk ops, byte-identical to Rev 2 (7c46395b, 5e45393e, f9e732e6). |
| `comps_after.json` | Rev 1 body inputs after the move (4022de3c): R136 at 180, U10 at 90, R80 on the Bottom at 90, R82 on the Bottom at 0. |
| `model_parts.json`, `model_placed.json` | The Rev 1 base with the parts moved (3bec3f28), then with the copper delta applied as well (430374ae). |
| `checks.py` | The own checks K N X C E H D P V M S L, ported by `work/port_checks.py`. Gate libraries come from Rev_2/tools (read-only); the mask, sliver and silk values come from Rev 1's Rules6. It writes `keepout.txt`. Since the release review its BEFORE inputs are pinned to the pre-apply copies (see Status). |
| `comps_base.json` | The pre-apply body inputs (1e66fbc9), a copy of `work/comps_reread.json`, byte-identical to the pre-apply `../body_gate/comps.json`; `checks.py` reads it as its BEFORE comps. |
| `silk_decode.py` | A raw olefile decode of the overlay silk and component flags (copy of Rev 2's). |
| `dot_check_merged.py` | led_port/dot_check on the four moved dots, on the Rev 1 board (`picture_dump.json` silk lines equal the decoded board). |
| `emit_scripts.py`, `pas_check.py` | The script generator and static checker, ported by `work/port_emit.py`: Rev_1 guards, the Rev 1 corpus with AsarRebuildConn.pas, and a control that seeds a Rev_2 guard. |
| `gates.sh` -> `gates.txt` | The whole-board gate run (one python process at a time). |
| `work/` | `raw_check.py` (olefile proof against the PcbDoc), the KiCad re-read (`model_reread.json`, `comps_reread.json`, `reread.log`), `laser_count.py`, `script_diff.py`, `route_check_altium_widths.py`, `relgate_plan.py`, `sideswap.py`, `empty_plan.json`, the two porters and the gate scratch files. |

To regenerate (before the apply), run `python -B build.py`, then `python -B emit_scripts.py`, then `sh gates.sh`. All
three are deterministic. Since the apply, `build.py` refuses on its md5 pins and `gates.sh` cannot be re-run as it
stands (see Status); `checks.py` alone still runs.

## Gates (gates.txt)

| Gate | Result |
|---|---|
| inputs | every md5 as asserted: Rev 1 board f1c7daee, model_base 71963043, comps 1e66fbc9; the Rev 2 board and delta files |
| KiCad re-read of the Rev 1 board (route_model + comps_from_board) | byte-identical to model_base and body_gate/comps.json |
| raw_check (olefile) | PASS: 82/82 tracks and 42/42 vias matched exactly once; guard point free; 0 additions present; 36 FROM pads in place |
| compare_r1_r2 | DIFFERENT (54), NO INTERACTION, exit 0 |
| build.py | BUILD PASS; plan/parts/silk byte-identical to Rev 2 |
| npth_gate base / placed | PASS / PASS (0 under 0.25) |
| route_check --clear 0.0762, empty plan on base (control) | 0 violations, 0 opens |
| route_check --clear 0.0762, plan on model_parts | 1 finding: `width VU L3-SIG 0.2500`. This is the router-table false positive: the router asks 1.1 mm on inner layers, but the Altium rule Width_PWR_U8 is min 0.2, and the board's VU L3/L5 legs are 0.25 today. 0 opens. |
| route_check with the Altium VU/USB5V0 width rule (work/route_check_altium_widths.py) | 0 violations, 0 opens, PASS |
| hole_gate 0.24, base control / placed | PASS / PASS |
| vip_check / vip_tight, plan on model_parts, and the whole placed board | all PASS (0 through vias in or touching an SMD pad) |
| pad_gate on all 11 moved parts, `--pcbdoc` Rev 1 | PASS. The minimum web is 0.115, C168-1 to X1-MH1, same net. |
| newpad_gate on the Top parts (base control 0.0819) | PASS, minimum 0.1000 |
| newpad_gate on the Bottom parts (side-swapped copy; base control 0.1100) | PASS, minimum 0.1202 (C168-2 to VU) |
| float_gate vs base | PASS |
| body_check whole board, base vs placed with comps_after | The same 5 findings in both: U7/L3 (-0.075 max, -0.000 nominal) and X2 vs C101/C102/C139 (0.040), all saved-board items. 0 new. |
| body_check, the 11 moved parts and their neighbours | 0 findings |
| release_body_gate verdict on the models, base / placed | BODY_GATE PASS / PASS |
| dot_check on the LD3/LD4/LD5/U4 dots | 4 of 4 PASS. The nearest is 0.270, U4-1. |
| own checks | PASS, 0 failures (see below) |
| pas_check / control | PASS / FAIL with 5 failures on 4 seeded defects (as intended) |
| script_diff (Rev 1 scripts vs Rev 2) | PASS: only guard and message/comment lines differ; every FROM/TO pad, removal, via, track and silk check is identical |
| laser count | the saved board's 1369 equals the model; the expected count is 1366 |
| boards untouched | Rev 1 f1c7daee, Rev 2 9909beed |

The own checks (`checks.py`) cover these blind spots of the project gates:

- **K, keepout:** both sides, copper and bodies at nominal and maximum (table above).
- **N:** NPTH per hole (table above).
- **X:** the four changed-copper boxes are at least 6.415 mm apart (A-B), with 0 double removals and 0 double moves.
- **C, clearance:** the exact clearance of all 125 changed objects against the Rev 1 board. 0 violations; the
  tightest is 0.1000 (U4-EP, no net, to an existing FPGA-CCLK laser).
- **E, edge:** the minimum is 0.425.
- **H, holes:** the minimum is 0.382.
- **D, dangling ends:** base 1, after 1, 0 new. The one is a pre-existing Rev 1 D6 Top end at (29.45, 17.012),
  outside every region.
- **P, netlist:** the pad-net map is identical (848 pads) and there are 0 opens.
- **V, vias:** all via types and widths are already used on the board.
- **M, mask:** the minimum web is 0.115, and a tented land is 0.125 from an other-net opening.
- **S, silk:** the moved silk is at least 0.295 from exposed copper (rule 0.254).
- **L, laser:** 1369 -> 1366.

## The scripts (Rev_1/tools/)

| Script | md5 | .PrjScr md5 |
|---|---|---|
| `AsarMountPlace.pas` (PlaceMount) | f27b1568 | c9b55579 |
| `FeatherCopper_MountFix.pas` (PlaceMountFix) | 65ad0fc1 | e1d13f44 |
| `AsarMountSilk.pas` (MoveMountSilk) | 320da05d | 4f4e4115 |

Each script refuses with nothing changed unless the focused document's DM_FullPath contains
`\Rev_1\Asar_feather.PrjPcb\asar_feather.PcbDoc`. The two hand-shaped scripts (Place, Silk) also check
`Brd.FileName`. They are the Rev 2 scripts line for line, except for the guards and messages (script_diff). Every
identifier is declared or appears in the proven Rev_1 scripts, and `pas_check.py` proves it.

1. **`AsarMountPlace.pas`, procedure PlaceMount.**
   - Before anything changes, it checks that every part is on its FROM side with exactly its plan pad count, and
     that every one of the 36 pads is at its FROM position within 0.005 mm.
   - Then it runs one PreProcess/PostProcess pass:
     1. Flip, if the plan says so.
     2. Set the plan rotation. The other quarter turns are tried, and reported, only if the two orientation pads do
        not line up.
     3. Translate by the anchor pad.
     4. Set NameOn and CommentOn to False.
   - Finally it checks all 36 pads at their TO positions, on the TO side, within 0.005 mm, and reports.
2. **`FeatherCopper_MountFix.pas`, procedure PlaceMountFix.** Rev_1/tools/emit_copper.py output, which already
   writes the Rev_1 guard, with a header added.
   - It refuses if the first plan via (PWR_PGOODALL 5.81, 3.40) is already on the board.
   - It refuses unless it finds exactly 82 tracks and 42 vias to remove.
   - It then places 37 vias and 52 tracks on 19 nets. No part moves.
3. **`AsarMountSilk.pas`, procedure MoveMountSilk.**
   - Before moving anything, it checks:
     - each of the 8 owned primitives is at its new place exactly once and gone from its old place, which proves
       PlaceMount ran;
     - the free X1 text is at its old place exactly once and not yet at its new one.
   - It then moves X1 with BeginModify/EndModify and verifies the result.

Each script is safe to run twice: a second run refuses because its FROM state is gone.

## Apply order (Rev 1)

1. **Back up.** Close the PcbDoc in Altium. Copy `Rev_1/Asar_feather.PrjPcb/asar_feather.PcbDoc` to
   `Rev_1/backups/asar_feather.PcbDoc.pre-mount-fix` and check the md5 is f1c7daee.
2. **Move the old microvia backup.** mark_microvias refuses while a backup exists, so move the existing
   `Rev_1/Asar_feather.PrjPcb/asar_feather.PcbDoc.pre-microvia` (md5 37717875, from the NPTH fix) to
   `Rev_1/backups/asar_feather.PcbDoc.pre-microvia_2026-12-01_npth-fix`.
3. **Run the three scripts.** Open the Rev 1 board, focus it, then run in this order and read each report:
   1. `Rev_1/tools/AsarMountPlace.PrjScr` / PlaceMount. Expect "placed 11 of 11 parts", 0 pads off plan, and no
      rotation note. If not, Undo.
   2. `Rev_1/tools/FeatherCopper_MountFix.PrjScr` / PlaceMountFix. Expect "removed 82 tracks and 42 vias, placed 37
      vias and 52 tracks", with no missing nets.
   3. `Rev_1/tools/AsarMountSilk.PrjScr` / MoveMountSilk. Expect "moved 1 free text", 0 problems.
4. **Repour All** (L2-GND, L5-VCC3V3). This is mandatory: the old fills still carry the antipads of removed vias, and
   no antipads yet for the new ones.
5. **Rebuild connections.** Run `Rev_1/tools/AsarRebuildConn.pas` (RebuildConnections). Rev 1 has no
   AsarSeriesRConn.
6. **DRC.** Run DRC with Component Clearance and 3D bodies ticked. Expect 0 violations. Save and close.
7. **Mark the microvias.** From Rev_1, run `python tools/mark_microvias.py Asar_feather.PrjPcb/asar_feather.PcbDoc
   --expect 1366`. Then run it again with `--verify`.
8. **Re-check in Altium.** Reopen the board, run DRC (expect 0) and save.
9. **Compare against the plan.**
   - From `Rev_1/tools`, run `ASAR_MODEL=route/mount_fix/model_saved_<md5>.json "C:/Program Files/KiCad/10.0/bin/python.exe" route_model.py`.
   - Then, from `Rev_1`, run `python tools/route/npth_fix/compare_saved.py tools/route/mount_fix/model_saved_<md5>.json
     tools/route/mount_fix/model_placed.json`.
   - Expect MATCH (pads, tracks and vias as rounded multisets).
10. **Body gate.** Run `python tools/release_body_gate.py`. Expect PASS (it calls route_model and comps_from_board
    itself).
11. **Release follow-up (outside this folder).** Done 2026-12-02: `Rev_1/docs/release_2026-12-02.md`. The FAB NOTES
    are generated by `tools/package_fabrication_release.py` on every run, so the panel diff, the change entry and the
    via-count history went into its source, not into the text file. The original instructions:
    - Apply `Rev_2/tools/route/mount_fix/holeB/fab_notes_panel_rev1.diff` to
      `Rev_1/fabrication/Asar_Feather_PCBWay_FAB_NOTES.txt` (CRLF; context at lines 346-348): the left edge stays free
      of tabs from y 7.3 to 20.3 for C168 and C161.
    - In the FAB NOTES:
      - add a change entry (Level 1 mounting-hole keepout; laser 1369 -> 1366, through 110, buried 315 -> 313) and
        update the via-count history at line 28;
      - re-run `tools/fab_facts.py` for the via-in-pad census;
      - note that C11 is now about 1.2 mm inside the right edge, not 0.85 (the old figure was the conservative one).
    - Rebuild the CPL/BOM (`tools/generate_pcbway_assembly.py`): R80 and R82 move to the Bottom, R136 and U10 turn,
      and seven parts move.
    - Rebuild the fabrication release (`tools/package_fabrication_release.py`).

## Residual risks

The same as Rev 2:

- **Bottom X2 header housing.** The stock Feather header sits at r 2.54 nominal at A, C and D on the Bottom; at
  drawing tolerance that is about 2.34-2.39. It is unchanged and inherent to the Feather pinout. With headers
  fitted, a Bottom-side standoff or washer at A, C and D must be 4.7 mm OD or less round (4.5 mm in practice: at the
  housing's length tolerance r 2.39 a 5.0 mm part interferes by about 0.11 mm), or mount from the Top.
- **X3 pads near C and D.** X3-B (no net, floating) is at 2.516 near C, with its mask opening at 2.475, inside the
  2.60 preference. X3-G3 (GND) is at 2.62 near D. A grounded or floating pad under a metal washer is benign; it is
  noted, not fixed.
- **Hex fasteners.** A 5 mm A/F hex reaches r 2.89 at its corners and lands on part bodies whatever its material
  (U10 2.620 and U4 2.685 on the Top, C164 2.726 and C161 2.845 on the Bottom). Use round hardware of 5.0 mm or less
  at every hole and no hex standoffs or nuts of any material; nylon is preferred.
- **Hole B tolerance stack at the X1 tabs.** U10's body is 0.270 from X1-MP1 nominal and 0.195 at maximum
  tolerance; C168's is 0.315 from X1-MH1 nominal and 0.190 at maximum. Both pass at nominal and neither overlaps at
  maximum.
- **C168 (hole B).** The Buck1 output cap position is acceptable only while Buck1 stays unloaded, as designed in
  holeB.
- **VU (USB input) 0.25 mm neck at hole B.** VU now reaches U8-1 on the Bottom only, through a 0.25 mm neck for
  1.7 mm. That adds about 7 mOhm (under 10 mV at 1 A) and is within Width_PWR_U8 (min 0.2), but it is the one place
  where the fix trades copper cross-section for keepout.
- **Repour.** Step 4 is mandatory: without it, the old L2/L5 fill shorts the moved vias.
- **Scripts.** Run in Altium on 2026-12-02; every report matched the plan (see "Applied" below).

Specific to Rev 1:

- **USB pair at 0.15 mm.** Rev 1's USB_D_P/N are 0.15 wide (Rev 2 0.10), so the moved LD5-A pad is 0.465 from
  USB_D_P instead of 0.490. That is six times the 0.0762 rule and about three trace widths, to a static LED net.
  The fix does not touch the pair itself, so its geometry and impedance are unchanged.
- **Pre-existing D6 dangling end** at (29.45, 17.012) on the Top. It is a saved-board item, outside every region,
  and unchanged (base 1, after 1).
- **pad_truth.json predates the LED port.** 12 pads, among them those of the LED-port parts R135, R136, LD5 and LD6,
  are not in Rev 1's truth file, so vip_check/vip_tight fall back to the model pad shape for them. pad_gate reads the mask rules from the Rev 1
  PcbDoc itself and passes. The Altium DRC in step 6 is the authority.
- **Rev 1's own gate copies are older.** The corrected 2026-11-30 gate set was run from Rev_2/tools (read-only), as
  in the Rev 1 NPTH fix. Rev 1 data (body_check, release_body_gate, mark_microvias, npth_gate, vip, dot_check,
  emit_copper) came from Rev_1/tools.

## Applied 2026-12-02 (steps 1-11)

| Step | Result |
|---|---|
| Backup | `Rev_1/backups/asar_feather.PcbDoc.pre-mount-fix` (f1c7daee); the NPTH-fix microvia backup moved to `Rev_1/backups/asar_feather.PcbDoc.pre-microvia_2026-12-01_npth-fix` (37717875) |
| PlaceMount | placed 11 of 11 parts (36 pads checked), 0 pads off plan |
| PlaceMountFix | removed 82 tracks and 42 vias, placed 37 vias and 52 tracks, no missing nets |
| MoveMountSilk | moved 1 free text, 8 owned primitives checked, 0 problems |
| Repour All, RebuildConnections | 159 nets re-analysed, 0 connection objects remain |
| DRC before marking | 20 Hole Size flags, all on the new 0.10 / 0.15 lasers (expected before marking); everything else 0 |
| Saved | e984f33a (15:14) |
| mark_microvias --expect 1366 | marked 28 of 1366 records; `--verify`: 1366 verified. New `Asar_feather.PrjPcb/asar_feather.PcbDoc.pre-microvia` = e984f33a, since moved to `Rev_1/backups/asar_feather.PcbDoc.pre-microvia_2026-12-02_mount-fix` (md5 e984f33a, checked after the move) |
| Reopen, DRC, save | **0 violations, 0 warnings**; final board **8a6e6844** (15:16:10). That report was overwritten by the release DRC below. |
| Release DRC (18:26:24, on the saved board, no save after it) | 36 rules, 0 violations, 0 waived; kept as `Rev_1/docs/drc_mount_fix.drc` (Altium's report with the `PCB File` line reduced to the project-relative path) |
| compare_saved (model_saved_8a6e6844.json vs model_placed.json) | MATCH: pads 848, tracks 4883, vias 1789 |
| npth_gate | PASS (closest X3-B 1.266 from the NPTH edge) |
| release_body_gate | PASS, 0 fail, 5 warn (the pre-existing U7/L3 and X2-over-C101/C102/C139 set) |
| comps_saved_8a6e6844.json vs comps_after.json | MATCH (185 parts) |
| checks.py (keepout.txt) | OWN CHECKS PASS. The 15:16:57 re-run read the live (applied) board and comps for its BEFORE side, so two BEFORE body cells of keepout.txt were wrong (B Top 1.4459 / 1.3573, C Top 3.0315 / 3.0037). After the release review `checks.py` pins its BEFORE inputs (see Status); its re-run equals the 14:20 own-check output line for line, and keepout.txt's table now equals the table at the top of this file (B Top before 1.910 / 1.835, C Top before 1.934 / 1.905). |

Step 11 (release follow-up) is done: the PCBWay fabrication and assembly release of 2026-12-02 (PROVISIONAL) is built
from board 8a6e6844 and both packagers PASS. See `Rev_1/docs/release_2026-12-02.md`; the release checks are in
`release_check/`. The 2026-11-28 packages are superseded and moved to `Rev_1/backups/`. Nothing is committed.
The release review's findings and fixes (Status paragraph, Verdict, checks.py pins, keepout.txt, the DRC copy, the
microvia backup move) are listed under "Review fixes (2026-12-02)" in that record.
