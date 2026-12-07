# X3 slot keep-outs, re-route and release (no-PMOD Rev 4, 2026-12-03)

Port of Fab B Rev 2's 2026-12-03 X3 work (master 39411a8, `Zulu_A7_Fab_B/Rev_2/docs/x3_3m.md`: "Review", "Slot
keep-outs: decided", "Fix check") to no-PMOD Rev 4. Board before: `Zulu_a7_no_pmod.PcbDoc` md5 `f13a8769`
(backup `backups/Zulu_a7_no_pmod.PcbDoc.pre-x3-ko`). X3 = 3M 2908-05WB-MG at (8.900, 12.700), rotation 90, Top.

**Status: DONE 2026-12-03.** Board after: md5 `fe2af4f7d7e0307c632c470115b44772`, SHA-256 `55DAA08B...60CC30`
(saved 22:03:35, microvias marked). DRC 0 violations / 0 warnings with Component Clearance (`docs/drc_x3_ko.drc`).
The saved board equals base + plan exactly. PCBWay fabrication and assembly releases dated 2026-12-03 both PASS,
with the body and mating gates. Committed and pushed on branch `zulu-a7-no-pmod` on 2026-12-07 (owner's yes).

## Why

The 3M 2908 is an open-frame socket: its eight contact springs deflect down into slots that are open to the board.
A Top track or via land under a slot sits under a moving, card-loaded spring with only solder mask in between, and
the spring tips are at the card's potential. TS-2197-02 also marks a "pattern prohibition area" under the shell's
GND flange. On f13a8769, 30 copper objects (36 box rows) sat in or within 0.09 mm of those areas:

| Box | Rows | Box | Rows |
|---|---|---|---|
| SLOT1 | 7 | SLOT5 | 6 |
| SLOT2 | 7 | SLOT6 | 0 |
| SLOT3 | 4 | SLOT7 | 4 |
| SLOT4 | 5 | SLOT8 | 2 |
| X3STRIP | 1 | | |

## Keep-outs (Top layer, board mm; Altium Clearance 0.09 mm around each)

| Name | x0 | y0 | x1 | y1 |
|---|---|---|---|---|
| X3STRIP | 3.50 | 19.35 | 16.30 | 19.95 |
| SLOT1 | 9.30 | 10.43 | 12.95 | 11.09 |
| SLOT2 | 9.30 | 11.53 | 13.35 | 12.19 |
| SLOT3 | 9.30 | 12.63 | 12.95 | 13.29 |
| SLOT4 | 9.30 | 13.73 | 12.95 | 14.39 |
| SLOT5 | 9.30 | 14.83 | 12.95 | 15.49 |
| SLOT6 | 9.30 | 15.93 | 12.95 | 16.59 |
| SLOT7 | 9.30 | 17.03 | 12.95 | 17.69 |
| SLOT8 | 9.30 | 18.13 | 12.95 | 18.79 |

Slot geometry: TS-2197-02 sheet 2 on 3M's 405.06 pt rear datum. Each slot is 0.60 mm wide. It runs from the mouth
at board x 9.356 to the tip-cap apex at x 12.75 (slot 2: 13.15). Box: x from 9.30 (mouth less 0.05 mm drawing
tolerance) to 12.95 (slot 2: 13.35); y = contact y ± 0.33. Fab B's review corrected the datum, so these boxes start
at x 9.30, not at the 9.45 of Fab B's first release. X3STRIP starts at x 3.50, so the 0.09 rule does not hit G2.

## Re-route

Tools are in `tools/route/x3_ko/`:

1. `prep.py` writes the boxes, conflicts and rip list. The rip takes 21 tracks and 17 vias (4 of them through).
2. `mkmodel.py` builds the router's start model. It removes the 66 tracks and 32 vias the rip leaves dead.
3. `manual.py` adds the hand-placed VU copper.
4. `rx.py` is Rev 4's router at 0.40 mm board edge.
5. `compose.py` builds the plan: rip, plus dead copper, plus hand copper, plus the router output. It prunes to a
   fixpoint with prune_stubs and Fab B's deadbranch (read-only).
6. `gl.py` straightens the new copper to 0/45/90°, using Rev 4's 2026-11-27 gloss on new chains only.
7. `final.py` removes the vias this plan leaves with copper on one layer only.
8. `check.py` is the gate.

`base_model.json` is a frozen copy of `tools/route/release_gate/model.json` (f13a8769, md5 117717d8), because a
release run rewrites that file.

**VU (LTC3556 PowerPath VOUT, about 0.8-1 A), placed by hand.** The rip split VU into three islands:

| Island | Holds |
|---|---|
| 1 | U8-24 VOUT side |
| 2 | U8-11 VIN3, U8-18 VIN2, X2-22 |
| 3 | C148-2, the VIN3 10 µF bypass, which sits under SLOT2 |

- **Island 1 to island 2:** a 0.40 mm Top track, octilinear, at least 0.65 mm west of the slot boxes. It meets two
  island-1 through vias, (8.45, 12.2) and, by a branch, (7.05, 11.325). A second via beside (8.45, 12.2) has no room
  (L4 PWR_SW1, the U8 pad row, the C167 pads, Top SD-CMD).
- **C148 to U8-11:**
  - Two Bottom-L5-L4-L3 microvia stacks sit at C148-2's south edge, at (11.6, 11.35) and (12.0, 11.35).
  - An L3 strip 1.10 mm wide (the PcbDoc's VU inner Width minimum) runs from them to a Top-L2-L3 stack at
    (12.0, 9.8).
  - From that stack, 0.40 mm Top copper lands on the island-2 track 0.1 mm from the (11.925, 9.3) VU column over
    U8-11.
  - The strip cannot end on the column centre: its 0.55 mm end cap would cross TCK on L3 (y 8.825), and VU on L3
    cannot be narrower than 1.10.

**Signals (router).** Run 2 routed SD-DAT3, SD-CLK, SD-DAT0, SD-DAT1, USB5V0 and LD4_A around the hand VU copper.
Run 4 routed PWR_CHRG alone at 3 M expansions, after run 2 failed it at its default budget. PWR_CHRG is an LED sink
(a few mA). It changes layer more than the old route did: LD4_A has to cross it next to LD4, and the A5–A7 via row
closes the Top channel south of LD4.

| Net | Length before (mm) | Length after (mm) | Vias before | Vias after |
|---|---|---|---|---|
| LD4_A | 19.0 | 18.9 | 3 | 3 |
| PWR_CHRG | 20.1 | 21.9 | 11 | 11 |
| SD-CLK | 47.4 | 47.8 | 12 | 12 |
| SD-DAT0 | 70.1 | 53.7 | 24 | 16 |
| SD-DAT1 | 49.0 | 49.3 | 13 | 15 |
| SD-DAT3 | 55.1 | 48.2 | 17 | 12 |
| USB5V0 | 53.7 | 53.6 | 15 | 15 |
| VU | 98.1 | 101.2 | 28 | 29 |

The SD lines stay within 6 mm of each other (about 40 ps): irrelevant at 25/50 MHz.

**Plan.** `tools/route/x3_ko/final_plan.json` (md5 `0458191b`):

- Removes 87 tracks and 53 vias; adds 86 tracks and 43 vias; 8 nets.
- Track length: 136.1 mm added, 154.1 mm removed.
- Vias, added / removed:

  | Via type | Added | Removed |
  |---|---|---|
  | through | 1 | 6 |
  | Top-L2 | 7 | 10 |
  | L2-L3 | 7 | 13 |
  | L3-L4 buried | 10 | 10 |
  | L4-L5 | 9 | 7 |
  | L5-Bottom | 9 | 7 |

- Board totals: 1986 vias become 1976; through vias 313 become 308; 0.30/0.15 lasers 1290 become 1285.
- The one new through via (LD4_A, (7.50, 17.725)) is clear of every SMD pad and at least 0.63 mm from G1/G2.

## Gates (`check.py tools/route/x3_ko/final_plan.json`): CHECK PASS

| Gate | Result |
|---|---|
| G1 emit_match | every removal key hits exactly one object; no duplicate or zero-length additions |
| G2 route_check | 0 violations, 0 open; new copper ≥ 0.40 mm from the edge |
| G3 widthcheck (PcbDoc Width rules) | 0 of 86 |
| G4 prune_stubs / route_conn | 0 dead, 0 open |
| G5 exact full-board DRC (rev2 judge) | 34 → 34, NEW 0 |
| G6 through via in or touching an SMD pad | 0 new. The base's two stay: GND (32.35, 16.575) in U2-EP and GND (32.475, 9.025) in X4-2 |
| G7 X3 | 0 Top copper within 0.09 mm of the 9 boxes; 0 new through vias under 0.63 mm from G1/G2 |
| G8 | USB_D_P/N identical; no thin power track |

## Altium (DONE 2026-12-03, one X2.EXE, only the Rev 4 project)

| Step | Result |
|---|---|
| Script `tools/FabBCopper_X3Ko.PrjScr`, **PlaceX3Ko** (generated by `emit_delta.py`, md5 `ad2215d4`; refuses unless every removal key selects exactly one object) | "Removed 87 tracks and 53 vias, placed 43 vias and 86 tracks. Missing nets:." |
| Script `tools/NoPmodX3Keepout.PrjScr`, **X3Keepout** (from `emit_keepout.py`; refuses if any Top copper other than X3's own pads is within 0.09 mm of a box) | "X3Keepout OK: 9 Top keep-out fills added (X3STRIP + SLOT1-8)", so Altium's own check of the placed copper found nothing in the boxes |
| `tools/NoPmod_Repour.PrjScr` | "Repoured 2 polygons." |
| `tools/FabB_RebuildConnR2.PrjScr` | "removed 0 connection objects; 0 remain after re-analysis" |
| Save (PcbDoc only), close | 22:03:35, md5 `afa1ae44` |
| `mark_microvias.py --laser 0.30/0.15 --expect 1285` (base 1290, less 37 removed lasers, plus 32 added) | 1285 found, the 32 new ones marked; md5 `fe2af4f7`, SHA-256 `55DAA08B...60CC30` |
| Reopen, DRC with Component Clearance | 22:05:37: 0 violations, 0 warnings, the same 32 rules as `docs/drc_r4_note.drc` (`docs/drc_x3_ko.drc`) |
| `route_model.py` extract vs `base_model.json` + `final_plan.json` (Fab B `led_port/compare_saved.py`, read-only) | MATCH: 880 pads, 4901 tracks, 1976 vias; prune_stubs on the extract: 0 dead tracks, 0 dead vias |
| Gerbers / NC drill | 22:10:33 / 22:12:04. "Use drilled slot command (G85)" had reset to off again and was re-ticked; the SlotHoles file has the 2 G85 slots |

Sheet 3 was edited on disk at 18:27, before this Altium was started (18:47), so Altium holds the edited sheet; only
the PcbDoc was saved. The Altium session still has two unsaved CAMtastic documents and the G85 tick in the project's
NC drill setup: close them without saving.

## fab_facts on fe2af4f7 vs `tools/fab_facts_2026-11-27_f13a8769.json`

| Fact | f13a8769 | fe2af4f7 |
|---|---|---|
| Via objects | 1986 | 1976 |
| Through / Top-L2 / L2-L3 / L3-L4 / L4-L5 / L5-Bottom | 313 / 350 / 313 / 383 / 303 / 324 | 308 / 347 / 307 / 383 / 305 / 326 |
| Laser microvias | 1290 | 1285 |
| Drill files vs board | 0 missing / 0 extra | 0 missing / 0 extra |
| Through vias in SMD pads | U2-EP, X4-2 (accepted) | the same two |
| Via-in-pad sites | 162 | 160: R108-2, R34-4, U8-5 removed; R34-1 new; X3-2's laser moved (6.300, 12.025) -> (6.575, 12.325) |
| Mask openings reaching a microvia | — | 2 more, both same-net: C148-2's opening 0.05 mm from the two new VU L5-Bottom stacks, hole not reached |
| Copper to edge, mask cover, different-net projected holes, mask over through vias | — | unchanged |
| Stacked L2-L5 sites (full Top-Bottom) | 46 (22) | 44 (20) |

## Release (2026-12-03)

- `fabrication/Zulu_A7_no_pmod_Rev_4_PCBWay_Fabrication_2026-12-03.zip`: `NO_PMOD_REV_4_PCBWAY_FABRICATION_RELEASE PASS`,
  23 entries, SHA-256 `2BC8020A...53502BC`. Body gate 0 fail and the same 18 warnings; mating gate 0 fail, 0 warn.
- `assembly/Zulu_A7_no_pmod_Rev_4_PCBWay_Assembly_2026-12-03.zip`: `ASSEMBLY_RELEASE PASS`, SHA-256 `BD2BA31A...71CA2BE3`.
  It has 70 BOM lines (69 placed, X2 loose), 2 DNS, 192 fitted (36 top / 156 bottom) and 192 CPL rows.
  - The CPL is byte-identical to 2026-11-27.
  - In the BOM only X3's line note changed: it now carries the reflow limit.
- The 2026-11-27 zips moved to `backups/*_2026-11-27_x3-ko_superseded.zip` (ignored by git; also in git history), so
  `fabrication/` and `assembly/` hold one zip each.
- Constants set:
  - `generate_jlcpcb_assembly.py`: RELEASE_DATE, FAB_ARCHIVE, ASSEMBLY_ARCHIVE.
  - `package_fabrication_release.py`: RELEASE_DATE, board hashes, EXPECTED_ROUND_DRILLS (TXT T02 308, TX3 383, TX6 347,
    TX7 307, TX9 305, TX10 326), EXPECTED_MICROVIA_TOTAL 1285.
  - `fab_notes.py`: RELEASE_DATE, SUPERSEDED_PACKAGE '2026-11-27', SUPERSEDED_FACTS
    `tools/fab_facts_2026-11-27_f13a8769.json`, EXPECTED_CHANGED.
- `fab_notes.py` changes beyond the constants:
  - **`cam_lines()` now resolves Gerber D-codes.** Altium renumbers every aperture when the aperture list changes, so
    a plain text compare called GM, GBS and GBP "changed". THIS ISSUE would then have told PCBWay that the outline and
    the bottom mask had changed while also saying "the outline is unchanged". With each aperture selection replaced by
    its definition, the measured change list is the six copper layers, the six round-drill files and the DRR.
  - Fab B's released note probably has the same over-report. Its own record (x3_3m.md, apertures resolved) found GM
    and GBS identical and GBP the same set in another order, yet its EXPECTED_CHANGED lists all three. Fab B was not
    touched here.
  - Fixed the wording "1 sites" in the via-in-pad sentence.
- THIS ISSUE reads as follows:
  - Copper is now kept out of the eight slots and the flange strip.
  - It names the nets that were re-routed, taken from the plan: SD card and LED nets, PWR_CHRG, USB5V0 and VU.
  - It gives the via counts by type, then the changed and unchanged exports. The outline is unchanged.
- The older CHANGES FROM NO-PMOD REV 3 sentence says the strip "is kept free of copper". It is now true. The
  X3Keepout check and the DRC found no Top copper within 0.09 mm of the strip.

## Text fixes (DONE)

**Sheet 3:** `tools/x3_review_sheet3_text.py` (Fab B's edits word for word); proof in `tools/x3_review_sheet3_proof.py`.

- Changes:
  - "(CMD0)" became "CMD8/ACMD41 reply".
  - The microSD and MASTER SPI BOOT frames now give the SD balls as U8/U7 (bank 34), C15/B15/A16 (bank 16) and L3
    (bank 35).
  - R9 is noted as removed; SDRAM A4 is on R3.
  - The pull-up text reads "4.7k (SD spec 10-100k)".
- Records 42, 43 and 17922 changed (Text only). Sheet 3 md5 went f44ba0de → 08c8bacb.
- Proof: ALL CHECKS PASSED.
  - Netlist identical: 226 nets, 878 pins.
  - Every ball matches the board's U1 pads and both XDCs.
  - The negative run fails as it should.

**Assembly notes and release gates:** ported from Fab B by the 2026-12-03 release-tool port.

- `mating_gate.py` and `mating.json`, with a new X5 JST-SM04B-SRSS-TB entry.
- `REFLOW_LIMITS`: X3 peak 250 °C, at most 40 s above 230 °C, checked against TS-2197-02.
- Edge and panel wording in `generate_jlcpcb_assembly.py`.
- The THIS ISSUE paragraph in `fab_notes.py`.
- Self-test on f13a8769: PASS. X3 faces west, 0.80 mm inside the edge; X5 faces east, 0.50 mm inside; X1 overhangs
  north by 0.71 mm.
- The reflow window is narrow. The CPG236 BGA wants a peak of about 235 °C or more, against X3's 250 °C maximum
  with at most 40 s above 230 °C. The notes ask PCBWay to profile the top side at X3.

## Not done / open

- Committed and pushed on branch `zulu-a7-no-pmod` on 2026-12-07, on the owner's yes: the PcbDoc, sheet 3, the
  outputs, the release folders, the tools and `tools/route/x3_ko/`. From `tools/route/x3_ko/work/` the plans, logs
  and release runs are kept; its ~850 KB board-model dumps (`m_*.json`, `saved_model.json`, `chk_*/result.json`,
  `chk_*/judge/result.json`) are git-ignored. `m_clean.json`, `saved_model.json` and the `chk_*` results can be
  rebuilt (`mkmodel.py`, `route_model.py` on the saved board, `check.py`); the router start models `m_man.json`,
  `m_r1b.json` and `m_r2b.json` are dropped, and their runs' outputs (`r1.json`, `r2.json`, plans) are kept.
- Reproducing: `compose.py` imports helpers from `Zulu_A7_Fab_B/Rev_2/tools/route/sync/` and the sheet-3 scripts
  import `schdoc`/`sch_netlist` from `Asar_feather/Rev_1/tools/`; both are on master, not on this branch. The md5s
  quoted here for text files (JSON, scripts) are of the Windows working copy (CRLF, core.autocrlf=true); an LF
  checkout gives other md5s for the same content. Binary hashes (PcbDoc, SchDoc, zips) are line-ending proof.
- `Imported zulu_a7.PrjPcb/Zulu_a7_no_pmod_schematic.pdf` (2026-11-27) predates the sheet 3 text fixes. It is not
  in either package.
- `docs/board_illustration_{top,bottom}.png` were not re-rendered. They are stylised, and `RELEASED_MD5` in
  `tools/board_illustration.py` still names 64aee8b3.
- The order-readiness review Fab B ran after its release (the "Review" and "Fix check" sections of `x3_3m.md`) has
  not been run on this release.

## Pre-existing items, not changed here

- GND through via at (0.875, 18.9): its land is 0.45 mm from G2, inside the 0.63 mm ring.
- Through vias in SMD pads: GND (32.35, 16.575) in U2-EP and GND (32.475, 9.025) in X4-2.
- Vias with copper on one layer only, on nets this change touched elsewhere:
  - USB5V0 through via (25.875, 21.725), Top only.
  - SD-DAT1 L4-L5 (14.95, 20.8), L4 only.
  - SD-DAT0 L5-Bottom (23.85, 18.4), Bottom only.
