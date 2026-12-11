# Fab B Rev 4: apply the JP3 / JP4 move beside X3 (prepared 2026-12-11, fix round and octilinear round 2026-12-11, NOT run)

> **APPLIED 2026-12-11 - see `final/APPLIED.txt`; the pre-apply text below is historical.** Corrections made after the
> independent review of 2026-12-11 (workflow wf_f5461d16-e1a) are marked "Correction (review 2026-12-11)".

**What this applies:** `final/final_plan.json` (plan C after the 2026-12-11 fix round and octilinear round, md5
`136bf037`) plus the 7-part placement and the JP3 / JP4 local pad stacks. The board is
`Zulu_A7_Fab_B/Rev_4/Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc`. The reasons are in `DECISION.md`; the fix round
(G1-G3 geometry, S1-S5 scripts) and the octilinear round (every added track re-drawn at 0 / 45 / 90 deg but one) are its
last two sections. The plan history is kept: `final/final_plan_v1.json` (plan C as first gated, md5 `ae140a8b`) ->
`final/fix_round.py` -> `final/final_plan_v2.json` (fix round, md5 `6a7741f2`) -> `final/octi_round.py` ->
`final/final_plan.json`.

**The parts that move:**

| part | from | to |
|---|---|---|
| JP3 (TCK / TMS / GND) | (64.30, 21.68) | (11.42, 21.00) r0 Top |
| JP4 (TDI / TDO / 3V3) | (64.30, 3.72) | (3.80, 21.00) r0 Top |
| C11 | (5.2999, 21.39) | (4.6499, 22.34) r0 Bottom |
| C12 | (7.5998, 21.39) | (6.9498, 22.34) r0 Bottom |
| C13 | (2.5999, 21.44) | (2.15, 19.59) r180 Bottom |
| R34 | (11.42, 19.29) | (14.42, 17.59) r90 Bottom |
| R35 | (9.8998, 21.39) | (10.57, 22.34) r180 Bottom |

JP3, JP4 and R34 land on the no-PMOD sites. The other four are moved off those sites; DECISION.md gives the reason.

**What else changes:**

- **Copper.** 62 tracks and 9 vias are removed. 104 tracks and 20 vias are added, on 12 nets.
- **Routing angles.** 103 of the 104 added tracks run at exactly 0 / 45 / 90 deg (octilinear rule); every run is at
  least 0.100 mm and no junction is under 90 deg (87 junctions measured). The one exception is the VU interface stub
  (9.2975, 18.07)-(9.0675, 18.0975), 0.2316 mm long, 6.818 deg off 45: it leaves the released VU trunk, which is itself
  drawn 6.8 deg off vertical, along that trunk's exact perpendicular. An octilinear branch there would meet the trunk at
  83.2 deg (an acute junction), and every other octilinear join needs released copper changed (measured in
  `final/octi_round.json` "vu_probe"; DECISION.md, octilinear round). ACCEPTED 2026-12-11 (engineering review): the
  octilinear rule was a planning-brief rule, not an owner rule, and the released board already carries off-45 copper;
  a perpendicular T is better than the 83.2 deg acute junction (acid-trap pocket). No owner action needed.
- **Designators.** X3, R34, JP3 and JP4 are hidden. C11, C12, C13 and R35 already are.
- **Unchanged.** The title (owner 2026-12-11: "ZULU A7 2.2" at (37.70, 3.77) stays; the title change comes later with
  the J1 move), the schematic, the netlist, USB_D_P/N and every SDRAM net. The gate proved all of them unchanged.

**Rules for every Altium script below:**

- **Path guard.** Each one refuses unless the focused document's path ends with
  `\Zulu_A7_Fab_B\Rev_4\Imported zulu_a7.PrjPcb\zulu_a7_fab_b.PcbDoc` (case-insensitive).
- **Preconditions first.** Each one checks all of its preconditions before it changes anything. "Refusing" means
  nothing changed.
- **DO NOT SAVE.** If a check fails after a change, the script shows **DO NOT SAVE**. Close the PcbDoc without saving,
  reopen it, and start again at step 1.
- **New names.** All script files and procedures have new names, because Altium caches compiled `.pas` files by name.
- **No silk script.** `tools/FabB4_Silk.pas` / `.PrjScr` were deleted in the fix round. If an old copy shows up, do not
  run it.

**Commands** run from `Zulu_A7_Fab_B/Rev_4`. Always pass `-B` to python, with `PYTHONDONTWRITEBYTECODE=1` set.

## 0. Before Altium

1. **Check the board** is the 2026-12-07 release copied to Rev_4.
   - `md5sum "Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc"` must print **`e7c1957dae58028baa9ffde699cb468b`**.
   - `python -B tools/mark_microvias.py "Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc" --laser 0.30/0.15 --expect 1323 --verify`
     must print **"verified 1323"**: Top -> L2 356, L2 -> L3 314, L4 -> L5 318, L5 -> Bottom 335.
   - Both were measured on 2026-12-11. The PcbDoc was unchanged after the measurement (md5 re-checked after the fix
     round's read of a scratch copy).
2. **Clear the backup name.**
   - If `Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc.pre-microvia` exists, rename it to
     `zulu_a7_fab_b.PcbDoc.pre-microvia-pre-jtag`.
   - This plan adds 11 net lasers, so mark_microvias will write, and it refuses while a `.pre-microvia` exists.
   - None existed on 2026-12-11.
3. **Back up the board.**
   - Copy the PcbDoc to `backups/zulu_a7_fab_b.PcbDoc.pre-jtag`. That name is new: `backups/` holds only
     `rev2_release_2026-12-07` and `zulu_a7_fab_b.PcbDoc.pre-rev4`.
   - This backup is the rollback: close Altium, copy it back, check md5 `e7c1957d`.
4. **Back up the fab facts.** Copy `tools/fab_facts.json` (the e7c1957d report) to
   `backups/fab_facts.json.rev4-e7c1957d`. `fab_facts.py` overwrites it in section 5.
5. **Optional: confirm the scripts are current.** Regenerate them; none of these commands touches the board.

   ```
   python -B tools/route/rev4/jtag/final/emit_rev4_copper.py --force    # "remove 62 tracks + 9 vias; add 20 vias + 104 tracks; 12 nets", read-back OK
   python -B tools/route/rev4/jtag/final/emit_rev4_scripts.py --force   # "read-back: OK, 0 problems"
   python -B tools/route/rev4/jtag/final/prove_scripts.py <scratch dir> # "prove_scripts: PASS" (copies the PcbDoc to <scratch dir>, reads the copy)
   ```

   Expected md5s (octilinear round 2026-12-11; PlaceJtag4 and RebuildConnRev4 unchanged since the fix round):

   | file | md5 | procedure |
   |---|---|---|
   | `tools/FabB4_JtagPlace.pas` | `e0b49bd019ccc4a3fa1cf705a7ded673` | PlaceJtag4 |
   | `tools/FabBCopper_Rev4Jtag.pas` | `b48ed8397f69118144884cc46b121e2c` | CopperRev4Jtag |
   | `tools/FabB4_Conn.pas` | `2e070140a10439a3f3b1a733d11974ca` | RebuildConnRev4 |
   | `tools/FabB4_Check.pas` | `a6495b4742d59f31c6654d0fc538f0d4` | CheckRev4 (read-only) |

   The `.PrjScr` md5s are unchanged:

   | file | md5 |
   |---|---|
   | `FabB4_JtagPlace` | `ae0921e4` |
   | `FabBCopper_Rev4Jtag` | `9045f4d5` |
   | `FabB4_Conn` | `53f9783e` |
   | `FabB4_Check` | `33541fc5` |

## 1. Altium, one session, board focused, nothing saved until step 6

Run each script with *File > Run Script*. *Browse* to `tools/<name>.PrjScr` and pick the procedure named in the table.
In FabBCopper_Rev4Jtag, pick only **CopperRev4Jtag**, never a helper. Follow this table; the scripts' closing "Next:"
texts give the same order.

| Step | Script > procedure | Expected dialog |
|---|---|---|
| 1 | `FabB4_JtagPlace.PrjScr` > **PlaceJtag4** | "PlaceJtag4 OK: 7 parts placed; 22 of 22 pads within 0.001 mm; JP3 / JP4 local stack (Bottom 1.30); X3 R34 JP3 JP4 designators hidden; ... Next: FabBCopper_Rev4Jtag > CopperRev4Jtag." |
| 2 | `FabBCopper_Rev4Jtag.PrjScr` > **CopperRev4Jtag** | "Removed 62 tracks and 9 vias, placed 20 vias and 104 tracks. Missing nets:. Next: Repour All, FabB4_Conn > RebuildConnRev4, FabB4_Check > CheckRev4, then save the PCB and mark microvias (tools/route/rev4/jtag/APPLY.md)." |
| 3 | Tools > Polygon Pours > **Repour All** | Both planes repoured (L2_GND_PLANE, L5_VCC3V3_PLANE). |
| 4 | `FabB4_Conn.PrjScr` > **RebuildConnRev4** | "RebuildConn: removed n connection objects; **0 remain** after re-analysis." The log goes to `tools/route/rev4/jtag/final/connections_after_rev4.txt`, and its first line must end with "0 after second". |
| 5 | `FabB4_Check.PrjScr` > **CheckRev4** | "CheckRev4 PASS: 7 parts placed, 22 of 22 pads in place with their nets, JP3 / JP4 stacks local (Bottom 1.30), 8 designators hidden, title ZULU A7 2.2 unchanged, 104 added tracks + 20 added vias present once, 62 + 9 removed absent, 20 via sites as planned." followed by "title ZULU A7 2.2 box ..." Read-only. |
| 6 | File > **Save** (the PCB only) | Note the time. |
| 7 | **Close** the PcbDoc | mark_microvias edits the closed file. |

### PlaceJtag4

**What it checks before changing anything** (all of these run before the refusal block, which comes before the first
write):

- the 7 parts' footprints, sides, origins (0.002 mm) and rotations;
- their hidden comments;
- C11, C12, C13 and R35 designators already hidden;
- **JP3, JP4 and R34 designators currently SHOWN** (the three this script hides);
- all 22 pads' names, nets and places;
- the six JP pads at Top 1.524 / Bottom 1.524 / hole 1.016;
- **X3** `3M-2908-05WB-MG` with 12 pads at its Components6 origin (8.9000, 12.7000), rot 90, on Top, designator SHOWN,
  comment hidden (measured from the PcbDoc's Components6 on 2026-12-11).

If JP3 already sits at (11.42, 21.00), it says so and changes nothing.

**What it does:**

- Places each part with the proven PlaceRN pattern: rotation first, then origin. It accepts only when the two anchor
  pads land within 0.001 mm.
- Writes the no-PMOD local pad stack on JP3 and JP4. These are NoPmodJtagFix's exact writes: `P.Mode :=
  ePadMode_LocalStack`, `P.BotXSize/BotYSize := 1.30`.
- Hides 4 designators.

**After** (any miss is DO NOT SAVE):

- origins, rotations, 22 pads within 0.001 mm with their nets, 8 designators hidden;
- Pin 1 reads Mid 1.408 round. Pins 2-3 read Mid 1.524 round. Bottom is 1.30 in the Top shape.
- This is the record no-PMOD has. The gate modelled 1.524 on every inner layer, so it was conservative.

### CopperRev4Jtag

**Refusals:**

- **"run FabB4_JtagPlace > PlaceJtag4 first"** unless all 7 parts sit at the new origins (0.002 mm, 0.01 deg). Its
  copper lands on the moved pads.
- **"found n of 62 tracks and m of 9 vias"** if the released copper is not exactly there.

If it refuses, stop.

**Tables.** `final/prove_scripts.py` read its RT / RV / T / V tables back and found them equal to
`final/final_plan.json` as multisets (62 / 9 / 104 / 20). Each of the 62 + 9 removal keys selects exactly one object on
`final/base_moved.json` and exactly one free track / via in an olefile parse of a scratch copy of the e7c1957d PcbDoc
(5691 tracks, 2059 vias; Board6 origin 0, 0). None of the 104 + 20 added keys already exists in either.

### Repour All

This step is required:

- The moved TH pads need antipads on both planes. JP3-3 (GND) needs its relief on L2 and JP4-3 (VCC3V3) on L5; the
  gate measured 4 spokes each.
- The old JP sites at x 64.30 leave stale voids.
- The 20 new and 9 removed vias change the antipads.
- C11-2 and R34-7 get new L5-Bottom microvias in their pads, which need plane antipads/connections on L5.

### RebuildConnRev4

Any survivor is a real open. Read the log and do not save.

### CheckRev4

Read-only. Besides the parts, pads, stacks, designators and copper keys, it checks that **exactly one free Top Overlay
"ZULU A7 2.2"** is at (37.70, 3.77) with size 1.30 / stroke 0.18 and that **no free "ZULU A7 2.7"** exists, and that X3
is still at (8.9000, 12.7000) rot 90 Top with its designator now hidden. Its AT / AV / RT / RV tables equal the plan
(104 / 20 / 62 / 9) and its 20 ViaCount sites equal `final/gates/final3/result_model.json` (8 sites with 0 vias left,
4 with 1, 8 with 2).

## 2. Laser vias (Python, board closed)

```
python -B tools/mark_microvias.py "Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc" --laser 0.30/0.15 --expect 1334
python -B tools/mark_microvias.py "Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc" --laser 0.30/0.15 --expect 1334 --verify
```

- **First command.** It marks the new lasers and writes `.pre-microvia`. It should list:

  | pair | count |
  |---|---|
  | Top -> L2-GND | 361 |
  | L2-GND -> L3-SIG | 319 |
  | L4-SIG -> L5-VCC3V3 | 320 |
  | L5-VCC3V3 -> Bottom | 334 |

- **Second command.** It must print **"verified 1334 Altium microvia record(s)"**.
- **Then** rename `.pre-microvia` to `zulu_a7_fab_b.PcbDoc.pre-microvia-jtag`, so the next run starts clean.

**Why 1334:**

- The base 1323 was measured read-only with `--verify` on e7c1957d.
- The plan's vias by type (the fix round moved the TCK Top-L2 + L2-L3 pair 0.10 mm west; no via type changed; the
  octilinear round changed tracks only):

  | type | added | removed | net |
  |---|---|---|---|
  | Top-L2 | 5 | 0 | +5 |
  | L2-L3 | 5 | 0 | +5 |
  | L4-L5 | 3 | 1 | +2 |
  | L5-Bot | 6 | 7 | -1 |
  | through 0.35/0.20 | 1 (TDI at (61.76, 3.72)) | 1 (GND at (1.75, 22.25)) | 0 |
  | buried 0.27/0.15 | 0 | 0 | 0 |

- So 1323 + 5 + 5 + 2 - 1 = 1334. This matches the gate's `lasers` check (final3: 1323 -> 1334) and
  `final/fab_predict.json`.
- No placement or ratsnest script adds or removes a via.

**If it says "REFUSED: found N",** do not force it. Find which via class differs.

## 3. Reopen, check and DRC

1. **Reopen the PcbDoc.** Do not repour; the planes were poured in step 3. Run **CheckRev4** again and expect PASS.
2. **Run Tools > Design Rule Check** in Batch with **Component Clearance ticked**. Use the same 32 rules as
   `docs/drc_j1_dot.drc`, the Rev 2 release report of 2026-12-07 with 0 violations. The rules include:
   - Clearance 0.09;
   - Hole To Hole 0.24;
   - Minimum Solder Mask Sliver 0.1;
   - Silk To Solder Mask 0.254 (IsPad);
   - Silk to Silk 0.254;
   - Component Clearance 0.254, and 0.05 for X2;
   - Un-Routed;
   - Net Antennae.
3. **Expect 0 violations and 0 warnings.** Save the report as **`docs/drc_rev4_jtag.drc`**.

   The 0 is a prediction from the model gates (gate final3, 2026-12-11, octilinear plan), not a measurement:

   | gate | result |
   |---|---|
   | official route_check, edge 0.30 | 0 |
   | in-process route_check, edge 0.40, SDRAM rules, X3 keep-outs | 0 |
   | drc_sdram | 34 -> 34, new 0 |
   | judge | new 0, open 0 |
   | copper minimum | 0.103 (moved JP3-1 pad to a VCC3V3 through via); new tracks 0.1045 |
   | new-copper edge minimum | 0.498 (JP4-1 pad) |
   | hole-to-hole minimum on a shared layer | 0.3803 |
   | sliver | 0 under 0.10, 27 under 0.11, 0 new |
   | silk, copper metric | 0 new findings |

4. **If the DRC is not 0, do not release.** These are the measured tight spots:

   | spot | measured | rule | margin |
   |---|---|---|---|
   | U7's Bottom pin-1 dot to the JP3-1 1.30 Bottom land (Silk To Solder Mask) | 0.255 | 0.254 | 0.001 |
   | X2[11-20] body to the C11-2, C12-2 and R35-2 pads (Component Clearance) | 0.070 | 0.05 | 0.020 |
   | JP3 pad extent to R34, JP4 pad extent to C13 (opposite sides) | 0.2481 / 0.248 | 0.254 | -0.006 |

   - **U7 dot.** No-PMOD has the same 0.255 and its DRC is 0.
   - **X2 body.** The same 0.070 exists in all three plans.
   - **JP pad extents.** JP3 and JP4 have no 3D body, so Component Clearance should use their pad extent. The gate
     marked this case "guess at Altium's no-body case". Two things suggest Altium does not flag it, neither proven:
     - The parts are on opposite sides (JP Top, R34/C13 Bottom).
     - No-PMOD carries the same JP3-R34 / JP4-C13 neighbours at its sites and its release DRC (`drc_x3_ko.drc`)
       is 0.

     If Altium flags them, the fix is a placement nudge. Do not waive them silently.

5. **Save again only if needed.** Save the board after the DRC only if Altium marked it modified. Then run
   mark_microvias `--verify` (1334) again.

## 4. Saved board == plan

```
FABB_PCB="Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc" FABB_MODEL=tools/route/rev4/jtag/final/model_saved_rev4.json \
  "C:/Program Files/KiCad/10.0/bin/python.exe" -B tools/route_model.py
python -B tools/route/led_port/compare_saved.py tools/route/rev4/jtag/final/base_moved.json tools/route/rev4/jtag/final/final_plan.json tools/route/rev4/jtag/final/model_saved_rev4.json
python -B tools/prune_stubs.py tools/route/rev4/jtag/final/model_saved_rev4.json
python -B tools/route_conn.py tools/route/rev4/jtag/final/model_saved_rev4.json
python -B tools/route/rev4/jtag/harness/sliver.py tools/route/rev4/jtag/final/model_saved_rev4.json
```

Expected results:

- **compare_saved:** `MATCH` with **pads 902, tracks 5733, vias 2070**. That is 5691 - 62 + 104 tracks and
  2059 - 9 + 20 vias, the same as the gate's `final/gates/final3/result_model.json` (md5 `024ff3fc`).
  - `base_moved.json` already holds the 7 parts on their new pads, which is why the plan has `moves: []`.
  - The unmoved board prints DIFFER on all 22 moved pads, so the check discriminates.
  - compare_saved keys pads by their Top-land w/h (1.524). The new Bottom 1.30 / Mid 1.408 lands are not part of
    the key; CheckRev4 proves them.
- **prune_stubs:** 0 tracks and 0 vias dead; open 0.
- **route_conn:** open connections 0 on 0 nets.
- **sliver:** this is the Rev 4 harness copy of Rev 3's `fix1/sliver.py`. It reads Rules6 and the saved Pads6 from
  the PcbDoc, including the new 1.30 Bottom land. Expect **0 webs < 0.10** and **27 < 0.11**, the same rows as the
  current board (gate final3: 0 new or changed).
- Write the model to `tools/route/rev4/jtag/final/`, not the default `tools/route/model.json`.

## 5. Release gates and fab facts

```
python -B tools/release_body_gate.py     # expect PASS, 0 fail; warnings 15 -> 18
python -B tools/mating_gate.py           # expect PASS, 0 fail
```

- **release_body_gate.** The 3 new warnings are X2[11-20]'s body to C11-2, C12-2 and R35-2 at 0.070. They are the
  same in plans A, B and C, and there are 0 overlaps.
- **mating_gate.** This was already measured on the model. `final/mating/mating_rev4.py` runs mating_gate's `judge()`
  on the board dump with the 7 parts moved, and gets PASS, 0 fails, 0 warns. X3's mouth is at the west edge, with
  0 hits. JP3 and JP4 do not match mating.json's connector_refs pattern `^(X|J|P|CN|USB)[0-9]+$`.

**Fab facts.** Regenerate the Gerbers and NC drill (G85 tick), then run `python -B tools/fab_facts.py`. Compare the
result with `backups/fab_facts.json.rev4-e7c1957d`. The expected values below come from `final/fab_predict.py`
(`final/fab_predict.json`, md5 `c68e8722`, from `gates/final3/result_model.json`), which uses fab_facts' own set logic
on the models. Its logic reproduced all 16 predicted facts of `tools/fab_facts.json` on the current board.

| fact | e7c1957d | after JTAG |
|---|---|---|
| through 0.35/0.20 (TXT vias; file incl. 60 pad holes) | 327 (387) | **327 (387)**: one removed, one added |
| Top-L2 0.30/0.15 (TX6) | 356 | **361** |
| L2-L3 0.30/0.15 (TX7) | 314 | **319** |
| L3-L4 buried 0.27/0.15 (TX3) | 409 | **409** |
| L4-L5 0.30/0.15 (TX9) | 318 | **320** |
| L5-Bottom 0.30/0.15 (TX10) | 335 | **334** |
| via_total | 2059 | **2070** |
| physical_hdi_sites | 887 | **891** |
| stacked_L2_L5_sites (full Top-Bottom) | 53 (31) | **53 (31)** |
| via_stacks top_l2_on_l2_l3 / l2_l3_on_l3_l4 / l3_l4_with_l4_l5 / l4_l5_under_l5_bottom | 298 / 115 / 125 / 306 | **303 / 115 / 125 / 308** |
| via_in_pad entries (L5-Bottom) | 141 (73) | **138 (70)** |
| through_vias_in_smd_pads | [] | **[]** |
| different-net projected hole overlaps | 6 | **6** (the same six rows; no new row) |
| JP3 / JP4 pad holes 1.016 | 3 / 3 | **3 / 3** (moved) |

- **Projected overlaps.** Plan C as first gated added a seventh row: TCK (Top-L2 + L2-L3 at (25.175, 12.30)) against
  SD-CLK (L4-L5 + L5-Bottom at (25.30, 12.30)), 0.025 overlap. The fix round moved the TCK pair to (25.075, 12.30):
  projected hole gap +0.075, so the count is back to the released 6 and `fab_predict.json` lists no new row.
- **Uncalibrated fact.** fab_predict's hole_touches_pad gives 134 on the current board against fab_facts' 133 (131
  predicted after), so I give no prediction for that fact.

**Then:**

- Rebuild the PCBWay packages.
- **CPL.** It changes on the 7 parts. JP3 and JP4 are through-hole and may not be in the CPL; check the assembly
  notes for hand-solder lines.
  **Correction (review 2026-12-11, finding netlist-4):** the CPL changes on the 5 SMD parts of this step (C11, C12,
  C13, R34, R35). JP3 and JP4 are DNS through-hole positions and are not CPL rows. Measured on the released CPLs: 10
  rows changed against Rev 2 in total, 5 per step.
- **Silk and drawings.** X3, R34, JP3 and JP4 no longer print their designators, as on no-PMOD. Check that the
  assembly drawing still identifies them.
- **Title.** Unchanged in this step ("ZULU A7 2.2"). The owner's "ZULU A7" (Top) / "REV 2.7" (Bottom) change belongs
  to the later J1-move / board-shortening step.

## 6. Re-generating the inputs (all read-only on the board)

```
python -B tools/route/rev4/jtag/final/fix_round.py      # final_plan_v1.json -> final_plan_v2.json (6a7741f2)
python -B tools/route/rev4/jtag/final/octi_round.py     # final_plan_v2.json -> final_plan.json (136bf037) + octi_round.json, about 90 s
python -B tools/route/rev4/jtag/final/fix_checks.py tools/route/rev4/jtag/final/base_moved.json tools/route/rev4/jtag/final/final_plan.json <out.json>
python -B tools/route/rev4/jtag/gate_jtag.py final3 tools/route/rev4/jtag/final/base_moved.json tools/route/rev4/jtag/final/final_plan.json tools/route/rev4/jtag/final/spots.json tools/route/rev4/jtag/final/gates/final3
python -B tools/route/rev4/jtag/final/indep_jtag.py final3 tools/route/rev4/jtag/final/base_moved.json tools/route/rev4/jtag/final/final_plan.json tools/route/rev4/jtag/final/gates/final3/indep
(cd tools/route/rev4/jtag/final && python -B fab_predict.py gates/final3/result_model.json fab_predict.json)
python -B tools/route/rev4/jtag/final/mating/mating_rev4.py
python -B tools/route/rev4/jtag/final/emit_rev4_copper.py --force
python -B tools/route/rev4/jtag/final/emit_rev4_scripts.py --force
python -B tools/route/rev4/jtag/final/prove_scripts.py <scratch dir> tools/route/rev4/jtag/final/prove_scripts.json
```

**Input md5s (octilinear round 2026-12-11):**

| file | md5 |
|---|---|
| `final/final_plan.json` (octilinear round) | `136bf03725683c330466db0c77f0d661` |
| `final/final_plan_v2.json` (fix round) | `6a7741f20fd449a5670586b28accd66c` |
| `final/final_plan_v1.json` (plan C as first gated) | `ae140a8b4ca6228a419a72fcbb9aba01` |
| `final/base_moved.json` | `273f5f2c0312ccc36f14b3bfea72df2a` |
| `final/spots.json` (title unchanged) | `746c75729507e28da7cc4736dd339d3e` |
| `final/spec.json` | `ec94a47a60037c1be4a02a55d5b36720` |
| `final/placement.json` | `fd9b01dc111b01d5abbaa062b7436d76` |
| `final/comps_jtag.json` | `9542bd0aa4309ef294f6e927262d8519` |
| `final/model.json` | `9a9804f5c5b0b281fd6f25b6ba5bd4c5` |
| `final/gates/final3/result_model.json` | `024ff3fce62585df47be5ccb7775f362` |
| `final/fab_predict.json` | `c68e8722521b5ded38fcf265b28fba67` |
| `final/emit_rev4_copper.py` | `c8c7b6ac47eaff34d10573c12d8939e1` |
| `final/emit_rev4_scripts.py` | `bb82b62f2d8d54dadb26864da9515267` |
| `final/fix_round.py` (now writes final_plan_v2.json) | `f43961ff09efbef2cefbb24927aa920e` |
| `final/prove_scripts.py` | `3a711a5ca8afb680c54ac68f1800e2fd` |
| `final/octi_round.py` | `df83da737f876666aeb58e68b1d99346` |
| `final/octi_round.json` | `e46ec6909e157f815330914dc638cecf` |
| `gate_jtag.py` (title-unchanged rule) | `b8b239baaf0b1ff1ac8b177c673b6ae0` |
