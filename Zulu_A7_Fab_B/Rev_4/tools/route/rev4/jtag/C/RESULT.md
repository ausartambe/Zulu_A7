# Planner C (minimal change): Fab B Rev 4 JTAG row (JP4 + JP3 beside X3, as on no-PMOD)

Gate: `gate_jtag.py C ... C/gate_final` exited 0 (PASS: 31 checks, 0 FAIL, 5 WARN).
Every number below is measured from the files unless marked "guess".

## Verdict

JP4 and JP3 now sit on the no-PMOD sites. The local re-work at the row is small: 62 tracks and 9 vias are ripped
across 13 nets. The through-via count does not change (327 -> 327). No through via lands in or touches an SMD pad.
The 55 SDRAM nets and the USB pair are byte-identical. All new copper keeps at least 0.1014 mm from other nets.
The cost is the JTAG branch length. The headers are now at the far west end, while the FT2232H JTAG pins sit near
x 23-29. As a result the four header branches are 27-45 mm long, and they need 17 vias (16 lasers + 1 through via
that restores the TDI chain). TCK is the edge-critical line, and its stub is the shortest of the four (27.06 mm).

## Files (md5)

| file | md5 |
|---|---|
| C/place/base_moved.json | 273f5f2c0312ccc36f14b3bfea72df2a |
| C/plan.json (twin, final_plan format, `moves: []`) | ae140a8b4ca6228a419a72fcbb9aba01 |
| C/spots.json | 93ce76a84bac61bb1aa8566fca0a2404 |
| C/spec.json | ec94a47a60037c1be4a02a55d5b36720 |
| C/jtag_routes.json (JTAG branches only, simplified) | 690ac855da9af76b66e6aa75e8057e39 |

Inputs: CURRENT model tools/route/illustration/base.json bb513e6c, PcbDoc e7c1957d (the gate checked both).
Gate output: C/gate_final/gate.txt and C/gate_final.log.

## Placement (C/spec.json -> place_jtag.py -> C/place/)

| part | site | rot | side | vs no-PMOD target |
|---|---|---|---|---|
| JP4 | (3.8000, 21.0000) | 0 | Top | on target |
| JP3 | (11.4200, 21.0000) | 0 | Top | on target |
| R34 | (14.4200, 17.5900) | 90 | Bottom | on target |
| C11 | (4.6499, 22.3400) | 0 | Bottom | 0.65 W of (5.2999, 22.34) |
| C12 | (6.9498, 22.3400) | 0 | Bottom | 0.65 W of (7.5998, 22.34) |
| C13 | (2.1500, 19.5900) | 180 | Bottom | target site, turned 180 |
| R35 | (10.5700, 22.3400) | 180 | Bottom | 0.67 E of (9.8998, 22.34) and turned 180 |

The footprint model matches no-PMOD with a max pad error of 0.00012 over 112 pads. base_moved holds 22 moved pads.

### Candidate search (C/cand.py; scores rips within 0.09, through-via-in-pad, linked pads, link estimate)

- **R34:** I scored 19667 feasible west-half sites.
  - The near-current centroids (12.17, 18.75) and (12.12, 18.21) at rot 0 have 0 feasible sites. The 2.70 mm
    footprint needs 2.66 mm of free space between C84-1 (top edge 17.4) and the JP3 ring (20.238), with 0.09 mm
    clearance on each side. An earlier qc trial at (11.37, 18.75) measured 0.0001/0.045/0.055 from C84-1.
  - (17.1, 21.1) rot 90 rips EE-DATA-DO and FPGA-TCK and needs a 13.43 mm SD link.
  - (16.0, 13.8) rot 0 rips PWR_PGOODALL and needs an 18.3 mm link.
  - **Chosen:** the owner site, centroid (14.42, 18.39) rot 90. It rips 7 tracks (1 of them power, VCC1V0) and
    1 via, has 2 of 8 pads linked, and needs about 4.98 mm of new link.
- **C11:** the owner site (5.2999) is infeasible because the existing GND through via sits in the pad. 4.6499 is
  feasible and keeps that via between the pads.
- **C12:** the owner site (7.5998) is infeasible for the same reason. 6.9498 is feasible at cost 0.3.
- **R35:** rot 0 at the owner site is feasible by the metric (link 0.95), but its SD-CMD and VCC3V3 links cross
  and one through via would have to be replaced. Rot 180 at 10.57 keeps both through vias, SD-CMD (10.1, 20.55)
  and VCC3V3 (9.92, 21.38).
- **C13:** owner rot 0 needs a 1.90 mm link; the chosen rot 180 needs 1.80 mm. Rot 180 lets a GND strap run to
  C149-1, so no new via is needed. no-PMOD's GND through via at (0.875, 18.9) would break the 0.63 mm G2-ring rule.

### Deviations from no-PMOD (all local, on the Bottom)

- **C11 / C12:** slid 0.65 mm west. Their existing GND through vias now sit between the pads (no through via in
  a pad, no new via). GND straps are 0.3 mm wide. The C11-2 VCC3V3 laser is placed inside the pad.
- **R35:** turned 180, so each existing through via faces its own pad. VCC3V3 drop is 0.2 mm. SD-CMD runs
  (10.1, 20.55)-(10.95, 22.2).
- **C13:** turned 180. The GND pad has a 0.4 mm strap to C149-1. The VCC3V3 laser moved south of the G2 ring to
  (1.3001, 17.75) through a 0.3 mm track 1.84 mm long. A laser on the pad sits inside the L5 G2RING box, and
  route_check_0.40 fails it at -0.15.
- **R34 at the owner site:**
  - VCC1V0 keeps its full 0.4 mm width and runs between the two R34 pad columns at x 14.45 (min 0.1019 to
    SD-DAT2). no-PMOD necked it to 0.15 mm and detoured it on L4 with 4 vias.
  - The four old VCC3V3 L5-Bot lasers at y 18.05 are replaced by one laser at (15.3199, 17.99) plus a 0.2 mm
    strap along pads 5-8.
  - SD-DAT0 is re-landed on the Bottom.
  - SD-DAT1's trunk moves to L4, which references the L5 plane. Its stack at (14.95, 20.8) is removed.
  - SD-DAT2 keeps its stack at (13.85, 16.3) and runs up the 0.28 mm lane between R34-1/-2 and VCC1V0 into R34-3.
    An earlier L4 variant left route_check with 1 open: route_check removes vias span-blind, which took the kept
    L3-L4/L2-L3/Top-L2 stack too.
  - SD-DAT3 is shortened.
- **VU:** a 0.4 mm loop of 16 segments over U7 is replaced by 4 segments under the U7 pin row
  ((9.325, 18.3)...(7.95, 19.1)), so JP3-1 has room.
- **TDI chain:** the chain used to run through the old JP4-1 hole. It is restored with one through via at
  (61.76, 3.72) on the old hole site, away from any SMD pad.
- **Dead east-end spurs pruned:** TCK (60.228, 19.378)-(61.76, 20.91)-(61.76, 21.68), 2.94 mm, and TMS
  (60.15, 18.578)-(62.0, 19.5)-(64.3, 21.68), 5.24 mm.

## Counts

- **Tracks:** removed 62 (37.21 mm), added 100 (188.33 mm). JTAG branches are 73 of the added tracks and
  155.39 mm; the local re-work is 27 tracks and 32.94 mm.

| net | removed (n, mm) | added (n, mm) |
|---|---|---|
| GND | 3, 2.32 | 3, 2.96 |
| SD-CMD | 1, 1.20 | 1, 1.86 |
| SD-DAT0 | 5, 4.10 | 3, 2.62 |
| SD-DAT1 | 6, 5.36 | 4, 7.12 |
| SD-DAT2 | 10, 4.56 | 3, 2.69 |
| SD-DAT3 | 3, 1.24 | 0, 0 |
| TCK | 2, 2.94 | 19, 27.16 |
| TMS | 2, 5.24 | 16, 39.88 |
| TDI | 0, 0 | 9, 43.60 |
| TDO | 0, 0 | 29, 44.75 |
| VCC1V0 | 12, 7.05 | 5, 7.20 |
| VCC3V3 | 2, 1.26 | 4, 6.16 |
| VU | 16, 1.95 | 4, 2.34 |

- **Vias removed: 9.**
  - through 0.35/0.20: 1 (GND at (1.75, 22.25))
  - L5-Bot: 7 (VCC3V3 at (3.025, 21.05), (5.675, 21.05) and (10.825/12.025/12.825/13.225, 18.05); SD-DAT1 at
    (14.95, 20.8))
  - L4-L5: 1 (SD-DAT1 at (14.95, 20.8))
- **Vias added: 20.**
  - through: 1 (TDI at (61.76, 3.72))
  - Top-L2: 5 and L2-L3: 5. These form 5 Top-L3 stacks: TCK at (26.725, 11.625), (25.175, 12.3) and
    (14.4, 18.725); TDI at (26.775, 4.725) and (25.075, 3.975).
  - L4-L5: 3 and L5-Bot: 6. These are the stacks TMS at (11.075, 13.975), TDO at (24.8, 4.975) and (11.1, 2.425),
    plus single L5-Bot lasers for VCC3V3 at (1.3001, 17.75), (5.2999, 22.34) and (15.3199, 17.99).

**Via totals:**

| type | before | after | change |
|---|---|---|---|
| Top-L2 | 356 | 361 | +5 |
| L2-L3 | 314 | 319 | +5 |
| L4-L5 | 318 | 320 | +2 |
| L5-Bot | 335 | 334 | -1 |
| all lasers | 1323 | 1334 | +11 |
| buried | 409 | 409 | 0 |
| through | 327 | 327 | 0 (+1 -1) |
| all vias | 2059 | 2070 | +11 |

**Nets touched (13):** GND, SD-CMD, SD-DAT0, SD-DAT1, SD-DAT2, SD-DAT3, TCK, TDI, TDO, TMS, VCC1V0, VCC3V3, VU,
in 20 added clusters.

## JTAG branches (gate `jtag`)

| net | header pin | branch mm | net length before -> after (mm) | layers | vias | joins at |
|---|---|---|---|---|---|---|
| TCK | JP3-1 | 27.0598 | 63.93 -> 88.16 (+24.23) | Top 13 + L3 6 | 6 lasers (3 Top-L3 stacks) | U2-16 area (26.725, 11.625) |
| TMS | JP3-2 | 39.8221 | 49.82 -> 84.46 (+34.64) | L4 7 + Bot 9 | 2 lasers (1 L4-Bot stack) | TMS copper at (35.8, 8.15) |
| TDI | JP4-1 | 44.1253 | 58.49 -> 102.09 (+43.60) | Top 8 + L3 1 | 4 lasers + 1 through (chain restore) | TDI copper at (34.35, 4.725) |
| TDO | JP4-2 | 44.6336 | 62.94 -> 107.69 (+44.74) | L4 7 + Bot 22 | 4 lasers (2 L4-Bot stacks) | TDO copper at (28.35, 4.35) |

Total net length change is +147.21 mm; the branches total 155.64 mm. TCK stays under the 30 mm TCK stub warning.

### Routing variants (C/route_jtag.py = router.py A* with EDGE 0.40, bucketed via_ok, via-cost multiplier vm)

Lengths are the router's raw lengths, before simplification.

| order, vm | TCK mm / vias | TMS | TDI | TDO | vias total |
|---|---|---|---|---|---|
| TCK only, vm 1 | 22.61 / 13 | - | - | - | - |
| TCK,TMS,TDI,TDO, vm 4 | 27.44 / 6 | 33.91 / 3 | 45.29 / 4 | 32.61 / 8 | 21 |
| TDI,TDO,TCK,TMS, vm 4 | 26.06 / 6 | 35.03 / 11 | 35.35 / 6 | 36.73 / 4 | 27 |
| TDI,TDO,TCK,TMS, vm 8 | 34.50 / 4 | 39.18 / 10 | 35.35 / 6 | 36.59 / 4 | 24 |
| TMS,TCK,TDO,TDI, vm 8 | 34.50 / 4 | 25.39 / 6 | 45.23 / 4 | 36.59 / 4 | 18 |
| **TCK,TMS,TDI,TDO, vm 8 (chosen)** | 27.44 / 6 | 40.14 / 2 | 45.29 / 4 | 45.59 / 4 | **16** |
| TCK,TMS,TDI,TDO, vm 16 | 34.61 / 4 | 40.13 / 2 | 45.32 / 4 | 45.53 / 4 | 14 (TCK over 30 mm) |

I chose the variant with the fewest vias that keeps TCK under 30 mm. C/simplify.py then straightened the router's
jog chains from 245 to 73 tracks, keeping at least 0.10 mm to other nets and 0.40 mm to the edge. The full gate
confirmed the result.

## Gates (C/gate_final/gate.txt), exit 0

**PASS:**

- **inputs, base_moved:** 22 moved pads.
- **route_check (official, edge 0.30):** 0 violations, 0 open.
- **widthcheck:** 0 of 100.
- **judge:** drc_new 0; dup t/v 23/0, same as current.
- **prune_stubs:** 0 dead.
- **route_conn:** 0 open.
- **route_check_0.40:** 0 violations, 0 open; SDRAM rules applied and 15 X3 keep-outs.
- **drc_sdram:** 34 -> 34, 0 new.
- **bottom_land:** 6 pads, 0 contacts.
- **ownership:** 13 nets.
- **sdram:** 55 nets, 529 tracks / 112 vias identical.
- **jtag:** see the table above.
- **via_types**
- **edge_new:** min 0.498.
- **copper_margin:** min 0.1014, 0 below 0.10.
- **hole_hole:** shared-layer min 0.3803.
- **through_over_smd:** 0; tangent 10 -> 10.
- **g_ring:** 0 through vias.
- **keepouts:** 0 overlaps; nearest new copper 0.288.
- **usb:** hash 8e4660cf3c4d702dc00fb57ce9212718 unchanged, P = N = 12.1863, gap 0.1500.
- **lasers:** 1323 -> 1334.
- **planeweb:** L2 1441.79 -> 1440.57 mm2, L5 1414.94 -> 1414.57 mm2.
- **relief:** JP3-3 on L2 4 -> 4 spokes, JP4-3 on L5 4 -> 4.
- **comp_clearance:** 0 new.
- **sliver:** < 0.10: 0; < 0.11: 27 -> 27.

**WARN (allowed):**

- **placement:** C11, C12, C13, R35 are off the no-PMOD target sites, as explained above.
- **via_in_smd_new:** 3 new microvia-in-pad pairs. One is not fully inside: the existing SD-DAT3 L5-Bot laser at
  (13.25, 19.45) sticks out of R34-4 by 0.04 mm. Same net.
- **body_check:** X2[11-20] body to C11-2, C12-2 and R35-2 is 0.070 mm. The owner's no-PMOD sites give the same
  0.070 mm.
- **silk:** a new opening finding: the U7 pin-1 dot arc (7.825, 20.4) is 0.205 mm from the JP3-1 opening.
  - X2 labels: worst to copper 0.2552 ('1V0'), worst to openings 0.254.
  - X3, R34, JP3 and JP4 designators are hidden.
  - The title changes 2.2 -> 2.7 at (37.70, 3.77).

## Margins (lowest new copper to other nets)

| gap mm | new copper | other net |
|---|---|---|
| 0.1014 | TDO L4 (24.8, 4.975)-(28.35, 4.35) | CHAN24 L4 |
| 0.1018 / 0.1019 | SD-DAT2 Bottom lane | R34-2 (SD-DAT1) / VCC1V0 0.4 |
| 0.1019 | TDO Bottom | FT-VPHY 0.37 |
| 0.1033 | TMS L4 | SD-DAT1 through via (7.25, 18.15) |
| 0.1048 / 0.1049 | TDO Bottom | X2-36 / X2-34 pads |
| 0.1067 | TDI Top | USB5V0 0.4 (DC rail) |
| 0.1069 | TDI Top | GND through via (20.7, 3.85) |

Other margins:

- edge 0.498
- hole-to-hole on a shared span 0.3803
- X3 keep-outs 0.288
- The header TH holes to X3 G2 are 0.5691 (JP4-1) and 0.6156 (JP4-2). These are the owner's header sites, and the
  gate does not apply its 0.63 through-via rule to them.

Disjoint-span via pairs (holes in different drill spans), listed by hole_hole:

- TCK Top-L3 stack at (25.175, 12.3) against SD-CLK L4-Bot at (25.3, 12.3): -0.025
- TCK at (26.725, 11.625) against N$LD1A L4-L5: 0.0268
- VCC3V3 laser (15.32, 17.99) against GND Top-L2: 0.1509

The L3-L4 core separates each pair. The CURRENT board, which is Altium DRC 0, already has 159 such pairs under
0.24 mm and 31 under 0.03 mm.

## Risks

1. **Stub length (electrical):** the header branches are 27-45 mm open stubs whenever no cable is plugged in.
   - At about 6.5-7 ps/mm (guess, stripline/microstrip on this stack), the TCK stub is about 0.18-0.19 ns one way
     and about 0.37 ns round trip. That is below an FT2232H edge of 1-2 ns, so expect only small edge shelving.
     TCK joins right at U2-16, the driver end, which is the benign end.
   - TMS, TDI and TDO are sampled on TCK edges and tolerate the ringing at JTAG rates (6-30 MHz). This is a guess,
     not simulated.
   - no-PMOD has the same topology. If it matters, a 0 ohm/22 ohm series part at the header is the industry fix
     (not done; it adds parts).
2. **Partial microvia-in-pad:** the existing SD-DAT3 laser overhangs R34-4 by 0.04 mm. With copper-filled lasers
   (PCBWay HDI, guess) there is no solder-wicking risk. Otherwise a small void risk at that joint.
3. **X2 body clearance:** the X2 body is 0.070 mm from C11-2, C12-2 and R35-2. The owner's sites give the same
   number, so this is inherited, not introduced.
4. **C13 decoupling loop:** the VCC3V3 via is now 1.84 mm away through a 0.3 mm track. The G2-ring rule forbids a
   via on the pad. Estimated extra 0.6-0.9 nH (guess). GND returns through a 1.6 mm strap to C149-1.
5. **TDI along the west edge:** TDI runs on Top along the west edge region (min edge 0.498). It passes USB5V0 at
   0.1067 and PROG# at 0.1105. Both are slow or DC nets.
6. **Silk:** the U7 pin-1 dot is 0.205 mm from the JP3-1 mask opening (WARN only).
7. **Disjoint-span laser overlaps:** the TCK stack overlaps SD-CLK and N$LD1A in XY across the L3-L4 core. This
   is the board's existing practice, but PCBWay CAM may query it.
8. **Model used for the routing run:** the JTAG router ran on work/route_model2.json, which still held the earlier
   L4 SD-DAT2 variant. The final plan was re-verified end to end by qc (0 new DRC, 0 open, 0 dead) and by the full
   gate (exit 0).
