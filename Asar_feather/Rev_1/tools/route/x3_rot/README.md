# x3_rot: X3 microSD turned 180 degrees on the Bottom (Asar Feather Rev 1)

**Applied 2026-12-06.** The run order below was applied in Altium. The saved board is MD5
`296763a971ef03fac0e2caeac021bec1`, saved 2026-12-06 21:14:04, after a DRC at 9:13:08 PM with 0 violations and 0
waived (36 rules, Component Clearance on; `Rev_1/docs/drc_x3_rot.drc`). It has 1380 lasers (microvias), 316 buried
and 109 through vias, as planned. The post-apply proofs below all pass on `model_saved_296763a9.json` /
`comps_saved_296763a9.json`: compare_saved MATCH (848 pads, 4964 tracks, 1805 vias), the saved parts equal
`comps_after.json`, `checks.py` with no failure (`checks_model_saved_296763a9.json`) and the release body gate with
0 fail. The release built on it is `Rev_1/docs/release_2026-12-06.md`; the applied state is recorded in
`Rev_1/docs/x3_rotation.md`. The rest of this file is the plan as it stood before the apply.

Offline preparation, 2026-12-06; review findings F1-F4 handled the same evening (see "Review 2026-12-06"). Nothing
had been applied then: the board was still `8a6e6844` (gates.txt step 18).
Design record: `design_2026-12-04.json` (option 0, "plan D", owner go-ahead 2026-12-04). Rev 2 has its own folder and
plan; nothing here touches it.

## Verdict

The turn is ready to apply. Every offline gate passes (gates.txt), and the plan routes completely with 0 violations
and 0 open connections. Altium was still needed to apply it (done 2026-12-06; see the top).

**Why the change is needed.** On the DM3D-SF, the card opening and the contact tails are on the same side of the
part. At Altium Bottom rotation 90 that side faces into the board, so a card cannot be inserted. At rotation 270 the
mouth faces the east routed edge (x = 50.8) and the card withdraws towards +x.

**What it costs.**

- **SD lengths.** The SD lines get 11-20 mm longer. The longest is now 46.6 mm, or 0.32 ns.
  - The spread is 13.6 mm, about 94 ps.
  - The SD clock is 25 or 50 MHz at SLOW slew, with 2-6 ns setup/hold windows, so the bus stays electrically short.
  - Do not raise SD drive or slew in the XDC.
- **Card bypass.** The nearest VCC3V3 capacitor to the card's VDD pin goes from C3 at 1.69 mm to C11 (Top) at
  5.64 mm, reached through the L5 plane. Neither is the card's own: C3 is one of U3's (SDRAM) decoupling caps and C11
  is U4's (SPI flash). A Top site 2.08 mm from pin 4 exists; see "Card VDD bypass" for why it is not used.

The reversed contact order is solved without any crossing on a layer:

- **SD-CMD** stays on L3 from its cut end to a buried L3-L4 under its in-pad stack. This is the same 3-high stack the
  old CMD pad had. CMD gains no hop and comes out at 34.56 mm (design forecast 33.7). Its R35 pull-up branch is
  untouched.
- **The other five SD nets** run on L4:
  - DAT2 and DAT3 arrive at their in-pad stacks from the west, under CMD.
  - CLK, DAT0 and DAT1 wrap round the south end of the via column and come up the east channel.

The added hops are:

- one off-pad L4-L5 + L5-Bottom laser stack each for DAT2, CLK and DAT1, which start on the Bottom at their cut ends;
- one 1.0 mm L3 hop for DAT3 (two buried vias) over FLASH-D01.

## Inputs (md5)

| File | md5 | What it is |
|---|---|---|
| `Rev_1/Asar_feather.PrjPcb/asar_feather.PcbDoc` | 8a6e68443195326cb2e2740386b22199 | the saved board (read-only here) |
| `model_base.json` | 750dfde3e786e441788f7f5e0c54b796 | route_model of it, `= mount_fix/model_saved_8a6e6844.json`; KiCad re-read of a scratch copy reproduces it byte for byte (gates 0b) |
| `comps_base.json` | bd2a09b4d518e5e5a16167c5b05e7245 | comps_from_board of it, `= mount_fix/comps_saved_8a6e6844.json`; re-read identical |
| `design_2026-12-04.json` | 07c97207091de874d5d89a6ebf60c48e | the design record (targets, keep-outs, rip set, forecasts) |
| `parts.json` | 3bf2617b2321bf3e256a0dea248c908d | X3 / R80 FROM and TO pads (from the raw Altium pad records) |
| `keepouts.json` | 3cf98555c391cad55d7e330900d6ca2c | the two Hirose boxes and holes A-D |
| `comps_after.json` | 54beaaec2844960b13ca7a8efecdebbf | comps with X3 rot 270 and the re-derived X3 body_mech entry |
| `body_mech_x3_rot270.json` | 262dbb50b65b76a0f93787f1c6937bbc | that X3 entry alone (for `tools/body_mech.json` after the apply) |
| `model_parts.json` | f0de6c44ca70a13818f3c29213e1b537 | model_base with X3 / R80 (and R80's laser) at their TO places |
| `rip.json`, `fixed.json`, `route_cfg.json` | 3111ebd6..., 751fcb9f..., 702b0ebf... | make_inputs.py output |
| `plan_raw.json` | 5f62f0a101d24016e19895953922a6c7 | route_x3.py output (run 3, `work/route3.log`) |
| `plan.json` | 334b455892a3fd76ed2a2fa81aff91ee | build_plan.py (plan_prune, emit_copper format) |
| `model_placed.json` | a8da01d115c2df70e61fba380d118fd8 | model_parts - rip + plan: the board as it must read after the apply |

Tools: Rev_1/tools `router.py` 60fb7dbb, `emit_copper.py` a753d033, `plan_prune.py` ee6c393b, `mark_microvias.py`
a4bf07fb, `AsarRebuildConn.pas` bad7e79d. Gate set as mount_fix: Rev_2/tools route_check, hole_gate, pad_gate,
float_gate and led_port/newpad_gate, read-only.

## What changes

**Parts** (by X3PlaceR1):

- **X3** DM3D-SF, Bottom: rotation 90 -> 270; origin (43.79996, 11.40498) -> (44.07500, 11.45489). Placed by pad
  targets: pad 1 to (49.425, 8.255), pad 8 checked at (49.425, 15.955).
  - The contacts are at x 49.425 (copper 48.55..50.30, 0.50 mm inside the edge).
  - The ground tabs are G1 (49.300, 17.155), G2 (41.700, 17.405), G3 (41.050, 5.455) and G4 (49.300, 5.805).
  - The pegs are A (38.625, 5.855) and B (40.200, 17.080).
  - The body box moves (38.075, 5.430)-(49.525, 17.380) -> (38.350, 5.480)-(49.800, 17.430).
- **R80** R0402, Bottom, rotation 90: moves 0.10 mm south.
  - Pads go to (40.85, 3.15) and (40.85, 4.45).
  - Its in-pad VCC3V3 L5-Bottom laser moves (40.85, 3.25) -> (40.85, 3.15) with a Y modify, so it keeps its microvia
    marking.
  - The N$LD0B Bottom stub (40.075, 4.55)-(40.85, 4.55) stays as it is. Its end is now 0.10 mm north of the pad
    centre, well inside the 0.70 mm pad.

**Removed** (FeatherCopper_X3Rot_R1; 10 tracks, 12 vias, each key matching exactly one primitive of the file):

| Net | Object | Why |
|---|---|---|
| SD-CMD | Bottom stub (37.645, 12.62)-(37.75, 12.60); stack L5-B, L4-L5, L3-L4 (0.27) at (37.645, 12.62) | old pad 3 fan-out |
| SD-DAT2 | Bottom stub (37.675, 14.95)-(37.75, 14.875) | old pad 1 (its L4-L5/L5-B stack stays: DAT2 restarts on that land) |
| SD-DAT3 | L4 tail (37.90, 13.675)-(37.90, 14.775)-(37.95, 14.825)-(37.95, 15.075); lasers L5-B, L4-L5 at (37.90, 13.675) | old pad 2 |
| SD-DAT0 | lasers L5-B, L4-L5 at (37.825, 7.80) | old pad 7 (its L4 staircase stays) |
| VCC3V3 | L5-B laser (37.75, 11.025) | old pad 4 |
| GND | three 0.2 mm Bottom stubs to x 39.58 and their through vias (39.58, 5.875), (39.58, 8.85), (39.58, 16.415) | two clash with the new pegs A and B |
| CHAN-CLK | Bottom (39.45, 7.30)-(43.075, 3.425) | crosses the new G3 |
| FLASH-D00 | Bottom (40.15, 7.00)-(45.70, 12.525) | crosses Hirose's long no-trace area |
| ANALOG-IO1 | through via (39.575, 12.85) | its Bottom land is in the small no-trace area |

**Added** (91 tracks, 28 vias):

- **In-pad stacks** at x 48.80 (the west end of each contact): L4-L5 + L5-Bottom lasers (0.30/0.15) on pads 1, 2, 3,
  5, 7 and 8. Pad 3 (SD-CMD) also gets a buried L3-L4 (0.27/0.15) under its stack.
- **Pin 4** (VCC3V3): one L5-Bottom laser in the pad at (48.80, 11.555). The pin reaches the L5 pour directly.
- **ANALOG-IO1**: a Top-L2 and L2-L3 laser over a buried L3-L4 at the old through-via point. Its Top track and L4
  track stay, and nothing of the net remains on the Bottom.
- **Router vias**:
  - laser stacks L4-L5 + L5-B at (38.775, 14.90) for DAT2, (38.05, 9.95) for CLK and (37.775, 6.625) for DAT1;
  - buried L3-L4 at (38.15, 14.95) and (39.175, 14.95) for DAT3.
- **GND**:
  - through-via dog-bones off the pads: X3-6 to (48.275, 13.75), G2 to (41.70, 16.725) and G3 to (40.075, 5.45);
  - 0.2 mm Bottom extensions from the kept vias (45.575, 4.80) and (45.75, 16.72) into G4 and G1.
- **Tracks**:

  | Net | Layer | Length |
  |---|---|---|
  | SD-CMD | L3 | 12.18 mm |
  | SD-DAT2 | Bottom + L4 | 13.58 mm |
  | SD-DAT3 | L4 + L3 | 12.76 mm |
  | SD-CLK | Bottom + L4 | 16.54 mm |
  | SD-DAT0 | L4 | 18.54 mm |
  | SD-DAT1 | L4 | 20.45 mm |
  | CHAN-CLK | Bottom | 5.78 mm |
  | FLASH-D00 | Bottom (round the long area) | 10.05 mm |
  | GND | Bottom, 0.2 mm | 8.37 mm |

**Keep-outs** (X3KeepoutR1): two Bottom keep-out fills, Hirose's "no conductive traces" areas (catalogue p.9 note 3)
grown 0.05 mm:

- HIROSE_LONG: x 42.50..44.60, y 7.805..16.405;
- HIROSE_SMALL: x 38.30..40.40, y 10.855..13.455.

**Via counts** (mark_microvias classes):

- lasers 1366 -> 1380 (-7 +21);
- through vias 110 -> 109;
- buried / other 313 -> 316.

`mark_microvias --expect 1380`.

## Routing (route_x3.py on Rev_1/tools/router.py)

**Rules on top of the router's own** (clearance 0.09, width table, hole-to-hole 0.24):

- new copper at least 0.40 mm from the routed edge;
- no new outer copper inside r 2.50 of holes A-D;
- the two Hirose areas painted as Bottom keep-outs;
- SD nets at least 0.30 mm from ANALOG-IO0/1 on the same layer;
- no router via land within 0.0762 of an SMD pad on its outer side.

**Order of routing**:

1. FLASH-D00 on the Bottom. On L3 it would cut CMD's direct path; on L4 it would cut the wrapped fan-in.
2. CHAN-CLK on the Bottom.
3. SD-CMD on L3 only.
4. DAT2 and DAT3, with guide blocks keeping them off the east channel.
5. CLK, DAT0 and DAT1, with guide blocks keeping them off the west face of the column.
6. The three GND ties.

**Run history.**

- Run 2 (`work/route2.log`) had CMD wrap round the column on L4 as well: 37.77 mm, 4.1 mm over the forecast. That
  was rejected.
- Run 3 (`work/route3.log`, picture `work/route3.png`) is the plan.

## SD lengths (sd_len.py: U1 ball to X3 pad along routed copper; the R35 / pull-up branches are in "net copper")

| Net | Before | After | Change | Design forecast | Net copper after | Via objects before -> after |
|---|---|---|---|---|---|---|
| SD-CLK | 24.29 | 40.82 | +16.53 | 34.8 | 40.86 | 13 -> 17 |
| SD-CMD | 22.38 | 34.56 | +12.18 | 33.7 | 34.66 | 9 -> 9 |
| SD-DAT0 | 28.08 | 46.61 | +18.53 | 41.8 | 51.78 | 22 -> 22 |
| SD-DAT1 | 23.05 | 43.51 | +20.46 | 38.6 | 55.07 | 10 -> 14 |
| SD-DAT2 | 24.10 | 37.68 | +13.58 | 37.4 | 37.72 | 9 -> 13 |
| SD-DAT3 | 21.71 | 33.05 | +11.34 | 32.9 | 33.04 | 9 -> 11 |

**Spread** goes from 6.37 to 13.56 mm (about 94 ps at 6.9 ps/mm).

**Against plan D.** CLK, DAT0 and DAT1 are 4.9-6.0 mm longer than plan D's forecast because they wrap the column on
one layer instead of crossing. Plan D paid for its shorter lengths with up to 19 layer hops on DAT0. Here DAT0 gains
no via, which is the better trade at these edge rates.

## Card VDD bypass (report only; nothing changed)

**Pin 4 and its nearest capacitors.** X3-4 (VCC3V3) is at (49.425, 11.555) on the Bottom. The nearest VCC3V3
capacitor pads are:

| Pad | Side | Position | Distance from pin 4 |
|---|---|---|---|
| C11-2 | Top | (47.95, 17.00) | 5.64 mm |
| C3-2 | Bottom | (36.95, 12.08) | 12.49 mm (1.69 mm from the old pin 4) |
| C12-2 | Bottom | (36.63, 7.23) | 13.51 mm |

**Supply path.**

1. X3-4.
2. The in-pad L5-Bottom laser (48.80, 11.555).
3. The L5-VCC3V3 pour, 6.12 mm straight.
4. The VCC3V3 stack (46.75, 17.325), Top..L5.
5. 1.24 mm of Top copper to C11-2.

**Return path.**

1. C11-1 (GND).
2. The stack (49.25, 16.25), Top..L2, 0.75 mm away.
3. The L2-GND pour, 2.68 mm straight.
4. The through via (48.275, 13.75).
5. The X3-6 dog-bone, 1.15 mm.

**Can C3 move within 2.5 mm of pin 4? Geometrically yes, on the Top, with no other change. It is not recommended.**
(The first version of this README said no. That came from a test of whether a body box covers the pin-4 point,
which says nothing about the free area around it; the 2026-12-06 review caught it.) checks.py section B now searches
C3's own pads and body at every 0.025 mm grid point, rotations 0 and 90, on both sides, with the VCC3V3 pad within
2.5 mm of pin 4. It applies clearance 0.09, NO-PLUG, the Rules6 mask web, body gap 0.10 (no new body-gate warning),
0.40 to the routed edge, Level 1 and the Hirose areas, and then the in-pad plane vias the cap needs. Gate 13b
re-judges the best site with the project's own gates on scratch copies.

- **Bottom: no site.** All 53765 positions overlap the X3 body (card cavity and contact row).
- **Top: 660 positions fit as the board is.** X5's body blocks most of the circle (48149 positions), but the strip
  north of it is free: X5's body ends at y 12.7 and X5-MP2 at y 13.1. Another 1151 positions would need the X3-6 GND
  tie via moved; that gains nothing (best 2.09 mm against 2.08 mm).
- **The closest site:** C3 Top, rotation 90, centre (49.500, 14.280).
  - VCC3V3 pad (49.500, 13.630), 2.08 mm from pin 4; GND pad (49.500, 14.930).
  - It needs C3 flipped to the Top, a Top..L5 VCC3V3 column in the VCC pad at (49.800, 13.630) (Top-L2 and L2-L3
    lasers 0.30/0.15, buried L3-L4 0.27/0.15, L4-L5 laser 0.30/0.15: the board's existing column), a Top-L2 laser in
    the GND pad, and C3's two Bottom in-pad lasers removed. Nothing else moves.
  - Margins: other-net copper 0.180 (X5-MP2), body 1.08 from X5, 0.85 from the routed edge. On L4 the column clears
    the SD-DAT1 track (x 49.5) by 0.112, which is why it sits at the pad's east edge.
  - Mask web to X5-MP2: 0.110 with C3's own 0.02 rule. At the default 0.05 it would be 0.080, under the 0.10 sliver
    rule. Any other part there needs its own mask rule, or must sit at least 0.02 mm further north (not gated).
  - Gate 13b on the site: route_check 0 violations and 0 open at 0.09 and 0.0762; pad_gate PASS; body gate PASS
    (0 fail, the same 5 warnings); body_check on C3 0 findings.
  - Path: the column is 2.30 mm from the pin-4 laser along L5. C11 is reached by 6.12 mm of L5 plus 1.24 mm of Top
    copper.
- **Why it is not adopted:**
  - C3 is not the card's capacitor. On sheet 4 (asar_a7_3) it is the first of U3's seven SDRAM decoupling capacitors,
    C3-C9, drawn one per supply ball under the "U3 DECOUPLING" note. On the board it sits under U3, 2.17 mm from
    U3-E7 (VDD) and U3-E3 (VSS). It was 1.69 mm from the old pin 4 only by coincidence. Moving it would take a 100 nF
    away from the SDRAM.
  - A capacitor for the card at that site would be a new BOM line (an extra 0402), not a move of C3.
  - The electrical gain is small. The design record puts the whole 1.69 -> 5.64 mm change at about 0.4 nH, a few mV
    on a 100 mA / 10 ns step, and both paths are plane-fed. Hot-insert droop is a bulk-charge question: the card's
    inrush into its own input capacitance against the rail's bulk and the regulator. A 100 nF cannot carry that,
    wherever it sits.

**Recommendation.** Accept C11 through the planes, as the design's owner decision 8 does: no BOM change. At bring-up,
hot-insert a card while scoping VCC3V3 at C11 and at X3-4. If that droop resets anything on the 3V3 rail, add bulk
capacitance in the next revision. A local 100 nF for the card, if wanted then, goes on the Top site above as a new
part.

## Review 2026-12-06

An independent review of this preparation raised four findings. Each was checked against the files, and gates.sh
was re-run in full (gates.txt 2026-12-06 20:42, every gate PASS).

- **F1 (should fix): fixed.** The bypass note said C3 cannot sit within 2.5 mm of pin 4. That came from testing
  whether a body box covers the pin-4 point. The review was right: the Top strip north of X5-MP2 is free. checks.py
  section B now runs a real free-space search, and gate 13b cross-checks the result. The best site is 2.08 mm from
  pin 4, with no other change, so it is closer than the review's estimate (2.26 mm, which needed the X3-6 tie moved).
  The recommendation stands, for a stronger reason than the one first given: C3 is U3's SDRAM decoupling cap, not
  the card's. See "Card VDD bypass".
- **F2 (nit): fixed.**
  - (a) The SD-DAT1 laser to X3-A copper gap is 0.1302, not 0.1226; 0.0826 is the gap to the mask opening.
    checks.py M now prints both.
  - (b) No X3 copper is inside r 2.50 of holes C / D: the minimum is 2.5315. Only the mask openings reach 2.487,
    over bare laminate. checks.py K now prints the mask-opening distances as information.
- **F3 (nit): fixed.** Post-apply step 5 now runs `python -B release_body_gate.py` from `Rev_1/tools`, like the other
  steps.
- **F4 (nit): declined, not this preparation's files.**
  - The Rev 2 scripts `AsarX3Place_R2`, `FeatherCopper_X3Rot_R2` and `AsarX3Keepout_R2` (.pas / .PrjScr) are dated
    2026-12-06 20:09:54. They are written by Rev 2's own generator: `Rev_2/tools/route/x3_rot/emit_scripts.py`
    names them, and its gates.txt is 20:10. This folder's emit_scripts.py writes only the three `_R1` scripts, and
    gate 16 regenerates those byte-identically.
  - `Rev_2/Asar_feather.PrjPcb/asar_feather.PrjPcbStructure` is dated 2026-12-05 22:23, before this run. It is a
    side-file that Altium writes when it opens a project; nothing here opened Altium.
  - Nothing was reverted, because this task must not touch Rev 2.
  - Owner: keep that PrjPcbStructure out of the Rev 1 commit.
- **Unchanged by the review:** plan.json (334b4558), model_placed.json (a8da01d1), the six script files (md5s
  below) and every number of the plan. Only checks.py, gates.sh (step 13b added) and this README changed, plus the
  new work/c3_site.py and its scratch outputs.

## Constraints of the task, as measured (checks.py, gates.txt step 13)

**(a) SD vs ANALOG-IO0/1.**

- The closest new copper on a shared layer is 0.3369 mm: the SD-CLK stack land (38.05, 9.95) against the
  ANALOG-IO1 L4 track.
- No new L3/L4 parallel run (within 20 degrees and 0.30 mm).
- Already on the saved board and unchanged by the plan:
  - 20 same-layer pairs under 0.30, the closest 0.0869 at U1's fan-out (26.1, 6.4);
  - one 1.91 mm SD-DAT2 / ANALOG-IO0 L3/L4 parallel run.

**(b) Via lands to the routed edge.** Every new via land is at least 1.85 mm from it. All changed copper is at least
0.4999 mm from it, and that minimum is the X3 contact row itself.

**(c) SD-CMD.** 34.56 mm (+0.86 against 33.7). The R35 pull-up branch is unchanged: the net is one island, and no Top
copper of the net is touched.

**(d) Solder-mask webs.**

- R80-2 to X3-G3: copper 0.2549, mask web 0.1649 (expansions R80 0.05, X3 0.04).
- pad_gate passes on X3 and R80, with a minimum web of 0.1199. That is X3-G1 to X3-8, inside the footprint and
  unchanged.
- Rules6 keeps X3 at 0.04 and C3 at 0.02; no script touches the rules.

**(e) Level 1 keep-out (r 2.50; copper / body nominal / body maximum, after).**

| Hole | Bottom | Top |
|---|---|---|
| A | 2.9896 / 2.5400 / 2.5400 | 2.6002 / 3.0513 / 3.0003 |
| B | 2.7040 / 2.7258 / 2.7085 | 2.7450 / 2.6200 / 2.5450 |
| C | 2.5315 (X3-G4) / 2.5400 / 2.5400 | 2.8001 / 3.0315 / 3.0037 |
| D | 2.5318 (X3-G1) / 2.5400 / 2.5400 | 2.8151 / 2.6849 / 2.6154 |

All PASS. The full listing is in `keepout.txt`. These are copper and body distances. The X3-G4 / X3-G1 mask
openings reach 2.4874 / 2.4877 from holes C / D, but the ring between the opening edge and the copper is bare
laminate, with no copper inside r 2.50. checks.py prints this as information. The saved board already had X3-B's
opening at 2.4753 from hole C.

**(f) Hirose areas.** No Bottom copper or via land is inside either area.

- HIROSE_LONG: nearest 0.1119, the new FLASH-D00 track along its east side.
- HIROSE_SMALL: nearest 0.7010.
- X3's own pads are 0.60 and 2.90 mm away.

**(g) Rip set.** 10 tracks and 12 vias, each needed (see the Removed table). Two of the five old GND vias stay and
are extended.

**Other checks.**

- Exact clearance over the 136 changed objects: minimum 0.1059 (rule 0.0762), 0 violations.
- Holes: minimum 0.3059 (rule 0.24).
- NPTH: minimum 1.2815 (rule 0.25).
- Netlist identical (848 pads); 0 open connections; no new dangling end.
- No through via touching an SMD pad. The 8 in-pad lasers are X3 1-5, 7 and 8 plus the moved R80 one; each land is
  inside its pad.

## Gates (gates.txt; `sh gates.sh`, one python process at a time)

| Step | Check | Result |
|---|---|---|
| 0 | Input md5s | as above |
| 0b | KiCad re-read of a scratch copy | model and comps identical to model_base / comps_base |
| 0c | `work/raw_check.py` (olefile) | PASS: 10/10 track keys and 12/12 via keys match exactly one raw primitive; guard point (48.275, 13.75) free; X3 / R80 FROM records, pads and nets exact; R80 laser once at 3.25, none at 3.15; no Bottom fill, arc, region or polygon; no keep-out yet |
| 1 | build_parts.py and make_inputs.py re-run | outputs byte-identical |
| 2 | build_plan.py | PASS: every removal exactly once in model_base and model_parts by emit_copper's match |
| 3 | npth_gate, base and placed | PASS |
| 4 | route_check control (empty plan) | 0 violations, 0 open |
| 5 | route_check, plan on model_parts, at 0.09 and at 0.0762 | 0 violations, 0 open |
| 6 | hole_gate, base and placed | PASS |
| 7 | vip_check and vip_tight (NO-PLUG), plan and whole placed board | 0 violating through vias |
| 8 | pad_gate X3 R80, base control and placed | PASS (min web 0.1199) |
| 9 | newpad_gate X3 R80 (Top/Bottom swapped) | base min 0.0820 (the old place); placed PASS, min 0.1174 |
| 10 | float_gate | 0 floating groups |
| 11 | body_check | the same 5 findings as the saved board (U7/L3, X2 over C101/C102/C139), nothing new |
| 12 | release_body_gate verdict on the models | PASS, 0 fail, 5 warn, base and placed |
| 13 | checks.py | OWN CHECKS PASS (0 failures); section B now includes the C3 site search |
| 13b | work/c3_site.py, then route_check, pad_gate C3, relgate_plan and body_check on scratch copies (report only, not part of the plan) | the Top C3 site: 0 violations, 0 open at 0.09 and 0.0762; pad_gate PASS (web 0.110); BODY_GATE PASS, 0 fail, 5 warn; body_check C3 0 findings |
| 14 | sd_len.py | table above |
| 15 | `work/laser_count.py` | PASS: saved board 1366 = model_base 1366, none still regular; 1366 - 7 + 21 = 1380 = model_placed |
| 16 | emit_scripts.py re-run | the six script files are byte-identical |
| 17 | pas_check.py | PASS; the control run with 7 seeded defects FAILs with 10 findings |
| 18 | Board md5 | 8a6e6844, untouched |

## Scripts (Rev_1/tools; generated by `emit_scripts.py`, never hand-edited)

| File | md5 | Procedure |
|---|---|---|
| `AsarX3Place_R1.pas` / `.PrjScr` | 605efa18d9f1816cc83c025d4ae83a6f / 2f3e2207... | X3PlaceR1 |
| `FeatherCopper_X3Rot_R1.pas` / `.PrjScr` | 1298f454de40b7fa50e8bb3b492176cd / bdc4359c... | PlaceX3Rot_R1 |
| `AsarX3Keepout_R1.pas` / `.PrjScr` | aa2e7af71d8a78a0bd35371d25d28764 / d3cc6159... | X3KeepoutR1 |

**Common guard.** All three scripts share one guard:

- `TargetPath` builds `\Asar_feather\Rev_1\Asar_feather.PrjPcb\asar_feather.PcbDoc` with `Chr(92)`. There is no
  backslash byte in any of the files.
- `GuardBoard` requires that path in the focused document's `DM_FullPath` and in `Brd.FileName`.
- Each script refuses, changing nothing, on any mismatch.

**X3PlaceR1.**

- *Refuses unless:*
  - X3 is the DM3D-SF on the Bottom at rotation 90, origin within 0.002 of (43.80, 11.405);
  - X3 has exactly 14 pads and R80 exactly 2, every one at its FROM place within 0.002;
  - X3's one 3D body is at its FROM box (within 0.02);
  - R80's laser is found once at (40.85, 3.25) and none sits at 3.15.
- *Then* it turns and places both parts by pad targets and moves the laser.
- *Afterwards* it re-measures all 16 pads, both origins, the body box (the point reflection through the move, equal
  to comps_after's) and the laser. Any miss reads DO NOT SAVE.

**PlaceX3Rot_R1.**

- *Refuses unless* X3 and R80 are at their TO places (`X3Placed`).
- *Refuses* if the guard via already exists.
- *Refuses* unless the 10 track keys and the 12 via keys select exactly 10 and 12 objects.
- *Then* it removes them and adds the 28 vias and 91 tracks.

**X3KeepoutR1.**

- *Refuses unless:*
  - `X3Placed` holds;
  - none of the fills exists yet;
  - no Bottom copper comes within 0.0895 of either box. That covers tracks, arcs, fills, regions, Bottom or
    multi-layer pads, and vias reaching the Bottom. X3's own pads are exempt, because of the BoundingRectangle trap.
- *Then* it adds the two Bottom keep-out fills and counts them back.

## Altium run order (Rev 1 only; done 2026-12-06, see "Applied 2026-12-06" at the top)

1. **Back up.** Close every Asar document in Altium.
   - Copy `Rev_1/Asar_feather.PrjPcb/asar_feather.PcbDoc` to `Rev_1/backups/asar_feather.PcbDoc.pre-x3-rot` and
     check that its md5 is 8a6e6844.
   - Check that no `Rev_1/Asar_feather.PrjPcb/asar_feather.PcbDoc.pre-microvia` exists (mark_microvias refuses
     otherwise; today there is none).
2. **Place.** Open and focus the Rev 1 board. Run `Rev_1/tools/AsarX3Place_R1.PrjScr` / X3PlaceR1.
   - Expect "X3PlaceR1 OK: X3 turned to 270 and placed by pad targets, R80 and its laser 0.10 mm south; 16 pads,
     both origins, the X3 body box and the laser re-measured", with no "did not line up" note.
   - Anything else: close without saving.
3. **Copper.** Run `FeatherCopper_X3Rot_R1.PrjScr` / PlaceX3Rot_R1.
   - Expect "Moved 0 parts, removed 10 tracks and 12 vias, placed 28 vias and 91 tracks. Missing nets:" followed by
     no net name.
4. **Keep-out.** Run `AsarX3Keepout_R1.PrjScr` / X3KeepoutR1.
   - Expect "X3KeepoutR1 OK: 2 Bottom keep-out fills added (HIROSE_LONG + HIROSE_SMALL)".
   - In the Properties panel, check that the two fills' keep-out restrictions are all ticked (the default).
5. **Repour All** (L2_GND_FEATHER, L5_VCC3V3_FEATHER). This is mandatory: the old pours still cover the new in-pad
   lasers and GND vias, and still hold antipads for the removed vias.
6. **Rebuild connections.** Run `Rev_1/tools/AsarRebuildConn.pas` / RebuildConnections. Expect 0 connection objects.
7. **DRC** with Component Clearance and 3D bodies ticked. Expected before marking: only Hole Size flags on the new
   0.30/0.15 lasers (at most 21). Everything else 0.
8. **Save** and close the project.
9. **Mark the microvias.** From `Rev_1`, run `python tools/mark_microvias.py Asar_feather.PrjPcb/asar_feather.PcbDoc
   --expect 1380`.
   - Expect "marked 21 of 1380" (the moved R80 laser keeps its mark).
   - Then run the same command with `--verify` and expect "verified 1380".
   - Move the new `asar_feather.PcbDoc.pre-microvia` to `Rev_1/backups/asar_feather.PcbDoc.pre-microvia_<date>_x3-rot`.
10. **Re-check.** Reopen, run DRC and expect **0 violations, 0 warnings**. Save.

## Expected transient DRC hits

**Between steps 2 and 4.** Do not run DRC here. If you do, it shows the half-done state:

- shorts and clearance hits between the turned X3 pads and old copper:
  - the CHAN-CLK track across G3;
  - the GND vias (39.58, 5.875) and (39.58, 16.415) on pegs A and B;
- un-routed SD, VCC3V3 and GND pins;
- old SD stubs dangling at the old pad sites.

**Between steps 3 and 5.** The pours have not been repoured:

- L5-VCC3V3 still covers the six SD in-pad stacks and the new GND through vias;
- L2-GND still covers the ANALOG-IO1 Top-L2 and L2-L3 lasers.

So short-circuit and clearance hits on L2 and L5 are expected until Repour All. Removed vias leave harmless antipads.

**At step 7.** Only Hole Size flags on the 21 new lasers, which are still regular blind/buried vias until step 9. The
mount fix saw the same: "20 Hole Size flags, all on the new lasers".

**At step 10.** 0 / 0. Anything else is a real finding: stop and compare against this plan.

## Post-apply proofs

Run these from `Rev_1/tools`. `KP` is KiCad 10's python; `S` is the new board md5.

1. **Re-read.** Copy the saved board to `route/x3_rot/work/scratch/asar_feather.PcbDoc`. Then:
   - `ASAR_PCB=route/x3_rot/work/scratch/asar_feather.PcbDoc ASAR_MODEL=route/x3_rot/model_saved_S.json "$KP" route_model.py`
   - `ASAR_PCB=route/x3_rot/work/scratch/asar_feather.PcbDoc "$KP" comps_from_board.py route/x3_rot/comps_saved_S.json route/x3_rot/comps_after.json`
     (this takes the mech table, including the re-derived X3 entry, from comps_after).
   - Then remove the scratch copy, as `gates.sh` does with its own. The 2026-12-06 run left it in place; on
     2026-12-07 it was moved to `backups/asar_feather.PcbDoc.x3-rot-scratch_296763a9` (byte-identical to the saved
     board, SHA-256 checked), and `.gitignore` now ignores `tools/route/**/*.PcbDoc`, as Rev 2's does.
2. **Compare the copper.** Run `python -B route/npth_fix/compare_saved.py route/x3_rot/model_saved_S.json
   route/x3_rot/model_placed.json`. Expect MATCH: pads 848, tracks 4964, vias 1805.
3. **Compare the parts.** `comps_saved_S.json` must equal `comps_after.json` (185 parts; X3 BOTTOM 270).
4. **Own checks on the saved board.** Run `python -B route/x3_rot/checks.py model_saved_S.json comps_saved_S.json`.
   - Expect OWN CHECKS PASS: the Level 1 check at holes A-D on both sides, the Hirose areas, the SD lengths and the
     via counts (laser 1380).
   - It writes `keepout_model_saved_S.txt` and `checks_model_saved_S.json`.
5. **Body gate.** Replace the X3 entry of `Rev_1/tools/body_mech.json` with the X3 entry of
   `body_mech_x3_rot270.json`: pad_ext, bodies, offs and off re-derived for rotation 270, rot 270. The current entry
   describes rotation 90.
   - Then, still from `Rev_1/tools`, run `python -B release_body_gate.py`. It finds the board and its own folders from
    its file location.
   - Expect BODY_GATE PASS with 0 fail and the same 5 warnings (U7/L3, X2 over C101/C102/C139).
6. **Keep the record.** Keep the DRC report and record the results here.

## Residual risks and follow-ups

- **Card bypass at 5.64 mm.** Do the hot-insert brown-out check at bring-up (see above). The Top site 2.08 mm from
  pin 4 is kept on record for a new part, if ever needed. C3 itself stays with the SDRAM.
- **Level 1 margins at C and D.** X3-G4 and X3-G1 copper sits 2.5315 / 2.5318 from holes C / D, so it is outside
  r 2.50.
  - Only their mask openings (X3's 0.04 expansion) reach 2.4874 / 2.4877. That 0.013 mm ring inside r 2.50 is bare
    laminate, not copper.
  - Round hardware of 5.0 mm or less touches no copper, as before.
- **Under the X3 shell.** These objects sit under the X3 body, outside Hirose's two areas, all tented:
  - the GND through via (48.275, 13.75);
  - the FLASH-D00 Bottom track (x 44.75-45.70, y 7.0-12.5);
  - the router's three off-pad laser stacks.

  The DM3D-SF shell is grounded.
- **X3 contacts 0.50 mm from the right edge.** No tab, rail, mouse-bite or V-cut on that edge. This goes into the
  panel text at release.
- **Off-45 segments.** The plan adds 25 any-angle segments:
  - 9 jogs of 0.03-0.09 mm onto the in-pad stack centres;
  - 16 straight any-angle runs, the longest SD-DAT3 L4 (43.90, 11.575)-(48.80, 9.355), SD-CLK L4 (38.05, 9.95)-(41.575,
    8.025) and SD-DAT2 L4 (45.35, 9.80)-(48.80, 8.255).

  The saved board already has 1169 of 4883 tracks off 45 (model_base), so this is the board's existing router style.
  Any-angle copper is fabricable and electrically neutral; it is a looks-only clean-up item.
- **Tented via land next to X3-A.** The SD-DAT1 L5-Bottom laser land at (37.775, 6.625) is near X3-A, the no-net
  Bottom solder tab (1.55 x 1.0 mm). The land is tented.
  - Copper gap to X3-A: 0.1302 (checks.py M; newpad_gate gives the same 0.1302).
  - Gap from the land to the X3-A mask opening: 0.0826. The nearest point is a corner of the opening, so the copper
    gap is not the mask gap plus 0.04.
  - That 0.083 mm mask dam is above a ±0.05 mask registration. The worst case is a sliver of the via land wetting
    into the X3-A fillet: an SD-DAT1 stub on a no-net tab, with no short.
  - Accept it, or ask PCBWay for their mask registration in the EQ.
- **Baseline SD/ANALOG proximity at U1.** 20 pairs under 0.30, and the 1.91 mm DAT2/IO0 L3/L4 run. Both are
  unchanged and outside this change.
- **Release follow-ups (not done here; docs come later).**
  - Write `docs/x3_rotation.md`.
  - Port the Fab B mating gate with its DM3D-SF entry.
  - Update the packagers:
    - EXPECTED_MICROVIA_TOTAL 1380, through 109, buried 316;
    - via-in-pad census: X3 7 pads plus the CMD 3-high stack;
    - the CPL row for X3 per the design record;
    - the R80 guards;
    - the X3 sentence in the assembly notes;
    - the reflow-limit note.
  - Update `tools/body_mech.json` (step 5 above).
  - Withdraw the 2026-12-02 Rev 1 packages.

## Files

| File | Role |
|---|---|
| `build_parts.py` | Writes parts.json, keepouts.json, comps_after.json, model_parts.json and body_mech_x3_rot270.json from the raw PcbDoc records |
| `make_inputs.py` | Writes rip.json (minimal rip, each key matched exactly once), fixed.json (in-pad stacks, pin-4 laser, ANALOG-IO1 stack, GND extensions) and route_cfg.json (routing steps) |
| `route_x3.py` | Router run, writing plan_raw.json and model_ripped.json (about 15 min; not re-run by gates.sh) |
| `build_plan.py` | plan_prune, then plan.json and model_placed.json with the removal-key asserts |
| `emit_scripts.py` | The three Altium scripts; runs emit_copper.py for the copper one |
| `pas_check.py` | Static DelphiScript check against the proven corpus, plus the content checks |
| `checks.py` | Own checks; writes keepout.txt and checks.json (a post-apply mode takes a saved-board model) |
| `sd_len.py` | SD routed lengths |
| `gates.sh` | Writes gates.txt |
| `work/` | raw_check.py, laser_count.py, rawlib.py, relgate_plan.py, sideswap.py, c3_site.py (gate 13b scratch models), render.py (pictures), survey.py, raw_x3.py, route logs and route3.png |
