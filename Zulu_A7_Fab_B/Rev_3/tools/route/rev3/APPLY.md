# Fab B Rev 3: apply the judged plan (prepared 2026-12-10, NOT run)

> Applied 2026-12-10. The DRC reports are `docs/drc_rev3_fix1.drc` and `docs/drc_rev3_eco.drc`; the record is
> `docs/rev3_layout.md`.

This applies `final_plan.json` (strategy B, md5 `60c90c54`) and the Rev 3 placement, body and silk edits to
`Zulu_A7_Fab_B/Rev_3/Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc`. The reasons are in `DECISION.md`.

Every Altium script below refuses unless the focused document's path ends with
`\Zulu_A7_Fab_B\Rev_3\Imported zulu_a7.PrjPcb\zulu_a7_fab_b.PcbDoc` (case-insensitive). Each script checks all of its
preconditions before it changes anything. If any check fails after a change, the script shows **DO NOT SAVE**. When
that happens, close the PcbDoc without saving, reopen it, and start again from step 1. All the script names are new,
because Altium caches compiled `.pas` by file name. Commands run from `Zulu_A7_Fab_B/Rev_3`. Always pass `-B` to
python.

## 0. Before Altium

1. Check the board is the released one: `md5sum "Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc"` must print
   `e7c1957dae58028baa9ffde699cb468b`.
2. Check that `Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc.pre-microvia` does not exist. mark_microvias refuses if it
   does. It was absent on 2026-12-10.
3. Copy the PcbDoc to `backups/zulu_a7_fab_b.PcbDoc.pre-rev3` (owner's usual backup step).
4. Do not run *Update From PCB Libraries*. The library's ZULU-DIP37 is stale: it has the Rev 1 pins 10 and 30. Pads
   10 and 30 are moved on the board only, the same way Rev 2 did it.

## 1. Altium, one session, board focused, nothing saved until step 8

Run each script with *File > Run Script*, then *Browse* to `tools/<name>.PrjScr` and pick the procedure.

| Step | Script (procedure) | Expected dialog |
|---|---|---|
| 1 | `FabB3_X2Pads.PrjScr` (**X2Pads3**) | "X2Pads3 OK: X2-10 and X2-30 at x 26.67 (0.001 mm, nets kept); C7 x 26.055..27.5xx ..., C20 x 25.655..27.9xx ...". It moves pads 10 and 30 by -10.16 mm, moves C7 to (26.1302, 22.189) and moves C20 to (25.730, 2.411) at rot 0. |
| 2 | `FabB3_Place.PrjScr` (**Place3**) | "Place3 OK: ... 25 of 25 pads within 0.001 mm of prep/base_new.json (R136 rotation r; R84 rotation r; R86 rotation r; )". It places X1 at (33.02, 21.2585), X4 at (33.39, 4.90), LD6 at (35.50, 20.00) rot 180, R136 at (35.60, 19.10), R84 at (32.15, 20.15) Bottom and R86 at (31.75, 22.95) Bottom. The reported R84/R86 rotations may differ from 180/270, because the bottom-side rotation sense is mirrored; only the pad landing counts. |
| 3 | `FabBCopper_Rev3.PrjScr` (**PlaceRev3**) | "Removed 136 tracks and 30 vias, placed 47 vias and 122 tracks. Missing nets:. Save only the PCB, then mark microvias." If it refuses with "found n of 136 tracks ...", the board is not the released copper. Stop. |
| 4 | `FabB3_X2Bodies.PrjScr` (**X2Bodies3**) | "X2Bodies3 OK: removed 4 Rev 2 bodies, added the 4 Rev 3 header housings (1-9, 10-20, 21-29, 30-40; 2.70 mm, Mechanical 13, Bottom)." |
| 5 | `FabB3_Silk.PrjScr` (**Silk3**) | "Silk3 OK: title ZULU A7 x 37.91..46.757 ...; REV 2.6 (Bottom, mirrored) x 50.558..57.375 ...; LD6 label x 37.065..39.348 ...; LD6 dot (33.7250, 19.9750); U2 NE corner removed (2 tracks)." See the note below this table if the script stops at MirrorFlag or reports a REV 2.6 box mismatch. |
| 6 | Tools > Polygon Pours > **Repour All** | Both planes repoured (L2_GND_PLANE, L5_VCC3V3_PLANE). |
| 7 | `FabB3_RebuildConn.PrjScr` (**RebuildConnR3**) | "RebuildConn: removed n connection objects; **0 remain** after re-analysis". Any survivor is a real open; read `tools/connections_after_rev3.txt` and do not save. |
| 8 | File > **Save** (the PCB only) | Note the time. |
| 9 | **Close** the PcbDoc | mark_microvias edits the closed file. |

**If Silk3 stops on `TR.MirrorFlag`.** That name is the one unverified API call. The new text object is built before
the board is touched, so the board is unchanged and the earlier steps stand. Place the text by hand instead: Bottom
Overlay, `REV 2.6`, stroke font, height 1.0 mm, width 0.15 mm, rotation 0, mirrored, location (57.300, 15.900). Its
ink must read x 50.56..57.38, y 15.83..16.98. Then run Silk3 again: it refuses while a REV 2.6 text exists. Either
edit the remaining items by hand to the values in `silk/spots.json`, or delete the hand-placed text and fix the API
name first.

**If Silk3 reports a REV 2.6 box mismatch,** the box side was not the planned one. Check on screen that the text reads
correctly from below and sits in the lane between the FPGA decoupling rows before you continue.

## 2. Laser vias (Python, board closed)

```
python -B tools/mark_microvias.py "Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc" --laser 0.30/0.15 --expect 1337
python -B tools/mark_microvias.py "Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc" --laser 0.30/0.15 --expect 1337 --verify
```

The first command marks 37 new vias of 1337 (Top-L2 363, L2-L3 317, L4-L5 320, L5-Bottom 337) and writes the
`.pre-microvia` backup. The second must print "verified 1337 Altium microvia record(s)".

**Why 1337:**

- The base of 1323 was counted by `mark_microvias.mark_stream`, read-only, on `e7c1957d`: Top-L2 356, L2-L3 314,
  L4-L5 318, L5-Bottom 335, all already marked. The count is the same with the default laser classes.
- `final_plan.json` removes 23 lasers (10 / 7 / 3 / 3) and adds 37 (17 / 10 / 5 / 5), all 0.30/0.15 on adjacent
  pairs, so 1323 - 23 + 37 = 1337.
- The plan's other vias are 9 buried L3-L4 at 0.27/0.15 and 1 through at 0.35/0.20 added, 3 buried and 4 through
  removed. None of those is a candidate.
- None of the placement, body, silk or ratsnest scripts adds or removes a via.

**If it says "REFUSED: found N"**, do not force it. Count which via class differs and find out why.

## 3. Reopen and DRC

1. Reopen the PcbDoc. Do not repour, because the planes were poured in step 6.
2. Tools > Design Rule Check: run it in Batch with **Component Clearance ticked**, using the same 32 rules as
   `docs/drc_j1_dot.drc`.
3. Expect 0 violations and 0 warnings. That is a prediction from the model gates, not a measurement. Save the report
   as `docs/drc_rev3.drc`.
4. If the DRC is not 0, do not release. Read the report against `DECISION.md`, which lists the measured tight spots:
   - 11 new-copper margins under 0.010 mm over 0.09;
   - the disjoint-span TDI/TDO plan-view overlap at (35.70, 0.70), whose precedent on this board is -0.066 with DRC 0;
   - X2 body gaps of 0.060 mm against the 0.05 X2 rule.
5. Save the board after the DRC only if Altium marked it modified. Then run mark_microvias `--verify` again.

## 4. Saved board == plan

```
FABB_PCB="Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc" FABB_MODEL=tools/route/rev3/final/model_saved.json \
  "C:/Program Files/KiCad/10.0/bin/python.exe" -B tools/route_model.py
python -B tools/route/led_port/compare_saved.py tools/route/rev3/prep/base_new.json tools/route/rev3/final_plan.json tools/route/rev3/final/model_saved.json
```

Expect `MATCH` with pads 902, tracks 5677 (5691 - 136 + 122) and vias 2076 (2059 - 30 + 47).

- `prep/base_new.json` already has every Rev 3 pad: X2-10/30, X1, X4, LD6, and R136/R84/R86 after their rotation.
  That is why the plan has `moves: []`.
- Write the model to `tools/route/rev3/final/`, not the default `tools/route/model.json`, which other tools read.

Then check the saved model for dead copper and opens:

```
python -B tools/prune_stubs.py tools/route/rev3/final/model_saved.json      # expect 0 tracks, 0 vias dead; open 0
python -B tools/route_conn.py tools/route/rev3/final/model_saved.json       # expect open connections 0
```

## 5. Release gates (before any fabrication package)

```
python -B tools/release_body_gate.py     # expect PASS, 0 fail; warnings = the same 15 pairs, with the X2 runs renamed (C7 out, C4 pad 1 in at 0.060)
python -B tools/mating_gate.py           # expect PASS; X1 moved +2.54 and X4 +2.00 along their edges
```

When Gerbers and NC drill are regenerated (G85 tick), also run `fab_facts.py` against the latest saved facts (`tools/fab_facts_rev2_2026-12-03.json` is the newest file present):

- through vias 327 -> 324;
- Top-L2 356 -> 363, L2-L3 314 -> 317, L3-L4 409 -> 415, L4-L5 318 -> 320, L5-Bottom 335 -> 337;
- `through_vias_in_smd_pads` unchanged (10 tangent, same-net);
- via-in-pad sites +11 (all laser).

The fab notes need the new title (`ZULU A7`, with the revision `REV 2.6` on the bottom) and the 2x PRPC009SAAN-RC +
2x PRPC011SAAN-RC header strips.

## 6. Re-generating the inputs (all read-only on the board)

```
python -B tools/route/rev3/final/make_final_plan.py                    # final_plan.json from B (refuses on md5 drift)
python -B tools/route/rev3/final/gate3.py final tools/route/rev3/final_plan.json tools/route/rev3/B/final_plan.json tools/route/rev3/final/gates/final
python -B tools/route/rev3/final/emit_rev3_copper.py --force           # FabBCopper_Rev3 (emit_delta + guard post-edit, read back)
(cd tools && python -B route/x2_label_swap/geom.py "../Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc" route/rev3/prep/base_new.json route/rev3/silk/comps_rev3.json . route/rev3/silk/geom_raw.json)
(cd tools && python -B route/x2_label_swap/geom.py "../Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc" route/rev3/prep/base_cur.json route/illustration/comps.json . route/rev3/silk/geom_cur.json)
python -B tools/route/rev3/silk/rev3_silk.py                           # spots.json + report.txt
python -B tools/route/rev3/final/emit_rev3_scripts.py --force          # FabB3_X2Pads / Place / X2Bodies / Silk / RebuildConn
```

(`silk/comps_rev3.json` is `route/illustration/comps.json` with only the rotations changed, R136 0, R84 180, R86 270, LD6
180, as written by gate3.py; body_check places each body from the model's pads. geom.py's 4th argument is the folder
holding body_check.py.)
