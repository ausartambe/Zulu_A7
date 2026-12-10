# Fab B Rev 3 routing prep (2026-12-09)

Routing base for the Rev 3 placement changes: X1 +2.54, X4 +2.00, X2 pads 10/30 -10.16, LD6 / R136 moved, Bottom
R84 / R86 moved off the new X1-MH1. MINIMAL rip (conflicts with the new lands, feeders of the old lands, whole via
stacks, owner decisions), not a whole-net window rip. Pattern: tools/route/x3_3m/prep (conflict rip, KO pads, opens)
and tools/route/rev2/F/minrip.py (split long tracks, keep the pieces).

Nothing here touches the PcbDoc or Altium; every script is read-only on the board and writes only into this folder.

Inputs (checked by md5, scripts refuse otherwise)

| input | md5 |
|---|---|
| `Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc` (Rev 2 release board, byte copy) | e7c1957dae58028baa9ffde699cb468b |
| `tools/route/release_gate/model.json` (route_model.py extract of that board) | bb513e6c222d8b51413f0078f785af78 |

## Commands (from `Rev_3/`, in this order)

```
python -B tools/route/rev3/prep/scripts/pcbread.py      # -> board_read.json   (olefile, read-only, ~5 s)
python -B tools/route/rev3/prep/scripts/rr_search.py    # -> rr_search.json    (~8 min, 1 process; --pick-only re-picks)
python -B tools/route/rev3/prep/scripts/prep.py         # -> base_cur/base_new/moves/keepouts/rip/conflicts/after_rip*/opens
                                                        #    (~3 min; prune_stubs.analyse alone is ~140 s)
python -B tools/route/rev3/prep/scripts/x4_compare.py   # -> x4_compare.json   (~1 min)
python -B tools/route/rev3/prep/scripts/site_check.py   # -> site_check.json   (~1 min)
python -B tools/route/rev3/prep/scripts/check_base.py   # -> check_base.json   (rev2 judge DRC, ~2 min)
```
prep.py options: `--x4-dx 2.00 --r84 X,Y,ROT --r86 X,Y,ROT --r136 X,Y,ROT --out DIR --quiet` (other spots go to
`--out`; base_cur.json is only copied when writing here).

Router trials (one router_a process at a time, ~2 GB each), from `tools/route/sync/A/`:
```
python -B router_a.py --model <prep>/after_rip.json --nets FT-RXTX-LED,UART_FT_RTS# --layers <prep>/trials/layers_ftled.json --rip 2 --pops 3000000 --out <prep>/trials/ftled_rts.json
python -B router_a.py --model <prep>/after_rip.json --nets <all opens but USB_D_P/N> --layers <prep>/trials/layers_ftled.json --rip 2 --pops 1000000 --out <prep>/trials/all_opens.json
python -B router_a.py --model <prep>/trials/after_rip_extra3.json --nets VU --rip 1 --pops 2000000 --out <prep>/trials/vu_extra3.json
python -B router_a.py --model <prep>/trials/after_rip_power_fixed.json --nets CHAN25 --rip 1 --pops 3000000 --out <prep>/trials/chan25_first.json
```
(trials/after_rip_extra3.json is byte-for-byte the copper of the final after_rip.json; the *_fixed.json models are
after_rip + earlier trial routes appended as board copper.)
Later, to compose a routed plan (keeps the split pieces, which tools/compose_plan.py would drop, and first snaps
router ends that T-join a track off its centreline onto it, see Risks 5):
```
python -B tools/route/rev3/prep/scripts/compose_rev3.py <prep>/base_new.json <prep>/rip.json <route_plan.json> <out_plan.json>
```

## Moves (prep/moves.json; board mm, origin 0,0, y up; component origins are the PcbDoc Components6 values)

| part | side | from (origin, rot) | to (origin, rot) | pads after |
|---|---|---|---|---|
| X1 Molex 105017-0001 | Top | (30.48, 21.2585) 0 | (33.02, 21.2585) 0, dx +2.54 | 1 (34.32, 21.2585) USB5V0 / 2 (33.67) USB_D_N / 3 (33.02) USB_D_P / 4 (32.37) / 5 (31.7201) GND, all y 21.2585; MH1 (30.5199, 21.2585) / MH2 (35.5201, 21.2585) PTH; MS1 (29.5199, 23.9585) / MS2 (36.5201, 23.9585) plated slots; MP1..MP4 x 29.8201 / 32.02 / 34.02 / 36.2199, y 23.9585 |
| X4 JST S2B-PH-SM4-TB | Top | (31.39, 4.90) 0 | (33.39, 4.90) 0, dx +2.00 | 1 VBATT (32.39, 7.75); 2 GND (34.39, 7.75); MP1 (30.04, 2.00); MP2 (36.74, 2.00) |
| LD6 LED0603 | Top | (35.1999, 20.40) 180 | (35.50, 20.00) 180 | K FT-RXTX-LED (34.6999, 20.00); A NetLD6_A (36.3001, 20.00) |
| R136 R0201 | Top | (36.00, 19.05) 90 | (35.60, 19.10) 0 (owner's alternative, see below) | 1 VCC3V3 (35.30, 19.10); 2 NetLD6_A (35.90, 19.10) |
| R84 R0402 | Bottom | (30.85, 20.8499) 0 | (32.15, 20.15) 180 | 2 N$LD2A (31.50, 20.15); 1 LED2 (32.80, 20.15) |
| R86 R0402 | Bottom | (30.85, 22.0498) 0 | (31.75, 22.95) 270 | 2 N$BTN (31.75, 22.30); 1 GND (31.75, 23.60) |
| X2 pad 10 (CHAN7) | thru | (36.83, 24.13) | (26.67, 24.13), dx -10.16 | net unchanged |
| X2 pad 30 (CHAN20) | thru | (36.83, 1.27) | (26.67, 1.27), dx -10.16 | net unchanged |

Rotations are in top-view board coordinates. R84 / R86 / R136 rotate: the placement script must set Rotation as well
as the position (FabB_SyncPlace.pas pattern) and, for the two Bottom parts, check the pad nets land where the table
says (Altium's bottom-side rotation sense is mirrored; R86 at 270 vs 90 swaps GND and N$BTN).

## Rip rules (prep.py; all clearances from tools/router.py clearance() + SDRAM-D0..15 as router_a)

- **C conflict**: other-net / no-net copper within clearance of any NEW land on any layer of that land (drilled lands
  X2-10/30, X1 MH/MS: all 6 layers); vias by hole-to-hole 0.24 to a new drilled land (other net: drill as a circle,
  as judge / router_a model it, so the 0.60 x 1.30 slots are 1.30 circles; same net: the real slot shape); a same-net
  THROUGH via whose land overlaps a new SMD pad (owner rule).
- **F feeder**: copper of a moved pad's net with an end (track) or centre (via) inside its OLD land, unless it still
  reaches a new land of its own net (then kept: the N$LD2A, N$BTN and GND feeders of R84 / R86, the X1 MS1-MP2 GND tie,
  the LD6-A stub; conflicts.json `kept_with_note`).
- **D decision**: FT-RXTX-LED copper except the U2-54/55 joiner and all its vias; the USB pair's 4 old corner / leg
  segments; other-net Top copper within clearance of the predicted pair; non-GND vias whose L2 void (land + 0.09)
  comes closer than 0.10 to the predicted pair copper (owner: no non-GND via under the pair); UART_FT_RTS#'s L3 run
  (31.95, 18.15) -> (36.65, 19.275), 31 segments (see FT-RXTX-LED below); the **power corridors** (see below):
  TDI's Top hop at x 34.35 (1 Top + 1 L3 track, 2 Top-L2-L3 stacks), CHAN23's 3 Top tracks east of X4-MP2, C8-1's GND
  through via (37.15, 4.00) (VU); CHAN10's Top dogleg and its Top-L2-L3 stack at (31.725, 22.375) (USB5V0).
- **S stack**: every via at the same net and point as a ripped via.
- **Split** (minrip.py): a track > 0.30 mm ripped by rule C only loses just the stretch within clearance + 0.01 of the
  new land(s); pieces >= 0.05 mm that clear every new land stay (16 tracks split, 18 pieces kept; in after_rip*.json and
  in rip.json `tracks`, the original in `remove`).
- Dead copper after the rip (357 tracks, 100 vias, incl. dead middle pieces of CHAN13 and VU) is left for compose_plan's
  prune, as in the x3 prep: base_cur has 0 dead copper (prune_stubs.analyse), base_new already 135 tracks / 20 vias
  (antennae towards the moved pads); the router may re-use them, compose prunes what stays dead.

## Results (measured)

Rip: 100 tracks + 20 vias (4 through), 38.99 mm of copper net of kept pieces; categories track C 50 / D 49 / F 14,
via C 11 / D 8 / F 2 / S 1. SDRAM touched: only D3's through via (33.975, 8.925) (inside the new X4-2).
(Without the power-corridor rule: 94 tracks + 13 vias, 33.09 mm; VU and USB5V0 then have no legal path.)
New lands: 0 pad-to-pad violations; predicted pair: 0 violations.

| net | tracks | mm | mm net of kept pieces | split | vias (through) |
|---|---|---|---|---|---|
| CHAN10 | 2 | 0.62 | 0.62 | 0 | 2 (0) |
| CHAN12 | 1 | 1.80 | 1.63 | 1 | 0 |
| CHAN13 | 6 | 11.03 | 3.29 | 3 | 3 (0) |
| CHAN19 | 1 | 3.98 | 2.23 | 1 | 0 |
| CHAN20 | 1 | 0.67 | 0.67 | 0 | 0 |
| CHAN23 | 5 | 4.60 | 4.60 | 0 | 0 |
| CHAN25 | 2 | 6.72 | 2.02 | 2 | 2 (0) |
| CHAN7 | 1 | 2.30 | 2.30 | 0 | 0 |
| D3 | 0 | 0 | 0 | 0 | 1 (1) |
| FPGA-TCK | 1 | 0.59 | 0.59 | 0 | 0 |
| FT-RXTX-LED | 7 | 2.58 | 2.58 | 0 | 0 |
| GND | 1 | 0.20 | 0.20 | 0 | 4 (2) |
| LED0_R | 1 | 0.59 | 0.59 | 0 | 0 |
| LED2 | 11 | 5.19 | 2.60 | 5 | 1 (1) |
| N$BTN | 2 | 1.24 | 0.82 | 1 | 2 (0) |
| TDI | 2 | 1.58 | 1.58 | 0 | 4 (0) |
| UART_FT_RTS# | 31 | 6.42 | 6.42 | 0 | 0 |
| USB5V0 | 3 | 0.43 | 0.43 | 0 | 0 |
| USB_D_N | 2 | 1.40 | 1.40 | 0 | 0 |
| USB_D_P | 2 | 1.03 | 1.03 | 0 | 0 |
| VBATT | 1 | 0.77 | 0.77 | 0 | 0 |
| VCC3V3 | 1 | 0.46 | 0.46 | 0 | 1 (0) |
| VU | 16 | 10.11 | 2.17 | 3 | 0 |

Opens (route_conn on after_rip_noko.json): base_cur 0, base_new 14, after rip **29 on 24 nets**:

| net | open | islands (planar gap mm) |
|---|---|---|
| CHAN10 | 1 | X2-13 / U1-J19 (0.59, the dogleg) |
| CHAN7 | 1 | X2-10 / U1-G17 (10.97) |
| CHAN12 | 1 | X2-15 / U1-E19 (1.63) |
| CHAN13 | 1 | X2-16 / U1-H19 (10.92) |
| CHAN19 | 1 | X2-29 / U1-W15 (2.23) |
| CHAN20 | 1 | X2-30 / U1-V15 (9.67) |
| CHAN23 | 1 | X2-33 / U1-V14 (2.37) |
| CHAN25 | 1 | X2-35 / U1-W13 (1.94) |
| D3 | 1 | R122-2 / U1-W6 (0: the via point inside X4-2) |
| FPGA-TCK | 1 | U1-C8 / R5-2,R4-11 (0.59) |
| FT-RXTX-LED | 1 | LD6-K / U2-54,55 (3.12) |
| GND | 6 | plane / X4-2, X1-5, X1-MP3, U3-6, R86-1, C8-1 (its tie via ripped) |
| LED0_R | 1 | U1-P17 / LD0-4 (0.59) |
| LED2 | 1 | U1-M19 / R84-1 (1.40) |
| N$BTN | 1 | R86-2,R85-1 / BTN-3,4 (1.21) |
| NetLD6_A | 1 | R136-2 / LD6-A (0.35) |
| TDI | 1 | U2-17 / R90-1,R4-3,JP4-1 (1.58, the hop) |
| UART_FT_RTS# | 1 | U2-40 / U1-L18 (L3 run ripped) |
| USB5V0 | 1 | X1-1 / U8-25,C150-2 (3.03) |
| USB_D_N | 1 | X1-2 / U2-7 (hand-route: predicted pair) |
| USB_D_P | 1 | X1-3 / U2-8 (hand-route: predicted pair) |
| VBATT | 1 | X4-1 / U8-23,C151-2 (3.54) |
| VCC3V3 | 1 | R136-1 / plane (0.29) |
| VU | 1 | U7/U8 side / X2-22 (4.39) |

rev2 judge (check_base.json): after_rip_noko and after_rip_noko + predicted pair: 34 findings, NEW vs base_cur 0,
through vias in SMD pads 0. The 34 are all router-EDGE (0.40) band items already in the released Rev 2 copper
(ANALOG-IO0 etc. at y 0.30), not DRC errors on the PcbDoc.

USB pair (predicted = Rev 2 east corner + leg shifted +2.54, joined by straight run extensions; keepouts.json):
P 14.7263 / N 14.7263 mm (mismatch 0), Top only, 0.15 / 0.15, coupled length at 0.30 +- 0.01: 12.09 mm (now 9.55),
min gap 0.15. 12 KO pads in after_rip.json: the pair copper on Top, and grown 0.10 on L2 (no via land + 0.09 void
within 0.10 of the pair copper).

## Decisions

**X4 +2.00 kept** (x4_compare.json, X4's own rip = rip(dx) - rip(dx 0)):

| dx | X4 rip | SDRAM vias moved | gap X4-MP2 to X2-29 |
|---|---|---|---|
| 1.63 | 22 tracks 6.72 mm + 8 vias | D3, D4, D5 | 1.488 |
| **2.00** | 23 tracks 8.08 mm + 6 vias | **D3 only** | 1.118 |
| 2.20 | 23 tracks 8.21 mm + 5 vias | D3, D4 | 0.918 |
| 2.54 | 20 tracks 8.18 mm + 5 vias | D2, D4 | 0.578 |

+2.20 is not better (one more SDRAM DQ via). At +2.00 X4's own silk comes 0.10 from the 'ZULU A7 2.2' title and
the C20 label sits under X4's mask at every dx: both are later-stage silk items (title and C20 change anyway).
X4 MP1/MP2 stay 0.30 mm from the south edge (unchanged from Rev 2).

**R84 / R86** (rr_search.json): R84 / R86 lifted off, the copper feeding their old lands removed, every centre on a
0.05 grid in x 28.5..37.5, y 18.0..24.6, rot 0/90/180/270 (19 184 legal spots each). Legal: pads >= 0.40 from the
edge, >= 0.09 from Bottom pads and >= 0.10 from PTH lands, body (1.00 x 0.50 nominal / 1.05 x 0.55 max) >= 0.254
from other Bottom bodies (0.05 to the X2 run housings), body-pad >= 0.10, legal as a pair. Cost: copper the new pads
would rip (dead 0, GND 2, signal 3, power 8, SDRAM 15, CLK-12M-FT 25, USB 100) + a routing proxy (planar distance to
each island to join, +0.5 for a layer change, GND via 0.6), old feeders count when the new pad lands on them. Pick:
within 0.25 of the best score, the largest pad margin (capped at 0.15), then the score. Result:
R84 (32.15, 20.15) rot 180, R86 (31.75, 22.95) rot 270: **no copper ripped**, both re-use their old feeders
(N$LD2A (30.375, 19.65)-(31.225, 20.50); the R85 run (31.775, 22.35)-(33.775, 22.35)), CLK-12M-FT untouched.
Remaining joins: R84-1 to the LED2 / U1-M19 island ~1.4 mm, R86-2 to the BTN island ~1.2 mm, R86-1 GND to the
plane (needs a via). Margins: R84 pad gap 0.186 to X1-MH1 (rule 0.10), 0.20 to R81 / R82; R86 pad margin 0.22.
The investigation spots (R84 rot 0, R86 rot 90) are legal but score 9.09 vs 3.26; the Rev 1 spots (+1.70, -0.60)
rip 16 CLK-12M-FT Bottom tracks + its L5-Bottom via (32.125, 20.675).

**LD6 / R136** (site_check.json): LD6 at (35.50, 20.00) rot 180 is legal: pads >= 0.0999 from other-net copper
(VCC3V3 via (34.00, 19.70)), 0.134 to X1-1, 0.164 to X1-MH2, edge 4.95; body clear (body_check: none; nearest
body-pad 0.134 to X1-MH2). R136: both owner spots are legal; the **alternative (35.60, 19.10) rot 0 is used**:
worst other-net gap 0.137 (vs 0.105 at (37.30, 19.70)); R136-1's pad edge is 0.09 mm from the end (35.575, 19.175)
of the plane-tied VCC3V3 track / stack (35.575, 19.60) (first spot: ~1.8 mm island gap, i.e. a new 4-level VCC3V3
microvia stack beside an 0201); R136-2's pad edge is 0.20 mm below the kept LD6-A stub (35.90, 19.45) (first spot:
0.76 island gap); body 0.30 to the U2 body (>= 0.254). Rip and opens are identical for both spots.

**FT-RXTX-LED** (owner: laser via-in-pad on U2-54 or U2-55 to L3, under the USB pair, stacked microvia up at LD6-K):
- via-in-pad: U2-55 centre legal (margin 0.12, Top land to U2-56); U2-54 centre legal once the RTS run is gone
  (margin 0.12); both keep the L2 void >= 0.10 from the predicted pair.
- LD6-K: the pad centre is blocked on L3 by CHAN19 (32.70, 20.10)-(37.50, 19.80) (-0.25); a stack is legal only in
  the pad's south part (best (34.625, 19.60), margin 0.10; 74 of 561 positions).
- L3 escape: on the conflict-only rip, U2-54/55 sit in a closed L3 pocket (UART_FT_RTS# x 31.95 run and its
  y 19.3-19.8 staircase, CHAN19, FT-PWREN#, the VCC3V3 stack (30.825, 18.675)): every exit is 0.127-0.224 mm wide,
  a 0.076 track needs 0.256. router_a could not route FT-RXTX-LED on that base (any layer, 3 M expansions). So the
  RTS L3 run (31 segments, 6.42 mm, slow UART handshake) is ripped as rule D. On the final base router_a routes both
  (trials/ftled_rts.json): FT-RXTX-LED all on L3, Top-L2-L3 stacks at (31.825, 19.10) in U2-54 and (34.425, 19.65)
  in LD6-K; UART_FT_RTS# L3/L4 with 2 buried L3-L4 vias and one Top-L2-L3 stack (37.35, 18.625).

**Power corridors** (rule D, measured with router_a; trials/power_*.json, vu_extra*.json):
- On the C/F/D rip alone, router_a finds **no path** for VU and USB5V0 (`power_first.log`: both 'nopath'; VBATT routes).
- VU (U7/U8 side to X2-22, Top at 0.20, the released route ran under X4 between its MP row and its pin row): the new
  X4-2 (y >= 6.00) and X4-MP2 (x 35.99-37.49, y <= 3.70) sit on the old path. West: TDI's Top hop
  (34.35, 4.20)-(34.35, 5.575) with its Top-L2-L3 stacks walls x 34.35 from CHAN19 (y 3.90) to X4-2 (gap 0.275 between
  the stack land and X4-2, 0.38 needed). East: the neck between X4-MP2 (top 3.70) and the SD-CMD via (37.20, 4.50) is
  0.65 mm; C8-1's GND tie via (37.15, 4.00) sits in it (0.125 left), CHAN23's kept Top pieces (36.80, 3.90)-(37.00, 6.65)
  and (37.53, 3.83)-(38.20, 4.50) close the rest. With TDI's hop, the C8 via and the 3 CHAN23 tracks ripped VU routes
  alone on Top, 0.20, 0 vias (`vu_extra3.json`, 7 tracks through the neck at y 3.925).
- USB5V0 (X1-1 now at x 34.32, to its kept run ending (31.425, 22.15)): north of X1-2..5 the way west is closed by
  CHAN10's Top dogleg (31.35, 22.85)-(31.70, 22.50)-(31.725, 22.375) and its stack (south of it 0.295 to X1-5, 0.38
  needed). With those ripped USB5V0 routes on Top, 0.20, 0 vias (8 tracks, `power_extra.json`).
- Cost: +6 tracks, +7 vias (1 through: C8's), 5.9 mm; opens +3 (TDI 1.58, CHAN10 0.59, GND C8-1); CHAN23's gap
  0.74 -> 2.37. Nothing SDRAM. TDI (JTAG, slow) and CHAN10 / CHAN23 (X2 header I/O) re-route on inner layers.
- Physics: VU is the 5 V input from X2-22 to the LTC3556 (U8) and U7; it stays a 0.20 mm Top track as released (the
  owner's 0.40 preference does not fit the 0.65 mm neck with CHAN19 / CHAN23 also needing to pass X4-MP2: they go to
  L3 / L4). C8-1's GND tie must go back as close to C8-1 as the neck allows (C8 is a 3V3 decoupler; a longer GND
  return adds loop inductance): the router placed it in the trial, check its length.

**Router trials** (trials/; tools/route/sync/A/router_a.py on after_rip.json, one process; feasibility only):
- `ftled_rts.json`: FT-RXTX-LED + UART_FT_RTS# route (2 of 2, 8 vias, 44 tracks). Composed with compose_rev3.py onto
  base_new: 0 dead copper after, opens 26 -> 24, rev2 judge NEW 0, no through via in an SMD pad, the FT-RXTX-LED stacks
  are in U2-54 and LD6-K.
- `all_opens.log` (every open net but the USB pair, --rip 2): every net got a first-pass route (some by ripping other
  router copper), then rip-up ping-pong CHAN23 <-> CHAN25 and CHAN12 <-> CHAN7 / FPGA-TCK / LED2 / N$BTN was still
  running at the 25 min cap; no plan written. Not a failure, not a result: the south region by the new X4-MP2
  (CHAN19 / CHAN23 / CHAN25 to the X2-29..35 pins) and the X2-10 / X2-15 / X2-16 region are the contested ones.
- `all_opens_rip1.*` (C/F/D rip only, --rip 1): routed 20 connections, failed 4: USB5V0 (nopath), VU, CHAN25, CHAN7
  (budget) -> led to the power-corridor rule.
- `all_extra3.*` (final rip, every open but the USB pair, --rip 1): routed 23, failed 4 (VU, CHAN23, CHAN25, CHAN7,
  budget): the signal nets took the X4-MP2 neck before VU (router_a routes power nets last).
- Order power first: `vu_extra3.json` + `power_extra.json` fixed (`after_rip_power_fixed.json`), then the signals
  (`signals_after_power.*`): routed 23 of 24, CHAN25 failed (budget). CHAN25 alone on the power-fixed base routes
  (`chan25_first.json`, 17 tracks, 4 vias: L3 / L4 under X4-MP2, then Top along y 2.5-2.8 to (47.9, 2.0)).
- `signals_last.*` (power + CHAN25 fixed, the other signals): routed 22 of 23, CHAN23 failed (budget); CHAN23 alone
  on top of all of it, 6 M expansions: 'nopath' (`chan23_last.*`; CHAN25 alone on top of signals_after_power:
  'nopath' too, `chan25_last.*`).
- So: every open but one routes in one go (best 23 of 24 nets, power first), and the last one is CHAN23 or CHAN25,
  whichever goes last. The south channel past X4-MP2 (VU on Top through the 0.65 mm neck, CHAN19 / CHAN23 / CHAN25
  on L3 / L4 under MP2, the SD-CMD / CHAN24 / SDRAM-CS# / VCC3V3 vias at x 37.2-38.5) is over-subscribed with the
  router's first choices. NOT shown routable to 100 %: the routing stage needs a local window rip there (the router's
  own rip only touches copper it placed) or a hand route of CHAN23 / CHAN25. Feasibility only: no plan here is
  composed or judged as a whole, widths are the router's (power 0.20, GND ties 0.076), lengths not optimised.
- Plane ties in these trials are not to be kept as they are: C8-1's GND tie came out as a 0.076 x 1.2 mm Bottom track
  to a 5-level stack at (38.025, 1.675) (decoupler return: use a short >= 0.25 mm track to a via next to the pad).
- Diagnostic leftovers (kept for the record): after_rip_extra / extra2 / power_test models and power_test /
  vu_extra2 plans are the steps that isolated the blockers.

## Files

| file | meaning |
|---|---|
| board_read.json | pcbread.py: component origins / rotations / layer / pattern and Top / Bottom overlay primitives with owner and ink box, from the PcbDoc |
| base_cur.json | the board now (copy of release_gate/model.json) |
| base_new.json | pads moved, copper unchanged (the 'moved' base for judge / route_check); 73 NEW judge findings = what the rip removes |
| moves.json | component moves (origin, rotation, dx/dy, rotates), the X2 pad moves, every moved pad's new place |
| keepouts.json | predicted USB pair (the hand-route proposal), the old segments it replaces, P/N lengths, the 12 KO boxes |
| rip.json | `remove` / `remove_vias` (board objects, match keys as emit_copper), `tracks` = kept pieces of split tracks, `vias` [], `moves` [] (pads already moved in base_new) |
| conflicts.json | summary, every ripped object with its reasons (C/F/D/S) and kept pieces, kept-with-note items, pad / edge / pair checks, the dead copper left |
| after_rip_noko.json | base_new - rip + kept pieces: the pure board model (route_conn, prune_stubs, judge) |
| after_rip.json | after_rip_noko + 12 KO pads (ref 'KO', no net): THE ROUTER START MODEL |
| opens.json | open connections after the rip (islands, pads, layers, bbox, planar gap) and the base_cur / base_new counts |
| rr_search.json | R84 / R86 search: top 40 per part, `winner` (best score), `chosen` (the prep spots), the named options and what they rip |
| x4_compare.json | X4 at dx 1.63 / 2.00 / 2.20 / 2.54: rip, SDRAM vias, added opens, pad gaps, body, silk |
| site_check.json | LD6 / R136 pads, bodies, edge, silk (pin-1 dot, free label), both R136 spots, via-in-pad scans of U2-54, U2-55, LD6-K |
| check_base.json | rev2 judge DRC of base_cur / base_new / after_rip_noko / + predicted pair, through vias in SMD pads, usb_metrics |
| trials/ | router_a feasibility trials (layer costs, plans, log); not a routing result |
| scripts/pcbread.py, prep.py, rr_search.py, x4_compare.py, site_check.py, check_base.py, compose_rev3.py | the tools above |

## Risks and open items (for the routing / placement stages)

1. Silk (later stage, not prep): LD6's pin-1 dot moves onto the U2-50 mask (-0.175); no spot within 1 mm west of K
   clears every mask by 0.254 without sitting 0.04 over the USB N leg copper (silk on masked copper, acceptable but
   note it); the free 'LD6' label overlaps the new LD6-A mask (-0.075); X4 silk 0.10 from the title; C20 / C7 / C19
   labels and the title / REV text as the owner listed.
2. LD6-K stacked via has <= 0.10 mm margin (CHAN19 on L3); a router via there is legal but tight.
3. UART_FT_RTS# is re-routed (rule D, above); the trial needed 4 microvias for it.
4. X1 slots: judge / router model them as 1.30 mm circles (conservative for other nets). Same-net GND via
   (30.40, 23.95) Top-L2 was kept: 0.505 mm real hole-to-hole to MS1 (0.155 in the circle model; judge skips
   same-net pad holes, Altium checks the real slot).
5. The kept pieces must go through compose_rev3.py (compose_plan.py ignores rip['tracks']). compose_rev3.py also snaps
   router ends that T-join a same-net track off its centreline: tools/prune_stubs.py accepts such a join but its trim
   step does not, and when the joined board track has lost its other end to the rip it deletes the whole branch back
   to the pad (seen on UART_FT_RTS#: the U1-L18 side vanished, net left open, at a 0.006 mm offset). Check the
   composed 'open' line after every compose.
6. VU / USB5V0 / VBATT route at the router's 0.20 outer width; the owner prefers VU 0.40 with 2 vias per layer change:
   pass `--widths` for VU where it fits.
7. GND: X4-2, X1-5, X1-MP3, U3-6 (its T-B via sat in the new X4-2), R86-1 and C8-1 (tie via ripped for VU) need
   plane ties; D3 needs its through via outside X4-2 (SDRAM DQ, router_a 0.10 rules).
8. The VCC3V3 Top-L2 via (33.65, 19.525) by U2-50 was ripped (under the predicted pair); U2-50 stays on the VCC3V3
   island through its other copper (VCC3V3's only open is R136-1).
9. Bottom part rotations: see the Moves note (mirrored rotation sense on Bottom).
10. Congestion: the X4-MP2 neck (VU, CHAN19, CHAN23, CHAN25 all pass X4-MP2) and the X2-10 / X2-15 / X2-16 group
    (CHAN7 / CHAN12 / CHAN13) are where the router fought; route power first, then CHAN25 (trials above).
11. The power-corridor rule is applied only at the decided spots (X4 +2.00, LD6 / R136 as moved); x4_compare.json
    and rr_search.json were computed before it (C/F/D rip) and are unchanged by it (it touches no Bottom copper near
    R84 / R86; for X4, geometrically, every dx >= 1.63 puts X4-MP2 on the old VU path (36.85, 3.475), so the
    comparison stays like for like; not router-measured at the other dx).
12. Guesses, not measured: the R84 / R86 routing proxy is planar distance, not a routed length; the pick window 0.25
    and margin cap 0.15 are judgement.
