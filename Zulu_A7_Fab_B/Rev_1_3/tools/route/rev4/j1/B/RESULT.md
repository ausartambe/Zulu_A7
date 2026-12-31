# Fab B Rev 4 -- J1 move + 2.70 in board -- planner B (Strategy B: re-pack)

Verdict: gate_j1.py B **PASS** (34 PASS, 1 WARN, 0 FAIL), exit 0, run 2026-12-11 on the final files below.
The only WARN is the Top-side J1 to R4 hand gap (2.3203 vs Rev 2 3.5903). That gap is set by J1's 1.27 mm move
against the R4 array, which did not move. J1 is soldered from the Bottom, so this does not limit soldering. Every
number below was measured by the gate or by `v6/measure.txt`; nothing is estimated unless it is marked as a guess.

## Final files (all in tools/route/rev4/j1/B/v6/)

| file | md5 | what |
|---|---|---|
| spec.json | 650ec78e780de3e1175aa9538f297064 | place_j1 spec |
| place/base_moved.json | cca12d47b57e0aabeaa29119fa937c7c | place_j1 output (CURRENT 024ff3fc + movers + east 68.58) |
| plan.json | 3fb3ee95753735cbcd2aa928facd1db4 | twin plan: moves [], remove 78, remove_vias 23, tracks 70, vias 8 |
| spots.json | 9748eaff5e5eddcbf796e5a67edee9aa | title ZULU A7 (Top), REV 2.7 (Bottom, mirrored), J1 dot info, hide_designators [] |
| manual_src.json / manual.json | ea805bcc / ef424022 | the hand-drawn copper (polylines / emitted segments) |
| cfg.json | e42493ab | rip config (extra rips, kept base copper) |
| gate/ , gate.log | | gate outputs (gate.txt, gate.json, judge/, result_model.json ...) |
| measure.txt , final_layers.png | | margin / hand gap / edge numbers; Bottom, Top, L3, L4 east-end plot |

Re-run from Rev_4:
`PYTHONDONTWRITEBYTECODE=1 python -B tools/route/rev4/j1/gate_j1.py B tools/route/rev4/j1/B/v6/place/base_moved.json tools/route/rev4/j1/B/v6/plan.json tools/route/rev4/j1/B/v6/spots.json <out>`

Tools I wrote (B/): blib.py (rip set), mk_manual.py (polylines to segments), route_B.py (router driver; the final run
routes nothing, so all copper is drawn by hand), simplify_B.py (octilinear simplifier with exact clearance checks),
build_plan.py (exact-match removals copied from base_moved, plus a stub prune using compose_plan/prune_stubs),
gapcheck.py, sites.py, plotB.py. Earlier iterations v1 to v5 were deleted. Their lessons are under "Iterations".

## Placement (all Bottom, 0201)

| part | net pads | old origin | new origin, rot | grid role |
|---|---|---|---|---|
| J1 | Pmod 2x6 TH | (66.40, 12.70) r90 Top | (65.13, 12.70) r90 Top | exactly 1.27 W; outer column to the east edge 2.1800 (Rev 2 2.18) |
| R90 | TDI pull-up | (63.15, 14.17) r0 | (61.10, 2.81) r180 | extends the x 61.10 column (R25..R99) south |
| R93 | CTS# pull-up | (63.15, 17.01) r0 | (61.10, 22.59) r180 | extends the x 61.10 column north (mirror of R90: 25.40 - 2.81 = 22.59) |
| R26 | JA1 / PMOD-1 | (63.15, 5.65) r0 | (63.1501, 22.59) r0 | in the R93 row, north of J1-1, x kept |
| R29 | JA4 / PMOD-4 | (63.15, 8.49) r0 | (61.10, 9.85) r180 | x 61.10 column, between rows 8.49 and 11.33; JA4 pad east |
| R32 | PMOD-9 / JA9 | (63.15, 11.33) r0 | (59.05, 9.85) r180 | x 59.05 column, same row; JA9 pad west on the JA9 trunk |

R4 was not moved; doing so is not worth it (see Risks). The old x 63.15 column is gone, so no SMD part is left
between the x 61.10 column and J1.

## Gate lines (v6)

- inputs: PASS. current 024ff3fc, pcb e7c1957d (patched), base_moved cca12d47, twin 3fb3ee95 (78+23 removed,
  70+8 added), spots 9748eaff. Outline east 68.5800 (2.7000 in). comps_jtag matches the post-JTAG Components6 for
  207 parts.
- placement: PASS. The footprint model was calibrated on 132 pads, max error 0.00010; placement.json agrees.
- base_moved: PASS. 22 moved pads; board 69.85 to 68.58 x 25.40.
- outline: PASS. Board6, region and Mech 1 are on the new rectangle. L2 and L5 polygons are [0.25..68.33] x
  [0.25..25.15], a 0.25 pullback on every edge.
- route_check (CLI, edge 0.30): PASS, 0 violations, 0 open. route_check_0.40: PASS, 0 violations.
- widthcheck: PASS, 0 of 70 tracks. All added tracks are 0.0762, the signal class.
- judge: PASS. drc unmoved 34 / result 34, new 0. through-in-SMD 0; duplicates 23/0, the same as CURRENT.
- drc_sdram: PASS. Current 34, result 34, new 0. sdram: 55 nets, 529 tracks and 112 vias identical to CURRENT.
- prune_stubs: PASS, 0 dead. route_conn: PASS, 0 open.
- ownership: PASS. 15 nets: JA1, JA4, JA9, PMOD-1/2/3/4/7/8/9/10, TDI, TDO, UART_FT_CTS#, VCC3V3. 17 clusters.
- via_types: PASS. New vias: laser L5-Bot 4, laser L4-L5 2, through 2.
- lasers: PASS. Lasers 1334 to 1328 (mark_microvias --expect 1328): Top-L2 361 to 358, L2-L3 319 to 316,
  L4-L5 320 to 319, L5-Bot 334 to 335, buried 409 to 406, through 327 to 321. Total vias 2070 to 2055 (-15).
- edge_new: PASS, min 1.2402 (J1-7..12 pads). edge_all: PASS. East 1.2402 (CURRENT to its own edge 1.2402).
  Board minima per edge are unchanged objects: west 0.3899, south 0.2619, north 0.2619. 0 objects outside.
- copper_margin: PASS. 160 items, min 0.1124, 0 below the 0.09 rule, 0 below the 0.10 aim.
- hole_hole: PASS, min 0.8253 (rule 0.24).
- through_over_smd: PASS. 0 overlapping (current 0); 10 tangent (current 10); 0 new tangent.
- via_in_smd_new: PASS. 3 new microvia-in-pad (R90-2, R93-2, R26-1), all fully inside the pad.
- hand_gap: **WARN**. Top min 2.3203 (J1-1 to R4-5; Rev 2 3.5903). Bottom min 1.3704 (J1-1 to R99-2, the
  unchanged x 61.10 column; Rev 2 0.5902). 0 pairs below 0.50.
- g_ring: PASS, 0. keepouts: PASS, 0 / 0.
- usb: PASS. Hash 8e4660cf3c4d702dc00fb57ce9212718 unchanged; P = N = 12.1863; gap 0.1500.
- octilinear: PASS. 70 tracks, 0 off-angle, 0 exempt, 56 junctions, 0 under 90 deg, 0 tracks under 0.06 mm.
- planeweb: PASS. L2 main 1440.57 to 1411.56 mm2, L5 main 1414.57 to 1384.47 mm2 (the cut is about 1.27 x 24.9).
  Off-main objects 0 to 0.
- relief: PASS. J1-5, J1-11, J1-6, J1-12, JP3-3 and JP4-3 all have 4 of 4 spokes.
- body_check: PASS, 18 findings (current 18), 0 new.
- comp_clearance: PASS. Nearest: J1 2.49 (R4); R26 1.45 (R93); R29 1.06 (R28); R32 1.06 (R27);
  R90 0.12 (X2[21-30], rule 0.05); R93 0.12 (X2[1-10], rule 0.05).
- sliver: PASS. 0 webs below 0.10; 27 below 0.11 (current 27); 0 new or changed below 0.11.
- outside: PASS. J1 body east x 67.67 (0.91 inside); J1 Mech 7 east 67.7716; overlay ink east-most 62.33;
  polygons east 68.33.
- silk: PASS. Findings: copper 0 to 0, opening 20 to 20 (details under Title).
- mating: PASS. 0 fails, 0 warns. J1 mates up out of the Top; outer column to the edge 2.1800; body east 67.67.

## Margins

J1 to SMD hand gap (copper to copper):
- Gate, exact octagons: Bottom minimum 1.3704. Rev 2 Bottom minimum was 0.5902, so iron access is 2.3x Rev 2.
  Top minimum 2.3203 (R4, WARN).
- Per mover, with J1 pads as their 1.8796 model squares (a lower bound; measure.txt): R29 1.3702 (J1-5),
  R26 2.4502 (J1-1), R90 2.8073 (J1-6), R93 2.8073 (J1-1), R32 3.4202 (J1-5).

Edge distances (copper edge to the new outline):
- J1 pads to the east edge: 1.2402. J1 outer column centre to the east edge: 2.1800.
- Movers' pads:
  - R26: N 2.6600, E 4.9800
  - R93: N 2.6600, E 7.0300
  - R90: S 2.6600, E 7.0300
  - R29: S 9.7000, N 15.4000, E 7.0300
  - R32: S 9.7000, N 15.4000, E 9.0800
- New tracks and vias, per edge:
  - east: 1.2402 (J1 pads; the nearest new track is the PMOD-7/8/9/10 entries into the outer column at x 66.40)
  - north: 2.6600 (VCC3V3 laser in R93-2)
  - south: 2.5619 (TDO L3 at y 2.60)
  - west: none near (all new copper is at x >= 55.31)
- Whole board (gate edge_all): west 0.3899, south 0.2619, north 0.2619. These are unchanged objects.

Copper (gate copper_margin; the 10 smallest new or moved items are in measure.txt):
- 0.1124: PMOD-7 Bottom diagonal to the CHAN19 L5-Bot via (60.00, 12.80)
- 0.1252: R32-2 (JA9) to the VCC1V8 through via (58.30, 10.00)
- 0.1289: PMOD-2 to PMOD-4 (Bottom)
- 0.1301: PMOD-10 Top to the LED0_R via (60.40, 13.10)
- 0.1301: PMOD-7 to the JA8 laser (58.70, 11.80)
- 0.1319: PMOD-8 to R31-2
- 0.1319: PMOD-7 to R5-2
- Everything else: >= 0.1338

Holes: min hole-to-hole on a shared layer is 0.8253 (rule 0.24).

## Routing (all hand-drawn, octilinear, w 0.0762)

- PMOD-1, Bottom, 0 vias: R26-2 (63.45, 22.59) to (63.86, 22.18) to J1-1. Length 17.87 to 3.71 mm; vias 2 to 0.
- JA1, L4: the base L4 hop (59.1, 7.9) to (61.35, 6.2) and its stack at (59.1, 7.9) are kept. A new L4 trunk runs
  (61.35, 6.2) to (61.75, 6.6) to x 61.75 up to 16.1, then to (62.4, 16.75), up x 62.4 to 22.14, then to
  (62.85, 22.59). There it meets an L4-L5 + L5-Bot laser stack in R26-1 (filled via-in-pad). The old through via
  (61.35, 6.2) is removed. Length 14.17 to 29.59 mm; vias 8 to 9.
- JA4: the base Top route is kept up to (61.7, 9.85) and runs straight on Top to a new through via (62.45, 9.85).
  Bottom then goes straight to R29-1 (61.40, 9.85). The old through via (62.45, 9.1) is removed: in the moved J1
  position its L2 void cut J1-5's west GND spoke (v4 measured relief J1-5 4 to 3). Vias 6 to 6.
- JA9, Bottom: (57.5, 9.5) to (58.4, 9.5) to R32-2 (58.75, 9.85). Length 14.08 to 8.77 mm.
- PMOD-9, Bottom, 0 vias: R32-1, then E along y 10.80, N along x 62.40, then through the J1-4/J1-3 channel at
  y 12.70 and the column gap at x 65.13 into J1-9. Length 6.31 to 9.34 mm.
- PMOD-4, Bottom, 0 vias: R29-2, N to y 10.36, E, then 45 deg into J1-4.
- PMOD-8, Bottom: under R31 at y 11.01, N along x 62.13, then through the J1-3/J1-2 channel at y 15.24 and the
  column gap into J1-8. Vias 1 to 0.
- PMOD-7, Bottom: R30-1, NE past the JA8 laser and the CLK-12M-FT via, N along x 61.90 / 62.60, then through the
  J1-2/J1-1 channel at y 17.78 into J1-7. Vias 3 to 0; length 18.98 to 12.53 mm.
- PMOD-3: Bottom stub from R28-2 to an L5-Bot + L4-L5 stack at (62.10, 8.725), then L4 along x 62.10 and 45 deg
  into J1-3 (TH). Vias 3 to 2.
- PMOD-2: Bottom from R27-2 between PMOD-4 and PMOD-9 to a through via at (62.475, 10.875), then Top along
  x 62.475 and 45 deg into J1-2. Vias 8 to 1.
- PMOD-10, Top: from the kept base Bottom escape and stack at (59.60, 14.60), past the LED0_R / CLK-12M-FT vias,
  then 45 deg into the J1-5/J1-4 gap at y 10.16 (0.29 to each pad) and into J1-10. Vias 5 to 5 (the kept stack).
- TDI: R90-1 on Bottom to the kept through via (61.76, 3.72), then L3 along x 61.95 up to (60.80, 17.40). The
  L4 trunk (61.76, 3.72)-(61.76, 11.71), the L4 / L3 / Bottom loop and both through vias by J1 are removed.
- TDO, L3: (55.35, 2.60) to (60.60, 2.60), then x 61.35 up to (61.70, 11.40), replacing the detour through the
  old JP4-2 site.
- UART_FT_CTS#, Bottom: (61.10, 17.35) to x 62.25, N, then 45 deg into R93-1.
- VCC3V3: one L5-Bot laser in each of R90-2 and R93-2. The two old through vias next to J1 (63.44, 13.74 and
  16.58), which now fall inside J1's new pads, are removed with their straps.

Counts:
- Removed 78 tracks + 23 vias. Added 70 tracks + 8 vias:
  - 2 VCC3V3 lasers-in-pad
  - JA1 L4-L5 + L5-Bot stack in R26-1
  - PMOD-3 L4-L5 + L5-Bot stack
  - JA4 through
  - PMOD-2 through
- Board vias 2070 to 2055 (through 327 to 321). Pmod-side nets (PMOD-1/2/3/4/7/8/9/10) carry 8 vias at 3 sites (PMOD-2 through,
  PMOD-3 stack, PMOD-10 kept 5-laser stack), down from 22 vias.

## Title

- Top: "ZULU A7" at (40.30, 3.77), 1.30 / 0.18, the old text centre kept. Box [40.21, 3.68, 49.0567, 5.16].
  Worst gap 0.394 (text C19) in both metrics; 3.68 to the edge.
- Bottom: "REV 2.7", mirrored, at (49.00, 15.20), 1.00 / 0.15 (the Rev 3 "REV 2.6" precedent size). Box
  [42.2583, 15.125, 49.075, 16.275]. Worst copper 0.375 and opening 0.325 (R134-2); 9.125 to the edge; 13.8452
  from J1's pads (no iron conflict).
- J1 pin-1 dot rides with J1 from (63.40, 19.05) to (62.13, 19.05). Copper 0.5902 and opening 0.5402 to J1-1, the
  same as CURRENT.
- The movers' designators and comments are hidden in CURRENT and ride along hidden. No extra designator is hidden.

## Iterations (deleted, numbers measured)

- v1 (router only): PMOD-10 had no path, JA1 needed 8 vias, routes were staircase.
- v2: JA4 through via at (58.75, 10.42) cut RST# / CLK-12M-FPGA on L3 (gap -0.1131). R93 at y 22.69 was 0.02 from
  the X2[1-10] body (rule 0.05).
- v3: the router put JA4 through a 5-laser stack.
- v4: gate PASS, but the kept JA4 via (62.45, 9.1) dropped J1-5 to 3 of 4 spokes, and PMOD-10 had a 0.05 mm track.
- v5: gate PASS; PMOD-2 used 2 lasers.
- v6 (final): PMOD-2 uses 1 through via. Margins improved from 0.1016 to 0.1124 (PMOD-10 start, PMOD-8 off R31-2,
  JA1 / PMOD-3 split on L4).

## Risks

- Top hand gap J1 to R4 is 2.3203, below Rev 2's 3.5903 (WARN). J1 is soldered from the Bottom; R4 rework on the
  Top needs care near the header plastic. Moving R4 (a 16-pin array with many Top routes and the JTAG step's copper)
  is not worth it.
- JA1 FPGA-side copper grows 14.17 to 29.59 mm on L4 (L5 / L3 references). At Pmod edge rates this is harmless.
  Guess: < 0.2 ns of extra flight time.
- Seven margins sit between 0.112 and 0.132, all >= the 0.10 aim and the 0.09 rule.
- Hidden ride-along texts: the R93 comment sits at (61.14, 25.83), outside the outline. Hidden texts are not
  fabricated, but the owner may want to tidy them in Altium.
- PCBWay prices by area class, so a 1.27 mm cut (about 1.8% of the area) is not expected to change the price
  (guess, per the task).
