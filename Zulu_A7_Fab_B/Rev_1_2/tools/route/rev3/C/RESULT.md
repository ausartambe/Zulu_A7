# Fab B Rev 3, routing strategy C (minimum disturbance): RESULT

**Verdict (measured): ALL GATES PASS.** route_check reports 0 violations and 0 opens. widthcheck reports 0. The judge
reports 0 NEW findings and 0 emit problems. prune_stubs finds 0 dead copper, route_conn finds 0 opens and hole-to-hole
finds 0 NEW. No through via sits in an SMD pad. The body gate finds no overlap, and its result equals the prep
placement. The USB rules pass. No router was run: every new track and via was placed by hand and checked with exact
geometry. That means no router processes were started and there are no orphans.

One rule is not met. The router EDGE band of 0.40 is broken by 2 CHAN25 Top pieces at 0.322 mm (see Weakness 1). The
official gates use 0.30, and they pass.

## Files and bases

| file | moves | base it assumes |
|---|---|---|
| `C/final_plan.json` (md5 3196ba65) | X1 dx +2.54, X4 dx +2.00, LD6 dx +0.3001 dy -0.4 (emit_copper format: ref, NEW origin, dx/dy) | `prep/base_cur.json` (md5 bb513e6c = release_gate/model.json = PcbDoc e7c1957d), pads UNMOVED, applied with compose_plan.apply. This is the **emit input** (rev2 `final_emit.json` role). |
| `C/final_plan_moved.json` (md5 a7cfd590) | [] | `prep/base_new.json` (md5 b4f2e944): pads moved, copper = base_cur copper. This is the **gate input** (rev2 `final_plan.json` / x3 `final_plan.json` role). |

Both files carry identical remove / remove_vias / tracks / vias (124 / 27 / 94 / 48).

make_final.py checks the following:
- base_cur copper equals base_new copper.
- apply(base_cur, final_plan) puts every pad of X1 / X4 / LD6 exactly on base_new.
- The only pads that still differ are R84-1/2, R86-1/2, R136-1/2, X2-10 and X2-30.

emit_copper cannot rotate parts or move single pads. R84 (32.15, 20.15) rot 180, R86 (31.75, 22.95) rot 270 and
R136 (35.60, 19.10) rot 0 must be placed by a placement script **before** the emit. The same goes for the X2-10 / X2-30
pad moves (dx -10.16). The FabB_SyncPlace.pas pattern covers the parts and FabB_Rev2Pads2.pas reversed covers the pads.
`_meta.placement_before_emit` lists these moves. Emit guard: the first free plan via is CHAN10 (37.825, 22.400)
Top-L2, which is not on base_cur.

## Commands (cwd `Rev_3/`, except hand.py)

```
cd tools/route/rev3/C/scripts && python -B hand.py        # -> C/work/rip_c.json, hand.json, after_hand.json
python -B tools/route/rev3/prep/scripts/compose_rev3.py tools/route/rev3/prep/base_new.json \
    tools/route/rev3/C/work/rip_c.json tools/route/rev3/C/work/hand.json tools/route/rev3/C/work/plan_moved.json
python -B tools/route/rev3/C/scripts/make_final.py        # -> C/final_plan.json, C/final_plan_moved.json
python -B tools/route/rev3/C/scripts/gates.py             # -> C/work/gates/ (gates.json + CLI outputs)
```

The gates script runs these CLIs from `tools/`, with every output in `C/work/gates/`:
- `route_check.py <plan_moved> prep/base_new.json`
- `widthcheck.py <PcbDoc> <plan_moved> route/sync/prep/extra_classes.json`
- `route/rev2/judge/judge.py prep/base_new.json prep/base_cur.json <plan_moved> C/work/gates/judge`
- `prune_stubs.py` and `route_conn.py` on `judge/result.json`
- `body_check.py judge/result.json --comps C/work/gates/comps_rev3.json` (rotations from prep/moves.json)

It also runs in-process checks that follow tools/route/x3_3m/A/scripts/check_x3.py.

Outputs of the last runs (measured):
- hand.py: every group OK, violations 0, opens after the hand copper {}.
- compose: one prune pass (17 dead tracks, 5 dead vias). The composed plan removes 124 tracks + 27 vias and adds 94
  tracks + 48 vias, with 0 dead after and 0 opens.

## Gate outputs (measured, C/work/gates/)

| gate | result |
|---|---|
| route_check official (EDGE 0.30) | plan 94 tracks, 48 vias, 124 removed; **violations 0**, opens 0, PASS |
| route_check, SDRAM-D0..15 rules, EDGE 0.30 | violations 0, opens 0, PASS |
| route_check, SDRAM-D0..15 rules, EDGE 0.40 (router band, informational) | FAIL: `edge track CHAN25 at 37.628,0.360` and `42.260,0.360` (Weakness 1) |
| widthcheck | width violations 0 of 94 tracks (PWR_SWITCH 6, PWR_RAILS 10) |
| emit match (judge + independent recount) | 0 problems on base_cur (final_plan) and base_new (final_plan_moved); Kill 124/124 tracks and 27/27 vias; same kill sets on both bases; 0 duplicate or zero-length lines |
| judge.py | emit_problems [], open_exact 0, DRC unmoved base 34 / result 34, **NEW 0**, fixed 0, through_via_in_smd_pad [] |
| full DRC with SDRAM-Dn patch | base_cur 34, result 34, NEW 0 (the 34 are the Rev 2 router-band edge items at y 0.30) |
| prune_stubs | 0 tracks, 0 vias dead; open after prune 0 |
| route_conn | open connections 0 on 0 nets |
| hole-to-hole 0.24 (all via pairs sharing a layer, same net included; via vs drilled pad, slots as 1.30 circles) | base_cur 0, result 0, NEW 0 |
| through via in SMD pad | 0 overlaps and 0 new touches. 10 Rev 2 through vias are tangent (within 0.05 um) to same-net pads in base_cur, unchanged and not counted by the judge. New through vias: only TDI (30.325, 8.500) |
| body gate (body_check.py has run-based X2 grouping) | no overlap (release_body_gate FAIL criterion); findings equal the prep placement (base_new); component clearance of the moved parts >= 0.254 (X2 >= 0.05); 15 CLI WARN pairs, the same count as base_cur (X2 housings 0.06, U7/C149 0.00 body-pad, pre-existing) |
| USB | Top only, 0.15 wide, 0 vias, new pair tracks == prep prediction, no NEW non-GND via voiding L2 within 0.10 of the pair |
| planeweb L2 / L5 | L2: 176 GND objects, 0 off the main pour (base_cur 176 / 0). L5: 99 / 0 (99 / 0) |

## Metrics (measured)

**Tracks per layer** (added n / mm, removed n / mm):

| layer | added | removed |
|---|---|---|
| Top | 34 / 62.53 | 49 / 42.11 |
| L3 | 27 / 25.41 | 40 / 24.20 |
| L4 | 22 / 24.86 | 10 / 14.45 |
| Bottom | 11 / 18.77 | 25 / 19.09 |
| total | 94 / 131.57 | 124 / 99.86 |

Added = 85 hand tracks (109.58 mm) + 9 re-laid kept pieces of split tracks (21.98 mm: Top 5 / 14.05, L4 4 / 7.93).

Removed:
- prep rip: 99 tracks, because I un-ripped the VBATT feeder.
- C extra rip: 13 tracks:

  | net | tracks | layer |
  |---|---|---|
  | USB5V0 | 3 | Top |
  | CHAN10 | 2 | L3 |
  | CHAN13 | 4 | L4 |
  | CHAN12 | 1 | Bottom |
  | TDI | 2 | L3 |
  | UART_FT_RTS# | 1 | Top, shortened |

- compose prune: 12 tracks and 5 via elements. The tracks are 10 dead LED2 Bottom pieces, 1 LED2 L3 piece and the
  Rev 2 X1-5 GND tie's Bottom stub. The via elements are that tie's 4-element L2-Bot column (29.675, 21.70) and its
  Top-L2 via (28.825, 20.875), all dead once X1 moved.
- Of prep's 14 kept pieces, 5 LED2 pieces were pruned.

**Via elements** (added / removed): 48 / 27 at 25 / 16 sites.

| type | added | removed | net |
|---|---|---|---|
| laser Top-L2 | 15 | 10 | +5 |
| laser L2-L3 | 11 | 7 | +4 |
| buried L3-L4 | 9 | 2 | +7 |
| laser L4-L5 | 6 | 2 | +4 |
| laser L5-Bot | 6 | 2 | +4 |
| through | 1 | 4 | -3 |

Board: 5691 tracks / 2059 vias before, 5661 / 2080 after.

**USB pair:**
- P 14.7263 mm, N 14.7263 mm, **mismatch 0.0000**.
- Top only, w 0.15, 0 vias, min P-N gap 0.150.
- Coupled at 0.30 +- 0.01: 12.092 mm (+- 0.005: 11.691). Prep gives 9.55 mm for Rev 2.
- Geometry is the prep prediction: the Rev 2 corner and leg shifted +2.54, keeping the south exit.

**CHAN7 / CHAN20** (2-pin nets, total copper):

| net | Rev 2 | now | via elements |
|---|---|---|---|
| CHAN7 (X2-10 to U1-G17) | 19.896 mm | **31.253 mm** (+11.357) | 11 -> 13 |
| CHAN20 (X2-30 to U1-V15) | 17.417 mm | **26.160 mm** (+8.743) | 4 -> 5 |

**Power:**
- VU: min width **0.20** (result and all new VU copper; Top). There is no new VU layer change, so no new VU vias.
- USB5V0: new copper 0.20.
  - Gap to X1-MH1 is **0.2165** (Rev 2 copper against the moved MH1 was 0.0983).
  - Min gap to any other X1 land is 0.2157 (X1-2).
- VBATT: new 0.20, 1.40 to X4-2.
- VU to X4-MP2 (no net): 0.100.

**SDRAM DQ:**
- All 16 DQ nets have length delta **0.000 mm**.
- D3's through via (33.975, 8.925), now inside X4-2, became an L3-L4 buried + L4-L5 + L5-Bot column at the same
  point. The D3 tracks are untouched (19.116 mm).
- D3 vias: through 2 -> through 1 + buried 1 + L4-L5 1 + L5-Bot 1.
- No other DQ via moved.
- D3 is checked with the SDRAM 0.10 inner rule.

**Other touched nets** (total copper, Rev 2 -> now):

| net | mm, Rev 2 -> now | change | notes |
|---|---|---|---|
| TDI | 58.49 -> 63.25 | +4.76 | through 3 -> 4 |
| UART_FT_RTS# | 33.40 -> 33.06 | | buried 6 -> 8 |
| FT-RXTX-LED | 2.88 -> 3.60 | | 3.30 mm on L3 under the pair; 2 Top-L2-L3 stacks |
| LED2 | 40.65 -> 34.94 | | |
| CHAN13 | | -0.82 | |
| CHAN19 | | +0.48 | |
| CHAN23 | | -0.59 | |
| CHAN25 | | +0.32 | |
| USB5V0 | | +2.78 | |
| VBATT | | +2.39 | |
| GND | | | via elements +3 |

## Tightest new clearances (measured, all legal)

| object | gap (mm) | required (mm) | layer |
|---|---|---|---|
| CHAN23 Top to the CHAN24 Top-L2 via (37.75, 4.45) | 0.0919 | 0.09 | Top |
| CHAN13 L4 to X1-MS1 | 0.092 | 0.09 | L4 |
| UART_FT_RTS# L3 to the FT-PWREN# buried via (32.35, 18.175) | 0.0921 | 0.09 | L3 |
| VU to X4-2 / X4-MP2 | 0.100 | 0.09 | Top |
| N$BTN L4 to X1-MH1 | 0.100 | 0.09 | L4 |

Minimum edge gap of new copper: 0.3219 (CHAN25). Every other new object is >= 0.40.

## What was done (strategy C)

Start: prep/base_new.json minus the prep rip, plus the kept pieces, plus keepouts.

Changes to the rip (recorded in `C/work/rip_c.json` `_meta.changes`):
- 13 extra tracks ripped and 2 extra RTS vias.
- 4 kept pieces dropped (CHAN13, CHAN12, CHAN19, CHAN25).
- The VBATT feeder un-ripped.

Hand copper (`scripts/hand.py`), each group checked exactly with `scripts/hc.py`:
- **USB pair**: the prep prediction, Top only.
- **USB5V0**: 0.20, lifted to y 22.30 over MH1 / X1-2..5, into X1-1.
- **X1 GND**:
  - X1-5: 0.25 Top stub to a Top-L2 laser.
  - Top-L2 lasers in MP2, MP3 and MP4. MP4's laser sits at (35.55, 23.96), 0.965 from the MS2 centre, which is 0.24
    hole-to-hole even in the circle model.
  - MP1 holds the kept Rev 2 laser (30.40, 23.95).
  - MH/MS reach the planes through the polygon.
- **R86-1 GND**: Bottom 0.25 to the MS1 slot.
- **FT-RXTX-LED**: via-in-pad stack in U2-54 (31.825, 19.10), then L3 under the pair, then a stack at LD6-K
  (34.40, 19.65). It takes UART_FT_RTS#'s Rev 2 L3 lane.
- **UART_FT_RTS#**: re-laid on prep's router_a trial topology, hand-straightened. L3, then buried (34.90, 18.475),
  then L4, then buried (37.15, 18.225), then L3, then a stack (37.35, 18.625), then Top, joining the Rev 2 Top run at
  (37.35, 19.156). The dead Rev 2 stack (36.65, 19.275) is removed.
- **VU**: 0.20 bridge and neck east of X4.
- **CHAN23**: re-hooked.
- **C8-1 GND**: L2-Bot column on its un-ripped 0.5 mm Bottom tie.
- **VBATT**: 0.20 Top to X4-1.
- **X4-2 GND**:
  - a Top-L2 laser in the pad;
  - a 5-element stacked column (34.50, 8.95), which also takes U3-6's Bottom GND (its Rev 2 through via sat in the
    new X4-2).
- **D3**: in place, as above.
- **TDI**: L3, then a through via (30.325, 8.50), then Bottom, then L5-Bot, then L4, then buried (32.10, 4.20), then
  L3.
- **CHAN19 / CHAN25**: L3 under X4-MP2, then stacks back to Top.
- **CHAN20**: from the new X2-30 on L4, then buried (35.575, 1.90), then L3.
- **CHAN7**: from the new X2-10 on L3, then a stack (25.475, 22.55), then Top east.
- **CHAN10**: Top dogleg and a stack (37.825, 22.40).
- **CHAN12**: a Bottom detour.
- **CHAN13**: Top, then a stack + buried (28.60, 23.225), then L4.
- **FPGA-TCK / LED0_R**: re-hooked.
- **N$BTN**: L4, then L5-Bot into R86-2.
- **LED2**: L3, then buried + L4-L5 + L5-Bot into R84-1.
- **NetLD6_A / VCC3V3**: at R136.

## Known weaknesses (measured unless marked as a guess)

1. **Router EDGE band 0.40 broken.** CHAN25's 0.31 mm Top joiner (37.75, 0.65) - (37.628, 0.36) ends on the Rev 2 run
   at y 0.36, which is re-laid as a kept piece of prep's split. Both are 0.3219 from the edge. Any join to that run
   ends at y 0.36. On every layer, the run must pass X2-29/28 (land edge y 0.508) at y <= 0.38. The run was already
   at 0.322 in Rev 2, and the official edge 0.30 passes. The alternative is a north approach between X2-28/27 to the
   column (42.9, 1.0): it was not tried, because it rips 4.6 mm more and crosses the CHAN19/CHAN20/CHAN24 field.
2. **VU stays 0.20, not the preferred 0.40.** The X4 corridor's kept Rev 2 pieces are 0.20. The neck between X4-MP2
   and CHAN23 cannot take 0.40, and VU passes X4-2 / X4-MP2 at 0.100. Guess, not computed from the board: about
   20 mOhm over this 0.20 stretch, or roughly 10 mV at 0.5 A.
3. **X4-2 holds a 5-element stacked microvia column** (34.50, 8.95, Top to Bottom) instead of a through via, because
   no through via may sit in an SMD pad. Stacked columns cost more and are less robust than a through via, but the
   board already uses them (for example CHAN25 at (42.9, 1.0)).
4. **10 new microvia elements sit in SMD pads:**
   - X1-MP1 (kept Rev 2 via), MP2, MP3, MP4
   - X4-2 (2)
   - U2-54 and LD6-K (stacks)
   - R84-1 and R86-2 (Bottom L5-Bot)

   They need filled and capped lasers (VIPPO), which stacked microvias need anyway. The U2-54 land (0.30) is wider
   than the 0.28 pad and overhangs its east edge by 0.085. The LD6-K land overhangs the pad's south edge by 0.05.
5. **TDI grew +4.76 mm.** It uses 1 new through via and crosses on Bottom (4 via changes). This is acceptable for
   JTAG (guess, not simulated).
6. **UART_FT_RTS#: prep rule D ripped the whole Rev 2 L3 run (31 segments).** It is re-routed with 2 more buried vias.
7. **Clearance margins of 0.002 mm** on CHAN23 / CHAN13 / RTS (table above): legal, but no margin for an Altium
   rounding difference. Re-check these in Altium DRC after the emit.
8. **CHAN7 +11.4 mm, CHAN20 +8.7 mm**: the consequence of moving the pads 10.16 mm.
9. **X4 at +2.20 was not evaluated by me.** prep/x4_compare.json shows that +2.20 displaces D3 **and** D4, against
   D3 only at +2.00, so it is not materially better. +2.00 is used.
10. **Pre-existing items, unchanged and not fixed:**
    - 34 router-band edge items (Rev 2 copper at y 0.30).
    - FT-VPHY L2-L3 via (25.175, 15.40) and N$LD0G through via (24.425, 15.70) void L2 under the pair at U2's end
      (Rev 2).
    - Body WARNs equal to the prep placement.
11. **Not done here:** silk (later stage), the placement script for R84 / R86 / R136 rotations and X2-10 / X2-30, and
    the Altium emit and DRC.

## Scripts and work files

- `C/scripts/`:
  - hc.py: exact checker
  - hand.py: rip changes and hand copper
  - render.py: layer PNGs
  - make_final.py
  - gates.py
- `C/work/`:
  - rip_c.json, hand.json, after_hand.json
  - plan_moved.json and plan_moved.json.merged_route.json
  - gates/ (gates.json, judge/judge.json, judge/result.json, CLI txts, comps_rev3.json)
  - r_*.png (debug renders, not committed)
