# Rev 3 route, strategy B (hand-first): result

Board: `Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc` md5 e7c1957d (not opened or changed). This run wrote only under
`tools/route/rev3/B/`.

## Verdict

**Every gate passes.** The plan closes every open connection (0 opens on 0 nets). It adds 0 new clearance or DRC
violations, 0 shared-layer hole-to-hole violations, 0 through vias in SMD pads and 0 dead stubs. The USB pair is
14.7263 / 14.7263 mm with 0 mismatch. The body gate gives the same 15 findings as today's board; the only change is
that the X2 pin runs are grouped differently.

All the deliberate nets are hand-routed: USB pair, USB5V0, VU, VBATT, the X1 / X4 GND ties, D3, FT-RXTX-LED, CHAN7,
CHAN20, plus TDI, CHAN19 and CHAN25. The router routed only 4 short leftovers: GND at R86-1, LED2, N$BTN and
UART_FT_RTS#.

## Files and which base each one assumes

| file | md5 | base |
|---|---|---|
| `final_plan.json` | f75cd759 | **prep/base_cur.json (md5 bb513e6c, pads UNMOVED)** + `moves` X1 dx +2.54, X4 dx +2.00, LD6 dx +0.3001 dy -0.4. This is the emit_copper input (rev2 final_emit.json / rev3 C precedent). R136 / R84 / R86 rotations and the X2-10 / X2-30 pad moves are in `_meta.placement_before_emit`: run a placement script (FabB_SyncPlace.pas pattern, FabB_Rev2Pads2.pas reversed) BEFORE the emit. |
| `work/plan_routed.json` | 3e65f45f | the same copper with `moves []`, for **prep/base_new.json (md5 b4f2e944, all pads moved)**. Every gate ran on this twin. |
| `work/hand.json` | a51e6808 | hand copper (tracks, vias from/to), its removals and the dropped kept pieces, relative to base_cur copper |
| `work/rip_B.json` | 1886d790 | prep/rip.json + 19 extra hand rips; 6 kept pieces dropped; `moves []` (compose_rev3 input) |
| `work/r4.json` / `work/r4b.json` | 91c2d14c / fd5f4c2c | router leftovers / the same with 2 DFA hand tweaks |

`scripts/final.py` proves three things:
- apply(base_cur, final_plan) and apply(base_new, plan_routed) give identical copper.
- The X1 / X4 / LD6 pads equal base_new's.
- The only pads that still differ are R136, R84, R86, X2-10 and X2-30, which the placement script handles.

## Commands (cwd `tools/route/rev3/B`, all `python -B`)

```
python -B scripts/hand.py            # hand copper -> work/hand.json + work/rip_B.json; exact check: 0 problems
python -B scripts/opens.py hand      # 4 nets left: GND(R86-1), LED2, N$BTN, UART_FT_RTS#
python -B scripts/mkmodel.py         # work/model_B.json = after_rip - hand rips + hand copper (router model)
python -B scripts/rx.py --model work/model_B.json --nets "GND,UART_FT_RTS#,LED2,N\$BTN" --rip 2 --pops 2000000 --order name --via-cost-mult 3 --out work/r4.json
python -B scripts/tweak_r4.py        # work/r4b.json (LED2 via off the R84-1 corner, GND through via centred MP1/MP2)
python -B scripts/compose_B.py work/r4b.json   # -> work/route_B.json -> prep/scripts/compose_rev3.py base_new rip_B -> work/plan_routed.json
python -B scripts/gate_B.py work/plan_routed.json gates   # all gates -> gates/check.json + *.txt
python -B scripts/final.py           # -> final_plan.json + the apply proofs
```

`scripts/rx.py` wraps router_a (SDRAM-D0..15 rules, through-via-in-SMD mask) with EDGE 0.40. At most 2 router
processes ran at once, and none of them is still running.

These router trials shaped the hand routes:
- r1 / r2 routed all 7 leftovers, but TDI came out at 11.6 mm with 14 vias.
- t_tdi routed TDI alone: 3.4 mm with 4 vias.
- t_c25 and t_c1925 routed CHAN25 with TDI held fixed. Both failed.
- t3a / t3b routed with the TDI diagonal ripped.

## Gate outputs (gates/check.json, plan md5 3e65f45f)

| gate | result |
|---|---|
| G1 emit_match base_cur and base_new, indep_emit | [] / [] / [] / []; kill sets identical; 136 tracks + 30 vias found |
| G1 plan duplicates / zero length / < 0.01 mm | 0 / 0 / 0 |
| G2 route_check.py (official, vs base_new) | violations 0, open 0, PASS |
| G2 route_check with SDRAM-D patch, EDGE 0.30 and 0.40 | violations 0, open 0, PASS (both) |
| G3 widthcheck.py | 0 of 122 tracks (PWR_SWITCH 6, PWR_RAILS 10 checked) |
| G4 prune_stubs.py | 0 tracks, 0 vias dead; open after prune 0 |
| G4 route_conn.py | open connections 0 on 0 nets |
| G5 judge.py (rev2, incl. usb_metrics) | open_exact 0; DRC base_cur 34 -> result 31, new 0, fixed 3; through via in SMD pad []; emit problems 0; dup tracks 23 (= base_cur's 23) |
| G5 edge, new copper | 0 below 0.40; min 0.4119 mm |
| G5 hole-to-hole, new vias, holes sharing a layer | 0 below 0.24; min 0.2405 mm. Board-wide shared-layer pairs: 0 (base_cur 0). X1 slots measured as real 0.60 x 1.30 slots. |
| G5 hole-to-hole, disjoint spans (information) | 7 new via-site pairs (14 via-to-via entries; see weaknesses); board via-to-via total 163 vs base_cur 155 |
| G6 through via land overlapping / touching an SMD pad | overlap [] ; touch: 10, all already in base_cur (0 new) |
| G6 microvias in SMD pads | 151 vs base_cur 141. The 12 new ones are all intended: X1-5 x2, MP2 x2, MP3 x2, MP4, the kept MP1 laser, U2-54, LD6-K, X4-2 x2 |
| G7 USB | P 14.7263 / N 14.7263, mismatch 0.0000, Top only, w 0.15, gap 0.15, 0 vias; coupled at 0.30 +/-0.01: 12.092 mm (base_cur 9.552; uncoupled 2.634 mm, unchanged) |
| G7 L2 under the pair | 0 new non-GND L2 lands within 0.19. 2 pre-existing near U2 (FT-VPHY L2-L3 (25.175, 15.40), N$LD0G through (24.425, 15.70)) |
| G7 body_check.py (comps_B.json: R136 0, R84 180, R86 270, LD6 180) | rc 1, 15 findings; base_cur rc 1, 15 findings. U7/C149 0.000 is pre-existing. X2 runs regroup [21-30]/[31-40] -> [21-29]/[30-40]: C7 drops out, C4 comes in; all at 0.060 (X2 rule 0.05) |
| G8 plane web | L2-GND 1 net component, 1441.79 -> 1442.31 mm2; L5-VCC3V3 1 component, 1414.94 -> 1415.58 mm2; 0 objects off the main web |

## Metrics (measured)

- **Plan size:** removes 136 tracks (126.23 mm) and 30 vias; adds 122 tracks (156.25 mm) and 47 vias; 3 part moves.
  - Board totals: tracks 5691 -> 5677, vias 2059 -> 2076, through vias 327 -> 324.
- **Tracks added / removed by layer:**
  - Top +45 (85.80 mm) / -51 (62.91 mm)
  - L3 +49 (48.67) / -49 (35.38)
  - L4 +20 (16.87) / -8 (12.24)
  - Bottom +8 (4.91) / -28 (15.70)
- **Vias added / removed by type:**
  - laser Top-L2 +17 / -10
  - laser L2-L3 +10 / -7
  - buried L3-L4 +9 / -3
  - laser L4-L5 +5 / -3
  - laser L5-Bot +5 / -3
  - through +1 / -4
- **USB pair:** today's south-exit topology +2.54. New legs: P 3.566 mm, N 3.939 mm. Totals: P 14.7263, N 14.7263 (base_cur 12.1863 each), mismatch 0.
- **CHAN7:** new hand Top run 12.853 mm, 0 vias: (26.67, 24.13) -> (27.55, 22.85) -> (37.25, 22.85) -> (37.25, 21.25). Net total 19.896 -> 30.450 mm.
- **CHAN20:** new hand L3 run 11.685 mm, 0 new vias; it ends at the existing pocket buried via (36.275, 2.40). Net total 17.417 -> 28.436 mm.
- **Power nets:**
  - VU minimum width 0.20, the same as today. Of the new 11.19 mm, 2.36 mm is at 0.40 and 8.83 mm at 0.20.
  - USB5V0: new 3.63 mm at 0.25 (minimum 0.20 elsewhere on the net, unchanged).
  - VBATT: new 2.94 mm at 0.30 to X4-1.
- **DQ:** D3 is the only DQ net touched. Its length is unchanged, 19.1158 -> 19.1158 mm (delta 0.0000). Its through via at (33.975, 8.925) is now buried L3-L4 + L4-L5 + L5-Bot at the same point, so it has 4 vias instead of 2. The other D0-15 and SDRAM-D0-15 nets are unchanged.
- **Other net lengths, base_cur -> result:**

  | net | base_cur (mm) | result (mm) | change |
  |---|---|---|---|
  | TDI | 58.49 | 60.29 | +1.80 |
  | CHAN19 | 98.32 | 98.48 | |
  | CHAN25 | 45.02 | 43.37 | |
  | CHAN13 | 52.98 | 52.47 | |
  | CHAN10 | 44.56 | 44.14 | |
  | CHAN12 | 56.53 | 57.68 | |
  | CHAN23 | 45.42 | 44.71 | |
  | UART_FT_RTS# | 33.40 | 35.03 | |
  | LED2 | 40.65 | 34.66 | |
  | N$BTN | 26.30 | 26.38 | |
  | FT-RXTX-LED | 2.88 | 3.65 | |

## Known weaknesses

Measured:
1. CHAN7 is +10.55 mm and CHAN20 is +11.02 mm. The X2 pins moved 10.16 mm west, but the FPGA-side breakouts stayed east, so the new runs go back east.
2. Top traces now run under the X1 receptacle, between the signal row and the MP row:
   - CHAN7 at y 22.85 and CHAN10 at y 22.50.
   - The new GND through via (31.00, 23.325) for R86-1 sits between MP1 and MP2, about 0.1 mm from each (same net).
   Today's board already has Top copper under X1, so this is not new in kind.
3. VU stays 0.20 through the neck between X4-MP2 (top 3.70) and the SD-CMD laser (37.20, 4.50). CHAN23 shares that neck at y 4.17. Only 2.36 mm of VU reaches 0.40.
4. 7 new via-site pairs (14 via-to-via entries) of drills on disjoint layer spans are under 0.24 mm apart. The worst, at -0.0086 (overlapping in plan view), is the TDI Top-L3 stack (35.65, 0.75) over the TDO L4-Bot stack (35.75, 0.65). The others:
   - X1-5 GND lasers vs N$BTN / CHAN11 buried vias: 0.0066 / 0.10 / 0.15
   - FT-RXTX-LED U2-54 stack vs N$LD0R L4-Bot stack: 0.056
   - X4-2 GND laser vs CHAN26 buried: 0.194
   - X1-5 laser vs N$BTN L4-Bot (router): 0.227

   The board's own checker (geo / route_check) checks only drills that share a layer, and the released base_cur carries 155 such pairs (41 below 0.05).
5. 12 new microvias sit in SMD pads, and the FT-RXTX-LED via-in-pad stacks at U2-54 and LD6-K are stacked. All of them need filled and capped microvias. The board already carries 141 microvias in SMD pads.
6. The X1-MS1 slot and the kept GND laser (30.40, 23.95) measure 0.155 mm apart in the circle model (judge / router), but 0.505 mm to the real slot.
7. TDI gains 3 vias near X4-MP2, and UART_FT_RTS# uses 2 buried vias plus 1 stack (router).

Guesses (not measured):
- The disjoint-span near-overlaps (item 4) are probably acceptable to PCBWay, because each laser stops on its own capture pad across the L3-L4 core and the same pattern is already on the released board. Not confirmed with the fab.
- The longer CHAN7 / CHAN20 are probably harmless (header GPIO, no timing constraint known).
- Removing D3's Top-L3 via stub is probably a small SI improvement.

Not done in this step: silkscreen (later stage), Altium DRC on the emitted board, and the placement script.
