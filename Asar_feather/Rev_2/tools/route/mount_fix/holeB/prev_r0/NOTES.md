# Hole B (2.54, 20.32) Level 1 fix: Asar Feather Rev 2

2026-12-02. This is a plan only: the board, schematics and library are untouched. The start point is the saved board
`asar_feather.PcbDoc` (md5 9909beed237b728ac3dc660937cf36c7) and `../model_base.json` (md5 df27fef9…, identical to
`body_gate/model.json`).

## Verdict

The fix is ready. It clears the r 2.50 keep-out on both sides, at nominal and at maximum body tolerance:

| side | outer copper min r (before → after) | body min r, nominal / max (before → after) |
|---|---|---|
| Top | 1.919 → **2.745** | 1.910 / 1.835 → **2.620 / 2.545** |
| Bottom | 1.521 → **2.704** | 1.791 / 1.625 → **2.726 / 2.709** |

Before the fix, four things sat inside the washer footprint:
- U10's body and pads, with its VCC3V3 stack, on the Top;
- a 10 uF 0603 (C168), at pad r 1.52, the most flex-crack-prone part in the corner;
- two GND through vias;
- the PWR_FB3 feedback loop, a ~100 kohm node that runs the 3V3 buck-boost, routed at r 2.51 on the Bottom.

After the fix:
- The nearest Top copper is U10-5 (GND) at r 2.745.
- The nearest Bottom copper is C164's pad at r 2.704. C164 is the 10 pF 0201 that stays, as the task allows.
- Only the Top body at maximum tolerance falls under the preferred 2.60 (U10, at 2.545). It still clears 2.50.

The full listing is in `keepout.txt`.

## What moved

All positions are pad-extent centres in board mm, y up. `parts.json` lists every pad's target, and those targets are
authoritative.

| ref | side | from | to | why |
|---|---|---|---|---|
| U10 (93LC46B, TDFN-8 2x3) | Top | (5.45, 19.00) rot 0 | (3.60, 16.70) rot 90 | See below. |
| C168 (10 uF 0603, Buck1 output) | Bottom | (4.125, 18.31) rot 0 | (2.35, 15.95) rot 0 | Now tangential at pad r 3.88 (was 1.52). It sits west of the X1-MH1 tab line and as far out as the corner allows. |
| C161 (1 uF 0402, CLPROG) | Bottom | (3.35, 17.05) rot 0 | (2.65, 17.10) rot 0 | Moved 0.7 mm west to open the x 4.30 channel for FB1. Its old GND through via (3.325, 16.6) lands under U10's new EP. Still tangential, pad r 2.78 (was 2.82). The 0402 is the less flex-sensitive part, so it takes the inner slot. |

Why U10 goes to (3.60, 16.70) rot 90: this is the strip between the hole and the micro-B shell.
- The body is r 2.62 nominal and 2.545 max from the hole centre.
- The body is 0.27 nominal from the X1-MP1 tab and 0.52 from the X1 body.
- The pads are 1.725 from the west edge.

The other sites were rejected:
- The study's west site at rot 90 puts the pin-1 tick inside the 0.254 silk clearance of the MP1 opening, and its pads
  sit too close to the edge.
- Rot 270 crosses the EE fan-out.
- (3.40, 15.75) r90 overlaps the X1 body and MP1.
- No rot 0 site clears MP1 and the hole together.
- The east strip toward X4 is only 1.8 mm wide.

Silk (`silk.json`):
- The free Top legend "X1" moves from (2.25, 17.35) to (5.00, 14.00), beside MP1. Its old spot is under U10's new body.
- U10's pin-1 tick is a footprint primitive, so it follows the part: (4.15, 17.35)-(4.15, 17.55) becomes
  (5.25, 15.40)-(5.05, 15.40).
- The designators and comments of U10, C168 and C161 stay hidden, as they are now.

## Copper (`plan.json`, emit_copper format)

The plan removes 35 tracks and 18 vias and adds 21 tracks and 17 vias. Every removed object exists exactly once in
`model_base.json`; `build.py` asserts this.

Via count changes:

| via kind | removed | added | net change |
|---|---|---|---|
| laser | 13 | 14 | **+1** |
| through | 4 | 2 | **−2** |
| buried | 1 | 1 | **0** |

Every new via is a type the board already uses. The laser types placed in pads already sit in pads elsewhere on the
board: 159 of the 0.25/0.10 Top-L2 and 127 of the 0.30/0.15 Top-L2.

**U10 fan-out.**
- **Removed:** the 13 old vias, 3 lasers in each of 4 EE stacks plus the 4-via VCC3V3 stack and the GND Top-L2 laser, and the 4 Top and 3 L3 stubs.
- **EE pins:** pads 1-4 each get a stacked 0.25/0.10 Top-L2 + L2-L3. This is the type of the old EE-DATA-DO stack. The stacks are staggered in x (4.85 / 5.25) so their L2 antipads stay apart.
- **L3 hook-ups:** four short 0.0762 tracks join the existing EE runs.
- **Pad 8 (VCC3V3):** the same 4-level stack as before (0.30/0.15 Top-L2, L2-L3, 0.27/0.15 L3-L4, 0.30/0.15 L4-L5) to the L5 plane.
- **Pad 5 (GND):** a 0.30/0.15 Top-L2 laser to L2.
- No through via fits between the pad rows and the EP, so all through vias went west.

**VU.**
- **Removed:** the through via (4.25, 16.275) and the west Top trunk to (8.05, 16.925).
- **New path:** C149-2 now feeds U8-1's existing VU through via (8.36, 15.17) entirely on the Bottom: 0.40 north on x 3.95 to y 15.2, then 0.30 east.
- **Result:** the path is about 5.8 mm with one via fewer, against about 6.5 mm before.

**C168.**
- **Removed:** its GND through vias and Bottom stubs, and the old FB1 stub.
- **GND:** a new 0.35/0.20 through via at (0.60, 15.95) with a 0.30 stub.
- **FB1:** a 0.0762 Bottom run, the only width the net uses, from C168-2 east to x 4.30, north up the channel between C161 and R103, then into L9-2 from below.

**C161.**
- **Removed:** its GND through via, its GND L5-Bot laser and the L5 GND link.
- **GND:** a new through via at (1.20, 17.10) with a 0.30 stub.
- **C161-2:** joins the existing CLPROG stack (3.925, 16.675) with a 0.0762 Bottom stub. The L4 CLPROG route is unchanged.

**PWR_FB3.**
- **Removed:** the 12-segment masked Bottom loop at r 2.51.
- **Added:** a 0.30/0.15 L5-Bot + L4-L5 stack at (6.65, 21.60) beside R115-2, a 0.0762 Bottom stub into R115-2, and a 0.0762 L4 run to C164-1's existing FB3 stack (5.45, 19.15).
- **Constraint:** the VC3 L4 track walls off any other L4 join, so the run must enter at that stack. It passes the VC3 stack at 0.112.

## Electrical reasoning

- **FB3 is the most important change.**
  - **Before:** a ~100 kohm divider node (R115 324k / R116) ran as a 3-mil Bottom loop just outside the hole edge. A washer, nut or debris touching it would have shifted or killed VCC3V3 regulation, and the loop formed an antenna on the board's outer edge.
  - **Now:** it runs on L4 between L3 and the L5 VCC3V3 plane, with no switching net on L3 within 0.2 mm above it.
  - **Length:** 15.73 → 15.33 mm, with 2 extra lasers.
  - **Reference plane:** its plane is VCC3V3, not GND. For a feedback node of that very rail, this adds roughly 0.07 pF of parallel capacitance to R115, which is negligible next to the 10 pF C164 and 330 pF C165 network.
  - **Switch-node spacing:** the nearest switch copper on any shared layer is unchanged at 0.53 to PWR_SWAB3, on the part of the route next to U8 that stays.
- **C168 and Buck1.**
  - PWR_FB1 is both Buck1's output node and its FB pin. Buck1 is LTC3556's unloaded sequencing slot.
  - The cap now hangs about 6.4 mm from L9-2 on 3 mil, which adds about 6 nH and 40-70 mohm. That works as extra ESR, a zero near 230 kHz, which is benign for the internally compensated buck at no load.
  - FB1 now clears PWR_SW1 copper by 0.39 (was 0.29).
  - The bigger win is reliability: a 10 uF 0603 at pad r 1.52 from a screw is a classic flex-crack site, and a cracked output MLCC shorts a regulator output to GND.
  - **If Buck1 ever carries load,** widen FB1 to at least 0.2 mm and put the cap back beside L9-2.
- **C161 and CLPROG.** CLPROG is a DC current-monitor node, so a 0.7 mm move and a 0.4 mm stub are irrelevant. Its GND return is now a through via to the L2 plane.
- **VU.**
  - **Load:** the input-limit worst case is about 549 mA. A 0.30 mm outer track (1 oz plus plating) carries more than 1 A at a 10 °C rise.
  - **Resistance:** the path is about 9 mohm, the same as the old path including its via.
  - **Bulk cap:** C149 is now slightly closer to U8-1.
- **U10.**
  - The Microwire EEPROM's bus is clocked at a few MHz at most, so the ±1 mm EE length changes do not matter.
  - The VCC and GND paths are the same via types to the same planes.
  - The 0.30 lands overhang the 0.25 pads by 0.025 per side in y, centred. The old stack overhung by 0.125, off-centre.
  - As before, U10 has no dedicated bypass cap. This is pre-existing and unchanged.

## Gates (full output in `gates.txt`, reproducible with `sh gates.sh > gates.txt 2>&1`)

| gate | result |
|---|---|
| inputs md5 | board 9909beed, model_base = body_gate/model.json df27fef9 |
| npth_gate (all copper, all layers, ≥ 0.25 from every NPTH edge) | PASS (base control PASS) |
| route_check plan on model_parts, 0.0762, edge 0.30 | PASS: 0 violations, 0 open connections |
| hole_gate on model_placed (removals applied) | PASS: 0 pairs (base control PASS) |
| vip_check / vip_tight (no through via in a pad) | PASS / PASS |
| pad_gate U10 C168 C161 (mask web ≥ 0.10, copper ≥ 0.0762) | PASS: 19 pairs ≤ 0.3, 0 failing; min web 0.100 (C168/C161 rows) |
| newpad_gate U10 (Top) | PASS: min 0.225 |
| float_gate | PASS: 0 floating groups |
| body_check placed vs base | Same 5 findings as the base, all pre-existing: U7/L3 body_pad −0.000 and max −0.075; X2 headers vs C101, C102, C139 at 0.040 |
| body_check `--refs U10,C168,C161,C164,C148` | 0 findings |
| body_check `--refs U10 --gap 0.25` | 0 findings |
| own checks (`checks.py`) | PASS. See the breakdown after this table. |
| Informational: all four hole plans merged | 0 opens (VU edited by A and B is still connected); no object removed twice; hole_gate and npth_gate PASS. The one flag, `width VU L3-SIG 0.25`, is hole A's track (its documented width-override item), not this plan. |

`checks.py` covers:
- **Keep-out:** the r 2.50 limit is met on both sides, as in the table at the top.
- **Inner copper:** the nearest inner copper to the hole edge is ≥ 1.33 mm against the 0.25 required. The L2 and L5 pour pullbacks are unchanged.
- **Edge distances:** U10's pads are 1.725 from the edge and its body 2.100 nominal / 2.025 max from the outline.
- **Bodies to connector tabs:** U10 to MP1 is 0.270 nominal and C168 to MH1 is 0.315, against ≥ 0.25.
- **Silk:**
  - The X1 legend is 0.275 from the MP1 opening and the tick 0.300 from U10-1.
  - Silk-to-silk is ≥ 0.450, and no silk sits on a body.
  - The Bottom openings are ≥ 3.2 from any Bottom silk.
- **Vias:** every new via is an existing type.
- **Track widths:** every new width is at or above the rule and already used by its net.
- **Feedback vs switch nodes:** listed above.

Gate notes:
- **hole_gate:** it does not honour `remove_vias`. Run on model_parts it flags the four removed EE vias against the new
  stacks, which is a false FAIL. It is therefore run on `model_placed.json` with an empty plan.
- **route_check:** it has no NPTH rule; `npth_gate.py` covers that.
- **newpad_gate:** it judges Top only. route_check, pad_gate and `checks.py` cover the Bottom parts.
- **release_body_gate:** it reads the saved PcbDoc, so it can only run after the edit is applied. body_check on the
  placed model is its equivalent here.

## Touched region (all layers)

The box covers old and new pads with their mask, old and new bodies at maximum tolerance, the silk, and every removed
and added track and via:

**x 0.425 to 8.510, y 13.625 to 21.913 mm**

It is 6.4 mm from hole A's region (y ≤ 7.26) and about 29 mm from holes C and D (x ≥ 37.75).

## Residual risks and apply notes

1. **Tolerance stack at the X1 tabs.** U10's maximum-tolerance body is 0.195 from the X1-MP1 tab (0.270 nominal), and
   C168's is 0.190 from X1-MH1 (0.315 nominal). Both pass ≥ 0.25 at nominal, the body_check convention; neither
   overlaps at maximum.
2. **Hardware shape matters.** The keep-out is a circle of r 2.50. A hex nut or hex standoff of 5.0 mm across flats
   reaches r 2.89 at its corners. That would land on:
   - C164's pads and body (r 2.70 / 2.73, Bottom). A metal corner bridging PWR_VC3 and PWR_FB3 would wreck 3V3
     regulation.
   - C161's pads (r 2.78).
   - U10's body (r 2.62) and pad 5 (r 2.745, Top).

   Specify round washers or standoffs of ≤ 5.0 mm OD on both sides, or nylon hardware. C164 stays because moving it is
   not free (it is packed into the U8 compensation network).
3. **C148 (10 uF 0603, VU bulk) stays radial,** with pad 1 at r 2.985 and its body outside r 2.9. Making it tangential
   is not cheap: L9-2, the board edge and L1/U8 block it. A flexible-termination part is the industry-standard
   mitigation, and a cheap BOM-only change. Reconsider in a later re-layout.
4. **C168's 6.4 mm, 3 mil feed** is acceptable only while Buck1 stays unloaded (see Electrical reasoning).
5. **Via-in-pad lasers in U10's pads** need filled and capped microvias. This process is already used in about 290
   pads on this board, so the fab note is unchanged. The via mix changes (laser +1, through −2), so re-run
   mark_microvias / fab_facts and rebuild the fab and assembly release after applying.
6. **Apply steps:**
   - Move and rotate U10, C168 and C161 so their pads land on the `parts.json` targets. U10's rotation is about its
     pad-extent centre, which is the EP centre.
   - Apply `plan.json` with emit_copper.
   - Move the free "X1" text.
   - Then run Altium DRC with Component Clearance, `release_body_gate.py`, and the release scripts.
   - Re-check the U10 tick and the "X1" legend against the saved board with the silk rules.
7. **Pre-existing findings,** not caused by this plan: the U7/L3 body-pad contact and the X2 header vs C101, C102,
   C139 at 0.040.
8. **Rev 1** was not assessed. Apply the same design there only after its own model passes these gates.

## Files

- `build.py` writes:
  - `model_parts.json`: base plus the part moves
  - `plan.json`
  - `model_placed.json`: parts plus the plan
  - `parts.json`: pad targets plus origins
  - `comps_after.json`: U10 rot 90
  - `silk.json`
- `gates.sh` writes `gates.txt`. It also runs `checks.py`, which writes `keepout.txt`.
- `work/` holds working files:
  - region dump and plots: `dump.py`, `plot.py`, `plot1.py`; `base_*.png` and `after_top.png` / `after_bot.png`
  - overlay decode: `silk_dump.py`, `silk_base.json`
  - `empty_plan.json`, used by hole_gate
  - `merge_check.py` and the `merged_*.json` it writes, for the informational four-hole merge
