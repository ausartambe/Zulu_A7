# Hole A (2.54, 2.54): Level 1 fix, Asar Feather Rev 2

The base board is 9909beed. This note was written when the fix was designed and gated, before any board was touched.
**Status: APPLIED to Rev 2 on 2026-12-02** through the merged four-hole delta in `../` (board 9909beed -> d341acbe,
saved 14:59:41; see `../README.md` and `docs/mounting_holes.md`). The hardware rule in `docs/mounting_holes.md`
supersedes the fastener advice in residual 2.

## Verdict

**Ready.** After the fix, no outer copper and no component body sits inside r 2.50 of hole A on either side.

- **Top:** the nearest copper is the LD3-A pad at 2.6002 (its mask opening is at 2.5499). The nearest body is LD3 at
  3.0513 nominal and 3.0003 at max tolerance.
- **Bottom:** the only object inside r 2.9 is the stock Feather X2[1-16] header housing at 2.5400. It was already there
  and is unchanged. The nearest Bottom copper is X2-1 at 2.9896.

**The LD3/LD4/LD5 column is kept.** The three LEDs move together by +0.86 mm in x, so the rows and pitch do not change.
The LEDs stay in a single straight column, and the DONE label now sits centred over LD5 (6.42 against 6.39). Before the
move it was off by 0.89.

## What moved

| Ref | From | To | Why |
|---|---|---|---|
| LD3 (PGOOD, LED0603) | A (4.7299, 3.03), K (6.3301, 3.03), rot 0 | A (5.5899, 3.03), K (7.1901, 3.03), rot 0 | LD3-A was at 1.74 and its body at 2.19; it now sits at 2.60 |
| LD4 (CHRG, LED0603) | A (4.7299, 4.33), K (6.3301, 4.33) | A (5.5899, 4.33), K (7.1901, 4.33) | LD4-A was at 2.20 and its body at 2.59 (max 2.52); moves with the column |
| LD5 (DONE, LED0603) | A (4.73, 6.76), K (6.3302, 6.76) | A (5.59, 6.76), K (7.1902, 6.76) | Keeps the three LEDs in one column; no keepout need of its own |
| R136 (LD6 1k, R0201) | rot 90, pad 1 (1.98, 5.21), pad 2 (1.98, 5.81), origin (1.98, 5.51) | rot 180, pad 1 (2.58, 5.85), pad 2 (1.98, 5.85), origin (2.28, 5.85) | R136-1 was at 2.55 (opening 2.50), and the VCC3V3 stack next to it at 2.495 |

The cathode dots, the hidden designator/comment texts and the Mech13 3D bodies belong to their parts, so they move with
them. No silk edit is needed. The dots end up at (8.165, 2.655), (8.165, 3.955) and (8.165, 6.385), each the same
K + (0.975, -0.375) offset as before.

The DONE and RXTX free texts stay where they are:

- **DONE:** 0.275 to the LD5 pads, centred on LD5.
- **RXTX:** 0.275 to LD6-A. LD6 does not move, and R136 is still beside the label.

## Copper (plan.json)

Every removed object exists exactly once in model_base.json, and every via is re-added at the same size, hole and span.
The totals are: remove 13 tracks and 11 vias, add 10 tracks and 11 vias. The laser count is unchanged (+0) and so is
the through-via count (+0).

| Net | Change |
|---|---|
| PWR_PGOODALL | The Top-L2-L3 laser pair in LD3-A moves with the pad, from (4.95, 3.40) to (5.81, 3.40). It is re-joined on L3 by (5.81, 3.40)-(5.325, 3.885)-(5.325, 5.55) to the old junction. The old L3 legs and the 0.025 Top stub are removed. |
| GND | The two in-pad Top-L2 lasers of LD3-K and LD5-K move with their pads: (5.975, 2.675) to (6.835, 2.675), and (5.975, 6.40) to (6.835, 6.40). |
| PWR_CHRG | The Top-L2-L3 laser pair moves into the LD4-K pad at (6.95, 4.33), as the reviewer preferred. It is re-joined on L3 by (6.95, 4.33)-(6.95, 5.05)-(5.525, 6.475) to the old L3 end. |
| LD4_A | Four Top segments become one: (5.59, 4.39)-(6.325, 5.125), from LD4-A to the existing LD4_A through via. |
| NetLD5_A | R135-2 to LD5-A: the old (4.73, 5.81)-(4.73, 6.76) becomes (4.73, 5.81)-(5.59, 6.67). |
| NetLD6_A | R136-2 to LD6-A: the old (1.98, 5.81)-(1.98, 6.76) becomes (1.98, 5.85)-(1.98, 6.76). |
| VCC3V3 | The Top-to-L5 4-stack (lasers plus the 0.27 L3-L4 buried via) moves from (1.875, 5.10) to the centre of the R136-1 pad at (2.58, 5.85). The board already has lasers centred in 0201 pads (R114-2, R19-1, C92-2). |
| VU | The through via at (7.65, 4.825) would sit under the new LD4-K pad, so it moves to (8.15, 5.05). The L3 and L5 0.25 legs from (7.49, 4.15) go to the new via, and a 0.40 Bottom leg (7.65, 4.825)-(8.15, 5.05) re-joins the existing Bottom track to R26-1. These widths match what the net already uses there. |

I found the VU spot with vu_search.py, keeping a margin of at least 0.218 mm over every rule. The new through via is
not in any pad (NO-PLUG plan: vip_check and vip_tight both report 0).

## Why this arrangement

- **LD3 has to leave the corner.** Its anode at 1.74 and its body at 2.19 are the worst intrusion at this hole. The cheap
  ways out are a move east or a move down. A move down (LD3 to y 2.90, LD4 to y 4.05) keeps the VU via, but it breaks
  the 1.30 row pitch to 1.15 and leaves an untidy column. Moving the whole column +0.86 east keeps the LED rows exactly
  as the owner set them.
- **The +0.86 step** is the smallest that puts LD3-A at 2.60 or more, so no free copper is left inside a 5.2 mm face.
  The only cost is the VU through via under LD4-K, which moves 0.55 mm.
- **R136 is turned 90 degrees** rather than moved, and it takes the VCC3V3 stack into its own pad. Its pads, body and
  via are now at 3.145 or more (body at max tolerance), outside even a 5 mm A/F hex corner (2.89). LD6 and the RXTX label stay where they are.

## Electrical reasoning

All the touched nets are DC or slow-indicator nets. No regulator hot loop, no switch node, no high-speed or SDRAM net
and no analog/XADC net is touched.

- **PWR_PGOODALL** is the LTC3556 open-drain PGOOD, with R107 680R from VCC3V3 feeding LD3. The LED current is about
  2 mA, and a 0.0762 track and two 0.15 lasers carry it with no measurable drop. The extra 1.5 mm of L3 is irrelevant
  for a static flag.
- **PWR_CHRG** is the LTC3556 open-drain CHRG, which sinks LD4's current through R108 1k from VU (about 2 mA). The
  in-pad laser pair now lands on LD4-K directly, so the path is shorter than before.
- **LD4_A, NetLD5_A and NetLD6_A** are LED anode legs at mA level. Each is shortened or kept at the same length, at the
  existing 0.0762 width.
- **VCC3V3 to R136** feeds the RXTX LED at mA level. The 4-stack now lands in the R136-1 pad instead of beside it.
  Inductance and current density do not matter at this load.
- **VU** is the PowerPath output. This branch serves R26-1 only: removing the via leaves R26-1 as the only isolated pad,
  which I checked with route_conn. R26 is the 100k EN pull-up, so this branch carries about 40 µA. The 0.25 inner legs
  and the 0.40 Bottom leg are already wider than that branch needs, and they keep the net's existing widths.
  - The router's width table asks for 1.1 mm on VU inner layers. That is the known false positive: the board's Altium
    Width rule (Width_PWR_U8) is a 0.2 minimum, and the existing legs are 0.25.
- **L2 GND and L5 VCC3V3 pours:** the moved lands open new antipads, and the old ones fill back in. A raster re-pour
  (work/pour.py) gives the same fragment list as the base: no new island and no cut-off piece. The planes under the LEDs
  are not split.
- **Netlist:** unchanged. All 877 pad nets are identical between base and placed, there are 0 opens on the whole board,
  and there are 0 floating copper groups.

## Gates (gates.txt holds the full output; run with `sh gates.sh`)

Every gate passes except one known false positive in the plain route_check (see the NOTE under the table).

| Gate | Result |
|---|---|
| md5 | Board 9909beed |
| npth_gate base / placed | Copper at least 0.25 from every NPTH: PASS / PASS |
| route_check `--clear 0.0762` (router width table) | FAIL, with 1 item: `width VU L3-SIG 0.2500`; 0 opens |
| route_check with the Altium Width rule for VU (min 0.2) | 0 violations, 0 opens: PASS |
| hole_gate 0.24 (vias plus 34 PTH/NPTH drills) | 0 pairs: PASS |
| vip_check and vip_tight (NO-PLUG) | 0 violating through vias: PASS |
| pad_gate LD3 LD4 LD5 R136 (Rules6 mask expansions) | 0 failing; minimum web 0.2001 (R136's own pads): PASS |
| newpad_gate | Minimum 0.3001: PASS |
| float_gate | 0 new: PASS |
| body_check placed (whole board) | Same 5 findings as base, all far from hole A (U7/L3, X2 vs C101/C102/C139); moved parts only: 0 |
| release_body_gate classification | 0 fail, 5 warn, identical to base |
| dot_check (moved dots plus LD6) | 4 PASS |
| pour (L2/L5) | No new fragments |
| chk.py, an independent check of everything above with exact pad corners, plus tented lands, Altium 3D bodies at 0.254, silk, edge and connectivity | PASS, 0 findings |

**NOTE:** the plain route_check FAIL is the documented router-table false positive. The NO-PLUG gates used the same
override (`R.WIDTH_OVERRIDE = {'VU': [0.2, 0.2], 'USB5V0': [0.2, 0.2]}`, in work/route_check_altium_widths.py).

## Touched region (all layers)

The region covers old and new pads with their mask, old and new bodies and dots, and every removed and added track and
via:

**x 1.725 to 8.365, y 2.455 to 7.260 mm**

- **Hole B's plan** spans y 13.82 or more, at least 6.5 mm away.
- **Holes C and D** span x 37.75 or more, about 29 mm away.

No removed object and no part is shared with the B, C or D plans. The B plan also edits VU, at y 13.8-16.9, so a merged
connectivity check of VU is still needed.

## Residual risks and apply notes

1. **Bottom X2[1-16] housing at 2.54.** This is the stock Feather header. It meets r 2.50 by 0.04 on the model, and the
   model's nominal equals its max. A real header housing with -0.15 tolerance could reach about 2.39. A metal face larger
   than 5.0 mm on the bottom bears on plastic, not copper, so this is a mechanical concern, not an electrical one.
2. **Hex standoffs and nuts (5 mm A/F, corner r 2.89).** The corners still reach LD3-A (2.60) and LD4-A (2.92) on Top.
   Use round faces of 5.0 mm or less at hole A, as the study's fastener rule says.
3. **The Altium script must move the parts as parts**, so that the owned cathode dots, hidden texts and Mech13 bodies
   follow. R136 turns about its origin to rot 180 at (2.28, 5.85).
4. **emit_copper.py has a Rev_1 path guard.** The DelphiScript refuses anything but Rev_1\...\asar_feather.PcbDoc, so the
   guard has to change to Rev_2 before this plan is emitted.
5. **Re-pour L2/L5 after applying, then run DRC** (expect 0 with Component Clearance). Measure the result with
   comps_from_board and route_model, and compare against model_placed.json.
6. **Merge order:** B, C and D are independent, but VU is shared with B (see above).
7. **Rev 1 is not done.** This plan is for Rev 2 only (9909beed).

## Files

| Path | What it holds |
|---|---|
| build.py | Regenerates every json here from ../model_base.json |
| plan.json | Copper changes (emit_copper format) |
| parts.json, comps_after.json | Part moves and R136's turn |
| silk.json | Dot moves owned by the parts, plus the kept texts |
| model_parts.json, model_placed.json | Models with the parts moved, and with the parts and plan applied |
| gates.sh, gates.txt | Gate script and its full output |
| keepout.txt | Keepout measurement |
| work/ | The helpers: chk.py, keepout.py, pour.py, vu_search.py, dot_check_holeA.py, body_gate_model.py, route_check_altium_widths.py, plot.py with base.png/placed.png, and ext_corner.py with corner_rev2.json |

Read-only scratch analysis from this session (near.py, rules_full.py) is in the session scratchpad, not in the project.
