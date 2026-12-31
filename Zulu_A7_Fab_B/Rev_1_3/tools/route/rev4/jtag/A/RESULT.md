# Planner A result: JP3/JP4 JTAG row beside X3 (Fab B Rev 4, from Rev 2)

**Verdict: gate_jtag A1 PASS.** 28 checks PASS, 2 WARN, 0 FAIL. Both WARNs (body_check, silk) also appear on the
harness placement-only run `harness/runs/neg_gate`, so the owner's placement causes them, not this routing.

Electrically the plan is sound:
- Every JTAG branch is a sub-50 mm stub on a 0.0762 mm signal.
- The TCK branch is 25.84 mm, under the 30 mm guide. At a 1-2 ns FT2232H edge, a 26 mm stub has a round trip of about
  0.35 ns, well inside the rise time (guess: 6.7 ps/mm FR-4 inner-layer delay).
- No SDRAM or USB copper changed.
- No new through via lands on or touches an SMD pad.

All numbers below are measured by the gate or by the A tools. Anything inferred is marked "guess".

## Placement (owner's spec, unchanged)

`A/spec.json` is a copy of `harness/specs/target.json` (md5 47d4bc7b854277ad4eec3e1336b31cc5).

| Part | Position | Notes |
|---|---|---|
| JP4 | (3.80, 21.00) r0 | holes at x 1.26 / 3.80 / 6.34 |
| JP3 | (11.42, 21.00) r0 | holes at x 8.88 / 11.42 / 13.96 |
| C11 | (5.2999, 22.34) | |
| C12 | (7.5998, 22.34) | |
| R35 | (9.8998, 22.34) | |
| C13 | (2.15, 19.59) | |
| R34 | (14.42, 17.59) r90 | |

- The row reads, west to east: TDI TDO VCC3V3 TCK TMS GND.
- JP3/JP4 have a 1.30 Bottom land.
- `place_jtag.py` reproduces the harness target: base_moved md5 identical. Footprint model: 112 pads, max error 0.00012;
  no-PMOD max 0.00012.

## Files (all under tools/route/rev4/jtag/A/)

| File | md5 |
|---|---|
| place/base_moved.json | 3ff612736beb1c8f15653bc171f8baed |
| plan.json (twin, final_plan format: moves [], remove, remove_vias, tracks, vias) | 98a8c3a9a63459af05a3b2aa94fa370e |
| spots.json (= harness/specs/spots_final.json: hide X3, R34, JP3, JP4; title ZULU A7 2.7) | 93ce76a84bac61bb1aa8566fca0a2404 |
| place/model.json | dabb414b14516792f623e1ebbe08f944 |
| place/comps_jtag.json | 78aa5faa714d49221ef7c591e6724d70 |
| place/placement.json | 65f7b65bd6cc423235d114fd3406e2c1 |
| work/rip.json (prep.py rips) | 31bf0cb95c3036e1b6739482f088e4f1 |
| work/local.json (make_local.py hand copper) | b9d208021741e7766a05f6c4c3867063 |
| work/rj_s6.json (router JTAG output, TCK seeded) | 49d27982a20459f6c881ad5b22125e01 |

- Gate output: `A/gate_A1/` (gate.txt, gate.json and the rest).
- Reproduce, from Rev_4, with PYTHONDONTWRITEBYTECODE=1:
  `python -B tools/route/rev4/jtag/gate_jtag.py A1 tools/route/rev4/jtag/A/place/base_moved.json tools/route/rev4/jtag/A/plan.json tools/route/rev4/jtag/A/spots.json tools/route/rev4/jtag/A/gate_A1`

## Method (strategy A: the no-PMOD recipe)

1. `prep.py` adapts the no-PMOD jtag_top rip rules. X3, BTN and C158 do not move. It rips:
   - copper that fed the movers' old pads;
   - other-net copper within 0.10 of a new pad (JP pads at 1.524 on every layer);
   - vias within hole-to-hole 0.24 of the new JP holes;
   - same-net through vias under new SMD pads;
   - stack partners of any ripped via.

   Old JP pads are not ripped. The old JP4-1 hole was TDI's in-line Top-to-L4 transition, so it becomes one TDI through
   via at (61.76, 3.72), the same spot. TDO's two L3 tracks share an end at (64.30, 3.72) and stay joined.
2. `make_local.py` adds the row-area non-JTAG copper by hand. It started from router.py output and fixed the router's
   faults:
   - The router put GND through vias inside C11-1 and C12-1, and on C13-1. They are replaced by:
     - C13-1: via (0.60, 18.75);
     - C11-1: via (3.90, 22.40);
     - C12-1: via (7.61, 21.50), clear of JP4-3's L5 +x spoke.
   - VCC3V3 lasers sit centred in the C11-2, C12-2, R35-2 and R34-6 pads. C13-2 runs on Bottom to a laser at
     (2.575, 20.775), outside the X3 G2 L5 ring keep-out.
   - SD-DAT2 and SD-DAT3 land on R34-3 and R34-4 with stacks centred in the pads.
   - VCC1V0 gets a 0.025 mm jog at (14.30, 16.075..16.10) so its T-junction is an end-join under prune_stubs semantics.
3. JTAG branches: `route_drv.py` runs router.py unchanged, with these settings:
   - via costs x6;
   - 2M pops;
   - a Top keep-out over U2's body interior;
   - TCK seeded from the x3 run.
4. `build_plan.py` composes the plan:
   - prunes dead copper to a fixpoint;
   - removes every duplicate of a removed key, as CP.apply does;
   - cancels identical remove/add pairs.
5. `chk.py` is a pre-gate (exact gaps, holes, edge, through-over-SMD, keep-outs), then gate_jtag.

**Alternative also gated PASS:** `work/plan_v3.json` (md5 50bb8e4d…, gate `work/gate_v3`). It is shorter but uses more
vias:

| | v3 | Chosen (s6) |
|---|---|---|
| Vias added | 48 | 44 |
| TDI branch | 35.19 mm | 42.67 mm |
| TDO branch | 37.06 mm | 32.87 mm |
| TCK / TMS branches | 25.84 / 31.80 mm | 25.84 / 32.06 mm |
| Total net length change | +123.29 mm | +128.60 mm |

The brief ranks fewest vias above short branches, so I chose s6.

## Counts (plan.json)

- **Tracks:** 66 removed, 213 added. The router's 0.025 staircase steps inflate the count.
- **Vias removed (17):**

  | Span | Count |
  |---|---|
  | L5-Bot | 9 |
  | L4-L5 | 2 |
  | Top-Bot | 5 |
  | L3-L4 | 1 |

- **Vias added (44):**

  | Span | Count |
  |---|---|
  | Top-Bot | 4 |
  | L4-L5 | 12 |
  | L5-Bot | 17 |
  | L3-L4 | 3 |
  | L2-L3 | 4 |
  | Top-L2 | 4 |

- **Lasers:** 1323 -> 1349 (+26). `mark_microvias --expect 1349`.

  | Span | Before | After |
  |---|---|---|
  | Top-L2 | 356 | 360 |
  | L2-L3 | 314 | 318 |
  | L4-L5 | 318 | 328 |
  | L5-Bot | 335 | 343 |

- **Buried:** 409 -> 411. **Through:** 327 -> 326 (4 added, 5 removed). **All vias:** 2059 -> 2086.
- **Through vias added (4):**
  - GND (0.60, 18.75), (3.90, 22.40), (7.61, 21.50);
  - TDI (61.76, 3.72), which replaces the old JP4-1 hole.
- **Nets touched (13):** GND, SD-CMD, SD-DAT0, SD-DAT1, SD-DAT2, SD-DAT3, TCK, TDI, TDO, TMS, VCC1V0, VCC3V3, VU.

Per net (from `summ.py`):

| Net | Tracks removed | Tracks added | Vias removed | Vias added |
|---|---|---|---|---|
| TCK | 2 (2.94 mm, dead east spur) | 23 (25.95 mm) | 0 | 5 (L3-L4 1, L4-L5 2, L5-Bot 2) |
| TDI | 0 | 100 (45.29 mm) | 0 | 5 (Top-L2 2, L2-L3 2, Top-Bot 1) |
| TDO | 0 | 19 (32.94 mm) | 0 | 8 (L4-L5 4, L5-Bot 4) |
| TMS | 2 (5.24 mm, dead east spur) | 30 (32.59 mm) | 0 | 7 (Top-L2 2, L2-L3 2, L3-L4 1, L4-L5 1, L5-Bot 1) |
| GND | 3 | 3 | 3 Top-Bot | 3 Top-Bot |
| VCC3V3 | 2 | 3 | 8 (L5-Bot 6, Top-Bot 2) | 5 L5-Bot |
| VCC1V0 | 14 | 6 | 0 | 4 |
| VU | 16 | 9 | 0 | 0 |
| SD-CMD | 1 | 2 | 0 | 0 |
| SD-DAT0 | 6 | 6 | 0 | 0 |
| SD-DAT1 | 6 | 8 | 2 | 2 |
| SD-DAT2 | 10 | 2 | 1 | 2 |
| SD-DAT3 | 4 | 2 | 3 | 3 |

## Gates (gate_A1/gate.txt)

**PASS:**

| Check | Result |
|---|---|
| inputs | twin 98a8c3a9, spots 93ce76a8, base_moved 3ff61273 |
| placement | |
| base_moved | 22 moved pads |
| route_check | official CLI, 0 violations |
| widthcheck | 0 of 213 |
| judge | drc result 34 = unmoved base 34, new 0; emit problems 0; open 0; through-in-SMD 0 |
| prune_stubs | 0 dead |
| route_conn | 0 open |
| route_check_0.40 | 0 violations |
| drc_sdram | new 0 |
| bottom_land | |
| ownership | |
| sdram | 55 nets, 529 tracks / 112 vias identical |
| jtag | |
| via_types | |
| edge_new | |
| copper_margin | |
| hole_hole | |
| through_over_smd | |
| via_in_smd_new | new 6, all fully inside their pads |
| g_ring | |
| keepouts | |
| usb | hash 8e4660cf3c4d702dc00fb57ce9212718 unchanged; P/N 12.1863; min gap 0.1500 |
| lasers | |
| planeweb | L2 1441.79 -> 1441.46 mm2, L5 1414.94 -> 1412.78 mm2, off-main 0 |
| relief | JP3-3 L2 4 -> 4, JP4-3 L5 4 -> 4 |
| comp_clearance | |
| sliver | |

**WARN (placement-driven, identical on harness neg_gate):**
- **body_check:** C11-2, C12-2 and R35-2 bodies sit 0.070 from the X2[11-20] pads.
- **silk:** U7 arc to the JP3-1 opening is 0.205.

## Margins (measured)

| Margin | Value | Rule |
|---|---|---|
| Copper, other net (new items + moved pads) | min 0.1068; 0 below rule, 0 below aim 0.10 | 0.09 |
| Hole-to-hole, shared layer | min 0.2508 (TCK L3-L4 (21.075, 6.200) to CHAN21 L2-L3 (21.100, 6.600)) | 0.24 |
| Edge, new copper | min 0.425 | 0.40 |
| Keep-outs (new copper to X3 Top keep-outs) | nearest 0.288; overlaps 0 | |
| X3 G1/G2 ring | through vias inside 0.63: 0 | |
| Mask webs | < 0.10: 0; new or changed < 0.11: 0 (27 below 0.11, as on the current board) | |
| X2 silk labels | worst 0.2552 to copper / 0.254 to openings (unchanged from the current board) | |
| X2 labels to JP pads | 0.352 to copper / 0.302 to openings | |

- The 0.1068 copper minimum is TMS L3 (13.800, 18.725)-(13.800, 19.725) to the SD-DAT3 L3-L4 via (13.520, 19.590).
- 12 hole pairs on disjoint spans are below 0.24. The smallest is 0.0858: TCK L4-L5/L5-Bot (13.950, 15.325) to SD-DAT3
  Top-L2/L2-L3 (13.825, 15.125). They share no dielectric (guess: no fab issue in sequential lamination).

## JTAG branches (gate jtag)

| Net | Pin | Branch | Net length | Net vias |
|---|---|---|---|---|
| TCK | JP3-1 | 25.84 mm (to the L3 TCK track at (23.50, 3.80)) | 63.93 -> 86.94 mm (+23.01) | 20 -> 25 |
| TMS | JP3-2 | 32.06 mm (to the TMS L5-Bot via (35.80, 8.15)) | 49.82 -> 77.18 mm (+27.36) | 31 -> 38 |
| TDI | JP4-1 | 42.67 mm (to the TDI Top track at (34.35, 4.20..5.575)) | 58.49 -> 103.78 mm (+45.29) | 12 -> 17 |
| TDO | JP4-2 | 32.87 mm (to the TDO L4 track at (28.35, 4.35)) | 62.94 -> 95.88 mm (+32.94) | 28 -> 36 |

- Total JTAG net length change: **+128.60 mm**.
- The dead east-end TCK and TMS spurs to the old JP3 were removed: 2.94 mm and 5.24 mm.

## Risks / notes

- **Official route_check reports "open connections 1 on 1 nets" (SD-DAT2).** This comes from the tool, not the board.
  - Cause: route_check's remove_vias match ignores span. The plan removes only the dead SD-DAT2 L5-Bot via at
    (13.85, 16.30), but route_check also drops the kept Top-L2/L2-L3/L3-L4/L4-L5 stack at the same point.
  - Every span-aware check shows SD-DAT2 closed: judge (emit_match "emit problems 0", open 0), CP.apply, prune_stubs and
    route_conn all report 0 open.
  - Twin application must use span-matched via removal, as emit_copper does.
- **Branch lengths and routing quality:**
  - The branches are long (26-43 mm) because the only free corridors run from U2's south side under U3 on Bottom and
    L4, then north-west past X3.
  - TDI runs Top along y 4.2 and then x 3-5 inside X3's outline. It is not in any X3 keep-out; existing Top copper also
    runs there.
  - The router's 0.025 staircase steps leave many short segments (TDI has 100 segments). They are cosmetic.
- **Coupling to FT2232H analog nodes (guess: minor).** Same-layer or L3/L4-adjacent spacings:

  | Net | Nearby node | Spacing | Layer |
  |---|---|---|---|
  | TCK | FT-VPLL | 0.212 | same layer |
  | TDO | FT-VPHY | 0.237 | same layer |
  | TDO | FT-REF | 0.399 | adjacent L3/L4 |
  | TMS | FT-REF | 0.474 | |
  | TMS | FT-VPHY | 0.307 | |

  FT-VPLL and FT-VPHY are decoupled 1.8 V rails. FT-REF is the 12k bias node.
- **Via-in-pad:** 6 new L4-L5/L5-Bot lasers sit inside SMD pads (C11-2, C12-2, R35-2, R34-6, R34-3, R34-4). They need
  the same fill/cap process as the board's existing 141 via-in-pad sites.
- **Fixed-placement WARNs (not routing-fixable):**
  - JP4-1 and JP4-2 holes are 0.569 / 0.616 from X3 G2 (listed by g_ring; TH holes, not vias).
  - The body_check and silk WARNs above come from the same placement.
