# Fab B Rev 4 -- J1 move + board cut, planner A (strategy A, minimal) -- RESULT

Date 2026-12-11. Gate: `gate_j1.py A` exit 0. Verdict **PASS**: 34 checks PASS and 1 WARN (the Top hand gap to R4,
explained below). Nothing in the PcbDoc, SchDocs, docs/, fabrication/, assembly/ or jtag/ was touched. Altium was not
opened. Every number below was measured by the gate (`gate_A/gate.json`) or by `alib.py` on the gate's result model.
Guesses are marked as guesses.

## Engineering verdict

The board can be cut to 2.70 in (68.58 mm) with J1 1.27 mm west. The physical cost is local:
- five Bottom R0201s are re-placed;
- 15 short nets are re-routed;
- the via count goes down by 1 (through vias -2).

Edge clearances are unchanged:
- J1's outer column stays 2.18 mm from the east edge (Rev 2: 2.18).
- The J1 body stays 0.91 mm inside the edge, and the mating gate passes.

Hand soldering on the Bottom is better than Rev 2: J1-to-SMD minimum 0.6702 vs 0.5902.

What it buys is small. The cut removes 1.27 x 25.40 = 32.3 mm2 of board, which is 1.8 % of the area. On PCBWay's
pricing I expect no price step (a guess, as stated in the brief). The value is the smaller outline the owner asked
for. It is not cost.

## Placement (spec.json -> place_j1.py -> place/)

| part | old (x, y, rot, side)        | new (x, y, rot, side)           | pads (net)                                  |
|------|------------------------------|---------------------------------|---------------------------------------------|
| J1   | 66.40, 12.70, 90, TOP        | 65.13, 12.70, 90, TOP           | col A x 63.86 (pins 1-6), col B x 66.40 (7-12), rows 6.35..19.05 |
| R26  | 63.15, 5.65, 0, BOTTOM       | 62.10, 5.65, 270, BOTTOM        | 1 JA1 (62.10, 5.95), 2 PMOD-1 (62.10, 5.35) |
| R29  | 63.15, 8.49, 0, BOTTOM       | 62.10, 8.49, 270, BOTTOM        | 1 JA4 (62.10, 8.79), 2 PMOD-4 (62.10, 8.19) |
| R32  | 63.15, 11.33, 0, BOTTOM      | 62.10, 11.33, 270, BOTTOM       | 1 PMOD-9 (62.10, 11.63), 2 JA9 (62.10, 11.03) |
| R90  | 63.15, 14.17, 0, BOTTOM      | 62.10, 14.17, 270, BOTTOM       | 1 TDI (62.10, 14.47), 2 VCC3V3 (62.10, 13.87) |
| R93  | 63.15, 17.01, 0, BOTTOM      | 62.10, 18.40, 90, BOTTOM        | 1 UART_FT_CTS# (62.10, 18.10), 2 VCC3V3 (62.10, 18.70) |

Why the column is at x 62.10, rotated:
- With the parts rotated 90/270, the pad east edge is at 62.25. That gives 0.67 to J1's column A copper (west edge
  62.92). The 0.50 hand gap holds, and the corridor between the R column and J1 stays as wide as possible.
- R93 moved to y 18.40 so that it clears the VCC3V3 through via at (61.82, 17.00).
- Placement gate: the footprint model is calibrated on 132 pads, max error 0.00010. Body-to-body Component Clearance
  0.254 holds with margin. Nearest bodies:
  - R26 / R25 0.5501
  - R29 / R28 0.5501
  - R32 / R31 0.5501
  - R90 / R5 0.5501
  - R93 / R92 1.0891
  - J1 / R4 2.49

## Routing (design_base.py + design.py -> build.py -> plan.json)

The routing is all hand copper: octilinear, 0.0762 width, no router output. Four layers carry new copper in the
corridor between the R column and J1 column A (x 61.9..62.8). The layer plan follows Rev 2, where Top was likewise
used only for the PMOD-10 crossing.

**L4**
- PMOD-2: stack moved to (62.05, 8.40) Top-L2-L3-L4. It runs x 61.98, then 62.55, then 45 deg into J1-2.
- PMOD-3: through via (62.10, 7.30) next to R28/R29, then x 62.70, then 45 deg into J1-3.
- PMOD-1: x 65.13 between the J1 columns, then y 4.75 south of J1-6, then via-in-pad L4-L5 + L5-Bot in R26-2.
- TDI: the L4 run is continued to a new through via (62.10, 15.25). From there it goes Bottom to R90-1 and L3 back
  to the (60.80, 17.40) stack. Two old TDI through vias are removed.

**L3**
- PMOD-7: x 61.96 (kept), then x 62.55, then the kept 17.78 channel, then a stub into J1-7.
- PMOD-8: through via (60.75, 10.75) at R31-1, then Top to a Top-L2-L3 stack at (62.45, 10.75), then x 62.74, then
  the kept 15.24 channel, then a stub into J1-8.
- TDO: re-run west of the corridor: (55.35, 2.60) to (61.30, 2.60) to (61.30, 5.00) to (61.70, 5.40) to the kept
  (61.70, 8.80). The old run crossed J1-6's new site.

**Top**
- PMOD-10: (59.60, 14.60) to (61.10, 14.60), 45 deg to (63.00, 12.70), the 12.70 channel, then into J1-10 from the
  north. Its corner clearance to J1-3's corner is 0.139.
- JA4: Top to a through via (62.35, 9.40), then Bottom to R29-1.

**Bottom**
- PMOD-4: R29-2 to x 62.75 to J1-4.
- PMOD-9: R32-1 to the kept 12.70 channel to J1-9.
- JA9: (61.62, 9.50) to R32-2.
- JA1: via (61.35, 6.20) to R26-1.
- UART_FT_CTS#: stack (61.10, 17.35) to R93-1.
- VCC3V3: the pull-ups R90-2 and R93-2 now use L5-Bot laser vias in the pad. These replace the two old through vias
  and their 0.2 stubs.

Plan totals:
- Removed: 65 tracks and 14 via records, on 15 nets.
- Added: 61 tracks and 13 via records.
- Pruned to a fixpoint: 0 dead.

Removed tracks by net:

| net | tracks |
|-----|--------|
| PMOD-2 | 10 |
| PMOD-3 | 7 |
| PMOD-8 | 7 |
| PMOD-7 | 6 |
| PMOD-10 | 6 |
| PMOD-1 | 5 |
| TDI | 5 |
| PMOD-9 | 4 |
| PMOD-4 | 3 |
| JA4 | 3 |
| TDO | 3 |
| UART_FT_CTS# | 2 |
| VCC3V3 | 2 |
| JA1 | 1 |
| JA9 | 1 |

Removed via records:

| net | location | records | type |
|-----|----------|---------|------|
| PMOD-3 | 63.10, 9.70 | 3 | stack |
| PMOD-2 | 62.40, 8.30 | 3 | stack |
| PMOD-1 | 63.85, 5.25 | 2 | stack |
| PMOD-8 | 62.30, 11.00 | 1 | through |
| JA4 | 62.45, 9.10 | 1 | through |
| TDI | 62.85, 15.35 | 1 | through |
| TDI | 62.75, 12.70 | 1 | through |
| VCC3V3 | 63.44, 16.58 | 1 | through |
| VCC3V3 | 63.44, 13.74 | 1 | through |

Added vias by type:

| type | count |
|------|-------|
| through | 4 |
| Top-L2 | 2 |
| L2-L3 | 2 |
| buried L3-L4 | 1 |
| L4-L5 | 1 |
| L5-Bot | 3 |

Via totals, current -> result:

| via type | current | result |
|----------|---------|--------|
| lasers (all) | 1334 | 1336 |
| Top-L2 | 361 | 362 |
| L2-L3 | 319 | 320 |
| L4-L5 | 320 | 319 |
| L5-Bot | 334 | 335 |
| buried | 409 | 408 |
| through | 327 | 325 |
| total vias | 2070 | 2069 |

`mark_microvias --expect 1336`.

Net copper length change (mm), current -> result, with via counts:

| net | length change | vias |
|-----|---------------|------|
| PMOD-1 | +0.06 | 2 -> 2 |
| PMOD-2 | -1.67 | 8 -> 8 |
| PMOD-3 | +1.45 | 3 -> 1 |
| PMOD-4 | -0.21 | 0 -> 0 |
| PMOD-7 | +0.10 | 3 -> 3 |
| PMOD-8 | +0.59 | 1 -> 3 |
| PMOD-9 | +0.04 | 0 -> 0 |
| PMOD-10 | -3.80 | 5 -> 5 |
| JA1 | -0.74 | 8 -> 8 |
| JA4 | -0.29 | 6 -> 6 |
| JA9 | -0.86 | 5 -> 5 |

## Gates (gate_A/gate.txt)

PASS:
- inputs: current 024ff3fc, pcb e7c1957d patched, base_moved 61238c89, twin 08da7ba2, spots 25e64d29.
- placement, base_moved (22 moved pads), outline (Board6 / region / Mech 1 edge tracks / L2+L5 pullback 0.25 on all
  four edges, polygons east 68.33).
- route_check (official CLI, edge 0.30): 0 violations, 0 open.
- route_check_0.40 (SDRAM rules, 15 X3 keep-outs): 0 violations, 0 open.
- widthcheck: 0 of 61.
- judge: drc result 34 = unmoved base 34, new 0, emit problems 0, open 0, through-in-SMD 0, dup 23/0 = current.
- prune_stubs: 0 dead. route_conn: 0 open.
- drc_sdram: new 0. sdram: 529 tracks / 112 vias identical.
- ownership: 15 nets, 19 clusters.
- usb: hash 8e4660cf3c4d702dc00fb57ce9212718 unchanged.
- via_types; edge_new; edge_all.
- copper_margin: min 0.1138.
- hole_hole: min 0.3565.
- through_over_smd: 0 overlapping; tangent 10 = current; new tangent 0.
- via_in_smd_new: +3, all fully inside.
- g_ring 0; keepouts 0.
- lasers.
- octilinear: 0 off-45, 0 junctions under 90 deg, 0 tracks < 0.06.
- planeweb: off-main 0.
- relief: J1-5/6/11/12 and JP3-3/JP4-3 all 4 -> 4.
- body_check: 18 = 18, new 0.
- comp_clearance: new 0.
- sliver: < 0.10 0, new < 0.11 0.
- outside; silk; mating (fails 0, warns 0).

WARN:
- hand_gap: Top min 2.3203 (J1-1 / R4-5, R4-6, R4-7; J1-2 / R4-2, R4-3), against Rev 2's Top 3.5903. Bottom min
  0.6702, against Rev 2's 0.5902. Nothing is below 0.50.
- The Top loss is geometric and cannot be avoided: J1 moves 1.27 toward the Top R4 array (60.15 + 0.45 = 60.60 vs
  62.92). J1 is through-hole and is soldered from the Bottom, and 2.32 mm is still more than 4 times the 0.50 rule.

## Margins (measured)

- **J1 to SMD pad copper (hand gap, exact J1 shapes)**
  - Bottom 0.6702: J1-1 / R93-1 and R93-2, J1-3 / R90-1 and R90-2, J1-4 / R32-1 and R32-2. Rev 2: 0.5902.
  - Top 2.3203: J1-1 / R4-5. Rev 2: 3.5903.
- **Lowest new copper-to-copper gaps** (rule 0.09, aim 0.10)
  - 0.1138: PMOD-7 / PMOD-8 on L3, x 62.55 vs 62.74, parallel for about 3.9 mm.
  - 0.1169: the PMOD-2 buried via (62.05, 8.40) to TDI L4.
  - 0.1269: the PMOD-3 through via to TDI L4.
  - 0.1290: PMOD-2 / PMOD-3 on L4.
- **Moved R pads to the nearest other-net copper**
  - 0.2378: R29-2 / PMOD-3 Bottom.
  - 0.2999: same-pad laser lands (own net).
  - 0.4001: R25, R28, R31 and R5 pads.
- **Edges (new outline 68.58 x 25.40)**
  - All copper, per edge: west 0.3899 (C78-1, unchanged), south 0.2619 (ANALOG-IO0 L4, unchanged, released
    board), east 1.2402 (J1 col B pads), north 0.2619 (FPGA-TCK L4, unchanged).
  - New tracks: east 2.1419 (PMOD-9 stub at x 66.40), south 2.5619 (TDO y 2.60), north 6.3119, west 55.31.
  - New vias: east 5.98, south 5.2001, north 6.5501.
  - J1 outer column centre to the east edge: 2.1800.
  - J1 pad copper to the east edge: 1.2402.
  - J1 body east x 67.67: 0.91 inside.
  - J1 Mechanical 7 east x 67.7716.
  - L2 and L5 polygons east 68.33: pullback 0.25.
- **Thermal reliefs** (worst spoke margin above the rule)
  - J1-5 L2: 4/4, worst -x 0.2052 (JA4 through via).
  - J1-6 L5: 4/4, worst +y 0.2954.
  - J1-11: 4/4. J1-12: 4/4.
- **Holes**: min hole-to-hole 0.3565 (rule 0.24).
- **Planes (raw pour model)**
  - L2 main 1440.57 -> 1409.49 mm2.
  - L5 main 1414.57 -> 1383.10 mm2.
  - The cut accounts for 1.27 x 24.90 = 31.62 mm2 of each. The routing change returns about +0.5 / +0.2 mm2
    (derived).

## Title / REV (spots.json)

- Top: "ZULU A7" at (40.30, 3.77), box [40.21, 3.68, 49.0567, 5.16]. Worst clearance 0.394 to the C19 designator.
- Bottom: "REV 2.7", mirrored, h 1.00 / stroke 0.15, at (49.00, 15.20), box [42.2583, 15.125, 49.075, 16.275].
  - Worst copper 0.375 to R134-2.
  - Mask opening 0.325.
  - 13.8452 from J1.
- J1 pin-1 dot at (62.13, 19.05): 0.5902 to J1-1 copper, 0.5402 to its opening.
- Silk findings: copper 0 -> 0, opening 20 -> 20 (no new ones).

## Risks

1. The plan sits on the post-JTAG model. `jtag/final/APPLIED.txt` does not exist yet, so the JTAG step must be
   applied first. After emitting this plan, Altium DRC has to be run on the saved board; this stage never drove
   Altium.
2. There are three new laser vias in R0201 pads (R26-2, R90-2, R93-2). They need the filled/capped microvia process
   the board already relies on (138 existing pairs). If the vias were unfilled, solder wicking would raise
   tombstoning and voiding risk on 0201s.
3. R26/R29/R32/R90/R93 change rotation (0 -> 270, or 90 for R93) and R93 moves 1.39 mm north. The assembly CPL must
   be regenerated from the saved PcbDoc.
4. PMOD-7 and PMOD-8 run parallel on L3 at 0.114 gap for about 3.9 mm. At Pmod GPIO edge rates the crosstalk is
   negligible (engineering judgement, not simulated).
5. The Top hand gap to R4 drops to 2.32 (WARN). This only matters for Top-side rework.
6. Cost (guess): the 1.8 % area cut is not expected to move the PCBWay price.

## Files (tools/route/rev4/j1/A/)

| file | md5 | content |
|------|-----|---------|
| spec.json | 816d0e32 | placement spec |
| place/base_moved.json | 61238c89 | place_j1 output; also model.json, placement.json (8d73907c), comps_j1.json |
| design_base.py | cfbe8782 | rips + hand copper |
| design.py | c627bfb4 | rips + hand copper |
| alib.py | 54fc83f4 | compose / prune / pre-checks |
| build.py | 29fe451f | compose / prune / pre-checks |
| build/ | | plan.json, result.json, qc.txt |
| plan.json | 08da7ba2 | twin plan: moves [], remove, remove_vias, tracks, vias |
| spots.json | 25e64d29 | title / REV spots |
| gate_A/ | | gate.json, gate.txt and every gate output; result_model.json 0e93b505 |
| gate_A.log | | gate log |

Reproduce from Rev_4 with PYTHONDONTWRITEBYTECODE=1:

```
python -B tools/route/rev4/j1/place_j1.py tools/route/rev4/j1/A/spec.json tools/route/rev4/j1/A/place
python -B tools/route/rev4/j1/A/build.py tools/route/rev4/j1/A/design.py tools/route/rev4/j1/A/place/base_moved.json tools/route/rev4/j1/A/build
python -B tools/route/rev4/j1/gate_j1.py A tools/route/rev4/j1/A/place/base_moved.json tools/route/rev4/j1/A/plan.json tools/route/rev4/j1/A/spots.json tools/route/rev4/j1/A/gate_A
```
