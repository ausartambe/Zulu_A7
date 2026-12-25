# Referee and checkers of the Fab B Rev 7 re-route, ported to Asar Feather Rev 4

2026-12-23. Source: `Zulu_A7_Fab_B/Rev_7/tools/route/human_route/` and `Zulu_A7_Fab_B/Rev_7/tools/route/x3_molex/lib/`. That folder was
only read. Nothing in Altium, the PcbDoc, git or any other revision folder was changed; the PcbDoc was read with olefile and, for
`kicad_check.py`, by KiCad's importer into scratch copies under `port_check/kicad*`.

**Verdict.** The base board (`model_base.json`, PcbDoc md5 `cb7d230a`, the Rev 3 board) passes every gate against itself, with and
without `--vias`. All 11 requested faults trip the gate they were aimed at; the off-45 fault trips nothing and only moves the style
score, which is what it should do. Three extra faults (illegal via type, edge, pour cut-off) cover the gates the list did not reach.
The ported KiCad 10 cross-check reports the base clean under the PcbDoc's own rules and catches four of the electrical faults on its
own. Every board constant comes from a file and none was guessed. One assumption is left: via barrel plating 20 um (see the open issues).

**Round 4 rule changes, 2026-12-24** (section "Round 4 rule changes" below, proofs in `R4/rule/`). Four changes:
- New copper inside the U1 ball field may clear U1 lands, vias and tracks at 0.085.
- The C88-1 stub (through via plus Bottom track) may be removed whole.
- The VBATT exit stack may move by up to 0.15 mm.
- A signal stack moved whole is no longer a "new stack over a buried via".

The new `R4/guard.py` compares a later stage with round 3 (crosstalk, near runs, clock proximity, AIN pairs, lengths, DC, vias).
Results: base PASS with and without `--vias`, FINAL_r3 `--vias` PASS, guard PASS on FINAL_r3 against itself. All 41 new proof cases
are as expected. 59 of the 60 earlier cases are unchanged; `branch_and_through_via` now passes, by design.

**Round 3 rule changes, 2026-12-24** (section "Round 3 rule changes" below, proofs in `R3/rule/`). FB and AN nets may be up to
1.05 x base + 0.30 mm long. Switch nodes keep base + 0.005 mm. Exposure to switching copper is unchanged for all of them. AIN skew may
grow by 0.50 mm. The C88 dead-branch buried via may be removed. Base, base `--vias` and R2 `--vias` pass. All 19 proof cases give the
expected verdict, and 40 of the 41 earlier proof cases are unchanged; `t16_feedback_longer` now passes, by design.

**Review fixes, 2026-12-24.** An independent review (`review/`, findings F01-F17, one proof file each) showed 17 ways the referee could
pass copper that Altium would reject or a reviewer would refuse, or fail copper identical to the base. All 17 are fixed (section
"Review fixes" below). The base still passes every gate with and without `--vias`. All 27 proof and control files give the expected
verdict: the review's 21, plus 6 made here (`fix_check/review_table.txt`). All 14 port faults still fire (`fix_check/faults/table.txt`).
Three gates are new: sensitive, power and planes. Since this fix, judge judges the copper Altium will hold after
`altium/diff_plan.py` and `emit_rev4.py`, not the floats in the file. Re-judged with the fixed referee, the round 1 drawing
`R1/result.json` now **fails**: objects (4 tracks moved 0.0001-0.0005 mm, which diff_plan folds back into the base objects) and
sensitive (13 feedback / switch-node / analog nets longer than the base, one of them with a new switching neighbour). Details in "R1 re-judged".

## Layout of the folder

| file | what it does |
|---|---|
| `judge.py` | The referee: hard electrical gates against the base plus a style score per layer (see the table below). `python -B judge.py RESULT.json [--vias] [--layers ...] [--json out] [--list N] [--no-dead] [--no-style] [--no-power]` |
| `hops.py` | Layer-change cost of the signal nets: via stacks, short runs between vias, spare vias. COST = 4 stacks + 3 short + 4 spare; add it to judge's TOTAL score |
| `power.py` | Field-solved DC resistance of every supply from its source pad to every other pad, plus GND / VCC3V3 pad-to-pour resistance. Base cached in `power_base.json`. At most 5 workers, 1 thread each, ~280 MB peak per worker |
| `look.py` | What a reviewer sees that judge does not score: shallow pad entries, off-centre via entries, wide side-steps, hooks, zigzags |
| `sensitive.py` | Analog, feedback, clock and switch-node nets: length, mm near switching copper on the same layer, mm stacked over it L3/L4 |
| `render.py` | PNG of one copper layer. Off-45 segments are red. Draws the rounded outline and, on Bottom, the nine X3 no-copper areas |
| `centre.py` | Runs a track end that sits inside a plated through-hole pad on to the pad centre, or lists it |
| `merge_layers.py` | Builds one board from four one-layer jobs. The five L5-VCC3V3 tracks come from START |
| `spare_vias.py` | Lists signal-net vias that no pad-to-pad connection needs |
| `compare_saved.py` | Compares a board read back from Altium with the planned model (tracks, vias, pads against the Rev 3 base) |
| `kicad_check.py` | Second opinion from KiCad 10's own DRC, with no code shared with judge. Run it with KiCad's python |
| `lib/facts.py` | Pulls every Asar constant out of the PcbDoc (olefile), `rules.txt`, `model_base.json`, `tools/router.py` and the X3 keep-outs, checks they agree, and writes `lib/asar_facts.json` (now with the two X1 obround lands) |
| `lib/geo.py` | Geometry and DRC for the referee: via types, slots, arc-aware edge distance, exact clearance (rewritten from Fab B geo). Via spans are rebuilt as the whole stack between the end layers. The X1 MH1 / MH2 obround capsules are wrapped into route_conn's `pad_point` / `pad_seg`. `drc(M, detail=True)` names the objects of each violation |
| `lib/planes.py` | Rasterised L2-GND / L5-VCC3V3 pours: islands, cut-off area |
| `lib/copper.py` | Copper net graph, idle-copper finder, resistance field solver. `supply(M, net)` runs power.py's solve on a model in memory, for the power gate (equal to `power_base.json` within 4.4e-16) |
| `lib/prune_stubs.py` | Fab B's `tools/prune_stubs.py`, which Asar's `tools/` lacks: dead-end copper to a fixpoint, run net by net (2 s instead of 2 min 42 s). Since the review a via is live only when its net's copper meets the stack on two distinct layers, and a via's land, not its centre, may touch a pad |
| `port_check/` | Evidence: `faults.py` (fault builder and runner), `faults/table.txt`, judge / power / sensitive / hops / look output on the base, renders, KiCad runs, `base_drc_census.py` |
| `R4/guard.py` | Round 4 regression guard: compares a result with R3/FINAL_r3.json (crosstalk K, near runs, clock proximity, AIN pairs, net length, DC, vias). `python -B R4/guard.py RESULT.json [--ref ...] [--no-power]`. Proofs and the round 4 rule evidence are in `R4/rule/` |
| `fix_check/` | Evidence of the review fixes: `run_review.py` (27 proof and control files, writes `review_table.txt` and `review/*.out.txt`), `run_faults.py` (the 14 port faults again, `faults/table.txt`), `make_split.py` / `make_void.py` / `make_ain.py` (the 6 extra proof files with their `.why.txt`), base output `base_novias.txt` / `base_vias.txt`, R1 output in `R1/` |

Imports: the lib modules take `route_conn` and `router` from `Rev_4/tools/`. The tools put `human_route/lib` on the path through
`judge.py`.

## Gates of judge.py on Asar

| gate | rule (everything is measured against the base, so nothing the base already has counts against a result) |
|---|---|
| (what is judged) | The copper Altium will hold, not the floats of the file (F01, F03). Every via span is rebuilt as the whole stack between its end layers. The result then goes through `altium/diff_plan.py`'s keys (0.001 mm, vias keyed without their size) and `emit_rev4.py`'s `'%.4f'`. An object diff_plan would leave as the base has it is judged as the base object, and every re-drawn number is rounded to 4 decimals before any gate |
| objects | Pads untouched. Legal via types only. Tracks on Top / L3 / L4 / Bottom. The five L5-VCC3V3 tracks of the base stay exactly as they are. Finite numbers, no zero-length or duplicate tracks. Vias may change only with `--vias`. New: via spans must be contiguous, and every object must be emitted as drawn. A row names the copper Altium keeps instead (for example "kept copper 0.0001 mm from it", or the kept via's size) |
| drc | Exact clearance at the 0.09 design target (router.CLEAR). SDRAM nets on L3/L4 0.10, SDRAM-CLK there 0.20, hole to hole 0.24, edge 0.30 measured to the round corners. Zero tolerance: asks 9.9e-5 more than geo, because Altium forgives no shortfall. X2-1 is its real 1.70 square on every layer, and X1 MH1 / MH2 are 1.71 x 1.01 capsules (F11). Base relief is by geometry (F08): a violation counts as the base's own when every object in it is base copper (a pad, a base via, or a track lying inside same-net base tracks at least as wide) and the clearance still meets the rule Altium checks (0.0762, SDRAM inner 0.10, SDRAM-CLK inner 0.20). Cutting a base track into pieces no longer fails. R4: inside the U1 ball field, new non-supply copper may clear U1 lands, vias and tracks at 0.085 (section "Round 4 rule changes") |
| edge | New copper keeps 0.40 from the outline (corner arcs included), or as far as the same net already was on that layer |
| keepout | No new Bottom copper in the nine X3 areas. New Bottom tracks and vias keep 0.09 from the 13 Altium keep-out fills. New tracks and vias keep Clearance_NPTH_Track exactly (9.8425 mil = 0.2499995 mm, plus the 9.9e-5 zero-tolerance margin) from the X2 NPTH holes on every layer, or stay no closer than the base itself was (F04) |
| conn | Every net is one island (route_conn on the real lands). A NEW track that reaches X2-1 must reach its round land 0.924 x 1.70 (SPEC), so a new track ending in a corner of the square is refused. Re-cut base copper that already sat there is excused. New (F05): no floating copper, meaning a track or via that reaches neither a pad nor its net's pour (route_conn drops such islands silently; Altium reports them) |
| dead | No new dangling track or dead via (prune_stubs, Fab B's 0.01 mm join rule). A via must meet its net on two distinct layers (F06), and a via land touching a pad counts (F02). Compared with the base by geometry (F09): a dead track is excused if it lies inside base dead copper or inside live same-net copper of the result. A dead via is excused if a base dead via sat at the same place with the same end layers. R3: once the C88 dead-branch buried via is gone, the C88-1 stub it hung on (VCC1V0 through via (23.9375, 3.8) and copper inside the Bottom track (23.4301, 3.8)-(23.9375, 3.8)) may be dead. R4: only while both stub objects are present; under `--vias` they may be removed together |
| width | Widths of a net on a layer are widths the base used there. Wider is allowed up to the Width rule maximum, except: the USB pair keeps exactly 0.10, and SDRAM nets (Width_SDRAM carries the impedance target) stay within 0.005 of their base width on that layer (F15). The widest-path width between terminals does not drop and no terminal pair is lost. This check always runs for supply nets and GNDADC (F02). Every track meets its Width rule's per-layer min/max in Altium units (2.54e-6 mm) after rounding (F12) |
| length | Per-net track length <= 1.10 x base + 0.5 mm |
| pairs | USB_D_P/N: coupled share no lower (0.02), gap within 0.01, skew no worse (0.005). AIN15, AIN16: leg-length difference no more than base skew + 0.50 mm (R3; was + 0.005). The AIN legs' coupled share, mean gap and share within 0.6 mm are printed (line `ain`), not gated |
| sensitive | New (F16). SPEC: "feedback / switch-node / analog nets (no longer, no new switching neighbours)". For sensitive.py's FB, SW and AN nets: mm near / over switching copper no more than base + 0.03 mm. Length (R3): SW nets no more than base + 0.005 mm, FB and AN nets no more than 1.05 x base + 0.30 mm (was base + 0.005 for all three). Exposure uses sensitive.py's rules sampled on a fixed 0.02 mm board lattice, so re-cutting identical copper moves it by at most 1e-4 mm. sensitive.measure itself moved by up to 0.12 mm on identical copper |
| power | New (F02). Every supply net whose tracks or vias changed is field-solved (`lib/copper.supply`, the same solve as power.py). No pad path may be worse than the base by more than 10 % and 0.3 mOhm (SPEC's 10 %; the 0.3 mOhm floor is power.py's own). The base comes from `power_base.json` when `--base` is the default |
| planes | New (F17). No new signal copper may run more than 1.0 mm over a void of its reference plane (L2-GND under Top / L3, L5-VCC3V3 under L4 / Bottom; lib/planes.py's void test). Runs are measured along chains of joined pieces, so a run cut into short pieces counts whole. A run is excused if the base's longest run on that net and layer was within 0.10 mm of it. The base's longest chained run is 0.86 mm |
| vias (`--vias`) | Power, ground and USB nets keep their vias, except the two idle GND lasers and (R3) the VCC1V0 L3-L4 buried via of the C88 dead branch at (25.2, 3.8), which may go when the power gate runs and passes (VFROZEN; FROZEN, which still holds the AIN legs, is kept for hops.py, R1 and the faults). AIN legs (F10): via sites per leg do not rise, and the legs change layer together (site counts within 1, or no further apart than the base). SDRAM and clock nets (F07): no extra via site and no deeper stack. A new 0.25/0.10 laser is allowed only where a 0.30/0.15 would not clear every rule (F14). A new via keeps 0.40 from the edge, stays out of the X3 areas if it reaches Bottom, and makes no new stack over a buried via. No pour island is cut off the main L2/L5 pour by more than 0.02 mm2. R4: the C88-1 stub (via (23.9375, 3.8) + its Bottom track) may go whole; the VBATT stack (13.05, 18.9) may move up to 0.15 mm whole; a signal stack moved whole (at most 0.30 mm, sites and hops cost not higher) is not a new stack over a buried via |
| through | No new through-via land within 0.10 of an SMD pad of any net (no-plug plan, no tolerance, F13). Always on |

The style score is the same as Fab B's (weights in `judge.py`).

## Base against itself

`python -B judge.py model_base.json` and `... --vias`: **VERDICT PASS**, every gate (`port_check/judge_base.txt`, `judge_base_vias.txt`).
Re-run with the fixed referee on 2026-12-24: PASS on all 14 gates, and all 15 with `--vias` (`fix_check/base_novias.txt`,
`base_vias.txt`). About 5 s: power, planes and sensitive only measure what changed.

| layer | tracks | off45 | off45 mm | micro | acute | square | jog | tee | overlap | bends | detour mm | tight mm | length mm | score |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Top | 1422 | 194 | 128.9 | 426 | 2 | 13 | 443 | 20 | 22 | 1103 | 53.7 | 231.3 | 645.3 | 6202.9 |
| L3-SIG | 1275 | 269 | 256.5 | 491 | 1 | 1 | 415 | 9 | 14 | 1010 | 30.9 | 142.0 | 751.7 | 7311.1 |
| L4-SIG | 1183 | 300 | 227.4 | 414 | 1 | 7 | 353 | 6 | 26 | 880 | 42.1 | 116.4 | 769.4 | 6989.7 |
| Bottom | 859 | 220 | 144.2 | 204 | 0 | 6 | 204 | 11 | 23 | 498 | 26.3 | 112.7 | 424.6 | 4392.8 |
| **total** | 4739 | **983** | 757.0 | 1535 | 4 | 27 | 1415 | 46 | 85 | 3491 | 153.1 | 602.4 | 2591.0 | **24896.5** |

(The 4744 tracks of the model are these 4739 plus the five L5-VCC3V3 tracks, which are not scored.)

Other base figures:
- hops: 448 stacks, 837 signal vias, 79 short runs, 0 spare, COST 2029.
- look: Top shallow 126 / off-centre 43 / widestep 25 / hook 3 / zigzag 141. L3 0/4/12/1/148. L4 0/5/8/0/111. Bottom 87/43/23/2/63.
- sensitive: 0 marked. Worst base exposures: SD-CLK 13.5 mm near SD-DAT0; NODE_P1 8.1 mm near the 12 MHz clocks; AIN15_N 10.3 mm stacked over LED0_G / SDRAM-CS#.

The DRC model agrees with Altium. At the PcbDoc's own 3 mil rule the base has 0 violations (Altium: DRC 0). At the 0.09 design target
it has 920 gaps between 0.0769 and 0.09 (Top 587, L3 92, L4 73, Bottom 168; `port_check/base_drc_census.py`). These are legal and
not held against a result. But any copper a re-route moves or adds must keep 0.09, so a re-route that touches them has to open them up.

## power.py on the base (`port_check/power_base.txt`)

All 19 supply nets solve and none is open. The worst path from the source pad on each net:

| net | source | pads | worst mOhm | | net | source | pads | worst mOhm |
|---|---|---|---|---|---|---|---|---|
| VU | U8-24 | 14 | 50.4 | | PWR_SW | U8-26 | 1 | 6.1 |
| USB5V0 | X1-1 | 3 | 108.4 | | PWR_SW1 | U8-4 | 1 | 1.1 |
| VBATT | X4-1 | 3 | 19.6 | | PWR_SW2 | U8-19 | 1 | 1.6 |
| VCC1V0 | L3-2 | 22 | 59.4 | | PWR_SWAB3 | U8-9 | 1 | 1.1 |
| VCC1V8 | L2-2 | 12 | 99.7 | | PWR_SWCD3 | U8-14 | 1 | 1.1 |
| VCCADC | L7-2 | 3 | 65.6 | | NetL3_1 | U7-5 | 1 | 2.7 |
| FT-VCORE | U2-49 | 7 | 141.8 | | GNDADC | L6-2 | 7 | 264.4 |
| FT-VPHY | L4-1 | 2 | 85.6 | | PWR_FB1 | L9-2 | 2 | 34.5 |
| FT-VPLL | L5-1 | 2 | 96.1 | | GND | L2 pour | 221 | 27.4 |
| | | | | | VCC3V3 | L5 pour | 134 | 5.0 |

Detection check: narrowing all 76 VCC1V0 tracks wider than 0.30 down to 0.15 gives 22 paths worse by more than 10 % (U7-4 12.3 to
29.2 mOhm, FPGA VCCINT balls about +120 %). A single VCC3V3 Bottom track at 0.19 instead of 0.20 stays under 1 %, as it should,
because the L5 pour carries that rail.

## Fault injection (`port_check/faults.py build`, then `run`; table in `port_check/faults/table.txt`)

Each fault is a copy of the base with one change, found by a search over the base (only the X3 area and the X2-1 corner are named by
hand, because they are the point of those tests). Where possible a fault is built so that nothing dangles, so that only its own gate
can see it.

| # | fault | flags | gates fired | fired |
|---|---|---|---|---|
| 1 | Top RST# track bumped to 0.0799 mm from FLASH-D00 | | drc | yes |
| 2 | SDRAM WE# on L3 bumped to 0.0949 from A3 (passes 0.09, fails the SDRAM inner 0.10) | | drc | yes |
| 3 | Cut track: CHAN22 L3 track removed | | conn, dead (the via it left) | yes |
| 4 | Dangling stub: 0.4 mm CLK-12M-FPGA stub off a Top track | | dead | yes |
| 5 | Off-45: N$BTN Top track bent 0.05 mm at mid-length | | none (style only: Top off45 194 to 196, score 6202.9 to 6231.2) | yes, style only |
| 6 | VCC3V3 Bottom track narrowed 0.20 to 0.19 | | width | yes |
| 7 | New GND Bottom track (both ends on GND copper) bending inside X3 area 0 | | keepout | yes |
| 8 | New GND Top track (both ends on GND) passing 0.20 from the X2 NPTH hole at (2.54, 20.32) | | keepout | yes |
| 9 | USB_D_P moved 0.15 mm away from its partner over 1.2 mm (coupled 0.814 to 0.661) | | pairs | yes |
| 10 | New through via 0.05 mm from SMD pad BTN-4, splitting its own track | --vias | through; since F06 also dead (the via joins copper on Top only) | yes |
| 11 | New RST# L3 track from the corner of X2-1 (1.089 mm from the centre; round land r 0.785) to a new L3-L4 via on the base's L4 RST# track | --vias | conn | yes |
| A | A laser 0.30/0.15 resized to 0.20/0.15 | --vias | objects: "not emitted as drawn" (diff_plan keys vias without size, so Altium keeps the 0.30; the row also says "no such via type") | yes |
| B | SD-DAT1 L4 track bumped to 0.35 from the right edge (DRC 0.30 passes) | | edge | yes |
| C | Closed ring of 10 new N$BTN L2-L3 lasers + L3 tracks around (3.4, 16.6) | --vias | vias (L2 pour cut off 0.67 mm2), length; since the fixes also conn (floating), dead and sensitive (PWR_CLPROG) | yes |

Re-run with the fixed referee (`python -B fix_check/run_faults.py`): 14 of 14 fire as aimed (`fix_check/faults/table.txt`).

Corner check of the arc-aware edge distance: a 0.30 via at (0.9, 0.9) is 0.071 from the rounded corner. A box test would have said 0.75.

## kicad_check.py (KiCad 10.0.5 python): it works for Asar

`"C:/Program Files/KiCad/10.0/bin/python.exe" -B kicad_check.py WORKDIR [--target] NAME=RESULT.json ...` loads the PcbDoc into
scratch boards under WORKDIR, rebuilds the tracks and vias, refills the zones and runs `kicad-cli pcb drc`. KiCad maps Top=F.Cu,
L2-GND=In1.Cu, L3-SIG=In2.Cu, L4-SIG=In3.Cu, L5-VCC3V3=In4.Cu, Bottom=B.Cu.

The rules are the PcbDoc's own: 0.0762 generic, SDRAM inner 0.10, SDRAM-CLK inner 0.20, NPTH hole clearance 0.25, hole to hole 0.24,
edge 0.30, via 0.25/0.10 minimum, ring 0.06, track 0.0762. With these rules the base is clean (0 clearance, 0 unconnected).

Two references are always built: `base` (the PcbDoc as it is) and `model` (model_base.json through the same rebuild). Results are
compared with `model`, by violation type and item position.

| | base | model | drc_track | sdram_l3 | npth | cut | x3 |
|---|---|---|---|---|---|---|---|
| UNCONNECTED | 0 | 0 | 0 | 0 | 0 | **1** | 0 |
| clearance | 0 | 0 | 0 | **3** | 0 | 0 | 0 |
| hole_clearance | 0 | 0 | 0 | 0 | **2** | 0 | 0 |
| items_not_allowed (keep-out zones) | 0 | 0 | 0 | 0 | 0 | 0 | **4** |
| new against `model` (position diff) | | | 0 | 3 clearance | 2 hole_clearance | 1 unconnected + 1 via_dangling | 4 items_not_allowed |

The full output is in `port_check/kicad_check.txt`.

drc_track (0.0799 mm) is legal under the 3 mil PcbDoc rule, so KiCad passes it. Only judge's 0.09 design target catches it.

Noise to ignore: `holes_co_located` comes from the stacked lasers. It is 199 on the imported base and 85 to 122 on rebuilt boards,
varying from run to run with identical vias. `lib_footprint_issues` 199 means KiCad has no Altium library. The rest is the same on
every board, base included: `starved_thermal` 1, `track_dangling` 6, and `via_dangling` 2, which are the two idle GND lasers below.

`--target` (board clearance 0.09) is indicative only. The base already has 499 KiCad-reported gaps under 0.09, and KiCad's choice of
which violation to report per item shifts with object order: the drc_track run showed 64 "new" gaps, almost all spurious. Leave the
design target to judge.py.

## Every Asar constant and where it came from

| constant | value | source |
|---|---|---|
| Board | 50.80 x 22.86 mm (2000 x 900 mil), four corner arcs r 2.54 centred (2.54, 2.54), (48.26, 2.54), (2.54, 20.32), (48.26, 20.32) | PcbDoc Board6 outline vertices; model_base.json `board` |
| Copper stack | Top 0.035, L2-GND 0.018, L3-SIG 0.015, L4-SIG 0.015, L5-VCC3V3 0.018, Bottom 0.035; dielectrics 0.071 / 0.0714 / 1.065 / 0.0711 / 0.071 | PcbDoc Board6 (LAYERnCOPTHICK, DIELHEIGHT); asserted equal to router.STACK |
| Rule layer keys | Top TOPLAYER, L2-GND MIDLAYER3, L3-SIG MIDLAYER1, L4-SIG MIDLAYER2, L5-VCC3V3 MIDLAYER4, Bottom BOTTOMLAYER | PcbDoc Board6 LAYERnNAME / LAYERID |
| Pours | L2-GND = GND, L5-VCC3V3 = VCC3V3 (polygons on signal layers); Bottom '' = the keep-out zones | model_base.json `planes`; PcbDoc Polygons6 |
| Clearance | generic 3 mil = 0.0762; design target for new copper 0.09 | rules.txt `Clearance`; tools/router.py CLEAR |
| SDRAM clearance | 0.10 (3.937 mil) on L3/L4; SDRAM-CLK 0.20 (7.874 mil) on L3/L4 | rules.txt; SDRAM nets = classes SDRAM_DATA + SDRAM_ADDR + SDRAM_CTRL (55 nets), asserted equal to router.SDRAM |
| NPTH | Clearance_NPTH_Track 9.8425 mil = 0.2499995 mm (judged exactly, plus 9.9e-5), scope pads X2- / X1-, which are the four X2 mounting holes (drill 2.5 at the corner arc centres) | rules.txt; PcbDoc Pads6 (unplated holes) |
| Pour clearances | 0.0762 to other-net copper, 0.175 to through vias (Plane_ThruVia), 0.40 to NPTH (Plane_NPTH), pull-back 0.25 | rules.txt; measured on Rev 3 Gerbers G1/G4 |
| Polygon connect | relief, 4 spokes 0.15, air gap 0.20; vias direct | rules.txt PolygonConnect |
| Hole to hole | 0.24 (9.4488 mil) | rules.txt HoleToHoleClearance; router.HOLE_HOLE |
| Edge | 0.30 for DRC, 0.40 for new copper | tools/router.py EDGE (the PcbDoc has no outline rule); 0.40 from the SPEC / Fab B judge |
| Via types | lasers 0.30/0.15 and 0.25/0.10 on Top-L2, L2-L3, L4-L5, L5-Bot; buried L3-L4 0.27/0.15; through 0.35/0.20 | rules.txt RoutingVias_uVia (0.30/0.15, min 0.25/0.10), RoutingVias_Buried 0.27/0.15, RoutingVias 0.35/0.20; spans from model_base.json |
| Base use | Top-L2 230 + 180, L2-L3 205 + 128, L4-L5 246 + 62, L5-Bot 294 + 41 (0.30 + 0.25 lasers), buried 317, through 102 | model_base.json |
| Base-only vias | four buried 0.30/0.15 L3-L4: VBATT (11.6, 14.725), (11.15, 14.725); GND (15.15, 11.25), (14.75, 14.6). Legal only where they are | model_base.json (no RoutingVias rule makes them) |
| DEAD_VIAS | GND Top-L2 0.30/0.15 at (9.025, 19.425) and (10.575, 16.5): stack elements outside the layers their copper spans; removing them changes no island | lib/facts.py, proved with route_conn |
| Slots | X1 MH1 (1.45, 14.73), MH2 (1.45, 8.13): plated, 0.50 wide x 1.20 long along x | PcbDoc Pads6 hole shape 2; Rev 3 Gerber O1.71X1.01 |
| Obround TH lands | X1 MH1 (1.45, 14.73) and MH2 (1.45, 8.13): 1.71 x 1.01 capsules, same on top / mid / bottom, rot 0 | PcbDoc Pads6 (shape byte 49 = round with unequal sides), `asar_facts.json` `obround_pads`; Rev 3 Gerber O1.71X1.01 |
| Square TH land | X2-1 1.70 x 1.70 rect on top / mid / bottom, no per-layer table; round inner land for new tracks 0.924 x 1.70 = 1.571 | PcbDoc Pads6; Rev 3 Gerbers flash R1.7000X1.7000 on all six layers |
| X3 areas | nine no-copper areas on Bottom (Molex 503398 under the board) | tools/route/x3_molex/final/keepouts.json |
| Keep-out fills | 13 Altium keep-out fills, all on Bottom, drawn over the X3 areas | PcbDoc Fills6 (keep-out flag); no keep-out tracks, arcs, regions or vias exist |
| Width rules (priority order) | Width_SDRAM 0.0762-0.15, min 0.10 on L3/L4/Bottom; Width_PWR_VCC3V3 max 1.5, min 1.05 on L3/L4, 0.20 on Bottom; Width_PWR_U8 (VU, USB5V0, VBATT) 0.20-1.5; Width_PWR_VCC1V0 0.15-1.5, 0.30 on L3/L4; Width_PWR_SWITCH (class PWR_SWITCH: PWR_SW, PWR_SW1, PWR_SW2, PWR_SWAB3, PWR_SWCD3, NetL3_1) 0.20-1.5; Width_PWR_RAILS (class: FT-VCORE, FT-VPHY, FT-VPLL, VCC1V8, VCCADC) 0.15-1.0; Width 0.0762-0.5 | rules.txt (sparse per-layer deltas: override, else default), classes from PcbDoc Classes6; checked equal to the PcbDoc Rules6 |
| Pairs | USB (USB_D_P / USB_D_N, Top) 0.10 width / 0.20 gap; AIN15_P/N, AIN16_P/N | PcbDoc DifferentialPairs6; docs/outer_prepreg.md; schematic net names |
| Power nets (frozen vias) | the nets of the six PWR Width rules, plus GND, GNDADC and the three pairs | from the Width rules above |
| power.py sources | VU U8-24 (on Asar U8-28 is EN), USB5V0 X1-1, VBATT X4-1, VCC1V0 L3-2 (U7 SC189A buck), VCC1V8 L2-2, VCCADC L7-2, GNDADC L6-2, FT-VCORE U2-49, FT-VPHY L4-1, FT-VPLL L5-1, PWR_SW U8-26, PWR_SW1 U8-4, PWR_SW2 U8-19, PWR_SWAB3 U8-9, PWR_SWCD3 U8-14, NetL3_1 U7-5, PWR_FB1 L9-2; planes GND L2, VCC3V3 L5 | model_base.json pads (asserted at start), docs/ltc3556.md |
| sensitive.py lists | SW: PWR_SW, PWR_SW1, PWR_SW2, PWR_SWAB3, PWR_SWCD3, NetL3_1 (U7 switch node: an aggressor on Asar, so not quiet). FB: PWR_FB1/2/3, PWR_FB3_FF, PWR_VC3, PWR_VC3_RC, PWR_PROG, PWR_CLPROG. AN: ANALOG-IO0/1, NODE_P0/1, AIN15_P/N, AIN16_P/N, + FT-REF, AREF. CK: SDRAM-CLK, SD-CLK, CLK-12M-FT/-FPGA/-SHARED, FPGA-CCLK, + CHAN-CLK (class CLOCKS) | model_base.json (every name asserted to exist); PcbDoc classes |
| Altium numbers | internal unit 2.54e-6 mm (1e-4 mil); emit writes `'%.4f'`; diff_plan keys tracks and vias at 0.001 mm, vias without size | emit_rev4.py, altium/diff_plan.py |
| Frozen vias (`--vias`) | VFROZEN = the nets of the six PWR Width rules + GND, GNDADC, USB_D_P/N. The AIN legs have their own rule (F10) | judge.py, from the Width rules and DifferentialPairs6 |
| Timing nets (`--vias`) | router.SDRAM (55 nets) + sensitive.py's CK list: no extra via site, no deeper stack. Base sites: SD-CLK 8, CLK-12M-SHARED 9, CLK-12M-FPGA 5, FPGA-CCLK 4, CHAN-CLK 4, CLK-12M-FT 1, SDRAM-CLK 0 | SPEC ("SDRAM nets get no extra layer changes", clocks "same or fewer vias") |
| AIN via sites | AIN15_P 6, AIN15_N 8, AIN16_P 14, AIN16_N 7 | model_base.json |
| Sensitive limits | length: SW base + 0.005 mm, FB / AN 1.05 x base + 0.30 mm (R3); exposure + 0.03 mm on a 0.02 mm lattice (one 45-degree sample; noise on re-cut copper <= 1e-4 mm) | judge.py; noise measured on `fix_check/split_quiet.json` and `split_all.json` |
| Plane void run | 1.0 mm per chained run, 0.10 mm slack over the base's longest run (base longest 0.86 mm) | lib/planes.py voids (Fab B's 1.0 mm) |
| Supply criterion | worse by more than 10 % and 0.3 mOhm | SPEC (10 %); power.py (0.3 mOhm) |
| Barrel plating (copper.py) | 0.020 mm | **assumption**, Fab B's figure; in no Asar file |

## What changed in the port, and what could not be ported as-is

- **geo.py was rewritten, not copied.** It adds arc-aware edge distance (Fab B's board has square corners), slots that run along x,
  Asar's via-type table, and the four base-only buried vias. planes.py removes the rounded corners and cuts the NPTH holes at 0.40.
- **The X2-1 round inner land is not applied to DRC or connectivity.** The SPEC says X2-1 is round on L3/L4. The PcbDoc
  (top/mid/bottom all 1.7 rect, no per-layer table) and the Rev 3 Gerbers (R1.7000X1.7000 flashed on G2/G3) both say square. The base's
  own L4 RST# track ends at (7.025, 1.925), 0.94 mm from the centre. That is inside the square but outside a 0.785 round land, so
  Fab B's `inner_land` would call the base itself open. judge therefore measures DRC and islands on the real square. As the SPEC asks,
  it also refuses any NEW track that only reaches the square's corner (fault 11).
- **prune_stubs is stricter than Altium.** With its 0.01 mm join rule it calls 431 base tracks and 57 base vias dead (390 / 49 before the
  via-liveness fix F06), and pruning them
  would open 11 nets (CHAN20, CHAN21, UDQM, SDRAM-CLK, CKE, A4, A5, SD-DAT3, FLASH-D00, FPGA-TDI, AIN16_N). These are joints whose ends
  sit about 0.014 mm apart, which Altium accepts (DRC 0 with Net Antennae on). The dead gate compares with the base by geometry, so it
  still works.
  Do not apply its removal plan to the Asar base. DEAD_VIAS was computed separately and proved idle with route_conn.
- **spare_vias.py**: Fab B skipped `set(J.WMAX)`, which held its power nets. Asar's WMAX holds all 175 nets, so the port skips `J.POWER`.
- **merge_layers.py**: Fab B dropped tracks of layers other than the four routing layers. Asar has five L5-VCC3V3 tracks, so they are
  now kept from START. Without this, a merged board differed from the base by those five tracks.
- **power.py**: VU's source is U8-24. Fab B's U8-28 is EN on Asar, and `check()` asserts every source pad. PWR_FB1 (the unloaded Buck1
  sequencing slot, L9 to C168) is listed. Pool is capped at 5 with one BLAS thread each.
- **kicad_check.py**: it works on KiCad 10.0.5. Changes from Fab B: Asar's PcbDoc path and size; via minimum 0.25/0.10; the PcbDoc
  rules instead of 0.09; an NPTH hole-clearance rule; SDRAM nets from the classes; a `model` reference; a position diff; builds limited
  to 4 at a time.
- **DiffPairsRouting rule (0.15)** exists in rules.txt, but the USB pair is drawn 0.10 with a 0.20 gap for the 0.071 mm outer prepreg
  (docs/outer_prepreg.md). judge holds the USB widths to the base's 0.10. It does not apply the 0.15.
- **centre.py on the base** lengthens one CHAN6 L3 track into X2-9's centre and lists 27 entries it will not touch: the X1 slot lugs,
  X2 header pins, and X2-1's L4 corner entry. Run it on results, not on the base.

## Review fixes of 2026-12-24 (F01-F17)

Proof files are in `review/` (the reviewer's) and `fix_check/` (made here). `python -B fix_check/run_review.py` runs all 27 at once,
4 at a time, in about 110 s. It writes `fix_check/review_table.txt`, and each case's full output goes to
`fix_check/review/NAME.out.txt`. Result: 27 of 27 as expected.

| finding | proof file (flags) | what was wrong | what the referee does now | verdict now |
|---|---|---|---|---|
| F01 | t02_span_truncated; control c03 | A via's `span` list was trusted. A through via given only [Top, Bottom] had no copper on L3 / L4 in DRC, so an L3 track was drawn through it (-0.213 mm, a short) | `geo.span()` rebuilds the whole stack between the end layers, which is what Altium draws. A non-contiguous span list fails objects | FAIL objects + drc |
| F02 | t04_dead_via_left | Removing VBATT's 0.35 L4 track left three dead vias and cut supply copper. prune tested the via centre against the pad, not its land. The widest-path check skipped supply nets, and there was no supply-resistance gate | prune uses the land radius. The widest path always runs for supply nets and GNDADC, and lost terminal pairs are reported. New power gate | FAIL dead + width (3 pairs 0.35 -> 0) + power (U8-23 +26.2 %, C151-2 +21.9 %) |
| F03 | t10_emit_exact, t10_emit_rounded; control c01 | The file's floats were judged. emit_rev4 writes `'%.4f'`, so a 0.100012 gap passed and then became 0.099955 in Altium | The result goes through diff_plan's keys and 4-decimal rounding first, and that copper is judged | FAIL drc on both |
| F04 | t01_npth_shortfall; control c02 (keep-out fill) | The NPTH limit had a 5e-5 tolerance: 0.249913 passed a 0.2499995 rule | Exact rule plus the zero-tolerance margin. Base relief applies only below the base's own distance (base NPTH gaps are all >= 1.32 mm, so it never applies) | FAIL keepout |
| F05 | t03_floating_loop | route_conn drops islands with no pad and no plane, so a floating triangle was invisible | conn reports floating tracks and vias that the base did not already have | FAIL conn |
| F06 | t05_via_one_layer | A via that joined copper on one layer counted as live | Live only when its net meets the stack on two distinct layers and the element covers them | FAIL dead |
| F07 | t13_sdram_hop (--vias) | No via rule for SDRAM / clock nets | No more sites and no deeper stack for router.SDRAM + clocks | FAIL vias (SD-CLK sites 8 -> 10, depth 17 -> 19) |
| F08 | t07_split_low_gap; split_all | Base relief was keyed on object identity. Cutting a base track in two lost its relief, so identical copper failed | Relief by geometry (see drc) | PASS, and split_all (every track cut in two) PASS |
| F09 | t08_split_dead_chain; split_all | The same for dead | Dead relief by geometry | PASS |
| F10 | t12_ain_frozen (--vias); t18_ain_gain (--vias) | AIN legs were frozen, so upsizing a 0.25/0.10 laser to 0.30/0.15 (an improvement) failed | AIN legs leave the frozen set and get their own rule: sites per leg may not rise, and the legs change layer together | t12 PASS; t18 FAIL vias (AIN15_P sites 6 -> 8); drc fires too, because no clean place exists for the hop |
| F11 | t09_obround_corner | X1 MH1 / MH2 were modelled as rectangles. A track ending in the box corner, 0.059 mm off the real obround land, counted as connected | facts.py reads the obround lands, and geo wraps route_conn's pad tests with a capsule | FAIL dead (a Net Antenna; the track's other end is on X1-MP3, so conn stays one island) |
| F12 | t11_width_tolerance | A 5e-5 width tolerance let 0.1499499 pass a 0.1499997 minimum (emitted as 0.1499) | Per-track min / max in Altium units, after rounding | FAIL width |
| F13 | t14_noplug_shortfall (--vias) | Through-via land to SMD pad had a tolerance (0.099914 passed) | No tolerance | FAIL through |
| F14 | t06_laser_shrink (--vias) | Nothing stopped 0.30/0.15 lasers becoming 0.25/0.10 (0.10 mm laser holes, a yield cost) | A new small laser fails where a 0.30/0.15 clears every rule | FAIL vias |
| F15 | t15_sdram_widen | Widening SDRAM 0.10 -> 0.15 passed and moved them off the impedance target | SDRAM within 0.005 of the base width on the layer | FAIL width (+ sensitive: the wider D-lines come closer to AIN16_P) |
| F16 | t16_feedback_longer | No gate for feedback / switch-node / analog nets | New sensitive gate | FAIL sensitive (PWR_FB2 19.172 -> 19.379) |
| F17 | t17_plane_void, t17b_void_split; control c05_void_control (the review had no file) | No gate for signal copper over a plane void | New planes gate, chained runs | t17 / t17b FAIL planes (1.17 mm inside the L2 pour's 1.65 mm NPTH cut-out; t17b has the run cut into 0.6 mm pieces). c05 (the same detour outside the cut-out) fails on length only |
| controls | c01-c04 | The reviewer's controls: real violations near each fix | | all FAIL as the reviewer expected |
| stress | split_all, split_quiet | Identical copper cut into pieces (all tracks in two; FB / SW / AN in three) | | both PASS |

One expectation of the runner was corrected, not the finding. t09 fires dead, not conn, because the track's far end sits on X1-MP3,
so the net stays one island and Altium reports a Net Antenna. That is the right gate.

One suggestion of F04 is deliberately not taken: giving the NPTH pads copper on every layer in drc. The keepout gate already measures
copper to the hole wall on every routing layer against 0.2499995 mm with zero tolerance. A drc clearance to an all-layer NPTH pad would
be 0.09, so it could never fire where keepout has not already fired. t01 and the port fault `npth` prove the keepout side.

## R1 re-judged with the fixed referee

`R1/result.json` (md5 `f27606b3`, the round 1 drawing; every via the base's) was judged with `python -B judge.py R1/result.json`, with
and without `--vias`. Output is in `fix_check/R1/judge_R1.txt`, `judge_R1.json` and `judge_R1_vias.txt`. With the old referee it
passed.

**VERDICT FAIL**: objects 4 and sensitive 14. drc, edge, keepout, conn, dead, width, length, pairs, power, planes, vias and through
all pass. Style is unchanged: off-45 983 -> 16, score 24896.5 -> 1723.2.

- **objects 4 (cosmetic, cheap to fix).** R1 wrote four tracks 0.0001-0.0005 mm off the base's own coordinates: LD4_A Top (5.5899,
  4.3899), AIN16_P L3 (28.3999, 10.4251) and two D3 L3 pieces at (32.5495, 16.1995). diff_plan's 0.001 mm keys fold them into the base
  objects, so Altium would keep the base copper. That copper passes drc and conn, so the board would be fine, but the file is not what
  gets built. Fix in R1: snap those ends to the base coordinates (its post-process leaves 4-decimal residue).
- **sensitive 14 (real, against SPEC "no longer, no new switching neighbours").** `fix_check/R1/sensitive_R1.txt` lists them:
  - Switch node and feedback: PWR_SW +0.117 mm (switch-node loop longer: radiated area, SPEC item 7). PWR_FB2 +0.028 mm, and it gains
    0.50 mm alongside EE-CS, a digital chip-select. That puts edge coupling into a high-impedance divider node, which shows up as
    output ripple. Also PWR_FB3 +0.219, PWR_FB3_FF +0.200, PWR_VC3_RC +0.200.
  - Analog: ANALOG-IO0 +1.476, ANALOG-IO1 +0.964, NODE_P1 +0.916, NODE_P0 +0.014, AIN15_P / N +0.645 / +0.637, AIN16_P +0.103,
    FT-REF +0.305.
  - On the analog nets R1 is electrically better despite the length. Their exposure to switching copper falls sharply: AIN15_N 16.0 ->
    12.3 mm, NODE_P1 8.7 -> 1.7, AIN16_N 8.5 -> 3.7, ANALOG-IO1 3.8 -> 1.0. For XADC inputs, neighbour coupling matters far more than a
    2-5 % length change. The gate still follows the SPEC wording.
  - The cleanest fix is to keep the base geometry of these 13 nets, or let the router redraw them only at no extra length, and to
    route PWR_FB2 away from EE-CS. If the owner prefers "less exposure" over "no longer" for the AN nets, that is a SPEC change (see
    open issues), not a referee change.

## Round 3 rule changes (2026-12-24)

Set by the orchestrator for round 3; proofs in `R3/rule/`. Only the sensitive length limit, the AIN skew limit and the C88 dead branch
changed. Every other gate is as the review fixes left it. The referee before this round is kept as `R3/judge_before_r3.py`.

**Why.** Round 2 kept 85 odd-angle pieces (67.2 mm), and 61.6 mm of them sit on FB / AN nets. Gate F16 allowed those nets
+0.005 mm of length. A 45-degree redraw of an odd-angle run of length L at angle t adds L (cos t + (sqrt 2 - 1) sin t - 1). That is at
most 8.24 % of L, at t = 22.5 degrees. So F16 left every one of those runs in its machine-drawn shape.

| change | rule now (was) | physical reason |
|---|---|---|
| FB and AN length | 1.05 x base + 0.30 mm (base + 0.005) | These are high-impedance divider, compensation and programming nodes of the LTC3556, and XADC inputs below 1 MHz. One extra mm of 0.076 mm track over its plane adds under 0.1 pF to ground and 15 mOhm in series on L3 / L4 (6.5 mOhm on the outer layers). Against divider resistors in the kOhm range, the XADC sampling capacitor and the anti-alias capacitors, that changes no ratio or settling time at these frequencies. Its inductance (about 3 mOhm per mm of reactance at 1 MHz) does not matter either. Noise reaches these nodes by edge and broadside coupling from switching and clock copper, so the near / over exposure part of the gate decides. It stays exactly as it was for all three groups (base + 0.03 mm) |
| SW length | base + 0.005 mm (unchanged) | The switch node swings the full input voltage in nanoseconds at 2.25 MHz. Its copper is both the E-field antenna and part of the hot loop. No length is free there |
| AIN skew | base skew + 0.50 mm (base + 0.005) | Delay is about 6.5 ps per mm, so 0.50 mm is about 3.3 ps. Skew turns common-mode noise at frequency f into differential error 2 pi f dt. At the 2.25 MHz switching frequency that is 4.6e-5 (-87 dB), below a 12-bit LSB (-72 dB). What governs AIN pickup is the loop between the legs and their via count. F10 (sites per leg may not rise, the legs change layer together) is unchanged. The legs' coupled share, mean gap and the share of the P leg running within 0.6 mm of the N leg are now printed (line `ain`), not gated, so later rounds can see whether the legs run together. Base: AIN15 coupled 0.009, mean gap 0.493 mm over 9 % of the P leg; AIN16 0.025, 0.355 mm over 6 % |
| C88 dead branch | the VCC1V0 L3-L4 buried via at (25.2, 3.8) (net, position within 0.002 mm, span L3-L4) may be removed under `--vias` when the power gate runs and passes; nothing else of VCC1V0 may change (all VCC1V0 vias were frozen) | The branch is an open stub of about 2.3 mm of copper path of the 1.0 V core rail: 0.50 mm L3 copper (23.6 -> 25.2, through the through via at 23.9375), the buried via, and an L4 stub to (25.775, 3.55). It hangs from the rail at that one through via. `R3/rule/dead_branch_proof.txt` shows on the base and on R2 that it reaches no pad except through that via and carries no current. Its only effect is as a stub antenna. Removing it changes no supply path and frees L3 / L4 room next to C88 |

Two follow-on changes keep the exception to exactly that via:
- **dead.** Once the branch is gone, the C88-1 stub it hung on is called dead by prune_stubs: the through via at (23.9375, 3.8) and
  the 0.51 mm Bottom track from C88-1 to it. The dead gate now excuses those two objects, only once the buried via is gone. They were
  already idle in the base (lib/copper.idle). prune_stubs saw them as live only because the branch's two overlapping L3 pieces hold
  each other up. Measured before this relief, removing the branch failed dead 2: those two objects.
- **width.** Before round 3, any via change of a net turned off its widest-path check. Removing the excepted via alone no longer does
  that. Only terminal pairs through that via are skipped. `branch_and_narrow` proves it: the branch removed plus the C88 L4 feeder
  narrowed from 0.50 to 0.30 mm. The power gate passes that file, and width fires.

**Proof of the dead branch** (`python -B R3/rule/prove_dead_branch.py`, about 6 s, writes `dead_branch_proof.txt`). Identical on
`model_base.json` and `R2/result.json`:
- A (copper graph, lib/copper.Net). Delete the through-via node and walk from the buried via. The walk reaches 18 nodes: the 8 branch
  tracks and the buried via, no pad. The only edge leaving that component ends on the through via. With the through via, the walk
  reaches all 23 VCC1V0 pads.
- The through via touches VCC1V0 copper only on L3 (the branch) and on Bottom (the 0.51 mm track to C88-1). It touches nothing on Top
  or L4. L2 and L5 are other nets' pours.
- B (plain geometry). The nearest other VCC1V0 copper is 2.000 mm from the L4 stub (the L4 feeder at y 3.8) and 4.605 mm from the L3
  copper. VCC1V0 has no pour.
- C (field solve, lib/copper.Field, the power gate's solve):
  - C1, one field with the branch in place, all 22 source-to-pad solves from L3-2: the branch cells sit at one potential to 1.2e-20 of
    the drop, and the net current out of them is at most 1.6e-20 A per A.
  - C2, branch removed with the solver grid held (two floating 0.01 mm anchors): every pad changes by at most 1.2e-8 mOhm.
  - C3, plain removal as the gate solves it: 0.0274 mOhm (+0.046 %) at C140-1. This comes from the 0.025 mm grid moving with the L3 /
    L4 bounding box, because the branch is the lowest VCC1V0 copper on both layers. It is not current. The gate allows 10 % and 0.3 mOhm.
- lib/copper.idle and prune_stubs agree: all 8 tracks and the buried via are idle (prune: 7 of 8 tracks).

**Headroom of the new length limit** (`python -B R3/rule/headroom.py` -> `headroom.txt`). If every off-45 piece R2 kept on an FB / AN
net were redrawn in place at 45 degrees, the worst case adds 0.046 mm (NODE_P0) to 0.482 mm (ANALOG-IO0). Every net then still has at
least 0.50 mm under the limit: NODE_P0 0.503 and FT-REF 0.516 are the smallest. SW nets hold no off-45 copper.

Because of the +0.30 mm term, a net is held to less than 6 % extra only above 30 mm. Every FB net is under 20 mm, so 6 % over the base
passes on all of them. For PWR_FB2 (19.172 mm) the limit is +1.259 mm, which is +6.57 %.

**Proof table** (`python -B R3/rule/make_faults.py`, then `python -B R3/rule/run_faults.py 2` -> `fault_table.txt`, outputs in
`R3/rule/out/`). Fault files are built from R2/result.json. A lengthening is a rectangular bump cut into one straight track of the net
(same width and layer). In a quiet spot it keeps 0.30 mm from foreign switching copper.

| case | flags | expected | got | gates fired |
|---|---|---|---|---|
| base_self: model_base.json against itself | - | PASS | PASS | - |
| base_self_vias: model_base.json against itself | --vias | PASS | PASS | - |
| r2_vias: R2/result.json (md5 ecb55803) | --vias | PASS | PASS | - |
| fb6_longer: PWR_FB2 at 1.06 x base (20.322 mm; limit 20.431). The task text expected "fires"; the specified rule passes it (see above) | --vias | PASS | PASS | - |
| fb4_longer: PWR_FB2 at 1.04 x base (19.939 mm), quiet spot | --vias | PASS | PASS | - |
| fb_over_limit: PWR_FB2 at limit + 0.02 (20.451 mm) | --vias | FAIL | FAIL | sensitive 1 (PWR_FB2 longer, limit 20.431) |
| an_exposure: AIN15_P: a 1.43 mm piece on L3 moved 0.07 mm to 0.13 mm from CFG-M1 (length 22.752, under its 24.041 limit) | --vias | FAIL | FAIL | sensitive 1 (near / over 8.33 -> 9.39 mm, limit 8.36) |
| sw_longer_0p01: PWR_SW1 +0.010 mm (end 0.01 deeper inside L9-1) | --vias | FAIL | FAIL | sensitive 1 (0.550 -> 0.560, limit 0.555) |
| sw_longer_0p004: PWR_SW1 +0.004 mm (control) | --vias | PASS | PASS | - |
| ain16_skew_0p6: AIN16_N +0.6 mm, quiet spot (skew 0.320 -> 0.920) | --vias | FAIL | FAIL | pairs 1 (limit 0.820) |
| ain16_skew_0p4: AIN16_N +0.4 mm (skew 0.720) | --vias | PASS | PASS | - |
| other_power_via: a different VCC1V0 buried via removed, (24.4, 11.93) | --vias | FAIL | FAIL | vias 1 (frozen net VCC1V0), dead 3 |
| branch_removed: the dead branch removed: buried via, 2 L3 tracks, 6 L4 tracks | --vias | PASS | PASS | - (before the dead relief: dead 2, the through via and the Bottom track) |
| branch_removed_nopower: the same without the power gate | --vias --no-power | FAIL | FAIL | vias 1 (exception needs the power gate) |
| branch_via_only: only the buried via removed | --vias | FAIL | FAIL | conn 6 (L4 stub floating) |
| branch_and_through_via: branch + through via + Bottom track removed | --vias | FAIL | FAIL | vias 1 (through via not excepted) |
| branch_and_other_via: branch + the other VCC1V0 buried via removed | --vias | FAIL | FAIL | vias 1, dead 3 (relief is local) |
| branch_and_narrow: branch removed + C88 L4 feeder 0.50 -> 0.30 | --vias | FAIL | FAIL | width 1 (narrower VCC1V0 L4); power passes |
| branch_l3_only: only the branch L3 tracks removed (via kept) | --vias | FAIL | FAIL | conn 7, dead 2 (no relief while the via stays), width 1 |

**Earlier proof suites with the round 3 judge** (`python -B R3/rule/regress.py`, outputs in `R3/rule/regress/`, `regress_table.txt`).
40 of the 41 earlier cases give the same verdict and the same aimed gate: the review's 27 and the port's 14. The one that changed is
`t16_feedback_longer` (PWR_FB2 19.172 -> 19.379 mm, +1.1 %). It now passes, as the new limit intends (20.431 mm).

**Still open after round 3**
- The through via at (23.9375, 3.8) and its Bottom track stay frozen. They are idle too. The via land is 0.0824 mm from the C88-1 pad
  edge, below the 0.10 mm no-plug rule that new through vias must meet. Removing it together with the branch is the clean result. It
  needs an owner decision, because it touches a second frozen VCC1V0 via. `branch_and_through_via` shows that the vias gate refuses it
  today.
- sensitive.py's own `*` mark still flags a feedback-net length +0.3 mm over the base. judge now allows 1.05 x base + 0.30. The mark is
  advisory and was not changed (not in this task).
- The AN exposure proof had to use CFG-M1, an FPGA mode pin (static in use), as the aggressor. sensitive.py counts every foreign signal
  as switching copper, and R2 cut the clock exposure of the AN nets so far below the base that no short bump toward a clock can exceed
  the base.

## Round 4 rule changes (2026-12-24)

Set by the orchestrator for round 4. Proofs are in `R4/rule/`, the new comparison guard is `R4/guard.py`. The referee before this round
is kept unchanged in `R4/before/` (judge.py md5 `2fdd10e4`, with sensitive.py, power.py, hops.py and look.py). judge.py is now md5
`037f96c4`. sensitive.py, power.py, hops.py, look.py and lib/* were not changed. Four judge rules changed. Every other gate is as round 3
left it.

| change | rule now (was) | physical reason |
|---|---|---|
| U1 ball-field relief (drc, and F14 in vias) | Inside the U1 pad box grown by 0.30 mm (x 19.475-29.325, y 6.505-16.355), NEW copper may clear U1 ball pads, vias and tracks at **0.085** (0.09). All three conditions must hold: the pair rule is the design 0.09 (so SDRAM on L3/L4 keeps 0.10 and SDRAM-CLK keeps 0.20); the new object is not on a supply net (POWER, GND, GNDADC); and both objects lie in the box (a pad or via wholly, a track by the stretch that comes closer than 0.09). Other pads in the box keep 0.09: these are the Bottom decaps under U1. F14 ("a 0.30/0.15 laser would fit") is judged at the same clearance | CPG236 balls are 0.25 mm lands at 0.5 mm pitch. A 0.0762 mm track on the channel centre line has (0.5 - 0.25 - 0.0762) / 2 = **0.0869 mm** each side, so no escape between two balls can meet 0.09. That target pushed every new escape off the centre line, or ruled it out. 0.085 is still 0.0088 mm above the 3 mil (0.0762) rule the board is fabricated and checked to (Altium DRC 0). The escapes are under 1 mm long. Track-to-track centre spacing goes from 0.166 to 0.161 mm, and k = 1 / (1 + (D / h)^2) at h 0.0885 rises from 0.221 to 0.232 (+5 %) over that length. Supply nets keep 0.09: a hairline short from a rail is a dead board rather than one dead signal, and the relief is meant for signal escapes. The decaps keep 0.09: they are not balls, so the 0.0869 channel geometry does not apply to them |
| C88-1 stub (dead, width, vias) | With the round 3 branch gone and the power gate passing, exactly the VCC1V0 through via (23.9375, 3.8) and the Bottom track (23.4301, 3.8)-(23.9375, 3.8) may be removed together. Both go or neither, and VCC1V0 must still be one island holding C88-1. The round 3 dead relief now holds only while both stub objects are present; a half stub is dead or floating copper again | The stub is 0.51 mm of 0.50 mm Bottom copper running to a through via that touches no other copper on any layer (lib/copper.idle and prune_stubs: both idle and dead). Once the branch is gone it is a pure open stub on the 1.0 V core rail. The via land is 0.0824 mm from the C88-1 pad edge, under the 0.10 mm no-plug distance: an unplugged hole that close to a capacitor land wicks solder away from the joint. C88-1 keeps its own via-in-pad L5-Bot via at (22.7, 3.8) |
| VBATT exit (vias, width) | Only the VBATT stack at (13.05, 18.9) may move, matched by net and position within 0.002 mm. It may move by at most 0.15 mm, whole: the same multiset of via elements at one new site, with no other VBATT via change. Conditions: the power gate passes and VBATT is one island. Its widest-path terminal pairs are matched to the old place. drc, planes, edge, X3 and through still apply | Measured in `R4/rule/vbatt_measure.txt` (below). The GND through via beside it, (13.002, 18.44), is the LTC3556 U8-16 ground via. It fails the 0.10 no-plug rule at all 2821 places within 0.15 mm (0.0775 mm from U8-16 today), and moving it turns its L2 ground web and its L5 web negative. The VBATT stack is two lasers that do not reach L5, carry no no-plug rule, and leave at least 0.31 mm of L2 web after a 0.15 mm move |
| signal via moves (vias) | Documented, plus one allowance. judge counts via sites; it has no "two for one" rule, which lives only in the round 2 router check `R2/E/sites.py`. So a moved via of a plain signal net is a move: counts and sites are unchanged, and edge, X3, F14, drc, planes and through apply to it. The row that did refuse moves was "new stack over a buried via", which fired for any moved stack holding a buried via. It is now skipped for a stack moved WHOLE when all of these hold: the same elements at one new site; at most 0.30 mm; one-to-one with a base site of the net; not frozen, not an AIN leg, not a timing net; the net's via-site count and hops.py cost do not rise. F14 is not asked of such a stack, because a moved laser is not a new laser | A stack moved 0.10-0.30 mm along its own track carries the same barrels, the same layer change and the same return-path disruption as before. Counting it as a new stack over a buried via penalised exactly the clean-up the owner wants. 45 such stacks exist on the base and 40 on FINAL_r3 |

**U1 census on the base** (`python -B R4/rule/census_u1.py` -> `census_u1.txt`). The base has 475 gaps below 0.09 with both objects in
the box and the pair rule 0.09; the smallest is 0.0784. 456 of them are U1 pad / via / track pairs, which the relief covers (smallest
0.0803). By gap: 152 below 0.085, 193 at 0.085-0.087, 130 at 0.087-0.09. The other 19 are decap-pad pairs, which keep 0.09. Per
layer: Top 341, L3 47, L4 39, Bottom 48. Histogram peaks: 136 at 0.082 and 196 at 0.087. The base draws its escapes on the 0.025 mm
grid, 0.005 mm off the centre line, giving 0.0819 / 0.0919. **A new escape meets 0.085 only on the exact centre line**, for example
y 7.68, not 7.675. One copied on the base's grid still fails.

**C88-1 proof on FINAL_r3** (`python -B R4/rule/c88_proof.py`, 2.3 s -> `c88_proof.txt`): C88-1 STAYS CONNECTED WITHOUT THE STUB.
- A (copper graph): from C88-1 the walk reaches 23 of 23 VCC1V0 pads through (22.7, 3.8) L5-Bot -> L4-L5 -> the L4 feeder.
- B: route_conn finds 1 island, with C88-1 in it, and leaves 0 floating objects.
- C: the stub via touches only the Bottom track. Both stub objects are idle (lib/copper.idle) and dead (prune_stubs).
- D: DC from L3-2. The worst path goes from 59.5895 to 59.5883 mOhm. The largest change is +0.052 mOhm at C92-1 (+0.13 %), which is
  the solver grid moving. C88-1 goes from 32.8152 to 32.8147 mOhm.

**VBATT measurement on FINAL_r3** (`python -B R4/rule/vbatt_measure.py`, about 4 min -> `vbatt_measure.txt`; `vbatt_exit2.py` -> `vbatt_exit2.txt`)

| | VBATT stack (13.05, 18.9), Top-L2 + L2-L3 0.30/0.15 | GND through via (13.002, 18.44) |
|---|---|---|
| legal places within 0.15 mm (0.005 lattice: 0.09 + ZT, hole 0.24, edge, no-plug) | 2059 of 2821 (762 fail clearance and hole) | **0 of 2821** (all fail no-plug, 2460 also fail clearance) |
| margin today | clearance +0.0474 | clearance +0.0030, no-plug -0.0230 (U8-16 at 0.0775) |
| L2 web after a 0.10 / 0.15 move, worst direction | 0.3591 / 0.3104 mm (base 0.4568) | -0.0381 / -0.0876 mm (base 0.0612) |
| L5 web | does not reach L5 | -0.0785 / -0.1283 mm (base 0.0212, to the PWR_FB2 via) |
| DC after a 0.10 move | VBATT worst 17.636 -> 17.320 to 17.922 mOhm by direction | U8-16 1.107 -> 1.148 mOhm east |

No pour island is cut off in any test (raster, L2 7 / L5 3 components unchanged).

**The move does not remove the VBATT off-45 piece.** At the 0.40 mm width VBATT uses on Top (the only Top width the base uses there, so
the width gate holds it), no octilinear exit from any legal place within 0.15 mm clears 0.09: 0 of 514 places on a 0.01 lattice, best
margin -0.0040. The slot between the GND via land and the X4-MP2 corner is 0.5957 mm wide, and a 0.40 track needs 0.58 across its
path. The -31 degree piece is the only direction that fits (margin +0.0077). At 0.35 the present place already has a clean
"east 0.14, then 45 degrees" exit (margin +0.0179), but a 0.35 Top width is not one the base used, so the width gate refuses it.

**R4/guard.py: regression guard against round 3.** judge compares a result with the base only, so a later stage could give back what
round 3 gained and still pass. `python -B R4/guard.py RESULT.json [--ref R3/FINAL_r3.json] [--no-power] [--json out] [--list N]`
prints PASS or FAIL and one row per check; it exits 0 on PASS. Both files are judged as the copper Altium will hold (judge.prepare).
Victim samples lie on a fixed 0.02 mm board lattice, so re-cut copper gives the same figures. One process, one thread. Each check
fails when, against the reference:
- a crosstalk K: the K from clocks and switch nodes into any AN or FB net (the R3/review/scan_kxt.py model, k = 1 / (1 + (D / h)^2),
  aggressor tracks, vias and pads) rises by more than 2 % + 0.02.
- b near runs: for an AN / FB / clock victim and any aggressor signal (not quiet, not its AIN partner), either the mm within 0.35 mm
  rises by more than 0.10 mm, or the exact smallest edge gap falls below min(reference, 0.20) by more than 2e-4 mm.
- c clock near: a clock's mm within 0.20 mm of any other net (GND left out) rises by more than 0.10 mm.
- d AIN pairs: the within_0.6 share or the coupled share falls by more than 0.001, or the skew rises by more than 0.05 mm.
- e net length: any net is longer than reference x 1.03 + 0.10 mm.
- f power: lib/copper.supply on every supply net whose copper differs from the reference finds a worst path more than 2 % worse, or an
  open pad.
- g vias: the via count or the signal via sites rise.

Time: 2 s on FINAL_r3 against itself (f solves nothing), 3 s with one supply net changed, 16 s when all 19 differ (the split_all
file). Model check (`R4/rule/guard_xcheck.py` -> `guard_xcheck.txt`):
- K matches scan_kxt within 0.6 % when pads are left out as scan_kxt does (2.2165 vs 2.2291). The guard counts pads too (2.2962).
- The exact gaps equal R3/fix/runs.py's sampled ones, or come out smaller where runs.py samples victim tracks only.

**Proof table** (`python -B R4/rule/make_faults.py`, about 25 s, then `python -B R4/rule/run_faults_r4.py 3` -> `fault_table_r4.txt`,
outputs in `R4/rule/out/`). Each file is R3/FINAL_r3.json with one change; its `.why.txt` names the change and the gaps measured on
it. **41 of 41 cases give the expected verdict and gates.**

| case | expected | got |
|---|---|---|
| final_vias: R3/FINAL_r3.json `--vias` | PASS | PASS |
| u1_0p084_inside: a CFG-M2 escape moved to 0.0840 from ball U1-U12 | FAIL drc | FAIL drc 2 (0.0841 < 0.085) |
| u1_0p086_inside: the same escape at 0.0860 | PASS | PASS |
| u1_0p086_outside: CHAN18 0.0860 from a VCCADC via outside the box | FAIL drc | FAIL drc 1 |
| u1_sdram_l3_0p086: A4 on L3 0.0860 from a via inside the box | FAIL drc | FAIL drc 1 (rule 0.10) |
| u1_supply_0p086: a GND Bottom track 0.0860 from a VCC1V0 track inside the box | FAIL drc | FAIL drc 2 |
| u1_otherpad_0p086: a Bottom track 0.0860 from decap C107-1 inside the box | FAIL drc | FAIL drc 1 |
| c88_both: stub via and Bottom track removed | PASS | PASS |
| c88_both_nopower: the same with `--no-power` | FAIL vias | FAIL vias 1 |
| c88_via_only: only the stub via removed | FAIL dead, vias | FAIL dead 1 (the dangling track), vias 1 |
| c88_track_only: only the Bottom track removed | FAIL conn | FAIL conn 1 (floating via), dead 1, width 2 |
| c88_other_vcc1v0_via: VCC1V0 buried via (24.4, 11.93) removed | FAIL vias | FAIL vias 1, dead 1 |
| c88_both_and_other: the stub and (24.4, 11.93) removed | FAIL vias | FAIL vias 1, dead 1 |
| vbatt_move_0p10: VBATT stack 0.10 east, L3 end carried | PASS | PASS |
| vbatt_move_0p15: the same at 0.15 (the limit) | PASS | PASS |
| vbatt_move_0p10_nopower | FAIL vias | FAIL vias 2 |
| vbatt_move_0p20: the same at 0.20 (geometry still clear, +0.0077) | FAIL vias | FAIL vias 1 ("moved 0.200 mm") |
| vbatt_move_split: only the Top-L2 laser moved | FAIL vias | FAIL vias 1, drc 1 (hole-hole), dead 14 |
| gnd_exit_via_move_0p10: the GND via (13.002, 18.44) moved 0.10 | FAIL vias | FAIL vias 1, through 1, drc 1 |
| other_gnd_via_move_0p10: GND stack (26.7, 14.3) moved 0.10, clear | FAIL vias | FAIL vias 1 |
| other_vbatt_via_move_0p10: VBATT stack (12.45, 14.9) moved 0.10, clear | FAIL vias | FAIL vias 1 |
| led0b_move_0p10: LED0_B via-in-pad (20.9, 12.93) moved 0.10, the least bad of 16 directions | FAIL drc only | FAIL drc 3 (0.0536 to FLASH-CS#), vias quiet |
| led0b_stack_move_0p10: LED0_B stack (22.5, 10.475) moved 0.10 | PASS | PASS |
| fd02_stack_move_0p10: FLASH-D02 stack over its buried via moved 0.10 east | PASS | PASS |
| fd02_stack_move_0p35: the same at 0.35 | FAIL vias | FAIL vias 3 (new stack over a buried via), drc 1 |
| fd02_move_plus_site: the 0.10 move plus a ninth FLASH-D02 site | FAIL vias | FAIL vias 3, dead 1 |
| guard on FINAL_r3 itself, with and without `--no-power` | PASS | PASS, PASS |
| guard_split_all: every track cut in two (same copper) | PASS | PASS |
| guard_a_k: CLK-12M-SHARED moved 0.47 -> 0.36 mm from NODE_P1 | FAIL a | FAIL a 1 (K 0.6616 -> 0.7105) |
| guard_b_near: CHAN8 moved to 0.15 mm from ANALOG-IO0 on L4 | FAIL b | FAIL b 2 (0.160 -> 4.095 mm) |
| guard_c_clock: CLK-12M-SHARED moved to 0.12 mm from GNDADC | FAIL c | FAIL c 1 (7.778 -> 8.758 mm) |
| guard_d_skew: AIN16_P +0.08 mm | FAIL d | FAIL d 1 (0.382 -> 0.462) |
| guard_d_share: an AIN15_N stretch moved from 0.52 to 0.75 mm off AIN15_P | FAIL d | FAIL d 2 (within_0.6 0.0952 -> 0.0917) |
| guard_e_length: N$LD1A +0.30 mm (+9 %) | FAIL e | FAIL e 1 |
| guard_f_power: VBATT L3 tracks narrowed to 0.20 | FAIL f | FAIL f 1 (17.636 -> 23.046 mOhm) |
| guard_f_power_nopower | PASS | PASS |
| guard_g_via: one extra CHAN0 laser | FAIL g | FAIL g 2 |
| guard on c88_both, vbatt_move_0p10, u1_0p086_inside | PASS | PASS, PASS, PASS |

Every guard fault trips only the check it was aimed at. The builder rejects a place where another check would also fire.

**Earlier proof cases with the round 4 judge** (`python -B R4/rule/regress_r4.py 3` -> `regress_table_r4.txt`, outputs in
`R4/rule/regress_r4/`). The suites are R3/rule/run_faults.py (19 cases), fix_check/run_review.py CASES + EXTRA (27) and the port
faults (14). Each case is compared with its round 3 output, verdict and firing gates. **59 of 60 are the same.** The one that changed
is `branch_and_through_via` (branch + stub via + stub track removed), which goes from FAIL vias to PASS. That is the C88-1 stub
allowance working as intended. Base against itself: PASS with and without `--vias` (8 s each). FINAL_r3 `--vias`: PASS, TOTAL 1112.5
unchanged (16 s).

**Still open after round 4**
- The VBATT off-45 exit piece stays unless VBATT may run at 0.35 mm on Top over its 1.17 mm exit ("east 0.14, then 45 degrees" to the
  y 18.175 run; see above). That needs an owner decision on the width gate.
- LED0_B's via-in-pad at U1-N17 cannot move 0.10 mm in any of 16 directions. The best margin is 0.0536 to the FLASH-CS# escape, east,
  against 0.085 needed. Moving it means moving the LED1 / FLASH-CS# escapes too.
- The U1 relief covers U1 lands, vias and tracks only. The 19 decap-pad gaps under U1 (down to 0.0784) are base copper and stay
  excused by the base relief. New copper beside a decap keeps 0.09.

## Open issues

- `altium/diff_plan.py` keys vias without their size, so a size-only via change never reaches Altium. judge reports it ("not emitted as
  drawn ... kept: <via>"). The cure belongs in diff_plan, which is not this folder's to change.
- The base has 17 exact duplicate track pairs. judge forbids new duplicates and leaves the base's alone. emit / diff_plan handle them
  by count.
- prune_stubs' 0.01 mm join rule is stricter than Altium (431 / 57 base copper "dead" at 0.014 mm joints). judge excuses by geometry.
  One consequence: a result that merges two base pieces across such a joint into one track can be called dead. That case has not been
  seen; split_all passes.
- `power_base.json` is power.py's cache of the default base only. With another `--base`, the power gate solves the base live
  (about 4 s for all 19 nets).
- Via barrel plating 0.020 mm in copper.py is an assumption (Fab B's figure). It scales every via's resistance alike, so it cancels in
  the relative 10 % test, but absolute mOhm figures depend on it.
- SPEC wording for the AN nets: "no longer" fails R1 although R1 reduces their switching exposure. Settled in round 3: FB and AN nets
  are judged on exposure with a length cap of 1.05 x base + 0.30 mm (section "Round 3 rule changes"); the SPEC text itself still says
  "no longer".
- The planes gate uses lib/planes.py's 0.02 mm raster. A run over a void narrower than one cell (a 0.0762 slot between two antipads)
  is resolved only to that cell size.
