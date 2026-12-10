# Rev 3 routing, strategy A (router-first): RESULT (2026-12-10)

## Verdict

**A complete, legal copper plan exists. ALL gates PASS on both files. The plan has 0 open connections, 0 dead stubs,
0 route_check violations, 0 width violations and 0 NEW DRC findings. No through via overlaps an SMD pad. The body gate
shows no overlap, and its findings are the same as the released board's.**

Physically the plan is sound:

- The USB pair keeps the released topology. It is 2.54 mm longer on both legs, still Top-only over L2 and still
  matched to 0 µm.
- VU, the current path from the USB connector to the charger, is now 0.40 mm through the X4 neck. The 0.20 copper it
  replaces was narrower.
- Every GND tie that moved lands in its pad on short lasers.

Strategy A pays its cost in the south-centre neck between X4-MP2 and the SDRAM via field:

- TDI takes a 10.6 mm, 10-via detour. It is a JTAG line clocked at a few MHz, so the detour is harmless.
- Three Bottom-side GND ties became 4-level microvia stacks.

Both points are listed under Weaknesses.

## Files and which base each one assumes

| file | moves | applies to | role |
|---|---|---|---|
| `tools/route/rev3/A/plan_a.json` (md5 cde411b7...) | `[]` | `prep/base_new.json`: pads ALREADY moved, copper = released e7c1957d | the gate file; every gate ran on it |
| `tools/route/rev3/A/final_plan.json` (md5 cdfacd00...) | 6 (X1, X4, LD6, R136, R84, R86) | `zulu_a7_fab_b.PcbDoc` md5 e7c1957d AS IT IS (pads UNMOVED = `prep/base_cur.json`), after the X2 pad script | the emit file. Its copper is identical to plan_a, and it was gated too |

This follows the x3 / rev2 precedent: the gate file has moves [] on the moved base, and the emit file carries the
part moves.

- `final_plan._meta.x2_pad_moves` holds the two X2 pad moves (X2-10 and X2-30 by -10.16 mm). These are pad-level moves.
  They must run BEFORE the copper. They are not in `moves`, because a `moves` entry for X2 would shift the whole header.
- `emit_copper` / `compose_plan.apply` only translate parts. R84 (0 -> 180), R86 (0 -> 270) and R136 (90 -> 0) also
  rotate, so a placement script must set their Rotation (FabB_SyncPlace.pas pattern).
- G0 on final_plan confirms the scope (measured). After translation, the only pads that differ from base_new are:
  - R136-1/2, R84-1/2, R86-1/2 (the rotations);
  - X2-10 and X2-30 (the pad moves).

  Every other pad of X1, X4 and LD6 lands exactly.

## Commands (all `python -B`, run from `tools/route/rev3/A/work` unless noted)

```
python -B ../scripts/manual_a.py                                   # -> manual_a.json: USB extension, X1 / X4-2 GND lasers, FT-RXTX-LED stacks
python -B ../scripts/build_model.py m1.json manual_a.json          # after_rip + hand copper
python -B ../scripts/rx.py   --model m1.json --nets "VU,VBATT,USB5V0" --widths widths_a.json --order short --rip 0 --pops 3000000 --out p1.json
                                                                   # VBATT 0.40 + USB5V0 0.20 routed; VU 0.40 'nopath' (grid margin)
python -B ../scripts/build_model.py m2.json manual_a.json p_vu30.json p1.json
python -B ../scripts/rx_a.py --model m2.json --nets CHAN25 --widths widths_a2.json --layers layers_a.json --order short --rip 0 --pops 3000000 --out r6.json
python -B ../scripts/build_model.py m4.json manual_a.json p_vu30.json p1.json r6.json
python -B ../scripts/rx_a.py --model m4.json --nets "CHAN10,CHAN12,CHAN13,CHAN19,CHAN20,CHAN23,CHAN7,D3,FPGA-TCK,FT-RXTX-LED,GND,LED0_R,LED2,N\$BTN,NetLD6_A,TDI,UART_FT_RTS#,VCC3V3" \
       --widths widths_a2.json --layers layers_a.json --order short --rip 2 --pops 1500000 --checkpoint r7.ckpt.json --out r7.json
                                                                   # 19 routed, CHAN23 failed (budget)
python -B ../scripts/build_model.py m6.json manual_a.json p_vu30.json p1.json r6.json r7.json
python -B ../scripts/hand_c23.py m6.json hand_c23.json            # CHAN23 by hand on L3, 0 problems
python -B ../scripts/build_model.py m10.json manual_a.json p1.json r6.json r7.json hand_c23.json --rip xrip_vu.json
python -B ../scripts/hand_vu.py m10.json p_vu40h.json 0.40         # VU 0.40 by hand through the neck, 0 problems
python -B ../scripts/compose_a.py plan_v4c.json manual_a.json p_vu40h.json p1.json r6.json r7.json hand_c23.json --rip xrip_vu.json xrip_c23.json
python -B ../scripts/smooth_a.py plan_v4c.json ro_v2.json plan_v4s.json          # ro_v2 = r6 + r7 + p1 (router copper only)
python -B ../scripts/widen.py plan_v4s.json plan_v4.json VU=0.40,0.35,0.30 --split 0.5
# from tools/route/rev3/A:
plan_a.json = work/plan_v4.json with moves [] and _meta (apply_to base_new)
python -B scripts/make_final.py plan_a.json final_plan.json
python -B scripts/check_a.py plan_a.json gates/plan_a
python -B scripts/check_a.py final_plan.json gates/final_plan
python -B scripts/summarize.py gates/final_plan        # -> gates/final_plan_summary.md (table below)
```

At most one router process ran at a time (r4 was stopped). No python process of this agent is left running; checked
with Get-CimInstance on python.exe.

### Pipeline fixes made on the way (measured)

- **Compose v1 was open 4** (GND U3-6, D3, VU, CHAN10). The plan before pruning was open 0, so the prune passes caused
  it. Two causes:
  - Router stacks sat on the interior of same-net tracks. `prune_stubs` only trims back to via centres lying on the
    centreline, so it cascaded dead-branch removal through whole nets.
  - The VU stub was ripped.

  Fixes:
  - `compose_a.split_at_vias`: split such tracks at the foot of the perpendicular. No copper moves. It split 6 tracks.
  - The hand VU starts exactly on (33.95, 5.70).
- **Two redundant CHAN23 L2-L3 microvias** (37.00, 6.65) and (41.15, 6.20) were left when the Top halves were pruned.
  `xrip_c23.json` removes them. `scripts/useless_stacks.py` now finds 0 NEW one-layer stacks; the 20 old ones are on
  the released board.

## Gate results (final_plan.json; plan_a.json identical except G0 = 0 moves)

| gate | result |
|---|---|
| G0 moves | 6 moves = prep/moves.json, 0 refs missing. Translation diffs only at the 3 rotated parts and X2-10/30 (expected, see above) |
| G1 emit (judge base_cur / base_new, indep) | problems 0 / 0, indep 0 / 0, kill 151 tracks 38 vias = remove 151 / 38, same sets True |
| G1 native keys | 151 track + 38 via removals; native-key misses: 0 tracks, 0 vias; duplicate keys in plan: 0 |
| G1 plan duplicates / zero length | all 0 |
| G2 route_check (official) | plan: 143 tracks, 72 vias, 151 removed; board then: 5683 tracks, 2093 vias / violations: 0 / open connections after the plan: 0 on 0 nets / PASS |
| G2 route_check SDRAM-D0..15, EDGE 0.30 and 0.40 | violations 0, open 0, PASS (both) |
| G3 widthcheck | width violations 0 of 143 tracks; classes {'PWR_SWITCH': 6, 'PWR_RAILS': 10} |
| G4 prune_stubs (official CLI) | 0 tracks, 0 vias dead; open after prune: 0 {} |
| G4 route_conn (official CLI) | open connections 0 on 0 nets |
| G4 dead (in-process) / dead branches / crumbs | 0 / 0 / 0 |
| G5 judge.py (official) | emit problems 0, open 0, DRC {unmoved_base 34, base_moved 107, result 31, **new_vs_unmoved 0**, fixed_vs_unmoved 3}, through-in-SMD 0, new uvia-in-SMD 12, dup tracks 23 (= released 23) |
| G5 exact DRC incl. hole-to-hole 0.24, SDRAM-Dn 0.10 (NEW vs base_cur) | base_cur 34, result 31, **NEW 0**, fixed 3 |
| G5 edge >= 0.40 for new copper | violations 0, min 0.5619 mm |
| G6 through via in SMD pad (overlap / touch / judge) | **0** / 10 (pre-existing same-net touches within 1 µm, all released) / 0 |
| G6 real X1 slot hole-to-hole (rule 0.24, all nets) | min 0.5051 (MS1), 0.5951 (MS2) |
| G6 X1 MH hole-to-hole (all nets) | min 0.484 (CHAN12 buried, MH2), 0.5066 (CHAN12 through, MH2) |
| G7 USB L2 reference | NEW non-GND via voids within 0.10 of the pair: **0**. The 6 listed are the released ones (FT-VPHY, N$LD0G); non-GND L2 tracks 0 |
| G7 X1 GND ties in pad | X1-5 1, MP1 1, MP2 1, MP3 1, MP4 1 |
| G7 X4-2 GND ties in pad | 2 |
| G7 FT-RXTX-LED | Top-L2-L3 stack in U2-54 (31.750, 18.975), L3 run, Top-L2-L3 stack in LD6-K (34.700, 19.575); 3.888 mm |
| G7 USB5V0 north | min pad gaps 0.1175 (X1-2), 0.124 (X1-3) vs rule 0.09; MH1 land gap 0.4277 |
| G8 USB | ok True: P 14.7263 / N 14.7263 mm, mismatch 0.000, Top only, w 0.15, 0 vias, min gap 0.15, coupled at 0.30 +-0.01 12.092 mm |
| G9 power | VU new 0.40 x5 / 0.35 x1 / 0.30 x1 (min 0.30), 0 vias; USB5V0 new 0.20, 0 vias; VBATT new 0.40, 0 vias |
| G11 body gate | 0 overlaps; 15 pair findings = the same 15 as the released board (U7/C149 0.000 and X2 0.06, X2 rule 0.05) |
| planeweb (info) | L2-GND and L5-VCC3V3: 1 component with net objects, 0 objects off the main plane (same as released) |

Full tables: `gates/final_plan_summary.md`, `gates/plan_a_summary.md`; raw: `gates/*/check.json`.

## Metrics (measured)

**Copper added / removed (plan vs released e7c1957d):**

| | Top | L3 | L4 | Bottom | total |
|---|---|---|---|---|---|
| tracks added | 41 (63.43 mm) | 55 (51.31 mm) | 34 (45.40 mm) | 13 (18.05 mm) | 143 (178.19 mm) |
| tracks removed | 53 (44.45 mm) | 46 (35.99 mm) | 17 (25.67 mm) | 35 (40.55 mm) | 151 (146.66 mm) |

| via type | added | removed | net |
|---|---|---|---|
| laser Top-L2 0.30/0.15 | 17 | 13 | +4 |
| laser L2-L3 0.30/0.15 | 14 | 10 | +4 |
| buried L3-L4 0.27/0.15 | 19 | 3 | +16 |
| laser L4-L5 0.30/0.15 | 10 | 4 | +6 |
| laser L5-Bottom 0.30/0.15 | 10 | 4 | +6 |
| through 0.35/0.20 | 2 | 4 | -2 |
| total | 72 | 38 | +34 |

Board totals: tracks 5691 -> 5683; vias 2059 -> 2093; through vias 327 -> 325. There are 2 new through vias, CHAN13
(28.525, 23.250) and CHAN12 (36.550, 21.200), and neither is in an SMD pad.

**USB_D_P / USB_D_N:**
- Both legs are 14.7263 mm; released 12.1863, so +2.540 each. Mismatch 0.000 mm.
- Top only, 0.15 / 0.15, 0 vias, min gap 0.150.
- Coupled length at 0.30 +-0.01 centre spacing is 12.092 mm (released 9.552). The uncoupled pad fan-out stays at
  2.634 mm, as released: the whole extension is coupled.

**CHAN7 / CHAN20** (net totals, released -> result; the X2 pads moved 10.16 mm):

| net | released -> result | delta | vias | new copper |
|---|---|---|---|---|
| CHAN7 | 19.896 -> 31.087 mm | +11.190 | 11 -> 13 | 13.49 mm (Top 12.07, L3 1.42), 1 Top-L2 stack |
| CHAN20 | 17.417 -> 27.310 mm | +9.893 | 4 -> 5 | 10.56 mm (L4 9.80, L3 0.76), 1 buried via |

**VU:**
- New copper min width 0.30 mm. It replaces 16 released 0.20 mm tracks.
- 0.40 mm for 9.0 mm, from (33.95, 5.70) through the X4-MP2 neck to (41.91, 3.02).
- Then 0.35 / 0.30 over the last 0.91 mm to (42.825, 2.95), where CHAN25's new Top run and TCK's via (43.00, 3.30)
  close in. It joins the released 0.20 run there.
- No layer change, so no vias; the "2 vias per layer change" preference does not arise.
- The VU outer minimum on the whole board is still 0.20, from the released run east to X2-22. That run is unchanged.

**VBATT and USB5V0:**
- VBATT: 0.40 mm, 2.72 mm, to the new X4-1.
- USB5V0: 0.20 mm, 2.99 mm, from the new X1-1, 0.4277 mm from the MH1 land.

**SDRAM DQ:** only D3 is touched.
- Length 19.116 -> 18.655 mm (-0.461).
- Its through via (33.975, 8.925), displaced by X4-2, becomes an L3-Bottom stack at (34.025, 8.700): buried L3-L4 plus
  lasers L4-L5 and L5-Bot. Via objects 2 -> 4.
- Exact DRC with the router_a SDRAM rules (0.10 inner) shows 0 NEW findings.
- The other 15 DQ nets are unchanged.

**Other nets:**

| net | released -> result | delta | vias |
|---|---|---|---|
| TDI | 58.491 -> 69.081 mm | +10.590 | 12 -> 22 |
| CHAN25 | 45.022 -> 43.135 mm | -1.887 | 13 -> 10 |
| CHAN23 | 45.421 -> 42.173 mm | -3.249 | 18 -> 16 |
| CHAN19 | 98.316 -> 99.754 mm | +1.438 | |
| CHAN12 | 56.528 -> 56.940 mm | +0.412 | 15 -> 25 |
| LED2 | 40.648 -> 34.520 mm | -6.128 | |
| FT-RXTX-LED | 2.875 -> 3.888 mm | | 0 -> 4 |

The full table is below.

## Known weaknesses

### Measured

1. **TDI detour**: +10.59 mm and +10 vias (14 new: Top-L2-L3 / L3-L4 stacks across the neck).
   - Cause: TDI's released Top hop at x 34.35 cannot coexist with VU's Top diagonal through the neck.
   - TDI is a JTAG line (a few MHz), so the extra length and via stubs are electrically irrelevant.
   - It costs laser count and drill time.
2. **Three Bottom-pad GND ties are 4-level microvia stacks** (L2-L3, buried L3-L4, L4-L5, L5-Bot at one point):
   - U3-6 at (34.575, 8.850);
   - R86-1 at (31.400, 23.325);
   - C8-1 at (37.150, 3.825).

   The U3-6 and C8-1 stacks replace GND through vias that X4 displaced, (34.475, 9.0) and (37.15, 4.0). R86-1 is the
   moved R86's tie.
3. **12 new microvias in SMD pads**:
   - 9 are intended: X1-5, X1-MP1..4, X4-2 x2, U2-54, LD6-K.
   - 3 are router L5-Bot lasers in Bottom passives: R86-1 GND, R86-2 N$BTN, R84-1 LED2.
   - No through via is in any SMD pad.
4. **Tight hand routes** (exact-checked, but with little slack):
   - CHAN23 on L3 has 0.0119 mm over the 0.09 rule between the D0 through via and the CHAN18 stack, and between
     VCC3V3 and LED0_G.
   - VU 0.40 has 0.0091 mm over 0.09 to X4-MP2's top edge and to CHAN24's via (37.75, 4.45).
   - Coordinates are emitted at 0.1 µm, so they hold. Any later nudge of X4 or those vias must re-check them.
5. **LD6-K microvia** (34.70, 19.575) sits in the south half of the pad (centre 0.025 mm inside the pad edge). The pad
   centre is blocked on L3 by CHAN19.
6. **VU east taper**: 0.30 / 0.35 for 0.91 mm at x 41.9-42.8. It is still wider than the released 0.20 everywhere.
7. **Pre-existing, not fixed by this plan:**
   - 6 non-GND via voids on L2 within 0.10 mm of the USB pair (FT-VPHY, N$LD0G).
   - Body findings U7/C149 0.000 and X2 0.06 mm.
   - 23 duplicate tracks.
   - 31 exact-DRC findings: 34 on the released board, of which 3 are fixed by this plan.
8. **Emitter scope**: the emitter does not perform the R84 / R86 / R136 rotations or the X2 pad moves. A placement
   script must run first, then the copper script.

### Guesses and judgement (not measured)

- **4-level stacked microvias**: stacks of 3 or more levels are the known weak point of HDI under thermal cycling.
  PCBWay already builds 27 stacked sites on this board (EQ 2026-10-26), so this adds 3 more of a kind already
  accepted. Each adds roughly 0.3-0.5 nH over a through via, which matters most for C8's GND return.
- **The 3 router microvias in 0402/0603 Bottom pads** need copper-filled, capped lasers (the HDI default) to avoid
  solder wicking and tombstoning. The BTN via-in-pad on the released board sets the precedent.
- **D3's -0.461 mm** is about 3 ps of skew. This is negligible at this SDRAM's clock rate.
- **CHAN7 / CHAN20 grew by about 10 mm.** This follows from moving X2-10 / X2-30 by 10.16 mm, not from router
  inefficiency.

## Per-net lengths (G10, from `gates/final_plan_summary.md`)

| net | base_cur mm | result mm | delta | vias cur | vias result |
|---|---|---|---|---|---|
| CHAN10 | 44.562 | 44.332 | -0.230 | 8 | 8 |
| CHAN12 | 56.528 | 56.940 | +0.412 | 15 | 25 |
| CHAN13 | 52.979 | 53.357 | +0.378 | 6 | 4 |
| CHAN19 | 98.316 | 99.754 | +1.438 | 30 | 32 |
| CHAN20 | 17.417 | 27.310 | +9.893 | 4 | 5 |
| CHAN23 | 45.421 | 42.173 | -3.249 | 18 | 14 |
| CHAN25 | 45.022 | 43.135 | -1.887 | 13 | 10 |
| CHAN7 | 19.896 | 31.087 | +11.190 | 11 | 13 |
| D3 | 19.116 | 18.655 | -0.461 | 2 | 4 |
| FPGA-TCK | 95.972 | 96.181 | +0.209 | 21 | 21 |
| FT-RXTX-LED | 2.875 | 3.888 | +1.013 | 0 | 4 |
| GND | 191.112 | 190.307 | -0.805 | 225 | 234 |
| LED0_R | 82.280 | 82.489 | +0.209 | 34 | 34 |
| LED2 | 40.648 | 34.520 | -6.128 | 19 | 21 |
| N$BTN | 26.295 | 26.379 | +0.083 | 11 | 11 |
| NetLD6_A | 0.600 | 0.850 | +0.250 | 0 | 0 |
| TDI | 58.491 | 69.081 | +10.590 | 12 | 22 |
| UART_FT_RTS# | 33.402 | 33.070 | -0.332 | 14 | 16 |
| USB5V0 | 66.174 | 68.733 | +2.558 | 12 | 12 |
| USB_D_N | 12.186 | 14.726 | +2.540 | 0 | 0 |
| USB_D_P | 12.186 | 14.726 | +2.540 | 0 | 0 |
| VBATT | 32.796 | 34.744 | +1.948 | 5 | 5 |
| VCC3V3 | 121.363 | 120.915 | -0.448 | 126 | 125 |
| VU | 96.697 | 96.515 | -0.183 | 28 | 28 |
