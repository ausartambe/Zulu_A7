# Planner B (bottom R136): LD6 west of X1, U2 kept. Result

User request: "LD6 only, keep U2". U2 has not moved and the U2-54 stack at (31.75, 19.1) is kept. The VCC3V3 stack at (34.0, 19.7) is not touched.

Verdict: **variant `column` passes every gate_ld6 check (exit 0).** The `through` comparison variant fails (see the end of this file), so it is rejected.

## Side-flip API (checked before planning)
A component can be flipped to Bottom with `C.Layer := eBottomLayer` inside `BeginModify/EndModify`. This is proven on Fab B:
- FabB_SyncPlace.pas: PlaceAt/PlaceR, about lines 186-260.
- FabBLtcPlace.pas, FabBLtcPlace2.pas, FabB_TpsPlace.pas: about lines 25-27.

Trap: a flip can turn the part. FabB_SyncPlace's PlaceR handles this by retrying rot + 90·k until both pads land within 0.001 mm of where they should be. The apply script must do the same pad-anchored check for R136.

## Placement (place_ld6.py, `B/column/place/`)
| part | from | to | pads |
|---|---|---|---|
| LD6 LED0603 | (35.5000, 19.9700) r180 TOP | **(27.8000, 21.1000) r180 TOP** | K (26.9999, 21.1000), A (28.6001, 21.1000), 0.90x0.90 |
| R136 R0201 | (35.6000, 19.1000) r0 TOP | **(28.0500, 20.9500) r0 BOTTOM** | 1 VCC3V3 (27.7500, 20.9500), 2 NetLD6_A (28.3500, 20.9500), 0.30x0.30 |

- The place_ld6 calibration predicted 220 pads with a max error of 0.0001 mm.
- LD6 body to the X1 body: 0.6449 (rule 0.254).
- R136 body to C156: 1.1101.

## Plan (`B/column/plan_twin.json`, final_plan format, moves [])
Removed: 5 tracks and 6 vias, all from the harness OLD_* lists, matched exactly.

Removed tracks:
- FT L3 (34.15,19.4)-(34.45,19.7).
- NetLD6_A Top (35.9,19.1)-(35.9,19.45) and (35.9,19.45)-(35.9,20.05).
- VCC3V3 Top (35.3,19.1)-(35.575,19.175) and (35.575,19.175)-(35.575,19.6).

Removed vias:
- FT at (34.45,19.7): Top-L2 and L2-L3.
- VCC3V3 at (35.575,19.6): Top-L2, L2-L3, L3-L4 (buried 0.27) and L4-L5.
- That is 5 lasers and 1 buried.

The four old FT L3 tracks from U2-54 to (34.15,19.4) are kept.

Added: 19 tracks (16.404 mm) and 10 vias.

FT-RXTX-LED: 18 L3 tracks (15.364 mm) and 1 L4 track (1.040 mm), all w 0.0762. 4 vias:
- buried L3-L4 at (32.55,21.05) and (31.83,21.80);
- Top-L2 and L2-L3 at (27.25,21.10), inside LD6-K.

The route runs along y 19.40 / 19.62 / 19.47, turns at x 37.82, comes back at y 20.41 / 20.36, and then:
- drops to L4 for 1.04 mm to cross the CHAN11 / CHAN19 / N$BTN wall;
- runs on L3 at y 22.425 to the LD6-K stack.

NetLD6_A has no tracks. It is one 5-level column at (28.35, 20.95): Top-L2, L2-L3, L3-L4 buried 0.27, L4-L5, L5-Bot. The column sits inside both LD6-A (Top) and R136-2 (Bottom).
- The board already has 30 such full-depth 5-span sites, for example UART_FT_TXD (35.55,14.125) and GND (25.375,21.5).

VCC3V3 has no tracks: one L5-Bot laser inside R136-1 at (27.75, 20.95), to the L5 plane.

Via count by span:

| span | added | removed | net |
|---|---|---|---|
| buried L3-L4 | 3 | 1 | +2 |
| Top-L2 | 2 | 2 | 0 |
| L2-L3 | 2 | 2 | 0 |
| L4-L5 | 1 | 1 | 0 |
| L5-Bot | 2 | 0 | +2 |
| through | 0 | 0 | 0 |

Board totals:
- lasers 1337 -> 1339 (Top-L2 363, L2-L3 317, L4-L5 320, L5-Bot 339);
- buried 415 -> 417;
- through 324 -> 324.

## Silk (`B/column/spots.json`)
- Label "LD6": (23.98, 20.88) rot 0, h 0.80, stroke 0.15. Ink box (23.905, 20.805)-(26.188, 21.755). It sits west of LD6-K.
  - Worst gap: copper 0.3590, opening 0.3550 (C155-2).
  - 0.8117 from the LD6 body.
- Cathode dot: (27.05, 20.17), outer r 0.2, directly south of LD6-K.
  - 0.2800 to LD6-K copper and opening.
  - K is the nearest pad, with a lead of 0.1201 over C155-1 (0.4001). U2-63 is 0.6222.
  - Own body gap 0.33.
- Why the dot moved: the riding dot position (26.025, 21.075) takes the only label room. Measured label limits around the new LD6 position:
  - Above LD6, the X2 'C7' text leaves too little room. The old label spot (26.40, 21.88) overlapped 'C7' by -0.641.
  - Below LD6 are the U2 pins.
  - East of LD6 is the X1 body.
  - With the dot riding, scan_label.py tried 25,344 anchors and rotations: 0 passed.
  - With the dot under K, it tried 34,404: 330 passed.

## Gate (`gate_ld6.py B_column ... --spots`, exit 0; `B/column/gate/gate.txt`)
- inputs: current 4fbc32e5, pcb 5482fda2, base_moved b5eb378a, twin 08133ec4.
- placement PASS; base_moved PASS: only LD6-A, LD6-K, R136-1 and R136-2 moved.
- route_check (CLI, edge 0.30): 0 violations, 0 open.
- route_check_0.40 (SDRAM-D rules): 0 violations, 0 open.
- widthcheck: 0 of 19.
- judge: DRC 31 / 31 / 31, new 0, emit problems 0, open 0, through-in-SMD 0, duplicate tracks/vias 23/0 (same as current).
- prune_stubs: 0 tracks and 0 vias dead, 0 open after prune, result == judge result. route_conn: 0 open.
- drc_sdram: 31 -> 31, new 0.
- ownership: 3 clusters on FT-RXTX-LED, NetLD6_A and VCC3V3, 0 problems.
- edge_new: min 2.9369 (rule 0.40).
- copper_margin: 33 items, min 0.1219 (FT L3 (37.37,20.41)-(36.20,20.41) to the LED2 via (37.2,20.1)), 0 below 0.10.
  - Next tightest: 0.1222 to CHAN19 L3, 0.1239 (FT buried (31.83,21.80) to CHAN11 L3), 0.1269 to the LED2 buried via (33.35,20.75), 0.1338 to LED2 L3.
- hole_hole: min on a shared layer 0.2829 (rule 0.24).
  - 1 pair below 0.24 with no shared layer: FT buried L3-L4 (31.83,21.80) and GND Top-L2 (31.72,21.55), 0.1231. Allowed, and listed by the gate.
- through_over_smd: 0 (current 0); tangent 10 = 10.
- via_in_smd_new: 151 -> 154. All 4 new vias are fully inside their pads:
  - LD6-K 0.0499, LD6-A 0.0499, R136-1 0.0, R136-2 0.0.
  - The old LD6-K via-in-pad is gone.
- usb: hash 5d6a7101e77d43830ff03f6fe53fffd4 unchanged; P 14.7263 = N 14.7263; min gap 0.1500.
  - L2 voids within 0.10: 2 = 2, 0 new.
  - New Top copper within 0.20: 0.
- planeweb: L2 1442.31 -> 1442.31 mm2; L5 1415.58 -> 1415.40 mm2.
- body_check: 15 = 15. comp_clearance: LD6-X1 0.6449, R136-C156 1.1101.
- sliver: < 0.10: 0 = 0; < 0.11: 27 = 27; 0 new.
  - Mover webs: LD6-K to C155-1 0.2062; R136-1 to R136-2 0.2000 (Bottom, mask +0.05); LD6 mask 1:1 (e 0.0).
- silk: copper findings 0 -> 0, opening findings 15 -> 15; dot and label numbers as above.

## FT-RXTX-LED routing exploration (tools/router.py A*, explore_ft.py, `B/try/`)
The U2-54 L3 pocket is boxed in:
- on L3 by CHAN19, CLK-12M-FT, N$BTN, FT-PWREN# and the UART lines;
- on L4 by SD-DAT0..3;
- on Top by the USB pair.

Router results:
- clearance 0.10, slack 0.02: 8 vias, about 9.5 mm;
- clearance 0.10, slack 0: 4 vias, about 17.8 mm;
- clearance 0.09: 4 vias.

The minimum is 4 FT vias. The hand-adjusted route keeps 4 vias in 16.404 mm with a 0.1219 margin.

## Rejected comparison: `through` (`B/through/`, gate FAIL)
Setup:
- R136 at (28.05, 21.70) on Bottom.
- One through via (0.35/0.20) at (28.60, 21.82), with short Top and Bottom stubs.
- 21 tracks (17.401 mm) and 6 vias.

Gate failures:
- The through land overlaps R136-2 by 0.075 (through_over_smd 1).
- It is -0.1742 and -0.0009 from the FT L3 route.
- It is 0.0669 from CHAN11 on L4.
- DRC new 3.

It also breaks the first preference (no new through via). It was not reworked.
