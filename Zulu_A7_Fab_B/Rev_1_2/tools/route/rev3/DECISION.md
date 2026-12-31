# Fab B Rev 3: judge decision (2026-12-10)

> Applied 2026-12-10. The DRC reports are `docs/drc_rev3_fix1.drc` and `docs/drc_rev3_eco.drc`; the record is
> `docs/rev3_layout.md`.

**Winner: B (hand-first).** `final_plan.json` carries B's gated copper unchanged, with no graft from A or C.

Why B wins, in physical terms:

- **C is out.** It puts new Top copper (CHAN25) 0.322 mm from the board edge, and the router's hard edge rule is
  0.40 mm. The official 0.30 check passes it, but the owner's rule does not.
- **The USB pair cannot separate the plans.** A, B and C produce the same pair, geometry hash `5d6a7101`. P and N are
  each 14.726 mm with zero mismatch, on Top at 0.15/0.15, with no vias and 12.09 mm of tight coupling. No new L2 void
  sits within 0.10 mm of the pair, and the released VCC3V3 via that sat under the pair (33.65, 19.525) is gone in all
  three.
- **SDRAM decides it.** B (and C) leave every SDRAM DQ track alone. The only SDRAM change is D3's through via at
  (33.975, 8.925), swapped in place for a filled L3-L4 + L4-L5 + L5-Bottom stack, so D3 keeps 19.116 mm and its exact
  topology. A re-routes D3: two tracks are ripped, the trace is 0.461 mm shorter, and the via moves to (34.025, 8.700).
  That is the one change the ranking puts first after USB.
- **VU width does not justify A.** A's 0.40 mm VU is the better power trace, but it saves only about 12 mOhm, roughly
  6 mV at the 0.5 A input limit, on a net that stays 0.20 mm elsewhere. To get it, A adds a TDI detour (+10.6 mm, 12 to
  22 vias), 25 more vias, three 4-level stacks and a 0.0013 mm clearance margin. That is a poor trade, so no graft.
- **B adds the fewest vias:** 47 (27 sites), against C 48 and A 72.
- **B's CHAN7 + CHAN20 is the longest of the three (58.9 mm against C 57.4 and A 58.4).** These are header GPIOs with
  no timing budget, and this criterion ranks last.

Measured facts and guesses are kept apart below. Unless a line says otherwise, everything in this file was measured
by my own re-gate (`final/gate3.py`, outputs in `final/gates/<A|B|C|final>/`). I did not take numbers from the
strategy agents' RESULT.md files.

## Inputs (measured)

| Item | Value |
|---|---|
| Board | `Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc` md5 `e7c1957d`, 69.85 x 25.40 mm, 6L HDI; unchanged by this stage |
| `prep/base_cur.json` (released copper and pads) | md5 `bb513e6c`; 902 pads, 5691 tracks, 2059 vias (327 through, 409 buried L3-L4) |
| `prep/base_new.json` (same copper, every Rev 3 pad moved) | md5 `b4f2e944` |
| A twin / emit | `A/plan_a.json` `cde411b7` / `A/final_plan.json` `cdfacd00` |
| B twin / emit | `B/work/plan_routed.json` `3e65f45f` / `B/final_plan.json` `f75cd759` |
| C twin / emit | `C/final_plan_moved.json` `a7cfd590` / `C/final_plan.json` `3196ba65` |
| **Winner file** | **`final_plan.json` md5 `60c90c54`** = B's twin copper (`moves: []`), written by `final/make_final_plan.py` (it refuses unless the copper equals both B files) |

For every plan, G0 confirmed that the emit file and its twin are the same copper (remove, remove_vias, tracks, vias
multisets equal). After compose_plan.apply, only R136-1/2, R84-1/2, R86-1/2, X2-10 and X2-30 differ from base_new;
these are the rotations and pad moves that the placement scripts make. All removals were found.
`final_plan.json` re-gated: identical to B in every key.

## Score table (ranking order top to bottom)

| # | Criterion | A | **B** | C |
|---|---|---|---|---|
| 1 | All gates pass | yes | **yes** | **NO**: router EDGE 0.40 FAIL, new CHAN25 Top (37.628, 0.360)-(42.260, 0.360) at 0.3219 mm |
| 2 | USB_D_P/N | 14.7263 / 14.7263, mismatch 0, Top, 0.15, 0 vias, coupled 12.092 mm (released 9.552), min gap 0.15 | **same (hash 5d6a7101)** | same |
| 3 | SDRAM changes | D3 re-routed: 2 tracks ripped/added, 19.116 -> 18.655 mm, via moved to (34.025, 8.700) | **D3 tracks untouched (19.116 mm); through via -> L3-L4/L4-L5/L5-Bot stack at the same point** | same as B |
| 4 | VU new copper (min width) | 9.01 mm @0.40, 0.458 @0.35, 0.458 @0.30 (min 0.30) | 8.83 mm @0.20 + 2.36 @0.40 (min 0.20 = released) | 10.29 @0.20 |
| | USB5V0 / VBATT new min | 0.20 / 0.40 | 0.25 / 0.30 | 0.20 / 0.20 |
| 5 | Vias added (sites) / removed | 72 (42) / 38 | **47 (27) / 30** | 48 (25) / 27 |
| 6 | CHAN7 + CHAN20 (mm) | 31.087 + 27.310 = 58.397 | 30.450 + 28.436 = 58.886 | 31.253 + 26.160 = 57.413 |
| - | Lasers -removed +added -> mark_microvias expect | -31 +51 -> 1343 | **-23 +37 -> 1337** | -21 +38 -> 1340 |
| - | Through vias board total (from 327) | 325 (2 new: CHAN13, CHAN12) | 324 (1 new: GND (31.000, 23.325)) | 324 (1 new: TDI) |
| - | TDI length / vias | +10.59 mm, 12 -> 22 | +1.80 mm, 12 -> 12 | +4.76 mm, 12 -> 12 |
| - | Tightest new-copper margin over its rule | 0.0013 (VU 0.30 vs TCK via) | 0.0019 (CHAN23 Top vs CHAN24 via) | 0.0019 |
| - | Disjoint-span via pairs, plan-view gap < 0 | -0.0599 (FT-RXTX-LED stack vs N$LD0R L4-Bot) | -0.0086 (TDI Top-L3 stack vs TDO L4-Bot) | none (min 0.0516) |
| - | New stacks of 3 or more levels | 6 (three 4-level) | 5 (two 4-level) | 5 (one 5-level) |

## Gate outputs (winner B; A and C ran the same gates)

| Gate | B result | A / C |
|---|---|---|
| `route_check.py` (official, edge 0.30) | violations 0, open 0, PASS | PASS / PASS |
| route_check in-process, SDRAM-D0..15 rules, edge 0.30 / 0.40 | PASS / PASS | A PASS / PASS; **C PASS / FAIL** (CHAN25 edge) |
| `widthcheck.py` (PCB rules + extra_classes) | 0 of 122 tracks (classes PWR_SWITCH 6, PWR_RAILS 10) | 0 of 143 / 0 of 94 |
| rev2 `judge.py`: emit problems, opens, DRC new vs unmoved, fixed | 0, 0, 0, 3 (34 -> 31) | A 0, 0, 0, 3; C 0, 0, 0, 0 |
| `prune_stubs.py` / `route_conn.py` | 0 dead / 0 open | same |
| Exact DRC with the SDRAM-D patch | base 34 -> 31, NEW 0 | A NEW 0; C NEW 0 (34 -> 34) |
| New copper to edge | min 0.4119 | A 0.5619; C 0.3219 |
| Hole-to-hole, shared layers | min 0.2405 (CHAN19 L2-L3 vs CHAN28 buried), 0 below 0.24 | A 0.2459; C 0.2531 |
| Through via land over an SMD pad | 0 (released 10 tangent same-net, unchanged) | 0 / 0 |
| New through via within 0.15 of an SMD pad | GND (31.000, 23.325): 0.095 to X1-MP2, 0.105 to MP1, 0.125 to R86-1, all GND | none / none |
| New microvias in SMD pads (VIPPO) | 11: X1-5 x2, MP2 x2, MP3 x2, MP4, U2-54, LD6-K, X4-2 x2 | 11 / 9 |
| USB L2 reference (new voids within 0.10) | none | none / none |
| `body_check.py` | rc 1, 15 findings = base_cur's 15 (X2 runs renamed only: C7 leaves the list, C4 pad 1 joins at 0.060 to X2[30-40]; U7/C149 0.000 pre-existing) | same |
| planeweb L2 / L5 objects off the main plane | 0 / 0 | 0 / 0 |
| Laser count after (formula = result) | 1323 - 23 + 37 = 1337 | 1343 / 1340 |

Full files: `final/gates/B/gate3.json`, `route_check_official.txt`, `route_check_sdram_edge0.40.txt`,
`widthcheck.txt`, `judge/result.json`, `body_check.txt`, `margins.txt`. Re-running all four (A, B, C, final)
reproduced the earlier scratch runs exactly.

### B's measured risk items (accepted)

- **11 new-copper margins under 0.010 mm.** The worst is 0.0019. All are above the 0.09 mm rule. They are model
  margins, so Altium's DRC is the final word.
- **Plan-view overlap of -0.0086 mm on disjoint spans:** TDI Top-L3 stack at (35.650, 0.750) against TDO L4-Bottom at
  (35.750, 0.650). The two never share a layer. The released board already carries a deeper one (-0.0662) with DRC 0
  under the Hole To Hole 0.24 rule, so this has precedent.
- **The new GND through via is 0.095 mm from X1-MP2.** It is the same net, and every through via is tented and plugged
  (IPC-4761 VI/VII), so there is no solder-wicking path.
- **CHAN10 and CHAN7 now run on Top under the micro-B shell, between the signal row and the mounting row.** This is
  common to all three plans and cannot be avoided by a graft. It is masked copper under a grounded metal shell. A
  short needs damaged mask, so this is a guess-level risk only.
- **FT-RXTX-LED follows the owner's topology.** It runs as a laser via-in-pad in U2-54, through L3, to a stacked
  microvia in LD6-K. The U2-54 via's L2 antipad is 0.135 mm from the pair, so no non-GND via sits under the pair or
  its L2 reference.

## Placement checks (measured)

- **X4 at +2.00 is confirmed; +2.20 is not better.** `prep/x4_compare.json` gives the SDRAM DQ vias each offset
  disturbs, with the copper it rips: +1.63 hits D3, D4, D5 (22 tracks, 8 vias); +2.00 hits D3 only (23, 6); +2.20 hits
  D3 and D4 (23, 5); +2.54 hits D2 and D4 (20, 5). At +2.00, D3's via is swapped in place and no DQ track moves. At
  +2.20 a second DQ via (D4) is disturbed, and the rip is no smaller.
- **R136 uses the alternative spot (35.60, 19.10) rot 0.** Worst other-net copper gap is 0.137 mm there, against
  0.105 at (37.30, 19.70). The new silk check found one consequence, fixed below: R136-1's land overlaps U2's
  north-east silk corner.
- **R84 and R86 come off the new X1-MH1.** R84 goes to (32.15, 20.15) rot 180 and R86 to (31.75, 22.95) rot 270
  (`prep/rr_search.json`). No copper is ripped and CLK-12M-FT is untouched.
- **X2 bodies, from `body_check.build` on base_new:** pins 1-9 at x 38.10..60.96, pins 10-20 at 0..27.94, pins 21-29
  at 38.10..60.96, pins 30-40 at 0..27.94 (9 x 2.54 = 22.86 and 11 x 2.54 = 27.94 mm). That matches 2x PRPC009SAAN-RC
  and 2x PRPC011SAAN-RC.

## Silkscreen (measured, `silk/rev3_silk.py`, report `silk/report.txt`, spots `silk/spots.json`)

**How the model was checked.** The rule being modelled is the board's own, as the released DRC runs it: Silk To
Solder Mask 0.254 mm measured to exposed copper (docs/pin1_silk_dots.md), and Silk to Silk 0.254 mm. The model
reproduces the released board exactly: 0 findings on the copper metric, which matches Altium's DRC 0.

**Margins required.** Every new spot also clears the mask opening (pad + 0.05 mm) by at least 0.26 mm. C7 and C20 are
the exception: they are held to the rule, because each moves exactly with its pin and copies the released
label-to-pin geometry, where the X2 row labels sit at exactly 0.254 mm from the pin opening.

**Bottom text direction.** Bottom Overlay texts are mirrored. Texts6 byte 35 is 1 on all 320 bottom texts and 0 on
all 134 top texts. The ink of a mirrored text runs -x from its anchor.

| Item | Rev 3 spot | Worst gap (copper metric / opening metric) |
|---|---|---|
| Title `ZULU A7` (1.3 / 0.18) | (38.000, 3.770) rot 0, ink x 37.91..46.76 y 3.68..5.16 | 0.394 to the C19 text / 0.370 to X4-MP2 |
| `REV 2.6` Bottom, mirrored, 1.0 / 0.15 | anchor (57.300, 15.900), ink x 50.56..57.38 y 15.83..16.98 | 1.225 / 1.164, off every body |
| `C7` | (26.1302, 22.189) rot 0 | 0.304 / 0.254 (X2-10) |
| `C20` | (25.730, 2.411) **rot 0** (was rot 90; now the row style, pin x - 0.94 like C21) | 0.304 / 0.254 (X2-30) |
| `C19` | **unchanged** (38.3032, 2.411): legal with X4 at +2.00 | 0.304 / 0.254 (X2-29); MP2's opening is now 0.69 mm away |
| `LD6` label | (37.140, 19.600) rot 0, east of LD6 in its row | 0.315 / 0.265 (LD6-A) |
| **LD6 cathode dot** (found here) | moved with LD6 onto **U2-50 (-0.125 mm to copper)** -> (33.725, 19.975) | 0.325 to K, 0.084 nearer K than X1-2; worst 0.275 opening |
| **U2 north-east corner L** (found here) | R136-1 at (35.30, 19.10) **lands on it (-0.025 mm to copper)**; no trim keeps 0.254 -> both tracks deleted | U2 keeps 3 corners, its pin-1 tick and dot |

Results:

- **Released board:** 0 findings.
- **Rev 3 with the parts moved and no silk edits:** 12 findings, including silk printed on U2-50, R136-1, X1-MP4,
  X1-MS2, LD6-A and X4-MP2.
- **Rev 3 with all edits:** 0 findings. On the opening metric, only the 15 pre-existing marginal ones remain (LD0,
  CHRG, Q1, BTN dots, X4 and U2 outline ticks), each over 0.254 to copper.

## mark_microvias --expect (measured)

The base was counted with `mark_microvias.mark_stream` read-only on `e7c1957d`, with both `--laser 0.30/0.15` and
the default classes. The plan's lasers are all 0.30/0.15 on adjacent pairs.

| Pair | Base | Removed | Added | After |
|---|---|---|---|---|
| Top-L2 | 356 | 10 | 17 | 363 |
| L2-L3 | 314 | 7 | 10 | 317 |
| L4-L5 | 318 | 3 | 5 | 320 |
| L5-Bottom | 335 | 3 | 5 | 337 |
| **Total** | **1323** | **23** | **37** | **`--expect 1337`** |

Also: through vias 327 -> 324 (-4 +1); buried L3-L4 409 -> 415 (-3 +9). None of the placement, body, silk or
ratsnest scripts adds or removes a via.

## Scripts (prepared, NOT run; all in `tools/`, new names, ENDS-WITH guard on `\Zulu_A7_Fab_B\Rev_3\Imported zulu_a7.PrjPcb\zulu_a7_fab_b.PcbDoc`)

| Order | File | Procedure | Generated by | What |
|---|---|---|---|---|
| 1 | `FabB3_X2Pads.pas/.PrjScr` | X2Pads3 | `final/emit_rev3_scripts.py` | X2-10/30 MoveByXY(-10.16, 0); C7 and C20 to their spots (C20 rot 90 -> 0) |
| 2 | `FabB3_Place.pas/.PrjScr` | Place3 | same | X1/X4/LD6 by origin (PlaceXY), R136/R84/R86 by rotation and origin with a pad-landing retry (PlaceR). **A placement script was used, not emit_copper 'moves'**, because emit_copper cannot rotate. 25 pads are re-measured. |
| 3 | `FabBCopper_Rev3.pas/.PrjScr` | **PlaceRev3** | `final/emit_rev3_copper.py` = `tools/emit_delta.py final_plan.json Rev3` (emit_delta unchanged) + guard post-edit | removes 136 tracks and 30 vias, adds 47 vias and 122 tracks on 24 nets; read back and equal to final_plan.json; every removal key is unique on base_cur |
| 4 | `FabB3_X2Bodies.pas/.PrjScr` | X2Bodies3 | `final/emit_rev3_scripts.py` | 4 Rev 2 X2 bodies -> 1-9 / 10-20 / 21-29 / 30-40, 2.70 mm, Mech 13, Bottom |
| 5 | `FabB3_Silk.pas/.PrjScr` | Silk3 | same | title, REV 2.6 (mirrored), LD6 label, LD6 dot, U2 NE corner |
| 6 | (Altium GUI) Tools > Polygon Pours > Repour All | - | - | as the x3_3m run |
| 7 | `FabB3_RebuildConn.pas/.PrjScr` | RebuildConnR3 | same, from FabB_RebuildConnR2 (whose guard names Rev_2) | ratsnest rebuild, log `tools/connections_after_rev3.txt` |

Run order and checks: `APPLY.md`.

## Guesses (not measured)

- **`IPCB_Text.MirrorFlag` is assumed to be the property that mirrors a text.** No earlier script in this repository
  sets it. Silk3 sets it first, on the new object, before the board is touched, so a rejected name aborts with nothing
  changed. The post-check reads back MirrorFlag and the bounding box side.
- **Altium's bottom-side rotation sense for R84/R86 is not assumed.** PlaceR tries all four rotations and accepts only
  exact pad landing.
- **The Altium DRC after apply is expected to be 0 violations.** This is a prediction from the model gates: route DRC
  NEW 0, body_check unchanged, silk model 0 findings. It has not been run.
- **`mating_gate.py` is expected to pass,** since X1 and X4 move only along the edges they mate across.
- **The silk-under-shell remark on CHAN10/CHAN7 is a judgement,** not a measurement.
