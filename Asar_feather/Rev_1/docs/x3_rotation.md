# Asar Feather Rev 1: X3 microSD turned to face the east edge (2026-12-06)

**Verdict: applied and released.** The bottom-side Hirose DM3D-SF microSD socket X3 had been placed at rotation 90.
At that rotation its card mouth faced west, INTO the board: a card could not be inserted. Rev 2 and the Zulu HDI
boards received on 2026-12-03 have the same reversal (Rev 2 was fixed the same day, `../Rev_2/docs/x3_rotation.md`).
X3 is now turned 180 degrees on the Bottom, to rotation 270 at origin (44.075, 11.455):

- the card mouth sits 1.00 mm inside the east (right) short edge;
- the contact tails sit 0.50 mm inside that edge;
- a fully inserted card stands 3.35 mm past it.

R80 (R0402, Bottom) moved 0.10 mm south to make room, and its in-pad laser moved with it. The schematic, BOM,
footprints and designators are unchanged.

The full plan is in `tools/route/x3_rot/README.md`. It covers the design decisions of 2026-12-04
(`design_2026-12-04.json`), the rip and add tables, the SD lengths, the card bypass, the gates, the scripts and the
Altium run order. The release built on it is `docs/release_2026-12-06.md`.

## Board

| | Before | After |
|---|---|---|
| PcbDoc MD5 | `8a6e6844` (`backups/asar_feather.PcbDoc.pre-x3-rot`) | `296763a971ef03fac0e2caeac021bec1`, saved 2026-12-06 21:14:04 |
| X3 | Bottom, rot 90, origin (43.800, 11.405), mouth facing west | Bottom, rot 270, origin (44.075, 11.455), mouth facing east |
| X3 pad 1 / pad 8 | (38.45, 14.605) / (38.45, 6.905), the contact row in mid-board | (49.425, 8.255) / (49.425, 15.955) |
| R80 pads | (40.85, 3.25) / (40.85, 4.55) | (40.85, 3.15) / (40.85, 4.45) |
| Pads / tracks / vias | 848 / 4883 / 1789 | 848 / 4964 / 1805 |
| Laser / buried / through | 1366 / 313 / 110 | 1380 / 316 / 109 |
| Via-in-pad contacts | 505 | 507 (X3 pads 1-5, 7, 8 on L5-Bottom; R80-1 moved with its pad) |

- Copper: 10 tracks and 12 vias removed, 91 tracks and 28 vias added (README, "What changes").
- Keep-outs: two Bottom keep-out fills were added by script X3KeepoutR1, HIROSE_LONG (x 42.50..44.60, y
  7.805..16.405) and HIROSE_SMALL (x 38.30..40.40, y 10.855..13.455). They are Hirose's no-conductive-trace areas
  (DM3 catalogue p.9 note 3) at the new X3 placement, grown 0.05 mm (`tools/route/x3_rot/keepouts.json`). The nearest
  track is 0.112 mm from HIROSE_LONG (the FLASH-D00 track along its east side) and 0.701 mm from HIROSE_SMALL.
  Keep-outs are not in the Gerbers; they live only in the PcbDoc (README, "Keep-outs").
- DRC at 9:13:08 PM: 36 rules, 0 violations, 0 waived, with Component Clearance. A path-free copy of the report is
  `docs/drc_x3_rot.drc` (only its `PCB File :` line differs from Altium's; SHA-256 `367E5788...`).
- The DRC ran 56 s before the final save. Altium's History copy `~(85)` (MD5 `b78c96c6`) is the microvia-marked
  board the DRC checked. Its route_model is byte-identical to `model_saved_296763a9.json`, the saved board's
  (848 / 4964 / 1805, `compare_saved` MATCH).
- The board before `mark_microvias` is `backups/asar_feather.PcbDoc.pre-microvia_2026-12-06_x3-rot` (MD5
  `5316cf99`).
- `tools/body_mech.json` carries X3's rotation-270 entry (`tools/route/x3_rot/body_mech_x3_rot270.json`, README
  post-apply step 5).

## Proofs on the saved board

- **Re-read and compare** (`tools/route/x3_rot/model_saved_296763a9.json`, `comps_saved_296763a9.json`):
  - compare_saved MATCH against the plan's `model_placed.json` (848 pads, 4964 tracks, 1805 vias);
  - the saved parts equal `comps_after.json` (185 parts; X3 BOTTOM 270, R80 BOTTOM 90);
  - own checks (`checks.py` on the saved model, `checks_model_saved_296763a9.json`): no failure. Level 1 copper at
    holes C / D is 2.5315 / 2.5318 mm, the Hirose areas are clear (0.112 mm to the nearest track), X3's pads sit
    0.50 mm from the edge, and the laser count is 1380.
- **Release body gate:** 0 fail; the 5 known U7/L3 and X2/C101/C102/C139 warnings remain warnings.
- **Mating gate** (`tools/mating_gate.py` with `tools/mating.json`, ported from Rev 2's copy of the Zulu_A7_Fab_B
  gate on 2026-12-06; every anchor re-checked on this board, misfit at most 0.00011 mm):
  - On the saved board:
    - X3 is ok: Bottom side, mates east, face 1.00 mm inside the east edge, card end 3.35 mm past it.
    - X4 is ok: Top side, mates north, face 0.56 mm inside the north edge, plug wire end 1.44 mm past it.
    - X1, X2 and X5 are EXEMPT (dated 2026-12-04).
    - Pad-to-edge check (review): X3's nearest pad is 0.50 mm and X4's 0.36 mm inside the outline, against
      `pad_edge_min` 0.30 mm.
    - Result: MATING_GATE PASS (0 fail, 0 warn, 3 exempt).
  - On the 2026-12-02 board (`backups/asar_feather.PcbDoc.pre-x3-rot`): MATING_GATE FAIL with 3 failures:
    - X3 mates west: its card opening faces into the board, 38.07 mm inside the outline;
    - its card envelopes overlap 9 bottom-side parts fully inserted and 38 when pulled free.

    The record is `tools/route/mating_gate/pre_x3_rot_gate.txt`.
- **CPL against the saved board:** all 178 rows are at their pad-extent centre within 0.0001 mm. Side and rotation
  match `comps_saved_296763a9.json`. Only the X3 and R80 rows change against the 2026-12-02 CPL.
- **Bottom drawing:** rendered and viewed. X3's contact row and the pin-1 dot (contact 1, SD-DAT2, south end) lie on
  the left of the mirrored bottom view, which is the right (east) board edge.

## Engineering notes

- **Reflow.** Hirose rates the DM3 for a 250 C peak (230 C minimum), about 50 s in the soldering zone, and 2 reflow
  cycles maximum (DM3 catalogue, "Recommended temperature profile"). A bottom-side X3 sees both reflows of the
  double-sided build, so it uses its whole rating. The assembly notes therefore ask that:
  - both profiles stay within the rating, measured at X3;
  - there is no third pass;
  - there is no hot-air rework at or near X3.

  A failed X3 joint after assembly means a new socket, not a touch-up.
- **Panel.** The contact tails are 0.50 mm from the routed east edge. A tab, mouse bite or V-cut there would flex
  those joints at break-off, and residue at the mouth would foul the card. Both notes therefore keep the whole right
  short edge free (x = 50.80, y 2.54 to 20.32 mm). X5's pads (0.30 mm) and C11 (1.20 mm, perpendicular) are on the
  same edge.
- **Card VDD bypass.** X3-4 reaches the L5 VCC3V3 plane through one in-pad laser. The nearest VCC3V3 capacitor is
  C11, 5.64 mm away through the plane (it was C3 at 1.69 mm, one of U3's SDRAM caps). That adds well under 1 nH,
  which does not matter at 25/50 MHz. A free Top site 2.08 mm from pin 4 exists but is not used: it would mean a new
  BOM line, and C3 stays with the SDRAM (README, "Card VDD bypass"). Plan a hot-insertion brown-out check at
  bring-up.
- **SD lengths.** The longest U1-to-X3 path is DAT0 at 46.61 mm, about 0.32 ns, with a 13.56 mm spread (about
  94 ps). On LVCMOS33 SLOW edges at 25/50 MHz every net is electrically short. Do not raise the SD drive or slew in
  the XDC.
- **Mask dam at X3-A.** The SD-DAT1 L5-Bottom laser land at (37.775, 6.625) is 0.1302 mm (copper) and 0.0826 mm
  (mask) from X3-A's no-net tab opening. The land is tented; the worst case is a sliver of the land wetting into the
  X3-A fillet, an SD-DAT1 stub on a no-net tab with no short (README, "Residual risks").
- **CPL Mid Y.** The pad-extent centre of X3 reads 11.42994 mm from this board, which the CPL writes as 11.4299, the
  same as on 2026-12-02 and on Rev 2. The task quoted 11.4300; the file is right.

## Review fixes (2026-12-06)

The release review's ten findings, and what was done with each, are in `docs/release_2026-12-06.md` ("Review
fixes"). Four of them touch this record:
- **Keep-outs.** The two Hirose keep-out fills were only implied here ("the Hirose areas are clear"); "Board" now
  names them with their boxes.
- **Edge clearance in the mating gate.** Its face windows ended at 0.00, so a connector whose own pads reached the
  routed edge passed, and the Asar DRC has no board-outline rule. The gate now also needs every pad of an edge
  connector 0.30 mm inside the outline, and the X3 / X4 windows close at 0.90 / 0.50 mm inside. The saved board
  still passes (X3 0.50 mm, X4 0.36 mm), and the pre-rotation board fails with the same output.
- **No washing.** Hirose's DM3 precaution (no immersion or cleaning of the connector with cleaning solution) is now
  in X3's BOM line and the assembly notes, tied to the same catalogue page as the reflow limit. An immersion,
  spray or ultrasonic wash leaves solution in the contact area, which is how a socket that passes at the factory
  later contacts the card only now and then.
- **DRC report.** Already kept as `docs/drc_x3_rot.drc` (see "Board"); re-checked.

The board did not change, and neither did any Gerber or drill file. The assembly BOM and notes gained the no-wash
rule.

## Verification fixes (2026-12-07)

A verification pass found two more items for Rev 1; the details are in `docs/release_2026-12-06.md` ("Verification
fixes"). The board and every package file are unchanged.
- **Reflow numbers.** The DM3D-SF limit printed in the BOM and the assembly notes ("Engineering notes", Reflow) is
  now built from one table, and every number of it, the 2 cycles included, is captured from the catalogue page and
  compared. The same fix went into Rev 2.
- **Scratch board copy.** Post-apply step 1 left a byte-identical copy of the saved board in
  `tools/route/x3_rot/work/scratch/`, outside `.gitignore`. It was moved to
  `backups/asar_feather.PcbDoc.x3-rot-scratch_296763a9`, and `.gitignore` now ignores `tools/route/**/*.PcbDoc`, as
  Rev 2's does.

## Still open

- **The X1, X2 and X5 mating-gate entries** wait for the manufacturer drawings in `Datasheet/`. They have dated
  exemptions until then (owner decision 2026-12-04).
- **Done: the `README.md` status.** Its header and "Altium run order" section read "Nothing has been applied" / the
  pre-apply wording until the sync with Rev 2. The README now opens with an "Applied 2026-12-06" paragraph, and its
  run order is marked done.
- **The 25 any-angle segments** the plan added (README, "Off-45 segments") are a looks-only clean-up item.
- **Done: Rev 2** has the shared review fixes since late 2026-12-06: the edge-clearance gate, the no-wash rule, the
  re-read "was" values and the keep-out wording (`../Rev_2/docs/release_2026-12-06.md`, "Sync with Rev 1's review
  fixes"). The gate and its table are now byte-identical in both Revs.
