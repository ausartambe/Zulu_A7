# Fab B Rev 3: X1 between X2 pins 9/10, X4 between pins 29/30 (2026-12-09 .. 2026-12-10)

Owner's request: "make a fab b Rev_3 revision where X1 is between x2 header pin 9 and 10, and X4 is between x2 header
pin 29 and 30? X2 header pins gaps will have to updated on the schematics". Decisions taken with the owner:

- LD6 goes right of X1, by U2.
- The top silkscreen title is "ZULU A7"; "REV 2.6" goes on the bottom silkscreen.
- X2 ships loose as 2x PRPC009SAAN-RC + 2x PRPC011SAAN-RC (9 + 11 per row). Rev 2 used 4x PRPC010SAAN-RC.
- Scope: through the PCBWay release. Nothing is committed without the owner's yes.

Rev 3 started as a copy of Rev 2 at the 2026-12-07 release board (md5 `e7c1957d`, kept as
`backups/zulu_a7_fab_b.PcbDoc.pre-rev3`).

## What changed (measured against the Rev 2 2026-12-07 release)

| Item | Rev 2 | Rev 3 |
|---|---|---|
| X2 pad 10 (CHAN7, top row y 24.13) | x 36.83 | x 26.67 |
| X2 pad 30 (CHAN20, bottom row y 1.27) | x 36.83 | x 26.67 |
| X2 free grid positions per row | x 26.67-34.29 (between pins 10/11, 30/31) | x 29.21-36.83 (between pins 9/10, 29/30) |
| X1 micro-USB | (30.48, 21.2585) | (33.02, 21.2585), +2.54 mm, the Fab B Rev 1 position |
| X1 slots MS1/MS2 | (26.9799 / 33.9801, 23.9585) | (29.5199 / 36.5201, 23.9585) |
| X4 battery header | (31.39, 4.90) | (33.39, 4.90), +2.00 mm |
| LD6 (Top) | (35.20, 20.40) r180 | (35.50, 19.97) r180 |
| R136 (Top) | (36.00, 19.05) r90 | (35.60, 19.10) r0 |
| R84 (Bottom) | (30.85, 20.85) r0 | (32.15, 20.15) r180 |
| R86 (Bottom) | (30.85, 22.05) r0 | (31.75, 22.95) r270 |
| Top title | "ZULU A7 2.2" at (37.70, 3.77) | "ZULU A7" at (38.00, 3.77) |
| Bottom silk | none | "REV 2.6", mirrored, anchor (57.30, 15.90) |
| Mask | board 0.05 mm everywhere but U1/U2/X3/vias | plus SolderMaskExpansion_LD6 and _R84 = 0 mm (1:1) |
| Vias | 2,059 (327 through, 1,323 laser) | 2,076 (324 through, 1,337 laser) |
| USB_D_P / USB_D_N | 12.186 mm each | 14.726 mm each (+2.54 mm with X1), same 0.15/0.15 on Top, no vias |

No part was added or removed. Every X2 pad keeps its net, so the pin-to-net map and the FPGA constraints do not
change; only the physical x of pins 10 and 30 moved.

## Schematic

`tools/rev3_x2_sch.py --write --before-board --altium-not-on-rev3` rewrote 125 records on sheets 1 and 2: the X2
MANF#, SPEC and NOTE parameters on all 41 parts, 7 frame lines, and the X4 NOTE. The `--altium-not-on-rev3` flag
skips the "X2.EXE is running" refusal. It is safe only when Altium holds no Rev 3 document. The exclusive-open check
still runs.

`tools/rev3_x2_sch_proof.py`: ALL PASS. The netlist is identical (234 nets / 900 pins). MANF# reads
'2x PRPC009SAAN-RC + 2x PRPC011SAAN-RC', which matches `generate_jlcpcb_assembly.py`.

Schematic PDF: re-exported 2026-12-10 04:52 for the first build, then again at 06:10:47 for the re-issue (md5
`3ce87e97`, see below); 8 pages: 7 sheets plus the PCB print, no BOM, no OutJob. Page 3
reads "between pins 9 and 10 above and between pins 29 and 30 below". The Rev 2 copy is in
`backups/zulu_a7_fab_b_schematic.pdf.rev2-2026-12-07`.

## Layout

The layout workflow (`wf_001faa2a-d60`) ran three routing strategies, A, B and C. The judge chose **B**
(`tools/route/rev3/DECISION.md`; `final_plan.json` md5 `60c90c54`):

- 136 tracks and 30 vias removed; 122 tracks and 47 vias added; 24 nets.
- SDRAM is untouched apart from D3's through via, which was swapped in place for a filled L3-L4 + L4-L5 + L5-Bottom
  stack.
- C was rejected: it put CHAN25 0.322 mm from the edge, against the 0.40 mm router rule.
- A was rejected: it re-routed SDRAM D3 and added 25 more vias.

The script review workflow (`wf_832206c6-c7f`) found 0 confirmed defects.

Applied in Altium on 2026-12-10, in this order (`tools/route/rev3/APPLY.md`):

1. X2Pads3
2. Place3 (25/25 pads within 0.001 mm)
3. PlaceRev3: "Removed 136 tracks and 30 vias, placed 47 vias and 122 tracks"
4. X2Bodies3 (4 housings, 1x9 + 1x11 per row)
5. Silk3 (REV 2.6 ink 0.085 mm east of plan, accepted)
6. Repour All
7. RebuildConnR3 (0 remain)

Saved 03:50. `mark_microvias --expect 1337` gave 1337. compare_saved: MATCH. prune: 0 dead. route_conn: 0 open.

### Fix1: solder-mask slivers next to X1

The DRC after the apply found 4 Minimum Solder Mask Sliver violations. The model gates had not checked the mask:

| Pair | Web |
|---|---|
| LD6-A / X1-MH2 | 0.034 mm |
| LD6-K / X1-1 | 0.034 mm |
| LD6-K / X1-MH2 | 0.048 mm |
| R84-2 / X1-MH1 (Bottom) | 0.066 mm |

Moving LD6 alone cannot fix this. LD6-K sits between U2-49 (mask +0.035 mm) and X1-1 / MH2 (+0.05 mm), and the
two webs always sum to 0.1485 mm, so they cannot both reach 0.10 mm.

The fix (`tools/route/rev3/fix1/FIX1.md`, workflow `wf_82a1404b-8f3`):

- New rules SolderMaskExpansion_LD6 and SolderMaskExpansion_R84 at 0 mm, priority 1. The openings are 1:1 with the
  copper.
- LD6 moved -0.03 mm in y; its dot moved with it to (33.725, 19.945).
- No copper change and no repour.

Webs after the fix:

| Pair | Web |
|---|---|
| LD6-K / X1-1 | 0.1135 mm |
| LD6-A / X1-MH2 | 0.1261 mm |
| LD6-K / X1-MH2 | 0.1416 mm |
| R84-2 / X1-MH1 | 0.1364 mm |
| LD6-K / U2-49 | 0.135 mm |

Board-wide there are 0 webs below 0.10 mm; the 27 below 0.11 mm were all in the Rev 2 release. 1:1 openings on two
passives are standard practice, and this board already uses them on the U1 BGA. A geometric fix would have meant
re-routing next to the USB pair and U2. The FAB NOTES ask PCBWay not to enlarge the LD6/R84 openings (engineering
question 4).

The Altium scripts are:

- `tools/FabB3_Fix1.pas`, procedure Fix1: "Fix1 OK ... 4 pad mask caches invalidated"
- `tools/FabB3_Fix1Check.pas`, procedure Fix1Check: PASS
- `tools/FabB3_Fix1Conn.pas`, procedure RebuildConnF1: 0 remain

**Fix1 board.** Saved 2026-12-10 04:46:36: MD5 `491e5e8de8b2460b0f1ee14c8848881b`, SHA-256 `485A9730...5AF8` (the
first build; superseded by the parameter ECO below, which changed no copper). Checks on it:

- mark_microvias `--verify`: 1337.
- route_model: pads 902, tracks 5677, vias 2076.
- compare_saved against the Fix1 twin: MATCH.
- prune: 0 dead. route_conn: 0 open.
- sliver: 0 below the rule.

**DRC 04:47:28: 0 violations, 0 warnings, 32 rules**, including Component Clearance and the mask-sliver rule
(`docs/drc_rev3_fix1.drc`).

## Release (2026-12-10)

The release was built twice on 2026-12-10. The first build (04:49-05:01, board 491e5e8d) is kept in
`backups/rev3_first_build_2026-12-10/` and was never sent. The independent review then found the PcbDoc's X2/X4
parameters out of sync with the schematic; the re-issue (06:05-06:15, board 5482fda2) is the release. See "Independent
review and re-issue" below. The figures in this section are the re-issue's unless they say otherwise.

**Exports:**

- Gerbers 06:08:39 (first build 04:49:16).
- NC drill 06:09:07 (first build 04:50:13), with G85 ticked by hand (it resets every time).
- Drill counts: TXT T02 324, T04 2, T05 58; TX3 415; TX6 363; TX7 317; TX9 320; TX10 337; microvias 1337.
- The slots are at (29.5199, 23.9585) and (36.5201, 23.9585).

**Gates:**

- release_body_gate: 0 fail, 15 warn. All are X2 bottom housings 0.060 mm from bottom parts, the same class as Rev 2.
- mating_gate: PASS. X1 face 0.71 mm past the north edge; X4 plug south; X3 west.

**Fabrication.** `fabrication/Zulu_A7_Fab_B_Rev_3_PCBWay_Fabrication_2026-12-10.zip`:
`FAB_B_REV_3_PCBWAY_FABRICATION_RELEASE PASS`, 23 entries, SHA-256 `F0E053FB...7D573DAF` (first build `FA373500...2DF2C342`).
The FAB NOTES are a first
issue: the Rev 3 changes are measured against the Rev 2 2026-12-07 release (facts, parts, pads, texts and package).

Compared semantically with the Rev 2 package, every export changed except GM and LDP. The LDP differs only in its
PCB-path header.

**Assembly.** `assembly/Zulu_A7_Fab_B_Rev_3_PCBWay_Assembly_2026-12-10.zip`: `ASSEMBLY_RELEASE PASS`, SHA-256
`111A0895...4794DE54` (first build `C4AA60E4...06622283`).

- 72 BOM lines: 69 placed plus 3 ship-loose.
- 199 CPL rows. Against Rev 2, the CPL differs only in the LD6, R84, R86, R136, X1 and X4 rows.
- The BOM differs only in the X2 strips and LD6's cathode x (34.70).
- Re-issue against the first build: BOM and CPL byte-identical; the notes differ only in the PCB SHA-256; both drawings
  changed (the label and pin-1 dot fixes below).

**Board illustrations.** `docs/board_illustration_top.png` and `_bottom.png` were re-rendered from the Rev 3 board.
`tools/route/illustration/base.json` is the Fix1 model and `comps.json` was re-read with comps_from_board. The Rev 2
pictures and inputs are in `backups/illustration_rev2/`. The first render of the bottom view did not show REV 2.6; a
re-run did, and is identical to a traced render. Top-row X2 pins 1 and 4-9 have no silk label, as on Rev 2: U4/Q1 sit
in that label row.

**Tools changed for the release:**

- `fab_notes.py`: the Rev 3 note. It is measured against `tools/fab_facts_rev2_2026-12-07.json` (Rev 2's
  fab_facts.json, byte for byte) and `tools/route/rev3/release_rev2_2026-12-07_components.json` (parts, X1/X2 pads and
  free texts read from the Rev 2 release board).
  - New refusals: the six moved parts and only those; X2 pads 10/30 only; both titles; 1:1 LD6/R84 flashes in
    GTS/GBS; the changed exports.
  - New engineering question 4 (LD6/R84 1:1), with the webs measured by `route/rev3/fix1/sliver.py`.
  - The LDP compare ignores the path header.
- `package_fabrication_release.py`: date, hashes, drill table, microvias 1337.
- `generate_jlcpcb_assembly.py`: both dates are 2026-12-10.
- `board_illustration.py`: RELEASED_MD5.
- Pre-edit copies are in `backups/*.pre-rev3-release`.

**Housekeeping.** The Rev 2 package copies that came over with the folder were moved from `fabrication/` and
`assembly/` to `backups/rev2_release_2026-12-07/`, so no Rev 3 step can pick them up.

## Independent review and re-issue (2026-12-10)

**Review.** Workflow `wf_a433e6d6-6dd`, four lenses, each finding checked by an adversarial verifier:

- fabrication/CAM;
- schematic/netlist;
- layout/electrical;
- assembly/mechanical.

Verdicts:

| Finding | Verdict | Action |
|---|---|---|
| The PcbDoc still held Rev 2's X2 MANF# ('4x PRPC010SAAN-RC'), X2 SPEC/NOTE and X4 NOTE. `rev3_x2_sch.py` edited the SchDocs outside Altium and no ECO followed. | **major**, confirmed | Parameters-only ECO; new gate (below) |
| Bottom drawing: the red X2 label hid R86's designator (Overview and West Detail) | minor, confirmed | Generator fix |
| The X2 note frame on sheet 2 clipped 4 of its 14 lines, so the Rev 3 strip split, THREE grounds and VU lines never printed (Rev 2 clipped the same way) | pre-existing, confirmed | Frame grown, text reflowed to 12 lines |
| Top drawing: X1's outer pin-1 dot sat on LD6 | nit | Generator fix. The new read-back check found 3 more dot clashes in the first build (X4's on U2, U7's on C149, U8's on C167); all 4 are fixed. Only X1/LD6 is new in Rev 3; the other three are in Rev 2's released drawings too (regenerate them only if Rev 2 is re-ordered) |
| `headers_ship_loose.md` said no Rev 3 package existed; `component_validation.md` cited the moved Rev 2 FAB NOTES | nit | Fixed (`bom_audit.py` re-run: 2 lines changed) |
| CHAN12 Bottom out-and-back at 26.9 degrees near X2-10 (an acid trap, same net) | nit | **Accepted.** No copper change after DRC 0 for a same-net feature that CAM fills. 83 such junctions already exist (84 in Rev 2) |
| New VU segment 0.100 mm from the pasted X4-2 GND pad, with 0.05 mm of mask cover | nit | **Accepted.** It is the board's 0.10 mm class, and Rev 2 already has VBATT 0.101 mm from R102-2 GND. EQ 2 already asks PCBWay about mask registration. A 0.05 mm shift brings the opening edge to the copper edge but exposes no copper |
| VBUS under the X1 shell 0.098 mm from the MH1 land (Rev 2: 0.120 mm) | nit | **Accepted.** Same class, pre-existing geometry |
| LD6/R84 0.16-0.20 mm pad-to-pad from X1/U2 pads | nit | **Accepted.** The mask dams are at least 0.11 mm; Rev 2 has 0.10 mm pairs with no dam; AOI is required by the notes |
| X1-5 microvia 0.0066 mm (projected) from an N$BTN buried via; L5 plane slivers +2 | nit / pre-existing | **Accepted.** No shared layer, and the 7-overlap EQ 5 policy is unchanged. The prior PCBWay HDI order had the same plane class with no query |
| Duplicate X2 designator on two ship-loose BOM lines | nit | Kept. **At quote time, check that PCBWay's parsed BOM shows 2 + 2 strips of two MPNs** |
| Schematic title blocks print no revision (pre-existing on every Zulu board) | pre-existing | Not changed; owner's call |

**Fixes.** Workflow `wf_f067ab9e-109`: three workers, each with an adversarial verifier, all `ok`. Then, in Altium:

1. Closed the Rev 3 project without saving. The open PcbDoc had only DRC state; the PrjPcb and CAMtastic documents
   were also not saved.
2. `python -B tools/rev3_x2_frame_sch.py --write --altium-not-on-rev3` grew frame RQLMHDNL from 1189..1269 to
   1194..1293 (99 units) and reflowed it to 12 lines. Facts are kept; "as in Rev 1" is dropped. Backup:
   `backups/zulu_a7_2.SchDoc.pre-rev3-x2-frame`. `rev3_x2_sch_proof.py` gives ALL PASS, with a new height check
   (8.02 units per line, measured from the PDF) and a 10-unit room check. The netlist is unchanged.
   - **Do not re-run `rev3_x2_sch.py --write`.** It would restore the clipped 14-line frame.
3. Reopened the project. Sheet 2 shows all 12 lines.
4. Ran Design > Update PCB Document. The ECO offered 37 rows. **Only the 2 parameter rows were executed:** X4 NOTE,
   and X2 MANF#/NOTE/SPEC. Unticked:
   - 15 Design Item ID changes (C-GENERIC / R-US library IDs);
   - 10 net-class removals and the USB diff-pair removal (the known trap);
   - 5 component-class adds;
   - 4 supply-net rule changes.
5. Saved 06:05:33: **MD5 `5482fda227a01d7fcce53c3bcf4cffd1`, SHA-256 `B537F7F9...555C`**. The old save is in
   `backups/zulu_a7_fab_b.PcbDoc.pre-eco-491e5e8d`, recovered from Altium's History zip.

**The re-saved board against 491e5e8d:**

- `param_sync_gate`: PASS (207 designators, 2454 parameters). Exactly 4 values changed (X2 MANF#/NOTE/SPEC, X4 NOTE)
  and no comment changed.
- route_model: identical (902 / 5677 / 2076).
- Pads6, Vias6, Arcs6, Regions, Polygons, Texts6, Fills6, Components6 and ComponentBodies6 are byte-identical.
- Tracks6 is identical as a set (Altium re-ordered it). PrimitiveGuids holds the same GUIDs, re-indexed with that
  re-order; each GUID stays with its track.
- Other stream differences, all benign:
  - FileHeaderSix: the per-save file GUID;
  - Board6: layer-cache flags and HASHKEY ordering;
  - Rules6: the two Fix1 mask rules' legacy LAYER field normalised from UNKNOWN to TOP, like every other rule;
  - DRC options: the report path was cleared;
  - Texts/Data: uninitialised padding.
- mark_microvias `--verify`: 1337.
- fab_facts: identical to the first build except the source hash.

**DRC 06:07:26 (report header): 0/0, 32 rules**, Component Clearance in batch (`docs/drc_rev3_eco.drc`).

**Exports after the save.** Gerbers 06:08:39 and NC drill 06:09:07 (G85). Their content is identical to the first
build except G04 comments and report dates; the drill files are byte-identical.

**Schematic PDF 06:10:47:** 8 pages, md5 `3ce87e97`. Page 3 prints all 12 frame lines. The first-build PDF is kept
in `backups/rev3_first_build_2026-12-10/`.

**New gate.** `tools/param_sync_gate.py` compares every component parameter and comment between the SchDocs and the
PcbDoc. It covers multi-gate parts, `{}` escapes and %UTF8% values. Results:

- the first-build board: exactly the 4 differences;
- Rev 2: PASS;
- 12/12 mutation tests pass.

`fab_notes.py`, `generate_jlcpcb_assembly.py` and `package_fabrication_release.py` all refuse before writing any
release output while it finds a difference. (The generator runs the body and mating gates first; they write only
their own scratch models under `tools/route/`.)

**Drawing fixes.** In `generate_jlcpcb_assembly.py`:

- `x2_label_spot()` puts the X2 label on the first clear spot along its row.
- `outer_dot_spot()` moves a part's outer pin-1 dot to the next side that is clear.
- `validate()` reads both PDFs back with pymupdf. It refuses on overlapping words, or on a pin-1 dot on another
  part. It would have caught the first build.

**Verification of the re-issue.** Workflow `wf_733d402f-993`, three adversarial verifiers (board/CAM,
schematic/gate, assembly/docs), all `ok`. Nothing above nit was found. The confirmed points include:

- 99 of 107 OLE streams are byte-identical. The other 8 are explained: 4 parameter values plus save artefacts.
- The GBS/GTS flashes for R84 and LD6 are still 1:1 after the Rules6 LAYER normalisation.
- CAM is semantically identical to the first build.
- Drill hits match the board vias one-to-one.
- No order number is in either zip.

The documentation nits were fixed. The rest are open below.

## Not done / open

- **Committed on master 2026-12-10, not pushed.** The repository is public, and the order number must
  stay out of every file.
- The Wurth 11-pin second source 61301111121 in `tools/bom_audit.py` is unverified and marked "verify before
  ordering". The 9-pin 61300911121 was found.
- `tools/FabB_SyncBodies.pas` is the Rev 2 sync script. It refuses on Rev 3 because the moved parts fail its
  placement check, so it was left as is. The Rev 3 X2 bodies come from `FabB3_X2Bodies.pas`.
- Top assembly drawing page 3 (East Detail): X4 straddles the window edge since its 2 mm move. Its pad-1 dot and
  outer dot are drawn in the page margin, west of the window. Polarity on the Overview and West Detail is correct.
  Bottom page 2 has the same pattern for U3 (since Rev 2). Generator fix for a later issue: draw the dots only where
  the window holds pad 1, and make `drawing_clash_problems()` require each pad dot on a drawn pad. Also make it
  compare the counts it finds with the counts drawn: today a colour change would empty its lists and pass silently.
- `param_sync_gate.py` hardening: refuse if a Footprint/System PrimitiveParameters group is ever non-empty (all
  207+207 are empty today), and compare the component Description (0 differences today).
- The Rev 2 released drawings carry the X4/U2, U7/C149 and U8/C167 outer-dot clashes. Regenerate them only if Rev 2
  is re-ordered.
- Line-ending trap (inherited from Rev 2): `generate_jlcpcb_assembly.py` md5-checks
  `tools/route/sync_altium/sync_data.json` as raw bytes. Git stores it LF, so a fresh Windows clone with
  `core.autocrlf=true` checks it out CRLF and the generator refuses. Fix in Rev 2 and Rev 3 together: a
  `.gitattributes` `-text` rule for md5-gated files, or hash with CRLF folded to LF.
