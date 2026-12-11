# Fab B Rev 4 -- J1 move + 2.70 in board cut, planner C (via-minimal)

Verdict: gate_j1.py exit 0, PASS with 2 WARNs (both explained below, neither is a DRC or a
fabrication issue). Net via change is -3: 2070 -> 2067 vias. Of the removed copper, 9 vias and
most of the 53 tracks had to go because J1 or the cut forced it. Every escape via that still
clears the new J1 is kept. Six old J1 fan-out segments that still lie in a J1 channel are kept
and re-terminated, not ripped.

Read-only on the project. Nothing outside tools/route/rev4/j1/C/ was written. The live PcbDoc
was not read (APPLIED.txt is absent): place_j1 and gate_j1 ran on their default scratch copy of
the pre-JTAG backup (md5 e7c1957d, patched). No git writes. No __pycache__ was left behind.
Python ran as "python -B" with PYTHONDONTWRITEBYTECODE=1.

## Files (all LF, ASCII)

| file | md5 | what |
|---|---|---|
| spec.json | 07b2806b | placement spec for place_j1.py (outline 68.58, J1 plus 5 R0201) |
| place/base_moved.json | eb5dc131 | place_j1.py output (also model.json, placement.json, comps_j1.json, place_j1.log) |
| plan.json | 4475c6fa | twin plan, final_plan format: moves [], remove 53, remove_vias 9, tracks 51, vias 6 |
| spots.json | b6723b5a | Top title "ZULU A7" (40.30, 3.77); Bottom "REV 2.7" (49.00, 15.20), h 1.00, stroke 0.15, mirrored |
| build.py | abc61433 | builds plan.json from place/base_moved.json; removals are matched exactly (tolerance 2e-3, exactly one hit each) |
| cands.py / cands.txt | 11c6402a / 6c9510a8 | numeric site search, at least 3 candidates per moved part (section 6) |
| gate/ | gate.json 84731f41, result_model.json 4956b8ca | gate_j1.py run "C_v6": every report |
| work/ | - | scratch: quick checker ctool.py, plots, earlier plans v1-v5 and gate_v1 (the one FAIL run, see section 7) |

Reproduce, from Rev_4:

```
python -B tools/route/rev4/j1/place_j1.py tools/route/rev4/j1/C/spec.json tools/route/rev4/j1/C/place
python -B tools/route/rev4/j1/C/build.py tools/route/rev4/j1/C/plan.json tools/route/rev4/j1/C/place/base_moved.json
python -B tools/route/rev4/j1/gate_j1.py C_v6 tools/route/rev4/j1/C/place/base_moved.json tools/route/rev4/j1/C/plan.json tools/route/rev4/j1/C/spots.json tools/route/rev4/j1/C/gate
```

## 1. Placement (Bottom R0201 rotations: 0 = pin 1 west, 90 = pin 1 south, 270 = pin 1 north)

| part | from | to | pins |
|---|---|---|---|
| J1 (2X06, Top, rot 90) | (66.40, 12.70) | (65.13, 12.70) | columns x 63.86 / 66.40, rows 6.35 .. 19.05 |
| R26 JA1/PMOD-1 | (63.15, 5.65) r0 | (62.00, 5.65) r270 | JA1 (62.00, 5.95), PMOD-1 (62.00, 5.35) |
| R29 JA4/PMOD-4 | (63.15, 8.49) r0 | (62.00, 7.27) r270 | JA4 (62.00, 7.57), PMOD-4 (62.00, 6.97) |
| R32 PMOD-9/JA9 | (63.15, 11.33) r0 | (61.90, 10.25) r270 | PMOD-9 (61.90, 10.55), JA9 (61.90, 9.95) |
| R90 TDI/VCC3V3 | (63.15, 14.17) r0 | (61.82, 13.35) r90 | TDI (61.82, 13.05), VCC3V3 (61.82, 13.65) |
| R93 CTS#/VCC3V3 | (63.15, 17.01) r0 | (61.70, 17.65) r0 | CTS# (61.40, 17.65), VCC3V3 (62.00, 17.65) |

The placement gate re-derived every mover from the calibrated footprint model: 132 pads, maximum
error 0.00010 mm, placement.json agrees. J1 moved by exactly (-1.27, 0). The pin-1 dot and the
hidden designator / comment ride with J1. All movers' designators and comments were already
hidden, so they move hidden.

## 2. Routing (per net; "kept" = existing copper left untouched)

- PMOD-1. L4: J1-1 (63.86, 19.05), 45 deg to (65.13, 17.78), down the J1 column channel x 65.13
  to y 4.95, west to a new L4-L5 + L5-Bot pair at (62.40, 4.95), then Bottom 45 deg into R26-2.
  This replaces the old run, which went down x 66.40 (now J1's outer column), and the old pair
  at (63.85, 5.25), which sat 0.01 from the new J1-6.
- JA1. Kept TH (61.35, 6.20), then Bottom (61.75, 6.20) and 45 deg into R26-1.
- PMOD-4. Kept Bottom stub (63.90 -> 65.13, 11.43) out of J1-4. New: down the column channel to
  7.62, west along channel 7.62 to (62.65, 7.62), then 45 deg into R29-2. Length +4.08 mm.
- JA4. Kept TH (62.45, 9.10) and its Top run, then Bottom down x 62.45 to 8.02 and 45 deg into
  R29-1.
- PMOD-9. Kept Bottom channel-12.70 piece (64.25 -> 66.40). New: up into J1-9, and west to
  (62.70, 12.70), down x 62.70 to 10.75, 45 deg, then west into R32-1. Length +1.50 mm.
- JA9. Kept Bottom run to (61.62, 9.50), then up and 45 deg into R32-2.
- PMOD-3. L3 west out of J1-3 to x 62.70, down to 10.00, 45 deg to a new L3-L4 + L4-L5 + L5-Bot
  stack at (62.30, 9.60), the end of the kept Bottom run to R28-2. It replaces the old stack at
  (63.10, 9.70), which is now inside J1-5. Same 3 vias.
- PMOD-8. Kept TH (62.30, 11.00) and its Bottom run. New L3: up x 62.40 to channel 15.24; the
  kept L3 channel-15.24 piece (64.095 -> 66.40); then up into J1-8.
- PMOD-7. Kept stack (62.00, 9.00) and the L3 run x 61.96 up to 13.30. New: 45 deg to x 62.17,
  up to channel 17.78; the kept L3 channel-17.78 piece (63.68 -> 66.40); then up into J1-7.
  L3 lane order west to east: PMOD-7 62.17 | PMOD-8 62.40 | PMOD-3 62.70.
- PMOD-2. Kept stack (62.40, 8.30) and the L4 x 61.96 run with its 45 deg to (62.40, 11.65).
  New L4: x 62.65 up to 15.40, east to the kept diagonal (63.60, 15.40) -> (64.71, 16.51) into
  J1-2.
- PMOD-10. Kept stack (59.60, 14.60) and the Top channel-10.16 piece (63.54 -> 66.40). New Top:
  (59.60 -> 62.50, 14.60), 45 deg, down x 62.70, east into the kept piece, then up into J1-10.
  The old (59.60 -> 62.90, 14.60) had to go: its end was 0.089 from the new J1-3 octagon.
- TDI. The TH (62.85, 15.35) was 0.056 from J1-2 and had to go. The TH (62.75, 12.70) also goes;
  both are replaced by ONE new TH joint P (61.60, 12.30):
  - L3: (60.80, 17.40) -> (61.45, 16.75) -> x 61.45 -> P;
  - L4: kept x 61.76 run -> (61.76, 12.14) -> P;
  - Bottom: P -> (61.60, 12.83) -> R90-1.
- R90-2. VCC3V3 Bottom 0.20 strap up x 61.82 into the kept VCC3V3 TH (61.82, 17.00). No new via.
- TDO. Its old L3 diagonal (61.70, 8.80) -> (64.30, 3.72) crossed the new J1-6. New L3:
  (61.70, 8.80) -> (61.70, 4.30) -> 45 deg -> (63.18, 2.82) -> (63.18, 2.60), the end of the kept
  y 2.60 run. It arrives from the north so the joint is 90 deg, not 45. It passes the TDI TH
  (61.76, 3.72) at 0.155.
- UART_FT_CTS#. Kept L4-L5-Bot stack (61.10, 17.35), then one 45 deg Bottom leg into R93-1.
- R93-2. VCC3V3 0.20 strap down to the same kept TH (61.82, 17.00). No new via.
- VCC3V3 THs. (63.44, 16.58) and (63.44, 13.74), with their straps, are removed (old R93-2 /
  R90-2 pull-up vias). Their hole-to-hole gap to J1's holes would be -0.18 / -0.13.

Widths: 0.0762 on every signal (as the existing nets). 0.20 on the VCC3V3 Bottom straps.
widthcheck: 0 violations in 51 tracks.

## 3. Counts

- Tracks: removed 53, added 51. Length removed 82.60 mm, added 86.69 mm.
- Vias: removed 9, added 6, net -3.
  - Removed: PMOD-1 L4-L5 + L5-Bot; PMOD-3 L3-L4 + L4-L5 + L5-Bot; TDI TH x2; VCC3V3 TH x2.
  - Added: PMOD-1 L4-L5 + L5-Bot; PMOD-3 L3-L4 + L4-L5 + L5-Bot; TDI TH x1.
  - Board totals: through 327 -> 324, lasers 1334 -> 1334, buried 409 -> 409, all vias 2070 -> 2067.
- Touched nets: 15 (JA1, JA4, JA9, PMOD-1/2/3/4/7/8/9/10, TDI, TDO, UART_FT_CTS#, VCC3V3).
  - Removed tracks per net: PMOD-7 7; PMOD-1, PMOD-2, PMOD-3, PMOD-8, PMOD-10 and TDI 5 each;
    PMOD-9 4; PMOD-4, JA4, TDO, CTS# and VCC3V3 2 each; JA1 and JA9 1 each.
  - Added tracks per layer: Bottom 21, L3 17, L4 8, Top 5. Nothing on L2 or L5 (ownership PASS).
- Net length change (mm, gate "pmod"): PMOD-1 +0.06, PMOD-10 -0.27, PMOD-2 -0.19, PMOD-3 -0.64,
  PMOD-4 +4.08, PMOD-7 +0.33, PMOD-8 -0.06, PMOD-9 +1.50, JA1 -0.84, JA4 +0.94, JA9 -2.02.
- Kept escape vias: JA1 TH, JA4 TH, PMOD-2 stack, PMOD-7 stack, PMOD-10 stack, PMOD-8 TH, CTS#
  stack, TDI TH (61.76, 3.72), VCC3V3 TH (61.82, 17.00) and (61.82, 19.84).
- Kept old J1 fan-out segments, re-terminated: PMOD-4 Bottom, PMOD-9 Bottom, PMOD-10 Top,
  PMOD-8 L3, PMOD-7 L3, PMOD-2 L4.

## 4. Gates (gate/gate.txt, exit 0, verdict PASS)

All 35 checks PASS except 2 WARN:
- inputs, placement, base_moved and outline.
  - outline: east 68.58; Board6, region and Mech-1 edge on the new rectangle.
  - L2 / L5 pullback 0.25 on all 4 edges, the same as measured before. Polygons east 68.33.
- route_check (official, edge 0.30): 0 violations, 0 open.
- route_check_0.40: 0 violations, 0 open.
- widthcheck: 0 / 51.
- judge.
  - drc: unmoved base 34, result 34, new 0.
  - emit problems 0, open 0, through-in-SMD 0, duplicate tracks / vias 23 / 0 (current 23 / 0).
- prune_stubs: 0 dead tracks, 0 dead vias.
- route_conn: 0 open.
- drc_sdram: new 0.
- sdram: 55 nets, 529 tracks / 112 vias, identical.
- usb: hash 8e4660cf3c4d702dc00fb57ce9212718 unchanged; P 12.1863, N 12.1863, min gap 0.1500;
  0 new L2 voids.
- ownership: 15 nets, 19 clusters, nothing on L2 / L5.
- via_types: L4-L5 2, L5-Bot 2, buried L3-L4 1, through 1.
- lasers: 1334 -> 1334 (mark_microvias --expect 1334).
- edge_new 1.2402 (rule 0.40) and edge_all 1.2402.
- copper_margin: min 0.1369, 0 below 0.10.
- hole_hole: min 0.347 (rule 0.24).
- through_over_smd: 0 new.
- via_in_smd_new: 0 new.
- g_ring 0; keepouts 0 new.
- octilinear: 0 off-45; 45 junctions, 0 under 90 deg; 0 tracks under 0.06.
- planeweb.
  - L2 main 1440.57 -> 1410.07 mm2; L5 1414.57 -> 1383.31 mm2.
  - That is mostly the cut: 1.27 x 24.9 = 31.6 mm2 per plane. Off-main objects 0 -> 0.
- body_check: 18 -> 18 findings, 0 new.
- comp_clearance: 0 new below 0.254.
- sliver: 0 webs under 0.10; 27 -> 27 under 0.11; 0 new.
- outside: J1 body east x 67.67, Mech 7 67.7716, overlay ink east-most 62.33.
- silk: copper findings 0 -> 0, opening 20 -> 20.
- mating: 0 fails, 0 warns.

WARN 1 -- hand_gap, Top side only.
- J1-1 / J1-2 to the R4 array (Top, x 60.15) are 2.3203, against the Rev 2 Top 3.5903.
- This is the direct geometric result of moving J1 1.27 mm toward R4: 3.5903 - 1.27 = 2.3203.
  No SMD pad was placed anywhere near J1 on Top.
- J1 is a through-hole header soldered from the Bottom, and 2.3 mm is ample iron clearance on
  the body side.
- Bottom side is 0.7702, above the Rev 2 Bottom 0.5902.

WARN 2 -- relief, J1-5 (GND) has 3 of 4 L2 spokes in the model.
- The -x spoke is cut by the kept JA4 TH (62.45, 9.10): margin -0.0828 against the 0.175
  plane clearance.
- J1-11 (GND), J1-6 and J1-12 (VCC3V3) keep 4 / 4. The PMOD-1 laser that blocked J1-6 in the
  J1-only run is gone.
- Clearing the spoke needs the JA4 TH at least 0.425 from (62.72, 8.89). Every such spot clashes:
  - with the PMOD-7 stack (62.00, 9.00), copper -0.06 at (62.25, 8.90);
  - with the PMOD-2 stack (62.40, 8.30);
  - or with the kept PMOD-3 Bottom run (61.95, 9.04) -> (62.30, 9.60): 0.057 at (62.40, 9.25).
- Fixing it means re-routing PMOD-3 and PMOD-7 as well: more rips and vias, against Strategy C.
- Electrically the GND pin is still well connected: three 0.15 mm spokes, plus J1-11 at four,
  carry a Pmod's < 1 A with negligible drop. Three spokes also make J1-5 a little easier to
  hand-solder. Left as WARN.

## 5. Margins

Hand-solder gap, J1 exact copper to SMD pad copper (Bottom). Minimum 0.7702: J1-6 / R26-1 and
J1-6 / R29-2. Rev 2 minimum 0.5902; hard limit 0.50.

| pair | gap |
|---|---|
| J1-6 / R26-1, J1-6 / R29-2 | 0.7702 |
| J1-1 / R93-2 | 0.8305 |
| J1-6 / R26-2 | 0.8589 |
| J1-4 / R32-1 | 0.9082 |
| J1-2 / R93-2 | 0.9295 |
| R90 | 0.9502 (search figure) |

Top: 2.3203 (J1-1 / R4-5), see WARN 1.

Copper margins. New copper to other nets, minimum 0.1369. That value occurs three times:
- PMOD-7 L3 to VCC3V3 TH (61.82, 17.00);
- TDI L3 to CLK-12M-FT TH (61.10, 13.00);
- TDO L3 to JA1 TH (61.35, 6.20).

Next nearest:
- P to PMOD-7 L3: 0.1469;
- PMOD-3 stack to PMOD-2 L4: 0.1519;
- PMOD-7 / PMOD-8 L3: 0.1538;
- TDO to TDI TH: 0.1546;
- R32-2 to the PMOD-3 laser: 0.1702;
- R29-1 to PMOD-4: 0.1740;
- J1-3 / J1-4 to the x 62.70 runs: 0.1821 (Top, L3, Bottom);
- R32-1 to PMOD-8 TH: 0.2155;
- R90-2 to R5-2: 0.2508.

Holes: new vias to any hole on a shared layer, minimum 0.347 (PMOD-3 stack / JA4 TH; rule 0.24).
P to the CLK-12M-FT TH is 0.685.

Bodies (Altium Component Clearance 0.254):

| part | nearest body | gap |
|---|---|---|
| R26 | R25 | 0.4501 |
| R29 | R28 | 0.8918 |
| R32 | R31 | 0.7207 |
| R90 | R5 | 0.4581 |
| R93 | R92 | 0.3400 |
| J1 | R4 | 2.49 |

Mask webs: none under 0.10 (sliver gate). From the search figures, the nearest webs of the moved pads are:
R90 0.1507 (R5-2); R26 0.2001; R93 0.2400; R32 0.4201; R29 0.5888.

Edges (new outline 68.58 x 25.40):
- J1 pad copper to the east edge: 1.2402 (equal to CURRENT to its own edge).
- J1 outer column centre to the east edge: 2.1800 (Rev 2 2.18).
- J1 body east 67.67 (0.91 inside); Mechanical 7 outline 67.7716 (0.8084 inside).
- New tracks / vias to the east edge: 2.1419 (the x 66.40 risers into J1-7 .. J1-10).
- New copper to the south edge: 2.5619 (TDO at y 2.60); to the north edge: 5.4102 (J1-1 pad);
  to the west edge: 59.56.
- Whole board after the cut, per edge, minimum copper (all pre-existing):
  - west 0.3899 (C78-1);
  - south 0.2619 (ANALOG-IO0 L4);
  - east 1.2402 (J1-12);
  - north 0.2619 (FPGA-TCK L4).
- Polygons: L2 / L5 east vertex 68.33 = edge - 0.25.

Silk:
- Title "ZULU A7" at (40.30, 3.77): box [40.21, 3.68, 49.0567, 5.16], worst 0.394 to silk text
  C19 (copper and opening metric).
- "REV 2.7", Bottom, mirrored, h 1.00 / stroke 0.15, at (49.00, 15.20): box
  [42.2583, 15.125, 49.075, 16.275]. Worst copper 0.375 (R134-2), opening 0.325 (R134-2).
  13.8452 from J1's pads.
- J1 pin-1 dot at (62.13, 19.05): copper 0.5902, opening 0.5402 to J1-1, and J1-1 is its nearest
  pad.

## 6. Site search (Strategy C: numeric, at least 3 candidates per part)

cands.py ran on place/base_moved.json + plan.json; the full table is in cands.txt (runtime 1 min
59 s).

What was searched:
- Sites: every R0201 site in the free Bottom area round J1, at all four rotations.
  - Strip x 61.60..62.60 by y 5.00..19.60 on a 0.05 grid.
  - South band y 2.30..5.00 and north band y 19.70..22.40, both x 61.60..66.00, on a 0.10 grid.
  - The chosen site was added if it fell off the grid.
- Environment: the result, with the part's own pads and its own nets' added copper removed.
- Feasible means all of:
  - hand gap >= 0.5902 (the Rev 2 Bottom minimum);
  - copper to other nets >= 0.10;
  - mask web >= 0.10;
  - R0201 body >= 0.254 from other Bottom bodies;
  - no through-via land over the pads.
- Rank, in order:
  1. new vias needed;
  2. straight pin-to-portal legs blocked by other-net Bottom copper;
  3. estimated route length;
  4. larger hand gap.
- Portals:
  - the kept escape via or track end;
  - the J1 channel mouths, with the channel length already counted;
  - PMOD-1's L4 run plus its 2 lasers;
  - VCC3V3: a kept VCC3V3 TH by strap, or one new L5-Bot laser (= 1 via).
- Route lengths are straight-line octilinear estimates, so differences under about 1 mm are noise.

Results (feasible counts are site x rotation; "hand" is the hand-solder gap):

| part | feasible | chosen site | chosen numbers | best-ranked alternatives |
|---|---|---|---|---|
| R26 | 7621 | (62.00, 5.65) r270, rank 42 | vias 2 (PMOD-1 pair), blocked 0, route 18.68, hand 0.7702, cu 0.3001, web 0.2001, body 0.4501 | #1-#8 (63.60..64.30, 4.60) r0: route 18.61, hand 0.6602 |
| R29 | 8290 | (62.00, 7.27) r270, rank 404 | vias 0, blocked 0, route 10.16, hand 0.7702, cu 0.6215, web 0.5888, body 0.8919 | #1 (62.15, 8.40) r270: route 8.74, hand 0.6202, cu 0.1316. #5 (62.05, 8.30) r270: hand 0.7202, cu 0.1316. #7 (62.15, 8.00): hand 0.6202, cu 0.4145 |
| R32 | 7661 | (61.90, 10.25) r270, rank 159 | vias 0, blocked 0, route 8.29, hand 0.9082, cu 0.1702, web 0.4201, body 0.7207 | #1 (61.90, 11.00) r270: route 7.24, cu 0.1119, web 0.1001. #2 (62.25, 10.15) r180: route 7.60, hand 0.6083. #6 (62.05, 10.00) r180: hand 0.6437, cu 0.1000 |
| R90 | 9357 | (61.82, 13.35) r90, rank 77 | vias 0, blocked 0, route 4.19, hand 0.9502, cu 0.2507, web 0.1507, body 0.4581 | #1 (61.65, 12.95) r90: same route, hand 1.1247. #4 (61.75, 15.25) r90: hand 1.0754 |
| R93 | 9047 | (61.70, 17.65) r0, rank 6 | vias 0, blocked 0, route 1.15, hand 0.8303, cu 0.3400, web 0.2400, body 0.3400 | #1 (61.60, 17.60) r0: route 0.97, hand 0.9418, web 0.1900, body 0.2900 |

The quoted alternatives are the top ranks plus a few further down that show the hand-gap or
margin trade-off.

Why each chosen site beats the higher-ranked ones:
- R26: same via count and route class as the top ranks (2 vias, 0.07 mm longer). It has a larger
  hand gap (0.7702 against 0.6602).
- R29: 1.4 mm more PMOD-4 (estimate) buys hand gap 0.7702 against 0.6202 and copper 0.62 against
  0.13. The top sites squeeze between the JA4 TH and the kept PMOD-3 Bottom diagonal.
- R32:
  - #1 straddles the kept PMOD-8 Bottom track: a track under the 0201 between its pads, at
    copper 0.112 and mask web 0.100. Rejected for DFM.
  - The r180 sites lose 0.23..0.30 of hand gap for about 0.6 mm of route.
- R90: every top site ties on vias and route and differs only in hand gap (all far above the
  board minimum 0.7702). x 61.82 gives a straight VCC3V3 strap into the kept TH (61.82, 17.00).
  Every south-band site (next to the TDI TH (61.76, 3.72)) needs a new L5-Bot laser, so the
  via-first ranking puts it below all the 0-via sites. That variant is work/build_south_r90.py.
- R93: #1-#5 sit 0.29 from R92's body (web 0.19). The chosen site keeps 0.34 / 0.24.

R26-R93 positions in the plan were set by routing first; the search confirms each is feasible
and that no higher-ranked site saves a via.

## 7. Deviations from "minimum rip" and why

- TDI TH (62.75, 12.70) was not itself in J1's copper: it was 0.196 to J1-4. It is still removed.
  TDI had to lose (62.85, 15.35), which cut the R4-3 L3 branch off from the rest of the net, so a
  new joint was needed in any case. One TH at P replaces both old THs and gives R90 its Bottom
  access. Net -1 via, and channel 12.70 is freed for PMOD-9 (Bottom) and PMOD-10 (Top).
- PMOD-7 L3 diagonal (61.96, 13.30) -> (62.55, 13.89) was clear of J1 but would cross the new
  PMOD-8 lane x 62.40.
  - The L3 lane order is forced by where the nets start and end. PMOD-8 starts at TH
    (62.30, 11.00), in the south. PMOD-3 goes south from J1-3. PMOD-7 comes from the west run
    x 61.96.
  - Only the order 62.17 / 62.40 / 62.70 has no crossings.
- PMOD-10 Top (59.60 -> 62.90, 14.60) was clear of the J1 squares but 0.089 from the J1-3
  octagon chamfer (rule 0.09). It is re-laid shorter on the same line.
- TDO (63.18, 2.60) -> (64.30, 3.72): the partner of the forced diagonal; its end would dangle.
- First gate run (work/gate_v1): one FAIL. A 45 deg acute joint at (63.18, 2.60) on TDO, where
  the new run doubled back onto the kept y 2.60 track. Fixed by arriving from the north.
  Margins were also widened in steps:
  - R26 / R29 moved 0.10 west: hand gap 0.6702 -> 0.7702.
  - The x 62.75 Top / Bottom runs became x 62.70: 0.1321 -> 0.1821.
  - R93 moved next to its CTS stack: CTS# leg 1.20 -> 0.42 mm, hand gap 0.62 -> 0.83, VCC strap
    to the nearer TH.
  - R90 moved from the south band (beside the TDI TH (61.76, 3.72), with a new L5-Bot laser) to
    beside P (the strap reuses the kept VCC3V3 TH). That saves one via.
    - The south-band variant is kept as work/build_south_r90.py.
    - It also gated clean in the quick checker: net vias -2, hand gap 1.77.

## 8. Risks / notes for the owner

- PMOD-4 is now 4.08 mm longer, routed down the J1 column channel and channel 7.62 between the
  VCC3V3 / GND pin rows. A Pmod I/O at a few MHz with a series R: no SI concern.
- Three J1-row channels carry one Bottom track each, between TH pads at 0.292:
  - column channel x 65.13: PMOD-4;
  - channel 7.62: PMOD-4;
  - channel 12.70: PMOD-9.
  Fine for wave/hand soldering with the mask web. A careless hand-soldering iron could bridge,
  though the tracks are under solder mask.
- The x 62.70 runs sit 0.1821 from J1-3 / J1-4 on Top, L3 and Bottom (rule 0.09).
- R90 / R93 VCC3V3 now share the VCC3V3 TH (61.82, 17.00) with R92. Pull-up currents are uA.
- J1-5 relief 3 / 4 (WARN 2). Top hand gap 2.32 to R4 (WARN 1).
- Everything was measured on the router model and the scratch PcbDoc patch. The real Altium
  application still needs DRC with the board's own rules, after the owner applies it.
