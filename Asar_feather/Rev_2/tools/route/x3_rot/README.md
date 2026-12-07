# x3_rot: X3 microSD turned to face the east edge (Asar Feather Rev 2)

**Applied 2026-12-06.** The R3 run below was applied in Altium. The saved board is MD5
`e9c20db0f5a9b5d4a6c516d41db688b7`, saved 2026-12-06 21:06:31, after a DRC at 9:05:26 PM with 0 violations and 0
waived (36 rules, Component Clearance on; `Rev_2/docs/drc_x3_rot.drc`). It has 1368 lasers (microvias), 315 buried
and 107 through vias, as planned. `post_apply.py` on `model_saved_e9c20db0.json` / `comps_saved_e9c20db0.json`:
POST_APPLY PASS. The release built on it is `Rev_2/docs/release_2026-12-06.md`; the applied state is recorded in
`Rev_2/docs/x3_rotation.md`. X3's CPL Mid Y is 11.4299 (pad-extent centre 11.42995), not the 11.4300 in the
follow-up list below. The rest of this file is the plan as it stood before the apply.

**Verdict: ready to apply in Altium (owner go-ahead needed).** Today the Hirose DM3D-SF (X3, Bottom, rot 90) has
its card mouth facing west, into the board. This is the same reversal as on the Zulu boards. The fix is a 180-degree
turn on the Bottom, from rot 90 to rot 270, placed by pad targets:

- the mouth sits 1.00 mm inside the east routed edge;
- the contact tails sit 0.50 mm inside that edge;
- the card stands 3.35 mm out.

The copper changes are confined to the X3 fan-in:

- the six SD nets;
- the five GND ties;
- the pin-4 laser;
- three foreign objects that sit in Hirose's no-conductive-trace areas or under the new pads.

Every offline gate passed. The board was then untouched (`d341acbe`).

The work follows `design_2026-12-04.json`, which records the owner decisions of 2026-12-04:

- origin (44.075, 11.455);
- R80 moved 0.10 mm south;
- both Hirose areas as Bottom keep-outs;
- SD-CMD keeps its R35 branch.

Everything in this folder was generated or measured by the scripts here (`sh gates.sh`, about 4.5 minutes, one
python process at a time). Nothing was typed in by hand.

**Script revision R3 (2026-12-06, after the independent review).** The plan, the rip set and every model are
byte-identical to the R2 run (same MD5s below). Two findings were verified and fixed:

- **F1 (confirmed).** The R2 place script took the R80 laser back through a `Var Found : IPCB_Via` parameter. No
  script that ran on this board passes an interface by Var; the 16-script proven corpus passes only Double, Boolean
  and String by Var. The precondition checked only the count, so a non-propagating Var would have let the moves run
  and then raised on `OldV.Net` with the board already changed. R3 returns the via as the function result (`ViaOne`,
  Nil unless exactly one matches: the FindVia / NetByName / FindPad pattern) and tests it for Nil before any change.
  `pas_check_x3` now has a signature gate (Var parameter types must be ones the corpus passes by Var, never an
  interface; function results must be types the corpus returns or an `IPCB_` interface), a Nil-guard content check,
  and a check that only the three current scripts sit in `tools/`. The run order now has a stop rule for every
  refusal or script error. All three scripts got new file names (Altium caches a compiled .pas by its file name).
  The copper and keep-out bodies are unchanged apart from the names and one header sentence. The R2 files were moved
  to `work/superseded_R2/` as `.txt`, so they cannot be run by mistake.
- **F2 (confirmed).** The Top-side bypass-site search used a generic 1.4 x 0.6 pad extent instead of this board's
  C0402 land. The land measured from C11 is two 0.70 x 0.90 pads at a 1.30 pitch (extent 2.00 x 0.90). With it,
  the R2 report's nearest site (49.425, 13.505) overlaps X5-MP2 (gap 0.000) and sits 0.052 from the pin-6 GND via.
  The corrected search finds **no** free Top site inside r 2.5. The recommendation is unchanged (see "Card VDD
  bypass").

## Inputs (MD5 asserted by build.py and gates.sh step 0)

| File | MD5 |
|---|---|
| `Asar_feather.PrjPcb/asar_feather.PcbDoc` (Rev 2 board, read through olefile only) | `d341acbe4150a2edb4f8f946449a4aa2` |
| `model_base.json` (route_model extract of a scratch copy) | `c60431339daae88b414bae0e773fd88c` |
| `../mount_fix/model_saved_d341acbe.json` (must be equal) | `c60431339daae88b414bae0e773fd88c` |
| `../body_gate/model.json` (equal as well) | `c60431339daae88b414bae0e773fd88c` |
| `../body_gate/comps.json` (comps_from_board of `d341acbe`) | `05e1901e709c5dce573cbece21d4f40e` |
| `design_2026-12-04.json` | the accepted design (not read by the scripts) |

### Outputs (deterministic, from the last `gates.sh` run)

| File | MD5 |
|---|---|
| `parts.json` | `145b26382822e7c86ec864cf245be140` |
| `rip.json` | `be3c4496d5f83af62a32f630fcbbc561` |
| `keepouts.json` | `62b19f5fcd2af06b0618c7aa5ee5a362` |
| `plan.json` | `535437ec06cf7852b5b1c589735dbe56` |
| `model_parts.json` | `dfefa1eccbd7049ef6779f0e92f58f27` |
| `model_placed.json` | `4ef20d8685f64fc6f0670f7cd0a43ddf` |
| `comps_after.json` | `814c303b8012113cbe31629b21a1fece` |
| `body_mech_x3.json` | `8c959a227f735f288856e6956dd0d971` |

## Plan deltas

### Placement (`AsarX3Place_R3`)

**X3 (DM3D-SF, Bottom):**
- Rotation 90 at (43.800, 11.405) goes to rotation 270 at (44.075, 11.455).
- It is placed by pad targets: pad 1 at (49.425, 8.255) and pad 8 at (49.425, 15.955).
- Its 3D body on Mechanical 13 moves from 38.075..49.525 x 5.430..17.380 to 38.350..49.800 x 5.480..17.430. Both
  boxes were measured from the board file (`work/body_measure.py`).
- The pad extent becomes 37.850..50.300 x 5.055..17.805.

**R80 (R0402, Bottom, rotation 90):**
- It moves 0.10 mm south. Pads go from (40.85, 3.25)/(40.85, 4.55) to (40.85, 3.15)/(40.85, 4.45).
- Its in-pad VCC3V3 laser (L5-Bottom, 0.30/0.15) is removed at (40.85, 3.25) and placed again at (40.85, 3.15).
- Its body moves to 40.60..41.10 x 3.30..4.30.

The schematic, BOM, footprint and designators are not changed, and X3/R80 stay NameOn/CommentOn False.

### Copper (`FeatherCopper_X3Rot_R3`)

The rip set is minimal: build.py found 21 tracks and 13 vias, and the finish_x3.py stub pass added 1 + 1, for
**22 tracks and 14 vias** in total. Each key matches exactly once in model_base, under three rules:
- exact match;
- emit_copper's 0.002 mm match;
- route_check's own removal rule.

| Net | Tracks removed | Vias removed |
|---|---|---|
| SD-DAT2 | 5 L4 + 1 Bottom stub | stack L4-L5 + L5-Bot (37.675, 14.95) |
| SD-DAT3 | 6 L4 | stack L4-L5 + L5-Bot (37.9, 13.675) |
| SD-DAT0 | - | stack L4-L5 + L5-Bot (37.825, 7.8) |
| SD-CMD | 1 Bottom (37.645, 12.62)-(37.75, 12.6); the R35 branch and junction stay | - |
| SD-CLK | 1 Bottom stub (37.30, 9.60)-(37.75, 9.95) | - |
| VCC3V3 | - | old X3-4 laser L5-Bot (37.75, 11.025) |
| GND | 5 Bottom 0.2 mm tie stubs | 5 through (39.58, 5.875), (39.58, 8.85), (39.58, 16.415), (45.575, 4.8), (45.75, 16.72) |
| CHAN-CLK | 2 Bottom (39.45, 7.3)-(43.075, 3.425)-(44.2, 1.9); this track overlaps the new G3 by 0.038 | - |
| FLASH-D00 | 1 Bottom (40.15, 7.0)-(45.7, 12.525), which crosses the long no-trace area | dead through via (45.70, 12.525) |
| ANALOG-IO1 | - | through (39.575, 12.85), inside the small no-trace area |

The additions are **92 tracks and 28 vias**:

| Net | Tracks added (count, mm) | Vias added |
|---|---|---|
| SD-DAT2 | L4 10, 15.62 | in-pad stack L4-L5 + L5-Bot at (48.80, 8.255) |
| SD-DAT3 | L4 12, 18.18 | in-pad stack at (48.80, 9.355) |
| SD-CMD | L3 9, 12.12 | buried L3-L4 + in-pad stack at (48.80, 10.455) |
| SD-CLK | L4 12, 15.21; Bottom 1, 1.91 | in-pad stack (48.80, 12.655); drop stack (38.625, 8.225) |
| SD-DAT0 | L4 14, 18.50 | in-pad stack (48.80, 14.855) |
| SD-DAT1 | L4 16, 20.21; Bottom 1, 0.025 (track end to via) | in-pad stack (48.80, 15.955); drop stack (37.775, 6.625) |
| VCC3V3 | - | X3-4 in-pad laser L5-Bot (49.425, 11.555) |
| GND | Bottom 5 x 0.2 mm dog-bone stubs (0.325-0.343) | 5 through, off-pad: (48.275, 14.125) pin 6, (50.175, 18.05) G1, (41.575, 16.725) G2, (40.075, 5.30) G3, (48.275, 6.55) G4 |
| CHAN-CLK | Bottom 7, 7.72 | - |
| FLASH-D00 | L3 1, 3.13; Top 4, 5.27 | Top-L2 + L2-L3 at (42.25, 9.325) |
| ANALOG-IO1 | - | buried L3-L4 + Top-L2 + L2-L3 at (39.575, 12.85); this replaces the through via, so there is no Bottom copper |

The pad order is reversed relative to U1, so the SD nets split by layer:
- **L4:** DAT2/DAT3 come in from the north band.
- **L3:** CMD.
- **Bottom to L4:** CLK/DAT0/DAT1 drop at x 37.8-38.6 and run along the south band and up the east strip.

Fences keep the two groups apart. The comparison with the design's scratch plan D shows the rip set is minimal:
plan D ripped 63 tracks and 20 vias and added 205 tracks and 39 vias.

### Via census and keep-outs

| Via kind | Base | Placed |
|---|---|---|
| through | 109 | 107 |
| laser (mark_microvias classes) | 1354 | **1368** (+21 plan, -7 plan; R80's laser is -1/+1) |
| buried L3-L4 | 313 | 315 |

**Keep-outs (`AsarX3Keepout_R3`):** two Bottom keep-out fills hold Hirose's no-conductive-trace areas. They are the
catalogue p.9 datums in the board frame, grown 0.05 mm for drawing tolerance (`design_2026-12-04.json`, plan step 3;
`KEEPOUTS` in `build.py`):
- LONG: 42.500..44.600 x 7.805..16.405 (datums 42.55..44.55 x 7.855..16.355);
- SMALL: 38.300..40.400 x 10.855..13.455 (datums 38.35..40.35 x 10.905..13.405).

`gates_x3.py` (O) grows these boxes a further `grow_gate` 0.05 mm. Its 0.741 / 0.455 mm (gate table below) are
therefore measured 0.10 mm beyond the datums. From the fills, the nearest Bottom copper is 0.804 / 0.505 mm
(re-measured 2026-12-07 on `model_saved_e9c20db0.json`), the figures to compare with Rev 1's 0.112 mm.

`keepouts.json`'s "source" text says only "from the drawing datums". Read it as "from the datums, grown 0.05 mm".
The file was left byte-unchanged: it is a `build.py` output pinned above (`62b19f5f`), and the applied
`AsarX3Keepout_R3.pas` (`0b7763fa`) quotes that text in its header. A hand edit would be undone by the next
`gates.sh` run, and a `build.py` edit would make the next run rewrite the applied script.

X3's own pads are exempt from the script's pre-check. None of them is near: the nearest is X3-G2 at 0.602 mm from
LONG.

## SD lengths

These are the shortest copper path from the U1 ball to the X3 pad (gates_x3 S), with the total net copper alongside.

| Net | U1 -> X3 | Path before | Path after | Net copper before | Net copper after | Via sites |
|---|---|---|---|---|---|---|
| SD-CLK | V17 -> 5 | 24.05 | 40.42 | 24.32 | 40.87 | 6 -> 8 |
| SD-CMD | V16 -> 3 | 21.90 | 33.84 | 30.22 | 42.24 | 8 -> 9 |
| SD-DAT0 | W18 -> 7 | 27.01 | 45.21 | 33.24 | 51.74 | 13 -> 13 |
| SD-DAT1 | H19 -> 8 | 21.40 | 41.25 | 34.61 | 54.85 | 5 -> 7 |
| SD-DAT2 | P17 -> 1 | 23.03 | 36.48 | 24.24 | 37.69 | 4 -> 4 |
| SD-DAT3 | W16 -> 2 | 21.37 | 32.59 | 21.70 | 33.00 | 5 -> 5 |

All lengths are in mm.

- **Longest path:** 45.2 mm, about 0.30 ns at 6.7 ps/mm.
- **Spread:** 12.6 mm, about 85 ps. DAT0 runs 4.8 mm longer than CLK.
- **Why this is harmless:** the edges are LVCMOS33 SLOW-slew (about 2-3 ns), and the period is 20-40 ns (25/50 MHz),
  so every net stays electrically short and unterminated.
- **XDC:** do not raise the SD drive or slew.
- **SD-CMD:** keeps its R35 branch at about 34 mm (owner decision). 44 of its 45 old tracks are unchanged.

## Gates (`gates.sh` -> `gates.txt`)

| Gate | Result |
|---|---|
| inputs: board `d341acbe`; model extract = `mount_fix/model_saved_d341acbe` (`c6043133`) | equal |
| build (md5 pins, pad-target map, rip keys exactly once, keep-outs, models) | BUILD PASS |
| route (`router.py` as a library) + finish (plan_prune + stub pass) | 0 open (board and placed); FINISH PASS |
| route_check --clear 0.0762: control on base, then plan on model_parts | 0 violations, 0 open, PASS (both) |
| npth_gate 0.25, base / placed | PASS / PASS |
| hole_gate 0.24, base / placed | PASS / PASS |
| vip_check + vip_tight (no through via in or near an SMD pad), plan and placed | 0 / 0 / 0 / 0 |
| pad_gate X3 R80 (copper 0.0762, mask web >= 0.10, Rules6 expansions X3 0.04, R80 0.05, C3 0.02 kept) | PASS; webs X3-G1/X3-8 0.120, X3-G3/R80-2 **0.165**, X3-G2/X3-B 0.170 |
| newpad_gate X3 R80, base control / placed | min 0.0820 / 0.1173, PASS |
| float_gate | 0 new floating groups |
| body_check, base / placed | the same 5 pre-existing findings (U7/L3, X2/C101/C102/C139); X3, R80 and neighbours 0 |
| release_body_gate verdict (relgate_plan), base / placed | BODY_GATE PASS / PASS (0 fail, 5 warn) |
| K Level 1 r 2.50 at A-D (strict: every outer object and body) | Bottom: G4 to C **2.532**, G1 to D **2.532** (old X3-B 2.516 exception gone). Top: GND via (50.175, 18.05) 2.795 to D. Bodies min 2.540 (X2 headers), X3 body 2.89 |
| O keep-out fills grown a further 0.05 (datums + 0.10): Bottom copper inside | 0; nearest 0.741 (LONG) / 0.455 (SMALL) |
| E edge: new via lands >= 0.40, new tracks >= 0.30 | 0.450 (G1 via) / 0.525 |
| A SD vs ANALOG-IO0/1 >= 0.30 same layer, broadside <= 0.5 mm on L3/L4 (new copper) | closest new pair 0.337 (L3); new broadside runs 0. The base's 1.061 mm DAT2-under-ANALOG-IO0 run and the old X3-2/X3-3 pads 0.092/0.219 from the ANALOG-IO1 via are gone |
| P through via vs SMD pads (land gap >= 0.0762) | closest new 0.100 (G1 via to X3-G1); 0 under |
| M mask web R80-2/X3-G3 | copper 0.255, web 0.165 |
| D dangling ends of the touched nets | 0 new |
| S SI lengths | table above; R35 branch kept |
| L lasers | base 1354 (= saved board through mark_microvias' parser), placed **1368** |
| Bottom silk (SilkToSolderMask / SilkToSilk 10 mil) | 0 / 0 (X3 and R80 own no Bottom overlay tracks or arcs; all Bottom designators hidden) |
| 3D-body ComponentClearance (Rules6), X3 and R80 | 0 under; no other Bottom body within 1.0 mm |
| emit_scripts + pas_check_x3 (identifiers, members, signatures, scopes, guards, Nil guards, only the 3 R3 scripts in tools/, content = plan/parts/keep-outs, board facts) | PASS |
| pas_check_x3 control: 10 seeded defects (incl. a `Var Found : IPCB_Via` parameter and an un-Nil-guarded move) | FAIL (14) as expected |
| signature control on the superseded R2 place script | finds `ViaCount Var Found : ipcb_via`, as expected |
| V report: Top C0402 sites with the real land (review F2) | 657 clear of bodies/pads, 0 clear of copper (all blocked by the pin-6 GND via) |
| gates_x3 control on the untouched base | FAIL (6) as expected |
| post_apply.py self-test (model_placed + comps_after) | PASS |
| board after the run | `d341acbe` |

## Scripts (generated by `emit_scripts.py`; checked by `pas_check_x3.py`)

| Script | Procedure | MD5 (.pas) |
|---|---|---|
| `tools/AsarX3Place_R3.pas` / `.PrjScr` | `PlaceX3Turn` | `0b5c4fd294c59ae623a5429f90bd3372` |
| `tools/FeatherCopper_X3Rot_R3.pas` / `.PrjScr` | `PlaceX3Rot_R3` | `abc72806b02010507c877834c5e26ebd` |
| `tools/AsarX3Keepout_R3.pas` / `.PrjScr` | `X3KeepoutR3` | `0b7763fad41a10b753d2c12c77b7fdc4` |

Superseded and never run in Altium: the R2 set (place `8fe6ed68`, copper `895bf968`, keep-out `fa4799b7`), kept
as `.txt` in `work/superseded_R2/`. `pas_check_x3` fails if any x3_rot script other than the three above is in
`tools/`.

All three scripts share these rules:
- **Board guard.** They build the board path at run time from `Chr(92)`
  (`<sep>Rev_2<sep>Asar_feather.PrjPcb<sep>asar_feather.PcbDoc`). They refuse unless the path matches both the
  focused document's `DM_FullPath` and the current board's `FileName`.
- **Hygiene.** No backslash and no absolute path is written in them. They are LF only.
- **Proven API only.** They use only identifiers and members found in 16 proven scripts. These are the Rev 2 corpus
  plus `AsarMountPlace`, `FeatherCopper_MountFix`, `AsarMountSilk`, `AsarSeriesRBodies`, and Fab B's
  `FabB_X3Place` and `FabB_X3Keepout2`.
- **Proven signatures only.** Var parameters are Double, Boolean or String (the only types the corpus passes by
  Var). No interface is ever passed by Var. Interfaces come back only as function results, as the corpus does for
  Pad, Arc, Component, Net, Board and Track.

### PlaceX3Turn

It refuses, with nothing changed, unless all of these hold:
- X3 is DM3D-SF on the Bottom, at rotation 90, with its origin within 0.002 of (43.800, 11.405);
- X3 has exactly 14 pads, each with its net at its FROM centre within 0.002;
- R80 is R0402 on the Bottom at rotation 90, with both pads in place;
- the laser is found exactly once at (40.85, 3.25), and no via sits at (40.85, 3.15). `ViaOne` returns the via
  only when exactly one matches (otherwise Nil, with the count in the message), and the script refuses on Nil
  before `PCBServer.PreProcess`;
- each part owns exactly one Mechanical-13 body on its saved box (0.005).

It then turns and places by pad targets, and moves the laser. The laser is looked up again with `ViaOne` and is
removed and re-added only inside `If OldV <> Nil`. Afterwards it re-measures:
- all 16 pads (0.001, Bottom);
- X3's origin and rotation;
- both body boxes;
- the laser.

Any miss shows **DO NOT SAVE**.

### PlaceX3Rot_R3

This is emit_copper's output, with the literal guard replaced. It refuses unless `X3Placed` finds X3 pads 1 and 8
and R80-1 at their new centres.

It finds all 22 + 14 rip keys before removing anything. The re-run guard via is FLASH-D00 (42.25, 9.325); it is not
on the board.

### X3KeepoutR3

It refuses unless:
- X3 is at its new place;
- no such fill exists yet;
- no Bottom copper (other than X3's own pads) lies within 0.080 of a box. That distance is the 3 mil Clearance rule
  plus margin. Polygon pieces are skipped because they repour.

It then adds the two Bottom keep-out fills and re-counts them.

## Altium run order (done 2026-12-06; see "Applied 2026-12-06" at the top)

1. **Back up.** Close the PcbDoc in Altium. Copy `Asar_feather.PrjPcb/asar_feather.PcbDoc` to
   `Rev_2/backups/asar_feather.PcbDoc.pre-x3-rot` and check the md5 is `d341acbe`.
   - Make sure no `Asar_feather.PrjPcb/asar_feather.PcbDoc.pre-microvia` exists, because mark_microvias refuses while
     one does. There is none today.
2. **Open the board and focus it.** Then run the three scripts in order and read each report:
   1. `AsarX3Place_R3.PrjScr` / **PlaceX3Turn**.
      - Expect: "PlaceX3Turn OK ... 3 of 3 moves (X3, R80, laser); 16 of 16 pads within 0.001 mm; X3 and R80 bodies on
        Mechanical 13 at their new boxes".
   2. `FeatherCopper_X3Rot_R3.PrjScr` / **PlaceX3Rot_R3**.
      - Expect: "Moved 0 parts, removed 22 tracks and 14 vias, placed 28 vias and 92 tracks. Missing nets:." with no
        net named.
   3. `AsarX3Keepout_R3.PrjScr` / **X3KeepoutR3**.
      - Expect: "X3KeepoutR3 OK: 2 of 2 Bottom keep-out fills added (LONG + SMALL)".
      - In the Properties panel, check that the two fills are keep-outs on the Bottom Layer with the Via, Track and
        Copper restrictions ticked (the default for a new keep-out).

   **Stop rule for 2.1-2.3.** Each script must show exactly the expected report. Stop on anything else:
   - a "Refusing" message;
   - DO NOT SAVE;
   - an Altium script-error box (for example an undeclared name, or an access violation mid-way);
   - a report with other counts;
   - no message at all.

   Then close the PcbDoc **without saving** and reopen it. If in doubt, restore `backups/asar_feather.PcbDoc.pre-x3-rot`
   from step 1 and check the md5 is `d341acbe`. Do not re-run a later script on a board an earlier one left half
   done. The copper script removes 22 tracks and 14 vias before it adds anything, so an error mid-way leaves a
   half-ripped board in memory. A refusal changes nothing: fix the cause on a fresh, unsaved board and start again
   from 2.1.
3. **Repour All** (L2-GND, L5-VCC3V3). This step is mandatory: the fills still carry the antipads of the 14 removed
   vias, and have none yet for the new ones.
4. **Rebuild connections:** run `AsarSeriesRConn.pas` (RebuildConnections).
5. **DRC with Component Clearance and 3D bodies ticked.** Expect 0 violations and 0 warnings. Then **save and close**.
6. **Mark the microvias.**
   - Run `python tools/mark_microvias.py Asar_feather.PrjPcb/asar_feather.PcbDoc --expect 1368`.
   - Then run the same command with `--verify`.
   - Move the `.pre-microvia` backup it writes to `Rev_2/backups/`.
7. **Reopen the board, run DRC (expect 0/0) and save.**

### Expected transient DRC hits (online DRC between steps)

Batch DRC runs only at step 5, where 0 is expected.

**After PlaceX3Turn, before PlaceX3Rot_R3** (measured on model_parts, `newpad_gate` + route_conn):
- short: X3-A (no net) over a GND tie track (-0.100);
- short: X3-B (no net) over a GND through via (-0.055);
- short: X3-G3 (GND) over the CHAN-CLK track (-0.038);
- clearance: X3-A to a GND via (0.005);
- clearance: X3-B to a GND track (0.020);
- 12 unrouted connections on 8 nets: GND 5, VCC3V3 1, and one each on the six SD nets.

The copper script removes all of them.

**After the copper, before Repour All:**
- The five new GND through vias cross the old L5-VCC3V3 fill.
- The new L4-L5 and L5-Bottom lasers and the ANALOG-IO1/FLASH-D00 Top-L2 lasers land in the old L5/L2 fills, which
  have no antipads yet.

These show as short-circuit, plane-clearance and modified-polygon hits until Repour All.

**Lasers before step 6:** the lasers save as plain blind vias until mark_microvias runs. In the mount fix, DRC was 0
with unmarked lasers, so no DRC hit is expected from this. The step-7 DRC confirms the marked state.

Any other hit at step 5 means **stop**: close without saving and restore the backup.

## Post-apply proofs (after step 7)

1. **Extract the saved board.** Use KiCad's bundled python, as for every route_model run:
   `ASAR_MODEL=tools/route/x3_rot/model_saved_<md5>.json <KiCad python> tools/route_model.py`
2. **Re-derive the X3 body outline.**
   `<KiCad python> tools/comps_from_board.py tools/route/x3_rot/comps_saved_<md5>.json tools/route/x3_rot/body_mech_x3.json`
   This rebuilds the parts list with X3's body outline re-derived for Bottom rot 270: pad_ext
   [37.8501, 5.0549, 50.30, 17.805], off [0.4999, 0.4251, -0.50, -0.375], body [38.35, 5.48, 49.80, 17.43].
3. **Run the proofs.** From this folder:
   `python -B post_apply.py model_saved_<md5>.json comps_saved_<md5>.json`
   It checks:
   - **compare_saved MATCH against `model_placed.json`:** pads 880, tracks 4803, vias 1790, as rounded multisets.
   - **X3 re-derivation:** X3 is BOTTOM / 270 / DM3D-SF, and the saved pad extent equals `body_mech_x3.json` within
     0.002.
   - **gates_x3 on the saved board:**
     - Level 1 at the 4 holes, strict;
     - keep-outs, edge, ANALOG, via in pad and mask web;
     - lasers 1368;
     - all 28 vias and 92 tracks of the plan present.
   - **release_body_gate verdict:** BODY_GATE PASS.
4. **Install the new body outline (owner go-ahead).** Copy `body_mech_x3.json` over `tools/body_mech.json`; only X3
   and the note change. Without this, `release_body_gate` fails on mech_mismatch. Then run
   `python tools/release_body_gate.py` and expect PASS. Refresh `../body_gate/comps.json` from step 2.
5. **Release follow-ups.** These are outside this folder and outside this step:
   - `EXPECTED_MICROVIA_TOTAL` 1354 -> 1368;
   - through 109 -> 107 and buried 313 -> 315 in fab_facts / FAB NOTES;
   - the computed X3 sentence and CPL row (X3, 44.0750, 11.4300, Bottom, 270; R80 0.10 S);
   - the R80 guards;
   - a tab-free right short edge in the PANEL notes;
   - Hirose's 2-reflow limit for a Bottom X3;
   - the mating-gate port;
   - Gerbers/NC drill (G85 and the plated split ticked by hand), then rebuild both packages;
   - then Rev_1 with its own plan and keys.

## Card VDD bypass (report only)

**Path.**
- X3-4 (VCC3V3, 49.425, 11.555) goes through one in-pad L5-Bottom laser into the L5-VCC3V3 plane.
- The nearest VCC3V3 capacitor is **C11 pad 2 (Top, 47.95, 17.00), 5.64 mm away**. It reaches L5 through its own
  via.
- C3 (Bottom, pad 2 at 36.95, 12.08) is now 12.49 mm away; it was 1.7 mm before the turn. C12 is 13.51 mm away and C4
  13.64 mm.

**Engineering view.**
- The laser and the plane add well under 1 nH between pin 4 and C11. That is negligible for a 25/50 MHz SD
  interface.
- The real concern is the card's hot-insertion inrush, which the plane and the bulk capacitors upstream carry. Plan a
  hot-insertion brown-out check at bring-up (owner decision 8 in the design).

**Can C3 move within 2.5 mm of pin 4?** Not on the Bottom.
- Inside r 2.5 the X3 body covers everything west of x 49.80.
- East of the body there is only the 0.50 mm strip to the routed edge, and it holds X3's own contact tails (copper to
  x 50.30).

**On Top** (gates_x3 V, re-run with the real C0402 land after review F2):
- The X5 STEMMA QT body (46.05..50.30 x 6.70..12.70) covers pin 4 itself.
- The site search uses this board's C0402 land, measured from C11 (C3 carries the same land turned 90 degrees): two
  0.70 x 0.90 pads at a 1.30 pitch (extent 2.00 x 0.90) plus the 1.00 x 0.50 body. Every rectangle must clear Top
  bodies, pads, tracks and via lands by 0.10. The search covers a 0.025 grid in both orientations.
- 657 sites inside r 2.5 clear Top bodies and pads. They all lie in one pocket north of X5, with centres at
  x 48.225..49.500 and y 13.655..14.055.
- **None of the 657 clears copper.** All are blocked by this plan's own X3 pin-6 GND dog-bone through via at
  (48.275, 14.125). The closest to fitting is (49.500, 13.655), horizontal, 2.10 mm from pin 4. It is 0.051 from
  that via (it needs 0.10; the rule is 0.0762) and 0.105 from X5-MP2.
- The R2 report's "nearest site" at (49.425, 13.505) does not exist. With the real land it overlaps X5-MP2 (gap
  0.000) and sits 0.052 from the same via.
- **Option for the owner only, not planned.** Opening that pocket means moving the pin-6 GND via. A cap there would
  also need a VCC3V3 drop to L5. A through via would land on the Bottom inside X3's pad column, so the drop would
  need a Top-L2-L3 + buried + L4-L5 chain. Both changes would need a new route and gate pass.

**Recommendation:** not worth it for this revision. Keep C11 through the plane and do no BOM change. Plan a
hot-insertion brown-out check at bring-up.

## Residual risks and notes

- **Level 1 margin.** G1 and G4 are 0.032 mm from the hole radius. Place by exact pad targets only (the script
  does), and re-check on the saved board (post_apply).
- **Pre-existing SD to ANALOG pairs near U1.** 25 old pairs are under 0.30 mm (closest 0.087 on the Bottom: SD-DAT1
  against the ANALOG-IO1 via at (26.375, 6.475)), plus 2 short old broadside runs. They are outside the minimal rip
  set and not made worse.
- **Body warnings.** The 5 pre-existing warnings (U7/L3, X2/C101/C102/C139) are unchanged.
- **Keep-out restriction flags.** They are not scriptable with proven API. Check them in the Properties panel after
  X3KeepoutR3 (default: all).
- **Rotation preconditions.** PlaceX3Turn's rotation check reads `Component.Rotation`, and the file says 90. If
  Altium reports a bottom-side rotation differently, the script refuses with nothing changed.
- **New GND via near X5.** The G4 GND via at (48.275, 6.55) has its Top land 0.025 mm inside the X5 body's plan
  outline (y 6.70). It is tented copper under a plastic body: not a DRC object, and route_check / newpad pass.
- **Reflow.** The bottom-side DM3D uses both of Hirose's 2 reflow cycles: no third pass, no hot-air rework.
- **Panel.** The tails are 0.50 mm from the routed east edge, so no tab may sit on the right short edge.
