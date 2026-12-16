# Asar Feather Rev 2: X3 microSD turned to face the east edge (2026-12-06)

**Rev 2 record.** On Rev 3 X3 is the Molex 503398-1892 at (43.975, 11.430), rotation 270 (`docs/x3_molex.md`,
2026-12-16); the positions, keep-outs and reflow limits below do not apply to it.

**Verdict: applied and released.** The bottom-side Hirose DM3D-SF microSD socket X3 had been placed at rotation 90.
At that rotation its card mouth faced west, INTO the board: a card could not be inserted. The Zulu HDI boards
received on 2026-12-03 have the same reversal. X3 is now turned 180 degrees on the Bottom, to rotation 270 at
origin (44.075, 11.455):

- the card mouth sits 1.00 mm inside the east (right) short edge;
- the contact tails sit 0.50 mm inside that edge;
- a fully inserted card stands 3.35 mm past it.

R80 (R0402, Bottom) moved 0.10 mm south to make room, and its in-pad laser moved with it. The schematic, BOM,
footprints and designators are unchanged.

The full plan is in `tools/route/x3_rot/README.md`. It covers the design decisions of 2026-12-04, the rip and
add tables, the SD lengths, the gates, the scripts and the Altium run order. The release built on it is
`docs/release_2026-12-06.md`.

## Board

| | Before | After |
|---|---|---|
| PcbDoc MD5 | `d341acbe` (`backups/asar_feather.PcbDoc.pre-x3-rot`) | `e9c20db0f5a9b5d4a6c516d41db688b7`, saved 2026-12-06 21:06:31 |
| X3 | Bottom, rot 90, origin (43.800, 11.405), mouth facing west | Bottom, rot 270, origin (44.075, 11.455), mouth facing east |
| X3 pad 1 / pad 8 | (38.45, 14.605) / (38.45, 6.905), the contact row in mid-board | (49.425, 8.255) / (49.425, 15.955) |
| R80 pads | (40.85, 3.25) / (40.85, 4.55) | (40.85, 3.15) / (40.85, 4.45) |
| Pads / tracks / vias | 880 / 4733 / 1776 | 880 / 4803 / 1790 |
| Laser / buried / through | 1354 / 313 / 109 | 1368 / 315 / 107 |
| Via-in-pad contacts | 507 | 509 (X3 pads 1-5, 7, 8 on L5-Bottom; R80-1 moved with its pad) |

- Keep-outs: two Bottom keep-out fills were added by script X3KeepoutR3 (`tools/AsarX3Keepout_R3.pas`), LONG
  (x 42.50..44.60, y 7.805..16.405) and SMALL (x 38.30..40.40, y 10.855..13.455). They are Hirose's
  no-conductive-trace areas (DM3 catalogue p.9 note 3) at the new X3 placement: the drawing's datums grown 0.05 mm
  for drawing tolerance, as on Rev 1. The datum boxes are long 42.55..44.55 x 7.855..16.355 and small
  38.35..40.35 x 10.905..13.405 (`tools/route/x3_rot/design_2026-12-04.json`, plan step 3). Read back from the saved
  PcbDoc (read-only), both are Bottom keep-outs with all five restrictions set.
  - The gate (`gates_x3.py`, `grow_gate` in `keepouts.json`) grows the fills a further 0.05 mm, so it judges the
    datums plus 0.10 mm. No Bottom copper lies inside those boxes; the nearest is 0.741 mm (LONG) and 0.455 mm
    (SMALL) from them.
  - From the fills themselves the nearest Bottom copper is 0.804 mm (LONG: a GND via land, 0.35 mm, at
    (41.575, 16.725), off the box corner) and 0.505 mm (SMALL: an SD-CMD via land, 0.30 mm, at (37.645, 12.620)).
    These are the figures to compare with Rev 1's 0.112 mm, which is measured from its fill. Re-measured on
    2026-12-07 with `gates_x3.py`'s own geometry on `model_saved_e9c20db0.json`.
  - Keep-outs are not in the Gerbers; they live only in the PcbDoc (README, "Via census and keep-outs").
- DRC at 9:05:26 PM: 36 rules, 0 violations, 0 waived, with Component Clearance. The report is kept as
  `docs/drc_x3_rot.drc` (SHA-256 `701518C6...`). It is Altium's git-ignored `Project Outputs` copy with the
  `PCB File :` line made repo-relative.
- The DRC ran 63 s before the final save. Altium's History copy `~(10)` (MD5 `37df1494`) is the board the DRC
  checked. Its pads, tracks and vias match the saved board's (880 / 4803 / 1790, `compare_saved` MATCH).
- The board before `mark_microvias` is `backups/asar_feather.PcbDoc.pre-microvia_2026-12-06_x3-rot` (MD5
  `3f6fd4d2`).

## Proofs on the saved board

- **`post_apply.py`** (`tools/route/x3_rot/post_apply.py` on `model_saved_e9c20db0.json` and
  `comps_saved_e9c20db0.json`): POST_APPLY PASS. It covers:
  - compare_saved MATCH against the plan (880 pads, 4803 tracks, 1790 vias);
  - the X3 pad extent equal to `body_mech_x3.json` within 0.0001 mm (X3 is BOTTOM / 270 / DM3D-SF);
  - gates_x3 PASS: Level 1 at the four holes, the Hirose keep-outs, the edge, ANALOG, via-in-pad, the mask web and
    1368 lasers;
  - the release body gate: BODY_GATE PASS. The 5 known U7/L3 and X2/C101/C102/C139 warnings remain warnings.
- **Mating gate** (`tools/mating_gate.py` with `tools/mating.json`, ported from Zulu_A7_Fab_B on 2026-12-06):
  - On the saved board:
    - X3 is ok: Bottom side, mates east, face 1.00 mm inside the east edge, card end 3.35 mm past it.
    - X4 is ok: Top side, mates north, face 0.56 mm inside the north edge, plug wire end 1.44 mm past it.
    - X1, X2 and X5 are EXEMPT (dated 2026-12-04).
    - Pad-to-edge check (since the sync with Rev 1): X3's nearest pad is 0.50 mm and X4's 0.36 mm inside the
      outline, against `pad_edge_min` 0.30 mm. The windows now close at 0.90 mm (X3) and 0.50 mm (X4) inside.
    - Result: MATING_GATE PASS, with the largest fit residual 0.0001 mm.
    - The mirror-image fits are 8.7606 mm (X3) and 6.7000 mm (X4) worse, so the anchors fix each part's handedness.
      The fitted sides equal the board layers. The gate checks both since the review fix (see "Review fixes").
  - On the 2026-12-02 board (`backups/asar_feather.PcbDoc.pre-x3-rot`), MATING_GATE FAIL with 3 failures:
    - X3 mates west: its card opening is 38.07 mm inside the outline, facing into the board;
    - its card envelopes overlap 9 and 38 bottom-side parts.

    The record is `tools/route/mating_gate/pre_x3_rot_gate.txt`.
- **CPL against the saved board:** all 194 rows are at their pad-extent centre within 0.0001 mm. Side and rotation
  match `comps_saved_e9c20db0.json`. Only the X3 and R80 rows change against the 2026-12-02 CPL.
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
  C11, 5.64 mm away through the plane. That adds well under 1 nH, which does not matter at 25/50 MHz. No free 0402
  site exists within 2.5 mm on either side (`README.md`, "Card VDD bypass"). Plan a hot-insertion brown-out check
  at bring-up.
- **SD lengths.** The longest U1-to-X3 path is 45.2 mm, about 0.30 ns, with a 12.6 mm spread. On LVCMOS33 SLOW
  edges at 25/50 MHz every net is electrically short. Do not raise the SD drive or slew in the XDC.
- **CPL Mid Y.** The pad-extent centre of X3 is 11.42995 mm, which the CPL writes as 11.4299, the same as on
  2026-12-02. The plan's follow-up list in `README.md` says 11.4300. The file is right.

## Review fixes (2026-12-06)

The release review's findings are listed in full in `docs/release_2026-12-06.md` ("Review fixes"). Three of them
touch this record:
- **Rev 1 status.** The "Still open" bullet below said that Rev 1 still had the reversed X3. Its board had in fact
  already been turned; the bullet is corrected.
- **DRC report.** It is now kept as `docs/drc_x3_rot.drc` (see "Board").
- **Mating gate.** It now fails a fit whose handedness the anchors cannot fix, or whose fitted side is not the
  board layer. Before, a mirror-image land pattern would have passed, moved to the other side. The saved board still
  passes, the pre-rotation board still fails with the same output, and the packages are unchanged in content.

## Sync with Rev 1's review fixes (late 2026-12-06)

Rev 1's release review raised four findings that hold for Rev 2 too. They were ported with Rev 2's numbers, and the
packages were rebuilt; the details are in `docs/release_2026-12-06.md` ("Sync with Rev 1's review fixes"). The board
did not change, and neither did any Gerber or drill file, the FAB NOTES, the CPL or the drawings.
- **Keep-outs.** "Board" now names the two keep-out fills with their boxes (Rev 1's finding 7).
- **Edge clearance in the mating gate.** Its face windows ended at 0.00, so a connector whose own pads reached the
  routed edge passed, and the Asar DRC has no board-outline rule. The gate now needs every pad of a gated edge
  connector 0.30 mm inside the outline, and the X3 / X4 windows close at 0.90 / 0.50 mm inside. The saved board
  still passes (X3 0.50 mm, X4 0.36 mm), and the pre-rotation board fails with the same output.
  `tools/mating_gate.py` and `tools/mating.json` are now byte-identical in Rev 1 and Rev 2.
- **No washing.** Hirose's DM3 precaution (catalogue p.11: no immersion or cleaning of the connector with cleaning
  solution) is now in X3's BOM line and the assembly notes. Solution left in the contact area is how a socket that
  passes at the factory later contacts the card only now and then.
- **"Was" values.** The packagers re-read their 2026-12-02 figures from the 2026-12-02 board, its `fab_facts.json`
  and the superseded 2026-12-02 CPL instead of trusting typed values.

## Verification fixes (2026-12-07)

A verification pass over both Revs found three more items for Rev 2; the details are in
`docs/release_2026-12-06.md` ("Verification fixes"). The board did not change, and neither did any package file
except the fabrication zip's stored times.
- **Keep-out wording.** This record, the x3_rot README and the release record called the two fills the raw
  catalogue datums. They are the datums grown 0.05 mm, as Rev 1 says, and the gate's 0.741 / 0.455 mm are measured
  0.10 mm beyond the datums ("Board" above). `keepouts.json` keeps its "source" text: it is a pinned `build.py`
  output, and the applied keep-out script quotes it.
- **Offset census.** The fabrication packager now pins the census (238 pairs, 46 overlapping) and counts change
  entry (5)'s new offset sites instead of typing "One".
- **Reflow numbers.** The DM3D-SF limit printed in the BOM and the assembly notes is built from one table, and every
  number of it, the 2 cycles included, is captured from the catalogue page and compared.

## Still open

- **Rev 1** was turned the same way: X3 is Bottom rot 270 at (44.075, 11.455). The board MD5 is `296763a9`, saved
  2026-12-06 21:14:04, after a DRC at 9:13:08 PM with 0 violations. Its record is
  `../Rev_1/tools/route/x3_rot/README.md`. Its release was built separately in `../Rev_1/`
  (`../Rev_1/docs/release_2026-12-06.md`). Do not apply the turn again. (Done since: Rev 1 took Rev 2's handedness
  fix, and Rev 2 took Rev 1's review fixes; the gate and its table are now shared.)
- **The X1, X2 and X5 mating-gate entries** wait for the manufacturer drawings in `Datasheet/`. They have dated
  exemptions until then (owner decision 2026-12-04).
- **Done: the `README.md` status.** Its "Altium run order" section read "nothing below has been done" until the
  sync. The README now opens with an "Applied 2026-12-06" paragraph, and its run order is marked done.
