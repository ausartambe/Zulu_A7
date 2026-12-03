# Hole C (48.26, 2.54) Level 1 fix, Asar Feather Rev 2

Start point: the saved board 9909beed (`../model_base.json`, md5 df27fef9; `comps_base.json`, md5 ff32c04e).
The plan existed only as files in this folder when this note was written; no PcbDoc, SchDoc, PcbLib or PrjPcb was
touched by it. **Status: APPLIED to Rev 2 on 2026-12-02** through the merged four-hole delta in `../` (board
9909beed -> d341acbe, saved 14:59:41; R80 at (40.85, 3.90), see `../README.md` and `docs/mounting_holes.md`). The
hardware rule in `docs/mounting_holes.md` (round hardware only, no hex of any material) supersedes the fastener
advice below.

## Verdict

Level 1 is met on both sides: no outer copper and no component body (nominal or maximum) lies within r 2.50 of the
hole centre.

Before the fix, the Top pocket next to the hole held:
- two LED resistors (R80, R82) and their exposed VCC3V3 pads, at 1.70 and 1.73
- two filled in-pad VCC3V3 stacks
- the green and blue anode runs along the board edge, at 1.53 from the centre
- the R80 body, at 1.93 nominal / 1.91 maximum

Any M2.5 screw head, washer or standoff on the Top would sit on live 3V3 copper. After the fix, the nearest Top
copper is the R81-1 in-pad via at 2.800.

| Side | Before: nearest copper | Before: nearest body nom / max | After: nearest copper | After: nearest body nom / max |
|---|---|---|---|---|
| Top | 1.532 (N$LD0G track) | 1.934 / 1.905 (R80) | 2.800 (R81-1 VIP, VCC3V3) | none within 2.9 (R81 about 3.03) |
| Bottom | 2.516 (X3-B, no net) | 2.540 / 2.540 (X2 housing) | unchanged | unchanged |

`keepout.txt` lists everything within r 2.9 on each side, before and after.

## What moved

| Ref | Value / role | From | To |
|---|---|---|---|
| R80 | 33R, LD0 blue anode (N$LD0B) | Top, rot 180, pads (48.05, 4.69) / (46.75, 4.69) | Bottom, rot 90, centre (40.85, 3.90): pad 1 VCC3V3 (40.85, 3.25), pad 2 N$LD0B (40.85, 4.55) |
| R82 | 33R, LD0 green anode (N$LD0G) | Top, rot 90, pads (49.55, 4.40) / (49.55, 5.70) | Bottom, rot 0, centre (38.40, 3.95): pad 1 VCC3V3 (37.75, 3.95), pad 2 N$LD0G (39.05, 3.95) |

R81 (330R, red) stays where it is.

Both resistors now sit on the Bottom directly under LD0, in the band between the X2 1x16 header housing
(y ≤ 2.54) and the X3 microSD body (y ≥ 5.43). The Bottom is already an assembled side (U7, L3, C101 and others),
so the move adds no assembly pass. It is a CPL change only; the BOM is unchanged.

The same rotation convention is used as for R102/C12 and R103/C8 on the saved board: Bottom rot 0 puts pad 1 west,
rot 90 puts pad 1 south.

### Copper changes (`plan.json`, emit_copper format)

Removed (each object matched exactly once in model_base):
- All 10 N$LD0G Top segments from LD0-5 to R82-2, including the y 3.5 edge run and the 2026-12-01 NPTH re-lay that
  was 0.28 from the wall.
- 7 N$LD0B Top segments from (39.45, 5.175) to R80-2. The LD0-1 stub (39.275, 5.25)-(39.45, 5.175) is kept.
- The two 4-via VCC3V3 in-pad stacks at (48.05, 4.69) and (49.20, 4.125). Each is Top-L2 and L2-L3 laser, L3-L4
  buried, and L4-L5 laser: 8 vias in total.

Added:
- TV_G: N$LD0G through via 0.35/0.20 at (39.75, 3.95). Tented, in no pad. Top track from LD0-5 at (39.2, 3.95);
  Bottom track to R82-2 at (39.05, 3.95).
- TV_B: N$LD0B through via 0.35/0.20 at (40.075, 4.55). Tented, in no pad.
  - Top: from the kept stub, (39.45, 5.175) → (39.70, 5.175) → (40.075, 4.80) → (40.075, 4.55).
  - Bottom: (40.075, 4.55) → R80-2 (40.85, 4.55).
- One VCC3V3 L5-Bottom laser, 0.30/0.15, in each moved VCC3V3 pad: R82-1 (37.75, 3.95) and R80-1 (40.85, 3.25).
  Each lands 100 % on live L5 pour copper.

All tracks are 0.0762, the width these LED nets already use. Only via types that already exist are used.

| Via type | Before | After | Change |
|---|---|---|---|
| Through | 109 | 111 | +2 |
| Laser | 1357 | 1353 | -4 |
| Buried L3-L4 | 315 | 313 | -2 |

`mark_microvias --expect 1353` applies to Rev 2 with this plan alone. The count changes once the plan is merged with
the other holes.

| Net | Track length before | Track length after |
|---|---|---|
| N$LD0G | 11.11 mm | 1.25 mm |
| N$LD0B | 8.67 mm | 2.00 mm |

### Changes from the study design (`docs/mounting_holes.md`, scratch plan_L1)

- R80 is at x 40.85, not 40.95. This moves its N$LD0B pad from 0.143 to 0.2505 from the CHAN-CLK Bottom track.
- N$LD0B now takes a short Top dog-leg to TV_B instead of the study's direct segment. This raises the gap to the
  red-anode pad LD0-3 from 0.103 to 0.212.

Neither change costs anything, and both turn near-minimum gaps into comfortable ones.

### Silk

Nothing changes (`silk.json` is `[]`). All designators except U1 are hidden (NameOn FALSE), and the R0402 footprint
has no overlay primitives. No pin-1 or cathode dot exists for R80/R82 (`pin1_dots/marks.json`), and the LD0 and BTN
dots stay where they are.

## Electrical reasoning

**LED anode nets.** N$LD0G and N$LD0B are DC or slow-PWM LED anode nets carrying about 10-12 mA:
(3.3 V − about 2.9 V Vf) / 33R. This is the 19-337 RGB part.
- A through via adds well under 1 pF and about 0.5 nH, which has no effect at these speeds.
- The new route is about 9.9 mm shorter in total, and it no longer runs along the board edge beside a fastener. That
  is less exposure to ESD and to chafing from the screw head or washer.

**VCC3V3 feed.** Before, each resistor was fed by a four-via staircase from the Top pad down to the L5 pour. Now each
is fed by one 0.15 laser straight into the L5 VCC3V3 pour under the Bottom pad.
- This path is shorter and has lower inductance than the old one.
- A single 0.15 laser carries hundreds of mA, against a load of about 12 mA.
- Both lasers land fully on live pour copper (pour_sim).

**Planes (pour_sim, 5 µm raster of the saved pours, repoured with the Polygons6 settings).**
- L2 GND regains 0.32 mm² next to hole C, where the two removed stacks' antipads were.
- The two new through vias cut r 0.35 antipads in L2 and L5 under LD0. That costs about 0.78 mm² per layer, with no
  dead islands.
- The only neck the repour removes is a 0.064 sliver of L2 between the TV_G antipad and the N$BTN via antipad (about
  0.009 mm²). Altium's REMOVENECKS takes it out, and it has no electrical role.

**Return paths.** The only signals whose reference plane is grazed by the new antipads are N$LD0R and N$BTN on L3,
overlapping by 0.055 and 0.022 mm. Both are DC: an LED anode and a push-button. No clock or data net (CHAN-CLK, SD-*,
DQ) crosses or comes near a new antipad, so there is no signal-integrity cost.

**Clearances (exact, all layers, rule 0.0762).** Tightest new gaps:

| Gap (mm) | Between |
|---|---|
| 0.120 | TV_B and the N$LD0R L3 track |
| 0.153 | TV_G and the N$BTN L3 track |
| 0.212 | N$LD0B Top and LD0-3 |
| 0.2505 | R80-2 and CHAN-CLK |
| 0.262 | TV_B and BTN-3 |

**NO-PLUG through-via rules.** Both through vias are unplugged and tented, in no pad.

| Via | Land gap to the nearest SMD pad (needs ≥ 0.0762) | Hole edge to mask opening (needs ≥ 0.10) | Nearest pad |
|---|---|---|---|
| TV_G | 0.175 | 0.200 | R82-2, same net |
| TV_B | 0.150 | 0.175 | R80-2, same net |

vip_check and vip_tight report 0 violations over 111 through vias.

**Bodies.**
- R80 is 0.86 nominal / 0.835 maximum from the X2 housing and 1.03 from X3. The X2 housing is 0.36 from the R80-1
  pad.
- R82 is 0.855 from X3-G1.
- The whole-board body_check and the release body gate show only the saved board's existing 5 warnings (U7/L3 and X2
  vs C101/C102/C139). There are 0 findings for R80/R82.

**Assembly (tombstoning).** Each moved resistor has one pad with a filled, capped in-pad laser into the L5 pour and
one pad with a thin 0.0762 track. That is the same imbalance as the original Top placement, which had an in-pad stack
on pad 1 and a thin track on pad 2. The project's imbalance metric is about 0.006, and mask webs are 0.50.

## Items the task asked about

**R81-1 (VCC3V3), Top.**
- Copper edge: 2.810 from the hole centre. Mask opening edge: 2.760. Its filled, capped in-pad laser (47.775, 5.450)
  is at 2.800.
- This passes Level 1 (≥ 2.50) and the preferred 2.60.
- It lies inside the 2.887 corner circle of a 5 mm A/F hex standoff. A metal hex standoff turned so a corner faces
  R81 could touch an exposed 3V3 pad, so the user should fit a round washer under any metal hex, or use nylon.
- Moving R81 as well would mean re-routing the red anode over LD0, for 0.09 mm of margin that only a corner-on hex
  needs. It is not worth it.

**X3-B.** This is terminal B of the Hirose DM3D-SF microSD card-detect switch, which closes to terminal A when a card
is inserted.
- In the schematic it is a single-pin net (N$X3-B). On the PCB both A and B have no net.
- It sits on the Bottom at 2.516 (mask opening edge 2.476).
- Because the whole switch floats, a fastener touching it, with or without a card, connects to nothing. It is legal
  for Level 1 and electrically harmless.

**Touched region.**
- Bounding box: x 37.3-50.0, y 2.80-6.15 (`region.json`), on Top, L2, L3, L4 (removed stack lands), L5 and Bottom.
- Against the other holes' fix regions as they stand now:
  - hole D (current plan/parts bounding box 38.67-49.60 x 12.40-18.35): 6.25 mm
  - hole A: 29.15 mm
  - hole B: no plan yet. Its hole is at (2.54, 20.32), more than 30 mm away.
- All of these exceed the 3 mm requirement.

## Gates (full output in gates.txt; all PASS)

1. build.py is deterministic, and every removal is matched exactly once (it asserts this).
2. npth_gate (base, parts, placed): 0 under 0.25. The whole-board minimum is the existing C168-1 at hole B, 0.2713.
3. route_check at 0.0762 and at 0.09: 0 violations and 0 opens on the whole board.
4. hole_gate 0.24: 0. The nearest new-via pair is 0.465.
5. vip_check and vip_tight: 0 / 0.
6. pad_gate R80 R82: 0 copper or mask-sliver pairs.
7. float_gate: 0 new floating groups.
8. body_check: the same 5 findings before and after; `--refs R80,R82` gives 0.
9. Release body gate:
   - saved board: 0 fail, 5 warn
   - the same code on model_placed + comps_after (relgate_plan.py): 0 fail, the same 5 warn
10. newpad_gate on the moved Bottom pads, run on a copy with the Top and Bottom layer names swapped: PASS, minimum
    0.2505.
11. dot_check: not applicable, since no dot moves. Shown for the record only.
12. hc_checks.py (independent): 0 failures. It covers:
    - removals and exact clearances
    - NPTH, hole to hole, NO-PLUG, mask web, and board edge (minimum 2.90)
    - via inventory and net lengths
    - pad-net multiset identical over 880 pads, one island per LED net, and the VCC3V3 plane ties
    - bodies
13. pour_sim.py: 0 dead islands, both lasers 100 % on live copper.
14. keepout.py: LEVEL 1 FAIL before, PASS after.

## Applying it in Altium (not done here)

1. Flip R80 and R82 to the Bottom at the rotations and centres above, using a pad-target placement script on the
   AsarC11Place.pas pattern. Guard the script on the pad nets and on the resulting pad centres. The 3D bodies flip
   with the footprints. Keep NameOn and CommentOn FALSE.
2. Emit the copper with `emit_copper.py plan.json` under the Rev 2 guard. A dry run is in `work/emit_dryrun`: 4 vias,
   6 tracks, 3 nets, with remove guards for 17 tracks and 8 vias. Run it, then Repour All, then save, close and
   reopen.
3. `mark_microvias --expect` with the merged count: 1353 if hole C is applied alone.
4. Run DRC with Component Clearance and 3D bodies ticked; target 0. Then run the release body gate, fab_facts, and
   rebuild the release. The CPL now lists R80 and R82 on the Bottom.

## Residual risks

- **R81-1 VCC3V3 at 2.80 on the Top.** It is inside a 5 mm A/F hex's corner circle (2.887). Use a washer or nylon
  hardware with a metal hex.
- **X2 header housing at 2.540 on the Bottom.** At the Sullins housing tolerance it could be about 2.39. This is
  plastic and the same on every Feather; a Bottom-side fastener head larger than r 2.4 bears on the header.
- **X3-B at 2.516 on the Bottom** (mask opening at 2.476). It is a floating, no-net contact, so it is harmless if
  touched.
- **Repour detail.** Altium removes a 0.064 L2 neck near TV_G (about 0.009 mm²). No dead copper is predicted, but the
  real repour must be checked.
- **Pending application.** The microvia `--expect` count and the release must be redone once all four holes are
  merged. The CPL side changes for R80/R82, so PCBWay must place them on the Bottom.
