# mount_fix: Level 1 mounting-hole keepout, all four corners (Asar Feather Rev 2)

2026-12-02. This folder merges the four verified hole designs (`holeA`..`holeD`) into one delta for the saved board
`Rev_2/Asar_feather.PrjPcb/asar_feather.PcbDoc` (md5 9909beed, model `model_base.json` df27fef9). It also holds the
three Altium scripts that apply that delta.

**Status: APPLIED on 2026-12-02.** The three scripts ran in Altium, followed by the repour, the connection rebuild,
DRC and `mark_microvias.py --expect 1354`. The board is now `d341acbe` (saved 14:59:41; DRC 14:58:22, 0 violations,
0 warnings). Its pads, tracks and vias match `model_placed.json` (`compare_saved.py` MATCH, 880 / 4733 / 1776), and
its components match `comps_after.json` (0 differences). It was released the same day
(`docs/release_2026-12-02.md`); `docs/mounting_holes.md` ("Applied 2026-12-02") has the record. The pre-apply board
is `backups/asar_feather.PcbDoc.pre-mount-fix` (9909beed). The text below was written before the apply: `gates.txt`
(14:04) ends with the then-unchanged board md5. `build.py` now refuses on its md5 pins, because the live board and
`body_gate/comps.json` changed, so `gates.sh` cannot be re-run as it stands. `checks.py` pins its BEFORE inputs to
the pre-apply copies, md5 asserted, and still runs; its re-run reproduces the 14:04 own-check output and rewrote
`keepout.txt`.

## Verdict

**Applied** (it was "ready to apply" when written). After the fix, every outer layer is clear of copper (bare or
masked) and of the bodies of the parts PCBWay fits (at nominal and maximum tolerance) inside r 2.50 mm of all four
2.5 mm NPTH holes. The customer-fitted X2 header housings on the Bottom are the exception at A, C and D (r 2.54, 2.39
at the length tolerance; see the residual risks). On the Top, every new object sits at 2.60 mm or more.

This matters physically for three reasons:

- An M2.5 screw head, washer or standoff (about 5 mm across) clamps on that annulus. Clamp load plus vibration wears
  through solder mask, so live 3V3 or 5V copper under the fastener is a short waiting to happen.
- An MLCC inside the clamp zone takes the board flex at the hole and cracks.

The four regions are independent:

- Their changed-copper boxes are at least 6.4 mm apart (A to B 6.415, C to D 6.899, every other pair more than
  29 mm).
- No object is removed twice and no part is moved twice.
- The merged board equals the base minus the union of the hole removals plus the union of the additions.

The merge needed no fix to any hole design.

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

NPTH clearance of tracks, vias and pads on every layer, minimum per hole (rule 0.25). The L2 GND and L5 VCC3V3 pours
are not in this table: they stay 0.40 mm from every hole wall (rule Clearance_Plane_NPTH; 0.4000 at all four holes in
the packaged G1 and G4 Gerbers). (Corrected after the release, 2026-12-02: this line said "NPTH clearance on every
layer" without that exclusion; `docs/release_2026-12-02.md`, "Post-release fixes".)

| | A | B | C | D |
|---|---|---|---|---|
| Before | 0.490 | 0.271 | 0.282 | 0.933 |
| After | 1.350 | 1.324 | 1.266 | 1.370 |

## What changes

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

The copper of each pocket is re-routed by its hole plan. All four are merged in `plan.json` (emit_copper format).

- **VU:** edited by both A (L3/L5/Bottom legs at x 7.5-8.2, y 4-5) and B (west trunk, dangling stub removed). The
  whole-board connectivity check puts VU in one island with 0 opens.
- **Silk:**
  - One scripted operation moves the free Top text `X1` from (2.25, 17.35) to (5.00, 14.00), clear of hole B.
  - Eight component-owned primitives move with their parts and are only checked by the silk script:
    - the LD3, LD4 and LD5 cathode dots, now at x 8.165;
    - the U10 pin-1 tick;
    - three U4 outline tracks and the U4 pin-1 dot, all at -0.55 x.
- **Labels:** all eleven moved parts keep their designator and comment hidden (NameOn/CommentOn False).

## Counts

| | |
|---|---|
| Tracks removed / added | 82 / 52 (board 4763 -> 4733) |
| Vias removed / added | 42 / 37 (board 1781 -> 1776) |
| Parts moved | 11, of which 2 flipped to the Bottom (R80, R82) and 2 turned (R136 to 180, U10 to 90) |
| Silk operations | 1 scripted (free X1 text) + 8 owned primitives checked |
| Laser microvias (mark_microvias classes 0.30/0.15 and 0.25/0.10 on Top-L2, L2-L3, L4-L5, L5-Bot) | 1357 + (A 0, B +1, C -4, D 0) = **1354** |
| Through vias | 109 -> 109 (B -2, C +2) |
| Buried / other | 315 -> 313 (C -2) |

`work/laser_count.py` reads the saved board through mark_microvias.py's own parser, in memory only. It finds 1357
candidates (all already microvia), which equals model_base, and model_placed gives 1354. So the apply step is
**`mark_microvias.py --expect 1354`**.

## Files

| File | What it is |
|---|---|
| `build.py` | The merge. It asserts every input md5 and that every removal matches exactly once, both exactly and under emit_copper's 0.002 tolerance. It also checks: no double removal or move; each hole's placed model equals its parts minus its removals plus its additions; the merged union equals the result; the guard via is not on the board. It writes the six JSON files below. |
| `plan.json`, `parts.json`, `silk.json`, `comps_after.json` | The merged delta, placement, silk and body inputs. comps_after has R136 at 180, U10 at 90, R80 on the Bottom at 90, R82 on the Bottom at 0. |
| `model_parts.json`, `model_placed.json` | The base with the parts moved, then with the copper delta applied as well. |
| `checks.py` | The own checks K N X C E H D P V M S L (below). It writes `keepout.txt`. |
| `silk_decode.py` | A raw olefile decode of the overlay silk and component flags, used by build and the checks. |
| `dot_check_merged.py` | led_port/dot_check on the four moved dots. Dots, overlay lines and texts are brought to the merged state. |
| `pas_check.py` | A static check of the three scripts (below), with a `--control` run on seeded defects. |
| `emit_scripts.py` | Generates the three scripts in `tools/`. |
| `gates.sh` -> `gates.txt` | The whole-board gate run (one python process at a time). |
| `work/` | `empty_plan.json`, `sideswap.py` (Top/Bottom-swapped model for newpad_gate on Bottom pads), `laser_count.py`, and the gate scratch files. |

To regenerate, run `python -B build.py`, then `python -B emit_scripts.py`, then `sh gates.sh`. All three are
deterministic.

## Gates (gates.txt)

| Gate | Result |
|---|---|
| build.py | BUILD PASS |
| npth_gate base / placed | PASS / PASS (0 under 0.25) |
| route_check --clear 0.0762, empty plan on base (control) | 0 violations, 0 opens |
| route_check --clear 0.0762, plan on model_parts | 1 finding: `width VU L3-SIG 0.2500`. This is the router-table false positive: the router asks 1.1 mm on inner layers, but the Altium rule Width_PWR_U8 is min 0.2, and the board's VU L3/L5 legs are 0.25 today. 0 opens. |
| route_check with the Altium VU/USB5V0 width rule (holeA/work/route_check_altium_widths.py) | 0 violations, 0 opens, PASS |
| hole_gate 0.24, empty plan on placed (it ignores remove_vias) + base control | PASS / PASS |
| vip_check / vip_tight, plan on model_parts, and the whole placed board | all PASS (0 through vias in or touching an SMD pad) |
| pad_gate on all 11 moved parts | PASS. The minimum web is 0.115, C168-1 to X1-MH1, same net. |
| newpad_gate on the Top parts (base control 0.0819) | PASS, minimum 0.1000 (U4-EP to an existing CCLK laser) |
| newpad_gate on the Bottom parts (side-swapped copy; base control 0.1100) | PASS, minimum 0.1202 (C168-2 to VU) |
| float_gate vs base | 0 floating groups, PASS |
| body_check whole board, base vs placed with comps_after | The same 5 findings in both: U7/L3 and X2 vs C101/C102/C139, all saved-board items. 0 new. |
| body_check, the 11 moved parts | 0 findings |
| release_body_gate verdict on the models (holeC/relgate_plan.py), base / placed | BODY_GATE PASS / PASS |
| dot_check on the LD3/LD4/LD5/U4 dots | 4 of 4 PASS. The nearest is 0.270, U4-1. |
| own checks | PASS, 0 failures (see below) |
| pas_check / control | PASS / FAIL with 5 failures on 4 seeded defects (as intended) |
| laser count | the saved board's 1357 equals the model; the expected count is 1354 |

The own checks (`checks.py`) cover these blind spots of the project gates:

- **K, keepout:** both sides, copper and bodies at nominal and maximum.
- **N:** NPTH per hole.
- **X:** interaction between the holes.
- **C, clearance:** the exact clearance of all 125 changed objects. 0 violations; the tightest is 0.1000.
- **E, edge:** the minimum is 0.425.
- **H, holes:** the minimum is 0.382.
- **D, dangling ends:** 0 new.
- **P, netlist:** the pad-net map is identical and there are 0 opens.
- **V, vias:** all via types and widths are already used on the board.
- **M, mask:** the minimum web is 0.115, and a tented land is 0.125 from an other-net opening.
- **S, silk:** the moved silk is at least 0.295 from exposed copper (rule 0.254).
- **L, laser:** the laser count.

## The scripts (Rev_2/tools/)

Each script refuses with nothing changed unless the focused document's DM_FullPath contains
`\Rev_2\Asar_feather.PrjPcb\asar_feather.PcbDoc`. The two hand-shaped scripts also check `Brd.FileName`. Every
identifier is declared or appears in the proven scripts (AsarC11Place, AsarLtcPlace3, AsarLedDots, AsarLedLabels,
FeatherCopper_NpthFix, AsarNpthRules, AsarSeriesRConn, FeatherSilk4, FeatherSilkFix4, AsarX1Clean), and
`pas_check.py` proves it.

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
2. **`FeatherCopper_MountFix.pas`, procedure PlaceMountFix.** emit_copper.py output with the guard changed from
   Rev_1 to Rev_2.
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

## Apply order

All steps were carried out on 2026-12-02 (`docs/mounting_holes.md`, "Gates and Altium facts", and
`docs/release_2026-12-02.md`). The mark_microvias backup of step 7 (`80ffae9c`) is now
`backups/asar_feather.PcbDoc.pre-microvia_2026-12-02_mount-fix`.

1. **Back up.** Close the PcbDoc in Altium. Copy `Asar_feather.PrjPcb/asar_feather.PcbDoc` to
   `Rev_2/backups/asar_feather.PcbDoc.pre-mount-fix` and check the md5 is 9909beed.
2. **Move the old microvia backup.** mark_microvias refuses while a backup exists, so move the existing
   `Asar_feather.PrjPcb/asar_feather.PcbDoc.pre-microvia` (md5 5cf6be9d, from the NPTH fix) to
   `Rev_2/backups/asar_feather.PcbDoc.pre-microvia_2026-12-01_npth-fix`.
3. **Run the three scripts.** Open the board, focus it, then run in this order and read each report:
   1. `AsarMountPlace.PrjScr` / PlaceMount. Expect "placed 11 of 11 parts", 0 pads off plan, and no rotation note.
      If not, Undo.
   2. `FeatherCopper_MountFix.PrjScr` / PlaceMountFix. Expect "removed 82 tracks and 42 vias, placed 37 vias and
      52 tracks", with no missing nets.
   3. `AsarMountSilk.PrjScr` / MoveMountSilk. Expect "moved 1 free text", 0 problems.
4. **Repour All** (L2-GND, L5-VCC3V3). This is mandatory: the old fills still carry the antipads of removed vias, and
   no antipads yet for the new ones.
5. **Rebuild connections.** Run `AsarSeriesRConn.pas` (RebuildConnections).
6. **DRC.** Run DRC with Component Clearance and 3D bodies ticked. Expect 0 violations. Save and close.
7. **Mark the microvias.** Run `python tools/mark_microvias.py Asar_feather.PrjPcb/asar_feather.PcbDoc --expect 1354`.
   Then run it again with `--verify`.
8. **Re-check in Altium.** Reopen the board, run DRC (expect 0) and save.
9. **Compare against the plan.**
   - Run `ASAR_MODEL=tools/route/mount_fix/model_saved_<md5>.json "C:/Program Files/KiCad/10.0/bin/python.exe" tools/route_model.py`.
   - Then run `python tools/route/npth_fix/compare_saved.py tools/route/mount_fix/model_saved_<md5>.json tools/route/mount_fix/model_placed.json`.
   - Expect MATCH (pads, tracks and vias as rounded multisets).
10. **Body gate.** Run `python tools/release_body_gate.py`. Expect PASS (it calls route_model and comps_from_board
    itself).
11. **Release follow-up (outside this folder):**
    - Apply `holeB/fab_notes_panel_rev2.diff`: the left edge stays free of tabs from y 7.3 to 20.3 for C168 and C161.
    - In the FAB NOTES:
      - add a change entry (Level 1 mounting-hole keepout; laser 1357 -> 1354, through 109, buried 315 -> 313);
      - re-run `fab_facts.py` for the via-in-pad census;
      - note that C11 is now about 1.2 mm inside the right edge, not 0.85 (the old figure was the conservative one).
    - Rebuild the CPL/BOM (`generate_pcbway_assembly.py`): R80 and R82 move to the Bottom, R136 and U10 turn, and
      seven parts move.
    - Rebuild the fabrication release (`package_fabrication_release.py`).

## Residual risks

- **Bottom X2 header housing.** The stock Feather header sits at r 2.54 nominal at A, C and D on the Bottom; at
  drawing tolerance that is about 2.34-2.39. It is unchanged and inherent to the Feather pinout. With headers
  fitted, a Bottom-side head, standoff or washer at A, C or D must be round and 4.7 mm or less across (4.5 mm in
  practice), or mount from the Top: a 5.0 mm face (r 2.50) overlaps the housing by about 0.11 mm at its length
  tolerance. (Corrected after the release review; this line first allowed 5.0 mm.)
- **X3 pads near C and D.** X3-B (no net, floating) is at 2.516 near C, with its mask opening at 2.475, inside the
  2.60 preference. X3-G3 (GND) is at 2.62 near D. A grounded or floating pad under a metal washer is benign; it is
  noted, not fixed.
- **Hex fasteners.** A 5 mm A/F hex reaches r 2.89 at its corners, which touches the new near-ring copper (LD3-A,
  U10, C164, R81-1, U4-8, C11-2) and, whatever the material, the bodies of U10 (2.620), U4 (2.685), C164 (2.726)
  and C161 (2.845). Use round heads, washers or spacers of 5.0 mm or less, nylon preferred, and no hex standoffs or
  nuts of any material (the hardware rule in `docs/mounting_holes.md`).
- **Hole B tolerance stack at the X1 tabs.** U10's body is 0.270 from X1-MP1 nominal and 0.195 at maximum
  tolerance. C168's is 0.315 from X1-MH1 nominal and 0.190 at maximum. Both pass the 0.25 body_check convention at
  nominal and neither overlaps at maximum; the Altium 3D-body clearance is U10 to X1 0.52, against the 10 mil rule.
  No closer site also clears the keepout (holeB/NOTES.md).
- **C168 (hole B).** The Buck1 output cap position is acceptable only while Buck1 stays unloaded, as designed in
  holeB.
- **VU (USB input) current path.**
  - At hole A, the new L3/L5 legs keep the saved board's 0.25 mm inner widths beside a 0.40 mm Bottom leg, so that
    spot is unchanged.
  - At hole B, the Top 0.40 mm trunk is gone. VU now reaches U8-1 on the Bottom only: 0.40 mm, then a 0.25 mm neck
    for 1.7 mm through the 0.50 mm gap at U7-3/R103-1, then 0.30 mm for 2.3 mm.
  - The neck is a single series path. Checked with route_conn: removing it splits VU into 2 islands.
  - With 35 um outer copper, that adds about 7 mOhm, which is under 10 mV at 1 A. The neck is short and heat-sunk
    by wide copper at both ends.
  - It is within the Width_PWR_U8 rule (min 0.2). Acceptable, but it is the one place where the fix trades
    copper cross-section for keepout.
- **Repour.** Step 4 is mandatory: without it, the old L2/L5 fill shorts the moved vias.
- **Scripts run in Altium on 2026-12-02** (superseded risk: when this was written they had not yet run). They had
  been statically checked (pas_check), reused only proven API, and refuse on any state mismatch; the result is
  `d341acbe`, measured equal to the plan.
- **Rev 1 not covered** by this merge. Only hole B has a Rev 1 port (holeB/rev1).
