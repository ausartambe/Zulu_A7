# Planner B (transplant) -- JP3/JP4 beside X3 on Fab B Rev 4: result

Verdict: **gate PASS (exit 0)**, 28 checks PASS, 2 WARN (body_check, silk; both come from the placement and the
router did not cause them), 0 FAIL. Model work only: Altium was not opened, and the PcbDoc, SchDocs and outputs were
not changed.

Engineering view: the header moved about 55 mm west, next to X3, as on no-PMOD. Each of the 4 JTAG nets now has a
29-42 mm branch from the header back to the FT2232H (U2) JTAG pins. At JTAG edge rates (FT2232H MPSSE <= 30 MHz,
edges about 1-2 ns), a 30-40 mm unterminated branch is electrically lumped: its round trip is about 0.5 ns, assuming
about 6.5 ps/mm on FR-4 (a guess; not simulated). So the cost is extra length, vias and routing density, not signal
integrity. The SD-card side (C11/C12/R35/C13/R34) uses the no-PMOD site pattern with 6 new microvias in pad, filled
and capped. The board already uses 141 of these, so this needs no new process.

## Placement (spec.json, = no-PMOD Rev 4 final sites)

| part | x | y | rot | side |
|---|---|---|---|---|
| JP4 (TDI, TDO, VCC3V3) | 3.80 | 21.00 | 0 | Top (holes 1.26 / 3.80 / 6.34) |
| JP3 (TCK, TMS, GND) | 11.42 | 21.00 | 0 | Top (holes 8.88 / 11.42 / 13.96) |
| C11 | 5.2999 | 22.34 | 0 | Bottom |
| C12 | 7.5998 | 22.34 | 0 | Bottom |
| R35 | 9.8998 | 22.34 | 0 | Bottom |
| C13 | 2.15 | 19.59 | 0 | Bottom |
| R34 | 14.42 | 17.59 | 90 | Bottom |

JP3/JP4 Bottom land 1.30. The gate measures 1.524 on every layer. place_jtag PASS, footprint model max error 0.00012 mm.

## Files

| file | md5 |
|---|---|
| place/base_moved.json | 3ff612736beb1c8f15653bc171f8baed |
| plan.json (twin, final_plan format, span vias) | 32f07599a4b553e09b3d262e2c6a2454 |
| spots.json (hide X3/R34/JP3/JP4 designators, title ZULU A7 2.7) | 93ce76a84bac61bb1aa8566fca0a2404 |
| fr_final.json (router branches after smoothing) | 271878b9bfc05cfc818ae98c78a5b4cf |
| stage1_plan.json (rip + transplant + hand copper) | 485f5c50d60fc9a8fb6976f212b1cf92 |

Gate output: gate_final/ (gate.txt, gate.json, result_model.json), log gate_final.log.
Command: `python -B tools/route/rev4/jtag/gate_jtag.py B1 .../B/place/base_moved.json .../B/plan.json .../B/spots.json .../B/gate_final`

## Method

1. **Rip** (build.py) the old copper inside the row area that the moved pads invalidate. The old JP pad feeds that
   still carry the U2 -> FPGA JTAG chains are kept.
2. **Transplant** no-PMOD copper where the nets and pad positions match: the VU 0.2 run (7.3,18.775)-(8.65,13.675),
   the SD-DAT0 Bottom run, and the SD-DAT1 L4 tail (13.65,19.375)-(14.95,20.8).
3. **Hand copper**:
   - SD-DAT1 is now L4 to a stacked via at R34-2.
   - SD-DAT2 is a Bottom dog-leg to R34-3.
   - SD-DAT3 is L3 to a buried+stack at (13.25,19.5) in R34-4.
   - SD-CMD is a Bottom x 9.9 jog. The dead VCC3V3 through via (9.92,21.38) is removed.
   - VCC1V0 is rerouted 0.4 at (12.69,23.05)-(12.69,20.1)-(10.6,18.01)-(10.6,17.2). A 0.4 junction (14.275,16.05)-(14.3,16.075)
     keeps the 0.15 VCC1V0 branch east of x 14 alive.
   - VCC3V3 uses L5-Bot lasers in C11-2/C12-2/R35-2 and an R34 0.2 spine with a laser at (15.32,17.99). C13-2 gets a 0.3
     track to a laser at (3.0,17.65), outside the X3 G2 L5 ring.
   - GND: C11-1 has a 0.3 track to the existing via (5.10,20.30). C12-1 has a 0.3 track to a GND through via at
     (7.62,21.38), which replaces a VCC3V3 through via at the same spot. C13-1 has a 0.3 track to a new GND through via
     at (0.6,18.6).
   - TDI: through via at the old JP4-1 centre (61.76,3.72). It re-joins the kept Top and L4 pieces of the U2-17 -> R90/R4 chain.
4. **Route the 4 header branches** (final_route.py, a faster router.py A* in fastroute.py):
   - Model: stage-1 board plus a Top keep-out inside the U2 pad ring.
   - Through-via land kept >= 0.25 from every SMD pad. Edge 0.40.
   - TMS clearance 0.09 (it needs one 0.09 passage at (27.1,9.1)), others 0.10.
   - 10 orders and cost settings tried (below). Order I was kept: fewest vias and fewest through vias.
5. **Octilinear clean-up** (smooth.py, new): every router chain was rebuilt with 0/45/90 runs and dog-legs. Each run
   was checked against all other-net copper (0.10; SDRAM-CLK 0.20, USB 0.15), keep-outs, the 0.40 edge and acute corners.
   Vias and chain ends stay put. Router tracks went from 302 to 83. Off-45 segments on JTAG: 0.
6. **compose.py**: prune to fixpoint, then check that every removal matches exactly one board object (0 mismatches).
   Then gate.

### Router variants tried (router-only branch length mm / via objects)

| order | TMS | TCK | TDO | TDI | total | via objs | gate |
|---|---|---|---|---|---|---|---|
| A TMS,TCK,TDO,TDI | 32.71/4 | 32.26/3 | 40.81/6 | 40.57/12 | 146.35 | 25 | not gated |
| B TMS,TDO,TCK,TDI | 32.71/4 | 32.65/4 | 37.69/2 | 38.83/13 | 141.88 | 23 | PASS, TCK WARN 32.13 > 30 |
| C TMS,TCK(lasers),TDO,TDI | 32.71/4 | 27.96/5 | 40.38/3 | 38.83/13 | 139.88 | 25 | PASS |
| D TDI,TMS,TCK,TDO | 31.41/5 | 26.37/6 | 40.74/3 | 37.19/12 | 135.71 | 26 | PASS, vias 2080, through 330 |
| E TMS,TDI,TCK,TDO | 32.71/4 | 27.47/6 | 39.28/2 | 35.65/13 | 135.11 | 25 | PASS, vias 2079, through 328, lasers 1336 |
| F TDI(0.09) first | no path | 26.08/6 | 40.74/3 | 41.73/4 | -- | -- | rejected (TMS no path) |
| G TDI via cost 12 | 32.71/4 | 27.96/5 | 40.74/3 | 46.20/11 | 147.61 | 23 | not gated |
| H TDI via cost 8 | 32.71/4 | 28.45/5 | 40.38/3 | 41.57/8 | 143.11 | 20 | PASS, vias 2074, through 329 |
| **I TMS,TDI(vc 8),TDO,TCK** | 32.71/4 | 28.83/5 | 38.38/2 | 41.57/8 | 141.49 | **19** | PASS, vias 2073, through 328 |
| J TMS,TDO,TDI,TCK | 32.71/4 | 27.47/6 | 37.69/2 | 37.66/13 | 135.53 | 25 | not gated |

After smoothing, the I branches measure TCK 29.39, TMS 33.36, TDI 41.77, TDO 38.50 (143.02 mm). Via counts are unchanged.

## Counts (plan.json: remove 70, remove_vias 18, tracks 114, vias 32, moves 0)

- Tracks: removed 70, added 114.
- Vias removed by span (18):
  - L5-Bot laser: 9
  - through: 5. GND (6.95,22.14), GND (4.65,22.15), GND (1.75,22.25), VCC3V3 (9.92,21.38), VCC3V3 (7.62,21.38).
  - L4-L5 laser: 3
  - L3-L4 buried: 1
- Vias added by span (32):
  - L5-Bot laser: 10
  - L4-L5 laser: 5
  - L3-L4 buried: 7
  - through: 6. GND (7.62,21.38), GND (0.6,18.6), TDI (61.76,3.72), TMS (15.95,14.125), TDO (11.425,5.025), TDO (26.7,1.825).
  - Top-L2 laser: 2
  - L2-L3 laser: 2
- Lasers 1323 -> 1330 (+7; mark_microvias --expect 1330):
  - Top-L2 356 -> 358
  - L2-L3 314 -> 316
  - L4-L5 318 -> 320
  - L5-Bot 335 -> 336
- Buried 409 -> 415 (+6). Through 327 -> 328 (+1: 6 added, 5 removed). All vias 2059 -> 2073 (+14).
- Nets touched (13), tracks removed/added and vias removed/added per net:

  | net | tracks removed | tracks added | vias removed | vias added |
  |---|---|---|---|---|
  | GND | 3 | 4 | 3 | 2 |
  | SD-CMD | 1 | 4 | 0 | 0 |
  | SD-DAT0 | 6 | 2 | 0 | 0 |
  | SD-DAT1 | 7 | 6 | 4 | 2 |
  | SD-DAT2 | 10 | 4 | 0 | 0 |
  | SD-DAT3 | 4 | 1 | 3 | 3 |
  | TCK | 2 (dead east spur 2.94 mm) | 18 | 0 | 5 |
  | TDI | 0 | 24 | 0 | 9 |
  | TDO | 0 | 15 | 0 | 2 |
  | TMS | 2 (dead east spur 5.24 mm) | 26 | 0 | 4 |
  | VCC1V0 | 17 | 6 | 0 | 0 |
  | VCC3V3 | 2 | 2 | 8 | 5 |
  | VU | 16 | 2 | 0 | 0 |

## Gate (gate_final/gate.txt)

PASS:
- inputs: current bb513e6c, pcb e7c1957d. comps == Components6 for 207 parts.
- placement: 7 movers. Footprint max 0.00012.
- base_moved: 22 moved pads.
- route_check (official CLI, edge 0.30): 0 violations, 0 opens.
- widthcheck: 0 of 114.
- judge: drc result 34 = unmoved 34, new 0, open 0, through-in-SMD 0.
- prune_stubs: 0 dead.
- route_conn: 0 opens.
- route_check_0.40 (edge 0.40, SDRAM rules on 55 nets, 15 X3 keep-outs): 0 violations.
- drc_sdram: current 34, result 34, new 0.
- bottom_land: 6 pads with a Bottom land, 0 same-net Bottom contacts.
- ownership: 13 nets, 21 added clusters.
- sdram: 529 tracks / 112 vias identical to CURRENT.
- jtag: below.
- via_types.
- edge_new: min 0.425.
- copper_margin: 198 items, min 0.10, 0 below the 0.10 aim.
- hole_hole: min 0.2743 on a shared layer, 5 disjoint-span pairs < 0.24 listed.
- through_over_smd: 0 overlap, tangent 10 = current, new tangent 0.
- via_in_smd_new: current 141, result 141, new 6, all fully inside the pad.
- g_ring: 0 through vias < 0.63 from X3 G1/G2. The TH header holes JP4-1 at 0.5691 and JP4-2 at 0.6156 from G2 come from the placement.
- keepouts: 0 overlaps, nearest 0.288.
- usb: hash 8e4660cf3c4d702dc00fb57ce9212718 unchanged, P = N 12.1863, min gap 0.150.
- lasers.
- planeweb: L2 1441.79 -> 1440.67 mm2, L5 1414.94 -> 1413.43 mm2, off-main 0.
- relief: JP3-3 L2 4 -> 4 spokes, JP4-3 L5 4 -> 4.
- comp_clearance: new 0.
- sliver: webs < 0.10: 0; new or changed < 0.11: 0.

WARN:
- body_check: 18 findings (current 15), 3 new, all 0.070 Bottom X2[11-20] body vs C11-2 / C12-2 / R35-2. This
  comes from the placement; the same pattern already exists at 0.060 under X2's other rows. 0 overlaps.
- silk: 1 new opening finding, U7 pin-1 arc 0.205 from the JP3-1 opening. Copper 0 -> 0. Title 2.2 -> 2.7. X3/R34/JP3/JP4 designators hidden.

## Margins

- Copper to other nets: min 0.10 on every new or moved item (0 below the 0.10 aim, 0 below the 0.09 rule). TMS was
  routed with a 0.09 setting, but the measured result is >= 0.10.
- Edge: min 0.425 (rule 0.40).
- Hole-hole: min 0.2743 (rule 0.24).
- Keep-outs: nearest 0.288.
- New through vias, land edge to the nearest SMD pad (measured by scratch script, axis-aligned pads):

  | via | nearest SMD pad | distance |
  |---|---|---|
  | TDO (11.425,5.025) | L2-2 VCC1V8 | 0.275 |
  | GND (0.6,18.6) | C13-1, same net | 0.337 |
  | GND (7.62,21.38) | C12-2 | 0.407 |
  | TDO (26.7,1.825) | C3-2 | 0.600 |
  | TMS (15.95,14.125) | R107-1 | 0.635 |
  | TDI (61.76,3.72) | R25-2 | 1.617 |

## JTAG

Branch from the header pad to the existing U2 island, gate measure:

| net | header pad | branch length | net length before -> after | change |
|---|---|---|---|---|
| TCK | JP3-1 | 29.18 mm | 63.93 -> 90.39 mm | +26.45 |
| TMS | JP3-2 | 33.36 mm | 49.82 -> 77.94 mm | +28.12 |
| TDI | JP4-1 | 41.52 mm | 58.49 -> 100.27 mm | +41.77 |
| TDO | JP4-2 | 38.50 mm | 62.94 -> 101.44 mm | +38.50 |

Total JTAG copper 235.18 -> 370.04 mm (+134.86). TCK is under the harness 30 mm warn.

Straight-line header-to-pin distance (computed, not routed): TCK 20.0, TMS 19.6, TDI 27.7, TDO 25.9 mm.

Branch layers (mm):
- TCK: L4 18.57, Bottom 8.58, L3 2.24.
- TMS: Bottom 21.72, L4 8.50, L3 3.13.
- TDI: Top 35.91, L4 3.59, L3 2.27. Its west-edge Top run at x 1.325 matches no-PMOD's own TDI run at x 1.35.
- TDO: L4 21.90, Top 16.60.

Via objects per branch: TCK 5 (2 L4-L5/L5-Bot stacks + 1 buried), TMS 4 (1 buried, 1 through, 1 L4-L5/L5-Bot
stack), TDI 8 (2 Top-L2/L2-L3 stacks + 4 buried), TDO 2 through. TDI also gets the through via at the old JP4-1 site.

## Risks

1. **Microvia-in-pad.** There are 6 new microvias in pad: C11-2, C12-2, R35-2 (VCC3V3 L5-Bot), R34-2 (SD-DAT1
   stack), R34-4 (SD-DAT3 stack) and R34-7 (VCC3V3). They must be filled and capped, as the 141 existing ones are. The
   in-pad total stays 141, because 6 old ones went with the rip.
2. **TDO through via under the inductor.** The via at (11.425,5.025) sits under the VCC1V8 buck inductor L2, between
   its pads: 0.275 from L2-2 (VCC1V8) and 0.675 from L2-1 (PWR_SW2 switch node). An existing VU through via already
   sits at (10.9,5.75) under the same part. The via is tented and not in a pad. My judgement (a guess, not simulated)
   is that switch-node coupling into a FPGA-driven LVCMOS TDO line is negligible.
   - Alternative: order H keeps the TDO vias away from L2, at the cost of +1 through via and +1 via overall.
3. **TDI zigzag.** TDI has a 4-buried-via L3/L4 zig-zag in the crowded area west of U2 (x 24.1-26.6, y 4.0-7.3). It
   is a router artefact. It is electrically harmless but costs 4 buried vias; a hand re-route in Altium could save 2-3.
4. **Changes outside the row area** besides the branches themselves:
   - The TDI through via at the old JP4-1 site (61.76,3.72). It is needed because the U2-17 -> R90/R4 chain ran
     through the old JP4-1 hole.
   - The TDO L3 chain keeps its V-kink through the old JP4-2 point (64.30,3.72). It is not a spur; cleaning it up is cosmetic.
   - The pruned dead spurs: TCK 2 tracks / 2.94 mm and TMS 2 tracks / 5.24 mm.
5. **Off-45 stubs.** 3 short GND 0.3 fan-out stubs are off-45 (C11-1, C12-1 to its through via, C13-1). Every JTAG
   segment is 0/45/90.
6. **Model only.** Altium DRC, polygon repour and mark_microvias (--expect 1330) still have to be run after the plan is
   applied. The gate's in-process DRC is exact on the model, but Altium is the final word.
7. **Branch length.** The JTAG branches are 29-42 mm (TDI 41.5). This is fine at JTAG speed (see the engineering view).
   TCK is 29.18 mm, just under the 30 mm harness warn.
