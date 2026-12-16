# Asar Feather: what sits under the mounting-hole fasteners (study, 2026-12-02)

Owner, 2026-12-02: "on asar, i see a trace and a pad touching the mounting hole area. I'm concerned" (hole C Top:
N$LD0G and R80/R82; hole B Bottom: C168-1).

**Verdict.** The concern is justified, at all four holes, not only the two in the screenshots. The board meets
PCBWay's drilling limits: 0.25 mm from the NPTH wall to tracks and pads, 0.40 mm to pours, DRC 0. Nothing on it is a
fastener keepout. At holes A, B and C every standard M2.5 or #2-56 head or spacer lands on a component body or bare
copper, so it cannot seat flat. With metal hardware it contacts VCC3V3 at C and GND at B. Rev 1 (`f1c7daee`) and
Rev 2 (`9909beed`) are identical within 4 mm of every hole.

Method:
- Workflow `wf_a0b21323-ae7` ran a per-hole measurement and fix design, web research and a circuit-consequence
  pass, then an adversarial check.
- Measurements were decoded from the saved PcbDocs and cross-checked against `picture_dump.json`,
  `body_gate/model.json` and the release Gerbers.
- The verifier re-measured 28 distances independently: all agree to 0.0005 mm.
- Distances are measured from the hole centre to the nearest point of the copper or body. The hole is 2.50 mm, so the
  wall is at 1.25 mm.

## Geometry the Feather format fixes

| Item | Distance from hole centre |
|---|---|
| Board corner arc, centred on every hole | 2.54 mm; any fastener over 5.08 mm in diameter overhangs the board |
| X2 header housing on the Bottom, holes A, C, D (headers fitted housing-down) | 2.54 mm nominal, 2.39 mm at the length tolerance |
| Nearest X2 header pad | A: 2.99 (X2-1 RST#); C and D: 3.17 (X2-16, X2-28); B: none within 13 mm |
| L2-GND / L5-VCC3V3 pour edge | 1.65 mm |

So the largest bearing face any Feather takes is about 5.0 mm in diameter (4.7 mm on the Bottom at A, C and D once
the headers are fitted, for the housing at its length tolerance): an M2.5 pan head (ISO 7045, 5.0 mm), a
cheese head (ISO 1207 / 14580, 4.5 mm), an ISO 7092 washer (5.0 mm) or a 5 mm round spacer. A 5 mm A/F hex standoff
or nut reaches 2.89 mm at its corners, and an ISO 7089 washer reaches 3.0 mm.

Adafruit's own Feathers keep their parts about 2.3-2.5 mm from the centre. Feather RP2040 examples: an LED pad at 2.50,
R2 at 2.35, a trace at 2.06. Asar's nearest parts are 0.6-0.9 mm closer than that.

## What was there before the fix (Rev 1 = Rev 2 at 9909beed; Rev 2 is now fixed, see "Applied 2026-12-02")

| Hole | Side | Nearest bare copper | Nearest body | Under a 5.0 mm head / spacer (r 2.5) |
|---|---|---|---|---|
| A (2.54, 2.54) | Top | LD3-A PWR_PGOODALL 1.74 | LD3 LED 2.19 (0.65 tall) | LD3 body; LD3-A; LD4-A (LD4_A) 2.20 |
| A | Bottom | none within 2.99 | X2 housing 2.54 | clear |
| B (2.54, 20.32) | Top | U10-8 VCC3V3 via-in-pad 1.99, pad 2.04 | U10 TDFN 1.91 (0.8 tall) | U10 body; U10-8 VCC3V3; U10-EP 2.31 |
| B | Bottom | C168-1 GND 1.52 (0.27 from the wall) | C168 10 uF 0603 1.79 (1.05 tall) | C168 body, both pads (PWR_FB1 2.42); masked PWR_FB3 tracks at 2.51 |
| C (48.26, 2.54) | Top | R82-1 / R80-1 VCC3V3 1.69-1.73; masked N$LD0G track 1.53 | R80 0402 1.93 | R80 and R82 bodies; VCC3V3 and N$LD0B pads |
| C | Bottom | X3-B (no net) 2.52 | X2 housing 2.54 | clear |
| D (48.26, 20.32) | Top | C11-2 VCC3V3 2.37 | U4 WSON corner 2.42 (0.8 tall) | U4 corner; C11-2 edge |
| D | Bottom | X3-G3 GND 2.62 | X2 housing 2.54 | clear |

## What can go wrong (from the netlist and `docs/ltc3556.md`)

- **Metal plate or chassis joining the fasteners:** VCC3V3 at C Top is a certain contact, through R80's termination
  at 1.93. GND at B Bottom is too, through C168's end cap at 1.79. Together they short VCC3V3 hard to GND. The
  buck-boost then sits in its 2-3 A current limit, which is at or above its 2.5 A absolute maximum, and the board is
  dead while it lasts.
- **C168 crushed or flex-cracked:** this is Buck1's output cap, and Buck1 is the unloaded sequencing slot. Buck1
  never reaches power good. If the sequencer waits on it, as the design assumes, VCC1V8 and VCC3V3 never start. The
  board stays dead until C168 is replaced.
- **FB3 link (destructive, needs a chain of events):** the bottom loop at r 2.51 is the only copper from R115 to U8's
  FB3 pin. Abrading it to a GND fastener opens the buck-boost feedback. VCC3V3 then runs toward VIN, which is over the
  3.6 V absolute maximum of the FPGA HR banks, and over-volts the FT2232H, SDRAM, flash and card.
- **Parts crushed:**
  - U10 crushed: the FT2232H falls back to its default descriptors.
  - U4's corner chipped: no boot from flash (JTAG still works).
  - LD3 / LD4 crushed: the indicators are lost.
- **Washers above 3.0 mm** also reach X2-1 (RST# / PROGRAM_B) at A, and the header I/O at C and D.
- **Do not drill the holes out.** At 3.4 mm the drill cuts the L2 / L5 pours, and a metal screw then shorts GND to
  VCC3V3.

## Fix designed (Level 1: no body and no bare copper inside r 2.5 on either side): study record, superseded

**Superseded: the fix was applied on 2026-12-02 (board `d341acbe`), with some sites changed from this table.** See
"Applied 2026-12-02 (Rev 2)" below for what is on the board. This section and the next are kept as the study's record.

| Hole | Change | Effort | Electrical effect |
|---|---|---|---|
| A | LD3 -> (6.39, 3.03, 0); LD4 -> (6.03, 4.33, 0); R136 -> (2.28, 5.85, 180) with its VCC3V3 stack at (2.58, 5.85); 7 via records moved; cathode dots moved | easy | none (DC indicator nets) |
| B | U10 to a Top site south of the hole; C168 -> (2.80, 17.10, 0), tangential to the hole; C161 -> (2.65, 15.95, 0); GND vias consolidated; VU via moved; FB3 bottom loop -> L4 through a laser stack at (6.65, 21.6) | moderate | negligible: Buck1 is unloaded, and the EEPROM bus is slow |
| C | R80 -> Bottom (40.95, 3.95, 90); R82 -> Bottom (38.40, 3.95, 0); the 10 mm N$LD0G/N$LD0B edge runs and two 4-high VIP stacks deleted; 2 tented through vias added. No schematic or BOM change, CPL only | moderate | neutral or better (shorter LED nets) |
| D | C11 kept tangential at (48.95, 16.60, 180) with a new GND dog-bone; U4 0.40 mm west to (43.90, 15.60), with the FLASH-D02, X3-G3 GND and CCLK vias moved (corner 2.42 -> 2.60). The C11 move alone is easy and removes the 3V3 exposure, but leaves U4's corner at 2.42 | moderate (easy for C11 alone) | negligible |

Caveats from the adversarial check, to settle in the Altium plan:
- **Hole B, U10 site:** the proposed site (2.20, 16.55, 90) is 0.12 mm from X1-MP1, the USB shell tab, and its pads
  are 0.325 mm from the west edge. Find a better site; `x4_jst_entry.md`'s (3.40, 15.75) r90 needs re-checking against
  today's copper.
- **Hole B, C164:** C164 (FB3/VC3, 0201) stays at 2.70-2.84, clear of a 5.0 mm round face but inside a hex corner.
- **Hole B, C148:** C148 (VU, 10 uF) stays radial at about 3 mm.
- **Hole D, C11:** do not use the radial C11 sites (48.00 / 48.40, 16.30, 90). They aim C11's long axis at the hole.
- **Rev 1:** it carries 1369 lasers against Rev 2's 1357, so the `mark_microvias --expect` counts differ.
- **Gates:** run DRC, the body gate (with comps.json regenerated for U10's rotation), the microvia marking and the
  release rebuild on both revisions.

## Hardware rule proposed by the study: superseded

**Superseded by "Hardware rule (all four holes)" at the end of this file.** Do not use this list: it allows hex
hardware of other materials, and a 5.0 mm Bottom face at holes A, C and D, both of which the applied rule forbids.

- M2.5 screws with a head of 5.0 mm or less (ISO 7045 pan, ISO 1207, ISO 14580).
- Round spacers of 5.0 mm OD or less; nylon preferred.
- Washers ISO 7092 (5.0 mm) only, not ISO 7089 (6.0 mm).
- No metal hex standoffs or nuts at C or D: after the fix their corners still reach VCC3V3 at 2.76-2.80 (R81-1,
  U4-8).
- Never drill the holes out.

## Applied 2026-12-02 (Rev 2)

Rev 2 as applied 2026-12-02 (board `d341acbe`). X3 was turned on 2026-12-06 and replaced on 2026-12-16; for Rev 3 see
"Rev 3 (2026-12-16)" below.

The Level 1 fix is on the Rev 2 board: `9909beed` -> `d341acbe`, saved 2026-12-02 14:59:41. The delta was built and
gated in `tools/route/mount_fix/` (see its README) and applied in Altium with its three scripts (`AsarMountPlace`,
`FeatherCopper_MountFix`, `AsarMountSilk`), followed by a repour, a connection rebuild and the microvia marking. It
was released the same day (`docs/release_2026-12-02.md`). Rev 1 is not covered here.

Result: no outer copper and no body of a part PCBWay fits lies inside r 2.50 mm of any of the four holes, on either
side, at nominal or maximum body tolerance. The exception is the X2 header housings, which the customer fits on the
Bottom: at holes A, C and D they sit at r 2.54 nominal and 2.39 at the header length tolerance (residual risk 1).

### Per hole: what was applied, and where it differs from the study

**Hole A (2.54, 2.54).**
- LD3, LD4 and LD5 moved +0.86 mm in x as one column, to (6.39, 3.03), (6.39, 4.33) and (6.39, 6.76), rot 0. Rows
  and pitch are kept, the cathode dots moved with the parts (x 8.165), and the DONE label is now centred on LD5.
  The study moved only LD3, to (6.39, 3.03), and LD4, to (6.03, 4.33). Moving all three keeps the LEDs in one
  straight column.
- R136 to (2.28, 5.85, 180), with the VCC3V3 Top-to-L5 stack moved from (1.875, 5.10) into the R136-1 pad at
  (2.58, 5.85). As in the study.
- The PWR_PGOODALL, PWR_CHRG and GND lasers moved with, or into, the LED pads. The VU through via moved from
  (7.65, 4.825) to (8.15, 5.05), out from under the new LD4-K pad.
- 13 tracks and 11 vias removed, 10 tracks and 11 vias added. Laser, through and buried counts unchanged.

**Hole B (2.54, 20.32).**
- U10 to (3.60, 16.70, 90), in the strip between the hole and the micro-B shell. Its pads 1-4 carry 0.10 mm lasers
  and pads 5 and 8 carry 0.15 mm lasers, all Top-L2. The study's site (2.20, 16.55, 90) was rejected: it was 0.12 mm
  from X1-MP1 and its pads were 0.325 mm from the edge. The alternative (3.40, 15.75, 90) overlaps the X1 body.
- C168 to (2.35, 15.95, 0) and C161 to (2.65, 17.15, 0). Both are tangential to the hole and perpendicular to the
  left edge, 0.95 and 1.65 mm inside it. The study had C168 at (2.80, 17.10) and C161 at (2.65, 15.95). The two
  swapped rows, and C161 went 0.05 mm north so that the four C161/C168 mask webs are 0.150 mm.
- GND: through vias (2.465, 18.00), (3.325, 16.60) and (4.10, 17.785) removed, and (0.60, 15.95) and (1.20, 17.15)
  added. VU: the through via (4.25, 16.275) and the Top VU trunk removed (see the residual risks).
- PWR_FB3: the masked Bottom loop at r 2.51 is replaced by an L5-Bottom + L4-L5 stack at (6.55, 21.625) and a
  3.18 mm, 3 mil run on L4 to C164-1. The study had the stack at (6.65, 21.6). The L4 run is an embedded microstrip
  referenced to the L5 VCC3V3 pour, which lies 0.071 mm away through the 1080 prepreg. Its other side is the
  1.065 mm core and the L3 signal layer; the L2 ground is about 1.2 mm away and is not its reference. That is
  benign: the run adds about 0.1-0.3 pF from FB3 to VCC3V3, its own regulated rail, in parallel with R115 (324k) and
  the Type III feed-forward branch R118 + C166 (33 pF), so under 1 % of C166.
- The free silk text X1 moved from (2.25, 17.35) to (5.00, 14.00).
- 36 tracks and 18 vias removed, 25 tracks and 17 vias added. Lasers +1, through vias -2.

**Hole C (48.26, 2.54).**
- R80 to the Bottom at (40.85, 3.90, 90) and R82 to the Bottom at (38.40, 3.95, 0). Each VCC3V3 pad carries an
  L5-Bottom laser. The study had R80 at (40.95, 3.95, 90).
- The Top N$LD0G and N$LD0B edge runs are removed, along with the two VCC3V3 four-via in-pad stacks at (48.05, 4.69)
  and (49.20, 4.125). Tented through vias were added for N$LD0G at (39.75, 3.95) and N$LD0B at (40.075, 4.55).
- CPL change only, no BOM or schematic change.
- 17 tracks and 8 vias removed, 6 tracks and 4 vias added. Lasers -4, through vias +2, buried vias -2.

**Hole D (48.26, 20.32).**
- U4 moved 0.55 mm west to (43.75, 15.60). The study had 0.40 mm, to (43.90, 15.60); 0.55 puts the body corner at
  2.685 nominal and 2.615 maximum, against the study's 2.60.
- C11 to (48.60, 17.00, 180), still tangential, with its GND dog-bone moved south. The study had (48.95, 16.60).
- FLASH-D02 through via moved from (40.695, 14.75) to (40.335, 14.331) and the X3-G3 GND through via from
  (46.275, 16.75) to (45.75, 16.72). The FPGA-CCLK laser pair and runs were re-laid around the moved exposed pad.
- 16 tracks and 5 vias removed, 11 tracks and 5 vias added. Counts unchanged.

**Totals:**
- 82 tracks and 42 vias removed, 52 tracks and 37 vias added (tracks 4763 -> 4733, vias 1781 -> 1776).
- Lasers 1357 -> 1354, through vias 109 -> 109, buried vias 315 -> 313.
- The pad-to-net map is unchanged.

### Keepout before and after

Distances in mm from the hole centre, as outer copper / body nominal / body maximum.

| Hole | Side | Before | After |
|---|---|---|---|
| A | Top | 1.740 / 2.192 / 2.140 | **2.600 / 3.051 / 3.000** (LD3-A, LD3) |
| A | Bottom | 2.990 / 2.540 / 2.540 | unchanged (X2-1; X2 housing) |
| B | Top | 1.919 / 1.910 / 1.835 | **2.745 / 2.620 / 2.545** (U10-5, U10) |
| B | Bottom | 1.521 / 1.791 / 1.625 | **2.704 / 2.726 / 2.709** (C164-2, C164) |
| C | Top | 1.532 / 1.934 / 1.905 | **2.800 / 3.032 / 3.004** (VCC3V3 via, R81) |
| C | Bottom | 2.516 / 2.540 / 2.540 | unchanged (X3-B, no net; X2 housing) |
| D | Top | 2.183 / 2.419 / 2.353 | **2.815 / 2.685 / 2.615** (U4-8, U4) |
| D | Bottom | 2.620 / 2.540 / 2.540 | unchanged (X3-G3 GND; X2 housing) |

**Sources.** The before values come from the 14:04 gate run (`tools/route/mount_fix/gates.txt`, own check K).

A 15:00 re-run of `checks.py` had read the live `body_gate/comps.json`, which was regenerated from the saved board at
14:59:55, so two before-body cells in that `keepout.txt` described the new rotations and sides (B Top 1.446 / 1.357,
C Top 3.032 / 3.004). `checks.py` now pins its before inputs to the pre-apply copies, md5 asserted:
`backups/asar_feather.PcbDoc.pre-mount-fix` (`9909beed`) and `holeA/comps_base.json` (`ff32c04e`, the pre-apply
`body_gate/comps.json`). Its re-run, on the evening of 2026-12-02, reproduces the 14:04 own-check output line for line,
and `keepout.txt` now carries the values in the table above, with a header that states both inputs and the applied
board.

The after values were computed on the plan model, and the saved board matches that model (`compare_saved.py`: 880
pads, 4733 tracks, 1776 vias, MATCH), so they hold for `d341acbe`.

Tracks, vias and pads to the non-plated hole wall, any layer, minimum per hole. PCBWay's limit is 0.25 mm. The L2 GND
and L5 VCC3V3 pours are not in this table: they stay 0.40 mm from all four hole walls (rule Clearance_Plane_NPTH,
pour edge at r 1.65), before and after the fix. (Corrected after the release, 2026-12-02: this line said "Copper to
the non-plated hole wall, any layer", which left the pours out; see `docs/release_2026-12-02.md`, "Post-release
fixes".)

| | A | B | C | D |
|---|---|---|---|---|
| Before | 0.490 | 0.271 | 0.282 | 0.933 |
| After | 1.350 (LD3-A) | 1.324 (PWR_FB3, L4) | 1.266 (X3-B) | 1.370 (X3-G3) |

### Gates and Altium facts

**Before the apply**, on the models (`gates.txt` 14:04, `final_check/` 14:43):
- build PASS and npth_gate PASS.
- route_check: 0 violations and 0 opens with the Altium VU width rule.
- hole_gate: 0.24 mm in the same dielectric, PASS.
- vip_check and vip_tight: PASS. No through via is in or touching an SMD pad.
- pad_gate, newpad_gate and float_gate: PASS. newpad_gate's minimum is 0.100 on the Top and 0.120 on the Bottom.
- body_check: 0 new findings. The release body gate: PASS.
- Cathode-dot check: 4 of 4 PASS.
- Own checks: PASS. The tightest clearance of a changed object is 0.100, U4-EP to a CCLK laser.
- final_check:
  - the raw PcbDoc equals model_base;
  - the removal lists match exactly 82 tracks and 42 vias;
  - every moved part is a rigid move (0.0000 mm);
  - the shipped copper script equals a fresh emit.

**In Altium and after:**
- **Backup:** `backups/asar_feather.PcbDoc.pre-mount-fix` (MD5 `9909beed`). Altium's History copy 7 (14:56) also
  holds that board.
- **Connections rebuilt** at 14:55:19: 175 nets, 0 connections left (`Project Logs for asar_feather/rebuild_conn.log`).
- **Microvia marking:** mark_microvias' backup `asar_feather.PcbDoc.pre-microvia` (MD5 `80ffae9c`) is dated 14:56:49.
  The marked board is History copy 8 (MD5 `edbfb12e`). The DRR lists 1354 microvias.
- **DRC at 14:58:22:** 36 rules, 0 violations, 0 warnings, 0 waived, Component Clearance included
  (`docs/drc_mount_fix.drc`). Short-Circuit and Modified Polygon both report 0, so the repour is in.
- **Saved at 14:59:41** as `d341acbe`. Its pads, tracks and vias equal History copy 8, which the DRC ran on, and the
  plan model.
- **On the saved board:**
  - the 11 parts are at their plan origin, side and rotation, with designator and comment hidden (raw Components6
    records, and the CPL);
  - the X1 free text is at (5.00, 14.00).
- **Two new offset drill pairs** in different laminations, whose spans share no layer (the board already had 230+
  such pairs). Both are asked of PCBWay in FAB NOTES Q3:
  - EE-CS (4.85, 15.95) with PWR_CLPROG (4.65, 15.95), 0.075 mm apart in plan view;
  - VCC3V3 (37.75, 3.95) with LED0_G (37.925, 4.10), 0.080 mm apart.
- **Board edge:** the nearest changed copper is the GND through-via land at (0.60, 15.95), 0.425 mm from the left
  edge.

### Residual risks

1. **Bottom X2 header housing.** The stock header sits at r 2.54 at A, C and D (2.39 at length tolerance). This is
   inherent to the Feather pinout and unchanged. A 5.0 mm Bottom face (r 2.50) clears the housing only at its nominal
   position; at the length tolerance it overlaps by about 0.11 mm. With headers fitted, anything on the Bottom at A
   (head, washer or spacer) must be round and 4.7 mm or less across (r 2.35; 4.5 mm is the practical size), or the
   board is mounted from the Top. At C and D the Rev 3 limit of 3.7 mm applies. Hole B has no header near it.
2. **X3 (Rev 3).** Its GND shell pads and housing stand inside r 2.50 at C and D on the Bottom (table in "Rev 3"
   below). A metal fastener there touches GND only, but a head over 3.7 mm presses on the solder joints or the
   housing.
3. **Hex hardware.** A 5 mm A/F hex reaches r 2.89 at its corners. There it lands on copper at 2.60-2.87, and on
   part bodies whatever the hex is made of, so a nylon hex cannot seat flat either and loads those bodies:
   - A: LD3-A 2.600.
   - B: U10 body 2.620 (Top); C164-2 (PWR_VC3) 2.704, C164 body 2.726, C161-1 (GND) 2.727 and the C161 body 2.845
     at maximum tolerance (Bottom). A metal corner bridging C164's PWR_VC3 and PWR_FB3 pads would upset the 3V3
     regulation.
   - C: a VCC3V3 via 2.800 and R81-1 (VCC3V3) 2.810.
   - D: U4 body 2.685 (2.615 at maximum tolerance), U4-8 (VCC3V3) 2.815 and C11-2 (VCC3V3) 2.870.
4. **C148 (10 uF 0603, VU bulk) stays radial at hole B.** Its pad corner is at r 2.985 and its body at 3.585 nominal
   / 3.460 max. A soft-termination 10 uF 0603 would be a BOM-only mitigation. It is not done.
5. **C168 (Buck1 output) is now 5.30 mm of 3 mil track from L9-2** (was 0.65). That adds about 6 nH and 40-70 mOhm,
   which is acceptable only while Buck1 stays unloaded, as designed. If Buck1 is ever loaded, put its output cap back
   beside L9-2 and widen PWR_FB1 to at least 0.2 mm.
6. **The X1 tabs.**
   - C168-1 (GND) is 0.215 mm from X1-MH1's land (also GND), beside C149-1 (GND, 0.225 mm), both on the Bottom, the
     side an iron would work from. About 1 mm is the usual keep-out around a hand-soldered through-hole land, so the
     assembly notes (review fix, 2026-12-02) make pin-in-paste the preferred process for MH1 and MH2: apertures
     added to the top stencil, overprint kept off U10-8 (VCC3V3, 0.59 mm from MH1's land) and LD6-A (0.42 mm from
     MH2's). The iron is the fallback. A bridge from MH1 to C168-1 or C149-1 is GND to GND and harmless; the real
     risk is re-melting their joints. C168-2 (Buck1 output, 0.61 mm) and C149-2 (VU, 0.73 mm) are not GND. (Corrected
     after the release, 2026-12-02: this line said 0.41 / 0.54 mm, a rectangle bound that ignored the round ends of
     MH1's 1.71 x 1.01 mm obround land; the flat-side gaps above, 0.215 and 0.225, are unchanged.) (Corrected again
     in the review of the post-release fixes, 2026-12-02: the nearest exposed VCC3V3 copper is U10-8's filled in-pad
     Top-L2 laser land, 0.58 mm (0.581) from MH1's land; the 0.59 mm above is the pad alone. The assembly notes now
     quote 0.58 mm.)
   - Body to tab: U10 is 0.270 nominal / 0.195 maximum from X1-MP1, and C168 is 0.315 / 0.190 from X1-MH1. Neither
     overlaps at maximum tolerance.
7. **VU at hole B.** The Top 0.40 mm trunk is gone. VU now reaches U8-1 on the Bottom only: 0.40 mm, then a 0.25 mm
   neck for 1.7 mm through the 0.50 mm gap at U7-3/R103-1, then 0.30 mm for 2.3 mm.
   - It is a single series path.
   - Resistance with 35 um copper: about 3 mOhm in the neck, about 7 mOhm with the 0.30 mm run. That is about 4 mV
     at the 549 mA input-limit worst case.
   - It is within the Width_PWR_U8 rule (min 0.2 mm). It is the one place where the fix trades copper cross-section
     for keepout.
8. **Left edge.** C168 and C161 are perpendicular to the left edge at 0.95 and 1.65 mm. The FAB NOTES PANEL section
   asks for no tab or rail on the left edge from y 7.3 mm to the corner. If a break-off tab lands there anyway, the
   flex-crack risk returns.

### Rev 3 (2026-12-16): X3 is the Molex 503398-1892

Accepted exception to the r 2.50 keepout, on the Bottom side of holes C and D only. Distances from the hole centre, mm:

| Hole | Nearest copper | X3 housing nominal / maximum / all tolerance on one side | Copper to hole wall |
|---|---|---|---|
| C Bottom | 2.100 (X3-G1, GND) | 2.340 / 2.140 / 1.940 | 0.850 |
| D Bottom | 2.060 (X3-G2, GND) | 2.340 / 2.140 / 1.940 | 0.810 |

For comparison, Rev 2 since the X3 turn of 2026-12-06: X3-G4 at 2.532 from C and X3-G1 at 2.532 from D (1.282 to the
wall). Holes A and B, and the Top of C and D, stay outside r 2.50. R80 is now at (41.40, 3.50, 180).

### Hardware rule (all four holes)

- **Round hardware of 5.0 mm or less across at every hole,** both sides, except the Bottom at A, C and D (next two
  items): M2.5 screw heads ISO 7045 pan (5.0 mm),
  ISO 1207 or ISO 14580 cheese (4.5 mm); washers ISO 7092 (5.0 mm) only, not ISO 7089 (6.0 mm); round spacers of
  5.0 mm OD or less. Nylon preferred.
- **Bottom side of holes C and D: 3.7 mm or less across, round, centred in the hole, headers fitted or not** (Rev 3,
  X3). No standard M2.5 head, washer, nut or spacer is that small: keep the Bottom there free and put head and spacer
  on the Top.
- **Bottom side of hole A with the X2 header fitted: 4.7 mm or less across** (4.5 mm in practice: a cheese head or a
  4.5 mm round spacer), or mount the board from the Top. See risk 1.
- **No hex standoffs or hex nuts, of any material, at any hole.** Their corners reach r 2.89 and land on the part
  bodies and copper in risk 3 (U10, U4, C164, C161).
- Never drill the holes out: at 3.4 mm the drill cuts the L2/L5 pours (edge at r 1.65).

The rule is for whoever mounts the board. PCBWay fits no fasteners, but the Rev 3 fabrication and assembly notes print
the same diameters for their support pins and fixtures.
