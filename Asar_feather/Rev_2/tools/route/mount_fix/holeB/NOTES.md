# Hole B (2.54, 20.32) Level 1 fix: Asar Feather Rev 2 and Rev 1 (round 2)

2026-12-02. This was written as a plan, before any board was touched. **Status: APPLIED to Rev 2 on 2026-12-02**
through the merged four-hole delta in `../` (board `9909beed` -> `d341acbe`, saved 14:59:41; see `../README.md` and
`docs/mounting_holes.md`). Rev 1 is not applied. The FB3 wording below was corrected after the release review, and
the hardware rule in `docs/mounting_holes.md` supersedes residual 2.

- Rev 2 starts from `asar_feather.PcbDoc` (md5 9909beed) and `../model_base.json` (md5 df27fef9).
- Rev 1 starts from `Rev_1/.../asar_feather.PcbDoc` (md5 f1c7daee) and `Rev_1/tools/route/mount_fix/model_base.json`
  (md5 71963043).
- Round 1 failed adversarial verification (`verify/verify_out.txt`). Its files are kept in `prev_r0/`.

## Verdict

**Ready, for both revisions.** The round-1 blocking defect is fixed, all the should-fix items are done or recorded,
and every gate passes on both revisions. That includes the verifier's own scripts and three new checks that close the
blind spot that let round 1 through.

**The edit is identical in Rev 1 and Rev 2.** `plan.json`, `parts.json` and `silk.json` are byte-identical between
the revisions, and every removal exists exactly once in each base. Rev 1 has its own gate run and its own placed
model in `rev1/`.

Keep-out result, the same on both revisions (r is measured from the hole centre):

| side | outer copper min r (before → after) | body min r, nominal / max (before → after) |
|---|---|---|
| Top | 1.919 → **2.745** (U10-5) | 1.910 / 1.835 → **2.620 / 2.545** (U10) |
| Bottom | 1.521 → **2.704** (C164-2, stays) | 1.791 / 1.625 → **2.726 / 2.709** (C164) |

Nothing on either outer layer is inside r 2.50.
- The bulk MLCCs are tangential:
  - C168 (10 µF 0603) has its pads at r ≥ 3.88.
  - C161 (1 µF 0402) has its pads at r ≥ 2.727.
- The only FB3 copper on an outer layer near the hole is C164-1's pad, at r 2.838.

## Round 2: what the verifier found, and what changed

### Blocking

**Dangling VU stub on Top: FIXED.**
- The stub was the Top VU track (7.315,16.835)-(7.922,17.932) w0.40. It was a T on the removed west trunk, and left
  alone it is a 1.25 mm net antenna. The board's NetAntennae rule is enabled with tolerance 0.
- It is now in `plan['remove']`.
- The VU through via at (7.922,17.932) keeps three Top tracks and its L4 link.
- Dangling ends: 0 on base, 0 after, by both my scan and the verifier's `v3_conn.py`.
- **Blind spot closed.** `checks.py` section A now scans every track end against all copper of its net on its layer.
  The control run on round 1 (`work/control_round1`, md5 3b99e9ed, identical to round 1's placed model) catches this
  exact stub.

### Should-fix

**C161/C168 mask webs had 40 nm of margin: FIXED.**
- C161 moved 0.05 north to (2.65, 17.15), and its GND via followed to (1.20, 17.15).
- All four webs are now 0.150 against the 0.100 sliver rule.
- The worst web on a moved pad is the same-net C168-1/X1-MH1 at 0.115.
- C161 stays outside the keep-out: pads at r 2.727, body at r 2.920 nominal / 2.845 max.

**VU pinch beside U7: FIXED, better than the verifier suggested.**
- VU now runs at 0.25 only through the 0.50 gap between U7-3/EN via and R103-1, with 0.125 a side.
- At x 5.65 it jogs 45 degrees north to y 15.55, then runs at 0.30 into U8-1's existing VU node (8.30, 15.60).
- New VU copper is now **0.450** from U7-4 (VCC1V0, the FPGA core); round 1 had 0.100.
- The neighbours at 0.125 are EN and CLPROG, which are VIN-tolerant pins.
- A 0.25 width is in the VU Width rule and is already used by VU on the Bottom.
- The new `checks.py` F check enforces ≥ 0.20 between new VU copper and VCC1V0, and fails on round 1.

**Panel note: DONE AS A PATCH.**
- I may not edit `fabrication/`, so `fab_notes_panel_rev2.diff` and `fab_notes_panel_rev1.diff` hold the exact
  insertion. It is five lines appended after the C11 sentence in the PANEL paragraph:

  > no tab or rail on the left edge from y 7.3 mm to the corner at y 20.3 mm

- It is a pure insertion, so it composes with hole D's edits of the C11 text.
- The FAB notes file is CRLF; keep it CRLF.

**Connector tabs at maximum body tolerance: RECORDED.**
- U10 to X1-MP1 is 0.270 nominal / 0.195 max.
- C168 to X1-MH1 is 0.315 nominal / 0.190 max.
- Both pass ≥ 0.25 at nominal, which is the body_check convention, and neither overlaps at maximum.
- The Altium 3D-body clearances are U10-X1 0.52 and C161-C168 0.55, against the 10 mil rule.
- See residual 1.

**Buck1 output cap now far from L9: RECORDED AS A LAYOUT CONSTRAINT.** See Electrical.

**Release paperwork: LISTED IN THE APPLY STEPS.**
- VIA_IN_PAD changes:
  - C161 loses both rows: the GND L5-Bot laser (2.925,16.9) and the CLPROG L5-Bot laser (3.925,16.675). The latter
    is now beside the pad.
  - U10 goes from 5 rows (pads 2, 3, 4, 5, 8) to 6 rows (pads 1-4 at 0.10/0.25, pads 5 and 8 at 0.15/0.30, all
    Top-L2).
  - Net change: −1 row.
- Via counts: through −2, laser +1, buried 0.
- Repour L2 and L5, because UnpouredPolygon is enabled. The repour must cover:
  - L2: the four EE antipads and the VCC3V3 stack's antipad.
  - L5: the two new GND through-via antipads and the FB3 laser antipad.

**Rev 1 transfer: DONE.** `build.py --rev1` writes to `rev1/`, and Rev 1 has its own full gate run (see Gates).

### Nits

**C161 tombstoning: FIXED.**
- Both C161's and C168's GND stubs are necked to 0.20, a width GND already uses on the Bottom.
- Each stub runs from its through via to inside the pad.
- The other pads have 3 mil stubs. The mismatch is now a 0.20 versus 0.076 neck feeding a 0.7 mm or 1.0 mm pad edge,
  which is ordinary for 0402/0603 reflow.

**FB3 laser land 0.10 from R115-2: FIXED.**
- The L5-Bot + L4-L5 stack moved to (6.55, 21.625).
- Land to R115-2 copper is now 0.20, and the tented web between the land and R115-2's opening is 0.15 (was 0.05).
- The stub into R115-2 is orthogonal.

**Off-45 segments: FIXED.**
- The EE-CS L3 hook-up is now 45 + 0 degrees.
- The plan adds 0 off-45 segments and removes 14, against the board's RoutingCorners 45-Degree style. `checks.py`
  enforces this.

## What moved (`parts.json`, pad centres in board mm, y up; the pad targets are authoritative)

The from-centres equal the Altium component origins, which are the pad-extent centres: U10 (214.567, 748.032) mil,
C168 (162.397, 720.866) mil and C161 (131.889, 671.260) mil. `build.py` asserts this.

| ref | side | from | to | why |
|---|---|---|---|---|
| U10 (93LC46B, TDFN-8 2x3) | Top | (5.45, 19.00) rot 0 | (3.60, 16.70) rot 90 | In the strip between the hole and the micro-B shell. |
| C168 (10 µF 0603, Buck1 output) | Bottom | (4.125, 18.31) rot 0 | (2.35, 15.95) rot 0 | Tangential; pad r 3.88 (was 1.52). |
| C161 (1 µF 0402, CLPROG) | Bottom | (3.35, 17.05) rot 0 | **(2.65, 17.15)** rot 0 | Tangential; pad r 2.727. Moved 0.05 north of round 1 for the mask webs. |

**U10 at (3.60, 16.70) rot 90:**
- Body at r 2.620 nominal / 2.545 max.
- Pads 1.725 from the west edge (requirement ≥ 0.50).
- Body 0.270 nominal from X1-MP1 and 0.520 from the X1 body (requirement ≥ 0.25).
- It cannot move north: the body at maximum tolerance would cross r 2.50. Moving east does not help, because MP1 is
  directly below it.

**Rejected sites, unchanged from round 1:**
- (2.20, 16.55) rot 90: the body is 0.12 from MP1 and the pads are 0.325 from the edge.
- (3.40, 15.75) rot 90, from x4_jst_entry.md: overlaps the X1 body and MP1.
- Rot 270: crosses the EE fan-out.
- No rot 0 site clears MP1 and the hole together.
- The east strip toward X4 is only 1.8 mm wide.

U10 has no dedicated bypass cap, as before. This is pre-existing.

**Silk (`silk.json`):**
- The free Top legend "X1" moves from (2.25, 17.35) to (5.00, 14.00). It is 0.275 from the MP1 opening and 0.450
  from the U10 tick.
- U10's pin-1 tick is a footprint primitive and follows the part to (5.25, 15.40)-(5.05, 15.40). It is 0.300 from the
  U10-1 opening.
- The designators and comments of U10, C168 and C161 stay hidden. There are no NameOn/CommentOn changes.
- Rev 1's silk in the region is identical to Rev 2's (`work/silk_base_r1.json`, decoded from the Rev 1 PcbDoc).

## Copper (`plan.json`, emit_copper format)

The plan removes 36 tracks and 18 vias and adds 25 tracks and 17 vias. Every removal exists exactly once in each base
model; `build.py` asserts this, and the verifier's `load_after` re-matches it against both decoded PcbDocs.

Every new via is a type already on the board:

| kind | removed | added | net change |
|---|---|---|---|
| laser | 13 | 14 | +1 |
| through | 4 | 2 | −2 |
| buried | 1 | 1 | 0 |

**U10.**
- **Removed:** 13 old lasers, plus 4 Top and 3 L3 EE stubs.
- **EE pins:** pads 1-4 each get a stacked 0.25/0.10 Top-L2 + L2-L3. This is the type of the old EE-DATA-DO stack, and
  159 of them already sit in pads. The stacks are staggered in x (4.85 / 5.25) so their L2 antipads stay apart.
- **Pad 8 (VCC3V3):** the old 4-level stack to the L5 plane.
- **Pad 5 (GND):** a 0.30/0.15 Top-L2 laser.
- **L3 hook-ups:** 4 short 0.0762 tracks join the existing EE runs.

**VU.**
- **Removed:** the through via (4.25, 16.275), the west Top trunk to (8.05, 16.925) and its T stub.
- **New path, on the Bottom:**
  - 0.40 from C149-2 (3.95, 13.825) up to y 15.2;
  - 0.25 east to (5.65, 15.2), then 45 degrees to (6.0, 15.55);
  - 0.30 east to (8.25, 15.55), then 45 degrees into (8.30, 15.60). That point is the junction of the existing 0.40
    tracks to U8-1 and to the VU through via (8.36, 15.17).
- C149-2 to U8-1 centreline: 9.54 → 5.82 mm, with one via fewer.

**C168.**
- **Removed:** its two GND through vias and stubs, and the old FB1 stub.
- **GND:** a through via at (0.60, 15.95) with a 0.20 stub.
- **FB1:** a 0.0762 Bottom run, the only width the net uses. It goes up the x 4.30 channel between C161 and R103 and
  over to L9-2.

**C161.**
- **Removed:** the old GND through via, the GND L5-Bot laser and the L5 GND link.
- **GND:** a through via at (1.20, 17.15) with a 0.20 stub.
- **C161-2:** joins the existing CLPROG L5-Bot stack (3.925, 16.675) through (3.50,16.90)-(3.70,16.70)-(3.925,16.70).
  The L4 CLPROG route is unchanged.

**PWR_FB3.**
- **Removed:** the 12-segment masked Bottom loop at r 2.51.
- **Added:**
  - an L5-Bot + L4-L5 0.30/0.15 stack at (6.55, 21.625);
  - a 0.0762 Bottom stub into R115-2;
  - an L4 run (6.55,21.625)-(5.15,20.225)-(5.15,19.45)-(5.45,19.15) to C164-1's existing FB3 stack.
- The VC3 L4 track walls off any other L4 entry. The run passes the VC3 stack at 0.112 and a GND through via at
  0.112.

## Electrical

**PWR_FB3** is the most important change. It is the ~100 kΩ divider node of the 3V3 buck-boost (R115 324k / R116).
- **Before:** a 3 mil Bottom loop at r 2.51 from the screw centre, inside the washer's reach. A washer, or a metal
  burr, would have dragged VCC3V3 regulation or killed it.
- **Now:** a 3.18 mm, 3 mil run on L4. It is an embedded microstrip over the L5 VCC3V3 pour, not a stripline:
  - Its reference is L5 VCC3V3, 0.071 mm away through the 1080 prepreg. L5 is the regulated rail itself, the node
    FB3 senses, and an AC ground.
  - On its other side are the 1.065 mm core and the L3 signal layer (no L3 copper within 0.3 of the run). The L2
    ground is about 1.2 mm away and is not its reference. (Corrected 2026-12-02 after the release review; this line
    first said "stripline under the L2 ground".)
  - The run adds about 0.1-0.3 pF from FB3 to VCC3V3. That is in parallel with R115 (324k) and the Type III
    feed-forward branch R118 121k + C166 33 pF, under 1 % of C166, so the compensation is unchanged.
- **Lengths:** R115-2 to C164-1 is 3.99 → 4.08 mm. Total FB3 track is 15.73 → 15.41 mm, with 2 more lasers.
- **Switch-node spacing:** the nearest switch copper on any shared layer is unchanged at 0.53 to PWR_SWAB3 (Bottom,
  on the part next to U8 that stays). The new laser land is 2.23 from L1-1.

**PWR_FB1 / C168 (layout constraint).**
- PWR_FB1 is Buck1's output and FB pin. Its only pads are C168-2, L9-2 and U8-6, so Buck1 is the LTC3556's unloaded
  sequencing slot.
- C168 now hangs 5.30 mm of 3 mil centreline from L9-2 (was 0.65). That adds ~6 nH and 40-70 mΩ, which acts as a
  benign ESR zero for an unloaded, internally compensated buck.
- FB1 to PWR_SW1 improves from 0.29 to 0.39.
- **CONSTRAINT: if Buck1 is ever loaded, put its output cap back beside L9-2 and widen FB1 to ≥ 0.2 mm.**
- The bigger win is reliability. A 10 µF 0603 at pad r 1.52 from a screw is a classic flex-crack site, and a cracked
  output MLCC shorts the regulator output.

**VU.**
- The input-limit worst case is ~549 mA.
- Even if all of it ran through the 1.7 mm, 0.25 mm neck, that is ~3 mΩ and under 2 mV, with a single-digit °C rise.
  The rest of the path is 0.30 / 0.40.

**CLPROG** is a DC current-monitor node. The 0.7 mm move and the 3 mil stub are irrelevant to it.

**U10 / Microwire bus.** The bus runs at a few MHz at most, so the ±1 mm EE length changes do not matter. VCC and GND
reach the same planes through the same via types.

## Gates

Full output is in `gates.txt`, reproducible with `sh gates.sh > gates.txt 2>&1`. The verifier-script output is in
`gates_verify.txt` (Rev 2) and `rev1/gates_verify_r1.txt` (Rev 1). Each row below gives Rev 2, then Rev 1 where it
differs.

| gate | result |
|---|---|
| inputs md5 | Rev 2: board 9909beed, base df27fef9 = body_gate/model.json. Rev 1: board f1c7daee, base 71963043 = body_gate/model.json. |
| plan / parts / silk Rev 1 vs Rev 2 | identical |
| npth_gate (all copper, ≥ 0.25 from every NPTH edge) | PASS / PASS. Base control PASS. |
| route_check (plan on model_parts, 0.0762) | PASS / PASS: 0 violations, 0 open connections |
| hole_gate (placed, 0.24 = Rules6 HoleToHole 9.45 mil) | PASS / PASS |
| vip_check / vip_tight (no through via in a pad) | PASS / PASS |
| pad_gate U10 C168 C161 (each board's Rules6) | PASS / PASS: 0 failing. Min web 0.115 (same-net), C168/C161 webs 0.150. |
| newpad_gate U10 | PASS / PASS: min 0.225 |
| float_gate | PASS / PASS: 0 floating groups |
| body_check placed (all) | The base's 5 findings and no others (U7/L3 body-pad −0.000 / max −0.075; X2 vs C101, C102, C139 at 0.040). Rev 1 is the same. |
| body_check moved and neighbouring parts, and U10 at gap 0.25 | 0 / 0 findings |
| own `checks.py` (K I E T S V F + new A P H) | PASS / PASS. Details after this table. |
| CONTROL: `checks.py` on round 1 | FAIL as expected: the VU antenna, VU 0.100 from VCC1V0, and 4 off-45 tracks |
| verifier scripts `verify/v1…v8` (Rev 2) | v1: models reproduced, PROBLEMS none. v2: nothing inside r 2.50, 0 clearance fails. v3: 0 antennae, every net one island, no floating copper. v4: min web 0.115. v6: mech match, body keep-out clear. v8: pad→net map unchanged. |
| verifier scripts, Rev 1 copies (`rev1/verify_r1/`, Rev 1 PcbDoc decoded independently) | Same results. Antennae are base 1 / after 1: the one is pre-existing, see below. |
| INFORMATIONAL: all four hole plans merged (Rev 2) | 0 opens, no object removed twice, hole_gate and npth_gate PASS. The one route_check flag, `width VU L3-SIG 0.25`, is hole A's track (its own documented width item), not this plan. |

The new own-check sections:
- **A, dangling ends:** base 0, after 0. Rev 1 is base 1, after 1, with nothing new.
- **P, moved pads vs all other-net copper on every layer they are on:** min 0.120 (C168-2 vs VU). This covers
  newpad_gate's Top-only prefilter.
- **H, new via holes vs PTH and NPTH drills:** min 0.663 (vs X1-MH1). This covers hole_gate's PTH blind spot.
- **H, new via lands vs other-net mask openings:** min 0.150.
- **F, new VU copper to VCC1V0:** 0.450.
- **V, off-45 segments:** 0 added.

**Pre-existing Rev 1 finding, not caused by this plan and far from hole B.**
- Rev 1's base has one dangling end: D6, Top, (29.45, 17.0122)-(29.45, 18.025). Its end overshoots the T with the
  (29.125, 17.075) track by 0.06 mm.
- Rev 2 does not have it.
- Look at it in Altium's NetAntennae report before the next Rev 1 release.

**Gate notes.**
- `hole_gate` ignores `remove_vias`, so it runs on `model_placed.json` with an empty plan.
- `release_body_gate` reads the saved PcbDoc, so it can only run after the edit is applied.
- Re-running the verifier scripts regenerates their scratch outputs (`verify/my_placed.json`,
  `verify/same_net_touch.json`). They now describe round 2; `verify/verify_out.txt` remains the round-1 record.

## Apply steps, for each revision separately; the edit itself is identical

1. **Parts.** Move U10, C168 and C161 so their pads land on the `parts.json` targets.
   - U10 rotates 90 degrees about its origin, which is the EP centre.
   - Copy the API names from AsarC11Place.pas and include its guards.
2. **Copper.** Apply `plan.json` with emit_copper.
   - **emit_copper writes a Rev_1 guard: change it to Rev_2 for the Rev 2 script.**
   - Keep the stub removal (7.315,16.835)-(7.922,17.932); it is the round-1 blocker.
3. **Silk.** Move the free "X1" text from (2.25, 17.35) to (5.00, 14.00).
4. **Pours.** Repour L2-GND and L5-VCC3V3, because UnpouredPolygon is enabled.
5. **Altium DRC.** Run it with NetAntennae, UnpouredPolygon, ComponentClearance and the silk rules on, and expect 0.
   Then run `release_body_gate.py`.
6. **Release paperwork.**
   - Regenerate `Asar_Feather_VIA_IN_PAD.csv` (−1 row; see Round 2).
   - Run mark_microvias and fab_facts: through −2, laser +1.
   - Apply `fab_notes_panel_rev2.diff` / `fab_notes_panel_rev1.diff`, keeping the file CRLF.
   - Rebuild the fab and assembly packages.

## Residual risks

1. **Tolerance stack at the X1 tabs.**
   - U10's maximum-tolerance body is 0.195 from the X1-MP1 tab (0.270 nominal).
   - C168's is 0.190 from X1-MH1 (0.315 nominal).
   - Both pass at nominal, and neither overlaps at maximum. There is no closer site that also clears the keep-out.
2. **Hardware shape.** The keep-out is a circle of r 2.50. A 5.0 mm across-flats hex reaches r 2.89 at its corners,
   which would land on:
   - C164's pads and body (r 2.70 / 2.73, Bottom), where a metal corner bridging PWR_VC3 to PWR_FB3 would upset 3V3
     regulation;
   - C161's pads (r 2.73);
   - U10's body (r 2.62, Top).

   Specify round washers or standoffs of ≤ 5.0 mm OD, and no hex standoffs or nuts of any material: a nylon hex
   corner still bears on U10, C164 and C161 (superseded by the hardware rule in `docs/mounting_holes.md`; this line
   first said "or nylon hardware"). C164 stays: moving it is not free, because it
   is packed into the U8 compensation network.
3. **C148 (10 µF 0603, VU bulk) stays radial.**
   - Its pad-1 corner is at r 2.985 and its body at r 3.585 nominal / 3.460 max.
   - A tangential (rot 90) 0603 needs 2.8 mm of height between L9-2 (top 19.96) and the top edge (22.86). It also
     collides with the R115/R117/C165 cluster.
   - Mitigation: a soft-termination (flex-term) 10 µF 0603 is a BOM-only change. Reconsider at the next re-layout.
4. **Buck1 constraint.** The 5.3 mm, 3 mil C168 feed is acceptable only while Buck1 stays unloaded.
5. **Via-in-pad lasers in U10's pads** need fill and cap. The process is already used in ~290 pads on this board.
6. **Panel.** C168 and C161 are perpendicular to the left edge at 0.95 / 1.65 mm. The panel note must reach PCBWay
   (apply step 6); otherwise a break-off tab there brings the flex-crack risk back.
7. **Pre-existing, not caused by this plan:**
   - the U7/L3 body-pad contact;
   - X2 vs C101, C102, C139 at 0.040;
   - Rev 1's D6 antenna.

## Touched region (all layers, both revisions)

The box covers old and new pads with their mask, bodies at maximum tolerance, the silk, and every removed or added
track and via:

**x 0.425 to 8.450, y 13.625 to 21.913 mm**

It is ~6.4 mm from hole A's region and about 29 mm from holes C and D. The four plans share no removed object.

## Files

**Build and plan outputs.**
- `build.py`. Run `python build.py` for Rev 2, or `python build.py --rev1` to write into `rev1/`. It writes:
  - `model_parts.json`, `plan.json`, `model_placed.json`;
  - `parts.json`, `silk.json`, `comps_after.json` (U10 rot 90).

**Gates and checks.**
- `gates.sh` writes `gates.txt`, `gates_verify.txt` and `rev1/gates_verify_r1.txt`.
- `checks.py` takes `--rev1`, and `HOLEB_DIR=<dir>` for control runs. It writes `keepout.txt` and `rev1/keepout.txt`,
  which are identical.
- `rev1/verify_r1/` holds the verifier's scripts with their paths pointed at the Rev 1 board and model. Their logic is
  unchanged.
- `work/control_round1/` holds `make.py`, which rebuilds round 1's placed model for the control run.

**Patches and history.**
- `fab_notes_panel_rev2.diff` and `fab_notes_panel_rev1.diff` are the PANEL note insertions.
- `prev_r0/` holds round 1's files.

**Scratch and decode files in `work/`.**
- `work/silk_dump.py`: `SILK_PCB=<board>` selects the board.
- `work/silk_base.json` and `work/silk_base_r1.json`: the decoded silk.
- `empty_plan.json`, `merge_check.py`, and the region dumps and plots.
