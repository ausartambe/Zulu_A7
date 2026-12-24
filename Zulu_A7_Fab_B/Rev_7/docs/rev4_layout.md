# Zulu A7 Fab B Rev 4: layout changes and PCBWay release (2026-12-11)

## Purpose and scope

Fab B Rev 4 started as a copy of the Fab B Rev 2 board released on 2026-12-07 (PcbDoc md5 e7c1957d, kept as
`backups/zulu_a7_fab_b.PcbDoc.pre-jtag` and `.pre-rev4`). It has two goals:

- The DNS JTAG headers JP3 and JP4 move away from the Pmod end into a row above X3.
- J1 moves 1.27 mm west so that the board can be cut to **68.58 x 25.40 mm (2.70 x 1.00 in)**. Rev 2 is 69.85 x 25.40 mm
  (2.75 x 1.00 in).

This record covers the two layout steps applied on 2026-12-11 and the PCBWay fabrication and assembly release built
from the result.

The schematic did not change. Every SchDoc and the schematic PDF are byte-identical to Rev 2; the PDF md5 is 4c17ddff.

Final board: `Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc`
- md5 4ab7ce28cb7ca568449b1161e50ce5f9
- SHA-256 0B0AA0D043D0635BCC3B63C21105F2CF55483350DFB4B5B154E893270D3DAA08
- 5136896 bytes
- saved 07:38:31, laser vias marked 07:38:55

The release step did not write the board.

## What changed

### Step 1: JTAG (tools/route/rev4/jtag/APPLY.md)

JP3 and JP4 moved from the east end into a row above X3, near the north-west corner:
- JP3: (64.30, 21.68) -> (11.42, 21.00)
- JP4: (64.30, 3.72) -> (3.80, 21.00)

Five bottom-side parts moved with them:

| part | Rev 2 | Rev 4 |
|---|---|---|
| C11 | (5.30, 21.39) | (4.65, 22.34) |
| C12 | (7.60, 21.39) | (6.95, 22.34) |
| C13 | (2.60, 21.44) r0 | (2.15, 19.59) r180 |
| R34 | (11.42, 19.29) r0 | (14.42, 17.59) r90 |
| R35 | (9.90, 21.39) r0 | (10.57, 22.34) r180 |

- JP3 and JP4 have a local pad stack: the Bottom land is now 1.30 mm (square on pin 1, round on pins 2-3), Top and
  inner layers are as on Rev 2 (1.524 mm on Top), and the hole is 1.016 mm. The Bottom ring is therefore 0.142 mm, by
  design; the FAB NOTES ask PCBWay to accept it as drawn (ENGINEERING QUESTION 6).
- **Do not run Update From PCB Libraries on JP3 / JP4.** The project PcbLib footprint 1X03-NOSILK still has the full
  stack with a 1.524 mm Bottom land; an update would silently restore it, and against C11-1 / C12-1 / R35-1 that leaves
  about 0.13 mm of copper and a 0.03 mm mask web (finding netlist-5).
- **JP3 / JP4 pinout:** JP4 (west) = TDI, TDO, 3V3; JP3 = TCK, TMS, GND; the square land is pin 1. The 1V0 .. C12 silk
  above them belongs to X2, not to the JTAG holes. They take pogo pins or flying leads only: a 2.54 mm header does not
  fit (its housing would sit on X3's shell, and over JP4 it would reach the west edge).
- **C13 / C149 shared GND return (finding layout-2).** C13 lost Rev 2's own GND through via at (1.75, 22.25). Its GND
  pad now reaches the planes over a 1.60 x 0.40 mm Bottom strap into C149-1 and then C149's 0.70 x 0.30 mm strap to
  the through via at (5.10, 20.30) (measured on `j1/final/model_saved_j1.json`). For a 10 uF bulk capacitor that is
  about 1 nH more loop and is accepted.
- The designators of X3, JP3, JP4 (Top) and R34 (Bottom) are hidden.
- Copper: 62 tracks and 9 vias removed, 104 tracks and 20 vias added.
- Result: board 71aeb8df, DRC 0/0 (`docs/drc_rev4_jtag.drc`), body gate 0 fail / 18 warn (Rev 2: 15). The three new
  warnings are X2[11-20]'s housing to C11-2, C12-2 and R35-2 at 0.070 mm, as predicted in jtag/APPLY.md.

### Step 2: J1, outline and title (tools/route/rev4/j1/APPLY.md)

- **J1:** moved 1.27 mm west, (66.40, 12.70) -> (65.13, 12.70), r90, pin order unchanged. Pin 1 (square) is now at
  (63.86, 19.05); the inner column is at x 63.86 and the edge column at x 66.40. Its 0.40 mm pin-1 silk dot moved
  from (63.40, 19.05) to (62.13, 19.05).
- **Bottom resistors re-packed beside J1:**

  | part | Rev 2 | Rev 4 |
  |---|---|---|
  | R26 | (63.15, 5.65) | (63.15, 22.59) |
  | R29 | (63.15, 8.49) r0 | (61.10, 9.85) r180 |
  | R32 | (63.15, 11.33) r0 | (59.05, 9.85) r180 |
  | R90 | (63.15, 14.17) r0 | (61.10, 2.81) r180 |
  | R93 | (63.15, 17.01) r0 | (61.10, 22.59) r180 |

- **Outline:** the board is cut to 68.58 x 25.40 mm, with the east edge at x 68.58. The L2 GND and L5 VCC3V3 planes
  were pulled back to x 68.33 and stay 0.25 mm inside every edge.
- **Silkscreen:** the top title "ZULU A7 2.2" at (37.70, 3.77) became "ZULU A7" at (40.30, 3.77). The bottom
  silkscreen gained "REV 2.7", mirrored, at (49.00, 15.125). Fab B Rev 3 prints "REV 2.6" in the same style.
- **Copper:** 78 tracks and 23 vias removed, 70 tracks and 8 vias added.

### Net result against Rev 2

- Exactly 13 parts moved: the 7 above plus the 6 above. No part was added or removed, and no pad changed net. 44 pads
  moved, all on the moved parts.
- The two copper plans, composed in order, remove 140 tracks and 32 vias and add 174 tracks and 28 vias, on 25 nets.
  fab_notes.py checks that this equals a direct diff of the Rev 2 PcbDoc copper against the Rev 4 PcbDoc copper; it
  does.
- Via objects: 2059 -> 2055.

| via type | Rev 2 | Rev 4 |
|---|---|---|
| through | 327 | 321 |
| Top-L2 | 356 | 358 |
| L2-L3 | 314 | 316 |
| L3-L4 buried | 409 | 406 |
| L4-L5 | 318 | 319 |
| L5-Bottom | 335 | 335 |
| laser microvias | 1323 | 1328 |

## Apply results (from the two APPLIED.txt files)

**JTAG step**
- Altium save, then mark_microvias: 19 new lasers -> 71aeb8df (verify 1334).
- compare_saved: MATCH. prune_stubs: 0. route_conn: 0 open. Sliver: 0 below 0.10 mm, 27 below 0.11 mm.
- DRC: 32 rules, 0/0.

**J1 step**
- PlaceJ1Rev4, OutlineRev4, CopperRev4J1 and TitleRev4 all reported OK. The title read-back matched the prediction.
- Altium save at 07:38:31 gave 058756b3. mark_microvias then marked 6 new lasers -> 4ab7ce28 (verify 1328).
- After reopen: CheckRev4J1 PASS.
- DRC at 07:42:48: 32 rules with Component Clearance, 0 violations, 0 warnings (`docs/drc_rev4_j1.drc`, identical to
  the Project Outputs report).
- compare_saved and saved_outline: MATCH. Body gate 0 fail / 18 warn. Mating gate 0 / 0.

**Exports:** Gerbers 07:45:31, NC drill 07:46:16-17 (G85 slots).

**route_model.py fix (made during the J1 apply, before this release step).**
- The fault: `tools/route_model.py` put the model origin at the edge-box centre minus a fixed 34.925 / 12.7. That is
  correct only for a 69.85 mm board. On the 68.58 mm board it shifted every coordinate by +0.635 mm.
- The fix: the board size is now measured from the Edge.Cuts line end points, and the origin is the box centre minus
  half the measured size.
- Regression check: on the 69.85 mm pre-J1 board it reproduces `jtag/final/model_saved_rev4.json` byte for byte.
- md5 4395ef4c -> fdbd6ef4. The pre-fix code is the Rev 2 copy (`Rev_2/tools/route_model.py`).
- The release step did not change route_model.py.

## The release

### Exports and gates

- **Gerber and drill exports:** 07:45:31 and 07:46:16, both after the DRC (07:42:48), which came after the save
  (07:38:55). fab_notes.py refuses any other order.
- **param_sync_gate:** `PARAM_SYNC PASS: 207 designators, 2454 parameters compared`. Ported byte for byte from Rev 3;
  only its docstring was updated. It runs in fab_notes.py, in package_fabrication_release.py main() and in
  generate_jlcpcb_assembly.py main(), before any output is written.
- **release_body_gate:** PASS, 0 fail, 18 warn.
- **mating_gate:** 0 fail, 0 warn.
  - X1 mates north; its face stands 0.71 mm past the north edge.
  - X3 mates west, card opening at the west edge.
  - X4 mates south.
  - J1 mates up.
- **Mask webs:** the Gerber-calibrated sliver check on `j1/final/model_saved_j1.json` (whose copper and pads
  fab_notes.py proves equal to the PcbDoc) finds none below 0.10 mm.

### Fab facts against the prediction

`tools/fab_facts.json` was regenerated on the saved board: source md5 4ab7ce28, outline 68.58 x 25.40, GM matches the
PcbDoc, every drill file 0 missing / 0 extra.

It was compared with `tools/route/rev4/j1/final/fab_predict.json`. Every value matches except one:
- `via_in_pad_summary.hole_touches_pad` is 133 in the facts and 134 in the prediction.
- j1/APPLY.md documents this count as uncalibrated: the predictor counts one higher.

Other facts:
- via_total 2055; stacked L2-L5 sites 52 (30 full Top-Bottom); physical HDI sites 890.
- 141 via-in-pad sites (133 hole in or on the pad edge, 8 land only).
- No through via in any SMD pad.
- The 6 projected different-net hole overlaps are the same 6 as on Rev 2.

Changed against the Rev 2 facts (`tools/fab_facts_rev2_2026-12-07.json`, a byte copy of Rev 2's):

| fact | Rev 2 -> Rev 4 | reason |
|---|---|---|
| board_outline | 69.85 -> 68.58 | J1 step cut |
| copper_to_edge | Top west 0.500 -> 0.498; every other value unchanged | JP4-1's 1.524 mm Top land at x 1.26 |
| via and drill counts | see the table above | both steps |
| mask cover under 0.044 mm | 43 -> 42 | minimum 0.020 mm and the tightest pairs unchanged |
| 0.0762 mm track count | 4130 -> 4183 | |
| unstacked outer microvias | L5-Bottom 29 -> 28, not in pads 33 -> 34 | |

Via-in-pad sites:
- Removed: C13-2, R34-5, R34-6, R34-8.
- Moved: C11-2, R34-7.
- New: R26-1, R34-4, R90-2, R93-2.

Unchanged: mask over through vias and microvias, abutting through-via lands (10 vias / 11 contacts), minimum
spacing, the USB pair, the drill / mask / clearance rules, the component hole sizes, and the X1 holes and slots.

### Packages

**Fabrication:** `fabrication/Zulu_A7_Fab_B_Rev_4_PCBWay_Fabrication_2026-12-11.zip` (re-issued three times the
same day under the same name and date: after the release-build review, see "Review fixes and re-issue", after the
independent review, see "Independent review (2026-12-11)", and after the recheck nits, see "Recheck nits
(2026-12-11)")
- 203804 bytes, 23 entries.
- SHA-256 FFE63E807F6A774217E3F7D117E8E8A24C644320F78C45CD57B529E7DBAE7A3D
- Builder output: `FAB_B_REV_4_PCBWAY_FABRICATION_RELEASE PASS`
- The note `Zulu_A7_Fab_B_Rev_4_PCBWay_FAB_NOTES.txt` (588 lines) has SHA-256
  6D58786ABDF95CD6934FB8E6EBFB0FAC7CA6E5FC7F9BB398EB7B9BB67AA79391. Only this member differs from the
  independent-review issue; the 22 others are byte-identical.
- Independent-review issue (superseded by the recheck-nits issue, never sent): 203591 bytes, SHA-256
  EC113658AEEBB91724A635FD813EF09E35CF118846F91E35583E74F7C9F76664, note 579 lines, SHA-256
  A4395E9B4A1D3D33489B72AB5ED69FC5FAB603D8143D88D40C046963FCDC8386; both kept in `backups/rev4_polish_prev/`.
- First re-issue (superseded by the independent-review re-issue, never sent): 202716 bytes, SHA-256
  63B6135804A3200126A6C96DE51639E6A3A8C98205924BA516F6C0344C78BFA3, note 548 lines, SHA-256
  11DD9DF6C9C722D930AF7E2637ADF9A450B9F8FB217C74DF01089796846E67CE; both kept in
  `backups/rev4_review_reissue_prev/`.
- First build (superseded the same morning, never sent): 202607 bytes, SHA-256
  2795F8A318919F0E2BFD4ACD4E9727D9E386967C7F2F12D09334543B4113A60C, note 545 lines, SHA-256
  464B03F50A464875CFF971FB524990596E7CBC5E0401AA8F88B9880E73CBF142; both kept in
  `backups/rev4_first_build_2026-12-11/`.

**Assembly:** `assembly/Zulu_A7_Fab_B_Rev_4_PCBWay_Assembly_2026-12-11.zip`
- 307386 bytes, 5 entries (re-issued twice the same day, after the independent review and after the recheck nits;
  each time only the notes member changed).
- SHA-256 1E1330AF742B6CB447D7715B84860731B4BBA31DFA422A315610B4A5BCD717D7
- Builder output: `ASSEMBLY_RELEASE PASS`
- Notes `Zulu_A7_Fab_B_Rev_4_PCBWay_Assembly_Notes.txt` 268 lines, SHA-256
  0F218A3E0E46F7C062B125435764B78086CD83DBF2A5ADEDB7C3729D74FD44C6.
- Independent-review issue (superseded by the recheck-nits issue, never sent): 307371 bytes, SHA-256
  B3C245AA0CD77492095368569E289A3CC549ED77FEB8FB4649389B7D36DFB265, notes 268 lines, SHA-256
  A15998B81995DA289CDCC705AB68E8D8533B8BC3934C0DA864AB37A14E38CB31; kept with its five members in
  `backups/rev4_polish_prev/`.
- First issue (superseded, never sent): 307237 bytes, SHA-256
  9E7C9912FFC11A4740A9377E58EFB5A724C39B140D340489841AF8390C449EA7, kept with its five members in
  `backups/rev4_review_reissue_prev/`.
- Contents: 71 BOM purchase lines (69 placed + 2 ship-loose: J1 x1, X2 PRPC010SAAN-RC x4), 2 DNS lines (JP3, JP4),
  199 fitted designators (39 top / 160 bottom), 199 CPL rows.
- A second run wrote byte-identical files. After the first re-issue of the fabrication package it was run again: it
  validated the new fabrication zip and note and wrote a byte-identical assembly zip (same SHA-256). After the
  independent-review re-issue it validated the new fabrication zip, and a second run again wrote a byte-identical zip.
  After the recheck-nits re-issue it validated the new fabrication zip (FFE63E80), and a second run wrote a
  byte-identical zip (1E1330AF) and byte-identical members.

### Fabrication zip against the Rev 2 2026-12-07 package

Both packages have the same 23 members with Rev_2 renamed to Rev_4. Gerbers and drills were compared semantically
(`tools/cam_semantic_diff.py`).

| member | status | why |
|---|---|---|
| GTL, G1, G2, G3, G4, GBL | changed | re-routed copper, both steps; planes cut back at the east edge |
| GTS, GBS | changed | mask openings moved with the moved pads; the JP3 / JP4 Bottom openings are 1.400 mm (Rev 2 1.624 mm), the new 1.30 mm Bottom land plus the unchanged 0.05 mm expansion |
| GTO | changed | title text, the J1 dot moved, the X3 / JP3 / JP4 designators hidden |
| GBO | changed | R34 designator hidden, REV 2.7 added |
| GBP | changed | bottom paste of the moved bottom parts |
| GM | changed | the 68.58 mm outline |
| RoundHoles TXT, TX3, TX6, TX7, TX9, TX10 | changed | via changes; J1 / JP3 / JP4 holes moved |
| DRR | changed | new counts |
| FAB_NOTES | changed | rewritten for Rev 4 |
| GTP | unchanged in content | bytes differ, Altium renumbers D-codes. No top SMD part moved |
| SlotHoles.TXT | byte-identical | X1 did not move |
| LDP | unchanged in content | only the PCB-path header line differs |

fab_notes.py refuses unless the changed set is exactly this one.

### Assembly zip against the Rev 2 package

Both packages have the same 5 members.

- **BOM:** byte-identical.
- **CPL:** changes only on the ten moved SMD parts: C11, C12, C13, R26, R29, R32, R34, R35, R90 and R93. J1 is shipped
  loose and JP3 / JP4 are DNS, so none of them is in the CPL. R34's CPL row is its pad centroid (14.42, 18.39) r90.
- **Assembly notes changed in:**
  - names, date and PCB SHA-256;
  - the board size (68.58 x 25.40 mm, outline 0,0 to 68.58,25.40);
  - the panel line, which now says the 1x4 panel was approved for the 69.85 mm Rev 2 board and this one is 1.27 mm
    shorter;
  - the short-edge list: C13 1.20 -> 0.75 mm from the left edge; JP4 0.50 mm from the left edge, now listed as "bare
    plated holes, DNS" (see Tools); J1 still 1.24 mm from the right edge, shipped loose;
  - the via-in-pad parts list: 54 -> 56 parts (C13 out; R26, R90 and R93 in);
  - independent-review re-issue: C13 marked as an MLCC in the short-edge list and named beside C78 in the
    do-not-flex sentence; a tombstoning check asked for R90 / R93 (one-sided via-in-pad);
  - recheck-nits re-issue (N3): both C13 phrases now say its long axis is perpendicular to the score line, and the
    do-not-flex clause reads "C13's long axis is perpendicular to the left score line, its pads 0.75 mm inboard of
    it" (it no longer reads as C13 straddling the V-cut).
- **Drawings (Top and Bottom PDFs):** re-drawn. Each still has 3 pages. The detail windows are now 0-35.87 mm and
  32.72-68.58 mm (Rev 2: 0-36.5 and 33.35-69.85), so R136, R83, C6, C38 and R123 changed window. JP3 / JP4 now show
  as DNP in the West detail. The drawing read-back clash check ported from Rev 3 passes: no overlapping words, and no
  pin-1 dot touches another part.

### Leak scan

Scope:
- every file under Rev_4 modified on 2026-12-11 (951 files, this record included);
- every member of the zips among them (30);
- the text of the four assembly-drawing PDFs, extracted with PyMuPDF.

Each was searched for the PCBWay order prefix and for any e-mail address.

- **Order prefix:** 0 hits.
- **E-mail addresses:** two kinds of hit, neither personal.
  - PCBWay's public service address (the "Service" mailbox at pcbway.com). It appears in the assembly notes line "email this file to
    ... with the order number", in the generator that writes that line, and in the Rev 2 notes the same way. It is not
    the owner's address and is not new.
  - `+S@-.en` in the PcbDoc and its backup copies. This is binary noise that the pattern happens to match.

The order-number guards (SHA-256 only, no number in the files) also ran in fab_notes.py, the packager and the
generator.

Re-run after the review re-issue: 955 files modified on 2026-12-11 (the first-build copies in
`backups/rev4_first_build_2026-12-11/` included), 53 zip members, 4 PDF texts, now also searched for credential
patterns (password / api key / secret / token assignments, private-key blocks, GitHub, AWS, Slack and similar key
prefixes). Order prefix 0 hits, credentials 0 hits; the e-mail hits are only the two kinds above (PCBWay's public
service mailbox 3 times, the PcbDoc binary noise 11 times).

### Tools changed

Each edited tool was copied first to `backups/<name>.pre-rev4-release`. Every edited `.py` tool is LF (measured with
Python on the bytes, 0 CRLF), as in Rev 2 and Rev 3, and the line endings were kept. The regenerated
`tools/fab_facts.json` is CRLF (6091 lines), as Rev 2's and Rev 3's are; `tools/route_model.py` (changed during the J1
apply, not by the release) is CRLF too (86 lines), as Rev 2's and Rev 3's are.

| tool | change |
|---|---|
| `tools/fab_facts.py` | docstring: Rev 2 -> Rev 4 board |
| `tools/fab_facts.json` | regenerated (pre-release copy `backups/fab_facts.json.pre-rev4-release`, = Rev 2's, b0595a87) |
| `tools/fab_notes.py` | rewritten from Rev 3's version for Rev 4; see below |
| `tools/package_fabrication_release.py` | Rev 4 names and date, board hashes, OUTLINE 68.58, drill table, microvias 1328, PASS label, param_sync_gate, note outline check |
| `tools/generate_jlcpcb_assembly.py` | Rev 4 names and dates, BOARD_WIDTH 68.58, panel line, Rev 3 param gate and drawing-clash machinery, DNS plated holes in the short-edge list, docstring |
| `tools/board_illustration.py` | RELEASED_MD5 4ab7ce28, fallback title 'ZULU A7' at (40.30, 3.77), docstrings |
| `tools/route_inputs.py` | REGION and OUTLINE x1 68.58 |
| `tools/sync_altium_emit.py` | first build: BOARD_W 68.58 and its message. Review fix: back to Rev 2's 69.85 and message (the emitter is historical: its GUARD and TGT_MD5_PRESYNC name the Rev 2 board, and its output again equals tools/FabB_Sync*.pas except the GENERATED date line, checked in memory without writing); a comment says so and that the scripts must not be re-run on Rev 4 |
| `tools/sync_altium_verify.py` | first build: docstring outline line. Review fix: its outline check uses its own OUTLINE_W x OUTLINE_H = 68.58 x 25.40 (this folder's board) instead of the emitter's BOARD_W; the result on Rev 4 is unchanged (31 fail, same lines), and on the Rev 2 board (`backups/...pre-jtag`) it reports the 69.85 outline as a FAIL, so the check is live |

New files:

| file | what it is |
|---|---|
| `tools/param_sync_gate.py` | from Rev 3; code byte for byte (checked: everything after the docstring is identical), docstring updated (the review fix corrected its own "byte for byte" claim; first-build copy `backups/param_sync_gate.py.pre-rev4-release`) |
| `tools/fab_facts_rev2_2026-12-07.json` | the Rev 2 facts |
| `tools/route/rev4/release/snapshot_rev2.py` | reads the released Rev 2 PcbDoc |
| `tools/route/rev4/release/release_rev2_2026-12-07_components.json` | that PcbDoc's parts, 902 pads, 40 free texts and shown designators (equal to Rev 3's snapshot of the same board) |

**fab_notes.py.** It measures Rev 4 against Rev 2 and refuses, writing nothing, unless all of the following hold:
- the parameter sync gate passes;
- both titles are where described, and no other revision title is on the board;
- exactly X3, JP3, JP4 and R34 lost their designators;
- J1 has the Pmod host order shifted -1.27 mm;
- the changed exports are exactly the list above;
- the J1 dot is in the GTO at its new place and gone from the old one;
- every pad of an unmoved part is unchanged, and every net is unchanged;
- JP3 / JP4 have the 1.30 mm Bottom land with everything else as on Rev 2;
- the smallest component-hole ring is JP3 / JP4's 0.142 mm (the next is 0.196 mm, X2 inner layers);
- the sliver model is the saved board;
- the rules, via sizes, hole sizes, X1 and USB are equal to Rev 2;
- the outline is 68.58 x 25.40;
- exactly the 13 parts moved, J1 in x only;
- the DRC is 0 with Component Clearance;
- the export order is PcbDoc < DRC <= Gerbers <= drill;
- the composed copper plans equal the direct Rev 2 -> Rev 4 copper diff;
- the via arithmetic holds.

Notes that still hold were kept, and size and title mentions were updated. Rev 3's LD6 / R84 question was not
carried over.

**Not ported from Rev 3:**
- the X2 1x9 / 1x11 strip split;
- the LD6 polarity changes (Rev 4 keeps Rev 2's LD6 at rot 180);
- the X2-run changes in body_check / mating_gate.

These describe the Rev 3 board only. Not changed: `tools/route_model.py`.

### Illustrations

The Rev 2 pictures and their inputs were copied first to `backups/illustration_rev2/` (`board_illustration_top.png`,
`board_illustration_bottom.png`, `base.json` bb513e6c, `comps.json` b9029b84).

New inputs:
- `tools/route/illustration/base.json` is now `j1/final/model_saved_j1.json` (d0cc6615).
- `comps.json` was re-read from the board with KiCad (`comps_from_board.py`, 4f5d279e). Against Rev 2 it differs only
  in the rotation of C13, R29, R32, R34, R35, R90 and R93.

Both pictures were re-rendered:
- **Top:** the title "ZULU A7"; JP3 / JP4 above X3; the 2.70 in board. The same seven X2 pins have no silk label as
  on Rev 2.
- **Bottom:** "REV 2.7" and R1 as the only bottom silk.

## Review fixes and re-issue (2026-12-11)

The release-build review of the first build (workflow wf_f200c52e-fa6) found six nits and no blocker. What was done:

| # | finding | action |
|---|---|---|
| 1 | FAB NOTES said the mask openings "moved with their pads" but not that JP3 / JP4's Bottom openings shrank | **Fixed.** fab_notes.py measures the JP3 / JP4 openings on this GTS / GBS and the Rev 2 package's (one flash per pad centre, the land's shape, the same expansion on both boards, Top as on Rev 2; else it refuses) and the note now says: Bottom 1.400 mm (Rev 2 1.624 mm), the 1.30 mm land plus the unchanged 0.050 mm expansion; Top 1.624 mm as before |
| 2 | "Top/L3/L4/Bottom copper is 1.240 mm from the east edge" is only Top/Bottom; L3/L4 is 1.312 mm | **Fixed.** CHANGES now gives 1.240 mm (Top/Bottom) and 1.312 mm (L3/L4), was 1.240 / 1.312; PANEL says "at least" and adds "(Top/Bottom; L3/L4 1.312 mm)". fab_notes.py refuses if Top/Bottom stops being the nearest group |
| 3 | The LDP member's first line carries the local Windows profile path | **Left.** Same line as the Rev 2 package, which the owner accepted; not an e-mail, order number or credential. The packager archives Altium's export unchanged |
| 4 | Generator docstring said "eight" moved bottom-side CPL parts | **Fixed.** Now "ten" with the list C11, C12, C13, R34, R35, R26, R29, R32, R90, R93 (docstring only; the regenerated assembly zip is byte-identical) |
| 5 | param_sync_gate.py claimed "copied byte for byte" although its docstring was edited | **Fixed.** "copied from Rev_3/tools (code byte for byte; this docstring updated)"; the code after the docstring was checked identical to Rev 3's |
| 6 | sync_altium_emit.py paired BOARD_W 68.58 with a Rev 2 GUARD | **Fixed.** See Tools changed: the emitter is back to Rev 2's 69.85 with a "historical, do not re-run on Rev 4" comment; sync_altium_verify.py holds Rev 4's outline itself |

Only the FAB NOTES changed in the fabrication zip (the 22 other members are byte-identical to the first build); the
package was rebuilt (PASS, 23 entries) under the same name and date, as Rev 3 did for its same-day re-issue. The
assembly package did not change. The board, the exports and every gate result are those of the first build.

## Independent review (2026-12-11)

After the release-build review (wf_f200c52e-fa6: six nits, no blocker, fabrication re-issue 63B61358, see above), a
second, independent review ran on the released board and packages: workflow wf_f5461d16-e1a, four lenses (layout,
fabrication, assembly, netlist), each finding re-measured by an adversarial verifier. 18 findings: 1 major, 4 minor
and 11 nits after verification, 2 refuted; 3 of the reviewers' "minor" were downgraded to nit. The owner's decisions
were applied the same day with **no layout change**: the PcbDoc is still 4ab7ce28, and the Gerbers, drills, BOM,
CPL and drawings are byte-identical to the first build. Only the FAB NOTES and the assembly notes changed in the
packages (both re-issued under the same names and date, both PASS; see Packages).

| id | verified severity | finding (short) | disposition |
|---|---|---|---|
| fab-1 | **major** (confirmed) | JP3 / JP4 Bottom ring 0.142 mm is in PCBWay's high-difficulty bin and the notes gave CAM no instruction; the likely CAM pad-up breaks the 0.10 mm mask web to different-net bottom pads | **Fixed (notes).** ENGINEERING QUESTION 6: accept as drawn, DNS pogo / flying-lead holes, never wave- or reflow-soldered; do NOT enlarge the Bottom land or its 1.400 mm opening; tell us if it cannot be built as drawn. It names the six different-net pairs with webs re-measured on this GBS: JP3-1 / R35-2 0.140, JP3-2 / R35-1 0.140, JP4-1 / C13-2 0.160, JP4-2 / C11-1 0.140, JP4-3 / C149-2 0.150, JP4-3 / C12-1 0.140 mm (copper 0.240-0.260 mm); a 1.42 mm (8 mil ring) land would cut them to 0.079-0.099 mm. fab_notes.py measures all of it and refuses if it stops holding. Recheck N2 added the ring PCBWay's CAM sees on its drill size (about 0.067-0.092 mm), also accepted |
| fab-2 | minor (confirmed) | L2 / L5 plane edges 0.25 mm from the V-scored short edges, no pull-back permission | **Fixed (notes).** PANEL now permits CAM to pull the L2 / L5 plane edges back to 0.40-0.50 mm along the two short edges only (recheck N1: the note now gives the strips a pull-back leaves beside the west-edge voids and asks CAM to remove slivers under 0.10 mm). Measured on G1 / G4: within 0.50 mm of those edges there is plane copper only (edge 0.250 mm; at the west edge 0.161-0.209 mm strips outside the voids of JP4-1, X2-20, X2-40); the nearest other L2 / L5 copper is 0.508 mm (west) and 1.312 mm (east). fab_notes.py refuses if anything but the plane enters the zone |
| fab-3 | refuted | FINAL VERIFICATION "no edit between the DRC run and the save" stale | No change. The sentence states no order and is true: save 07:38:31, microvia mark 07:38:55, DRC 07:42:48, nothing written in between |
| fab-4 | nit | Record called the Bottom land "1.30 mm round" | **Fixed (record):** square on pin 1, round on pins 2-3 |
| layout-1 | minor (confirmed) | JTAG nets became T-nets with long stubs; DECISION.md's "lumped, source end" reasoning wrong (TDO stub at the receiver) | **Fixed (records).** Re-measured pad centre to pad centre (`tools/route/rev4/jtag/stub_lengths.py`, recheck N4; the first fix's 27.3 / 40.1 / 45.3 / 45.6 / 6.7 mm excluded pad entry): stubs TCK 28.3 mm at the driver, TMS 40.9, TDI 46.1, TDO 46.3 mm branching 7.1 mm from the U2-18 receiver (Rev 2: TCK 3.0, TMS 5.2, TDI / TDO in line); totals Rev 2 -> Rev 4 TCK 63.9 -> 88.3, TMS 49.8 -> 84.7, TDI 58.5 -> 104.2, TDO 62.9 -> 105.3 mm. Harmless because R4's 100 ohm plus pin capacitance makes an over-damped RC line; TDO's extra ~5-6 pF slows its edge by ~1 ns, irrelevant below ~15 MHz TCK, worth noting only for 30 MHz MPSSE read-back. No copper change; see jtag/DECISION.md |
| layout-2 | nit (confirmed) | C13 lost its own GND via; return shared with C149 | **Accepted, recorded** (Step 1 above) |
| layout-3 | refuted | No release document says JP3 / JP4 are pogo / flying-lead only | No change needed: the BOM, the assembly notes and mating.json already say so. The one-line usage note was added to this record anyway (Step 1) |
| layout-4 | nit (confirmed) | New silk (ZULU A7 on Top, REV 2.7 on Bottom) partly over tented via lands | **Accepted.** Vias are tented; legibility only. Not a regression: the layout verifier counted fewer Top via lands under silk on Rev 4 than on Rev 2 (54 vs 65; see the verifiers' notes below) |
| assembly-1 | nit (downgraded from minor) | R90 / R93 (0201) have a VCC3V3 laser via in one pad only: tombstoning risk | **Fixed (notes).** The via-in-pad bullet now names R90-2 / R93-2 and asks for a tombstoning check at AOI and on the first article; the generator measures the one-sided via on fab_facts and refuses otherwise. Accepted for this layout |
| assembly-2 | minor (confirmed) | C13 (10 uF 0603) 0.75 mm from the left V-cut with its long axis across the score line | **Fixed (notes).** The short-edge list marks it as a 10 uF 0603 MLCC and the do-not-flex sentence names it beside C78 (the first wording, "across the score line" / "C13 lies across the left score line, its pads 0.75 mm from it", could be read as straddling the cut; recheck N3 changed both to "perpendicular to the score line" and "its pads 0.75 mm inboard of it"). "Depanel with a supported cutter, not by hand-snapping" kept. Next layout: turn C13 90 degrees or move it more than 1.5 mm inboard |
| assembly-3 | nit (downgraded) | X2's north-row silk labels sit above JP3 / JP4 and read as JTAG names | **Fixed (record):** JP3 / JP4 pinout line in Step 1 |
| assembly-4 | nit (downgraded) | A 2.54 mm header does not fit JP3 / JP4 | **Fixed (record):** "pogo pins / flying leads only" in Step 1 |
| netlist-1 | minor (confirmed) | Hidden JP3 / JP4 NOTE parameter (SchDoc and PcbDoc) still describes the Rev 2 site | **Open** for the next schematic touch (Open points); no PCBWay effect |
| netlist-2 | nit | Same "1.30 mm round" wording as fab-4 | **Fixed (record)** |
| netlist-3 | nit | jtag/DECISION.md says mode 1 gave L5 a land where there was none | **Fixed (record):** Rev 2's G4 already flashed L5 lands 1.408 / 1.524 |
| netlist-4 | nit | Planning records still said "NOT run" / "nothing applied"; CPL counts 7 and 6 | **Fixed (records):** APPLIED banners on jtag/APPLY.md, jtag/DECISION.md, j1/APPLY.md, j1/DECISION.md; CPL counts corrected to 5 SMD parts per step, 10 in total (measured on the two released CPLs); J1 / JP3 / JP4 are not CPL rows |
| netlist-5 | nit | Local JP3 / JP4 pad stack differs from PcbLib 1X03-NOSILK; a library update would restore the 1.524 land | **Fixed (record):** "do not run Update From PCB Libraries" in Step 1 |
| netlist-6 | nit | fab_notes.py could only run from an ignored backup; 5 MB scratch boards not ignored | **Fixed.** fab_notes.py reads `../Rev_2/Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc` first and falls back to `backups/zulu_a7_fab_b.PcbDoc.pre-jtag`, md5 e7c1957d checked on either. `.gitignore` now ignores the 13 non-deliverables over 1 MB in `tools/route/rev4/` (listed below); nothing deleted |

**Verifiers' "missed" notes.**
- Layout (quoted from the layout verifier of wf_f5461d16-e1a, not re-measured here): no new problem. Two facts it
  added: (1) layout-4 is not a regression, since Rev 4 prints silk over fewer via lands than Rev 2, 54 against 65 on
  Top; (2) the only close via pairs among the added copper are laser vias of different nets on layer spans that do
  not overlap (for example TCK Top-L2 / L2-L3 at (26.725, 11.625) beside N$LD1A L4-L5 at (26.70, 11.80)). That
  pattern already exists: 56 close different-net pairs on Rev 2, 62 on Rev 4, and PCBWay has built Rev 2, so it is
  not a new class of risk. (The first version of this section reduced the layout note to "nothing new"; recheck N5.)
- Fab: every JP pair across the 0.14-0.16 mm Bottom webs is a different-net pair, VCC3V3 to GND and to VU included, so a lost web means a solder bridge, not only a starved joint (now in EQ 6). The old Open point said a PCBWay query would be answered with a larger Bottom land, which is wrong (corrected: accept as drawn). Checked clean: the JP holes (T5 1.016 PTH, 58 hits, as in the DRR), JP4-1 Top land 0.498 mm from the west edge, the save / DRC / export order.
- Assembly: nothing new. C13 is the only capacitor within 3 mm of a short edge that lies across it (C78 and C147 are parallel). The moved CPL rows are all non-polarised parts, so the r180 turns carry no polarity risk. The via-in-pad parts list matches the board. Evidence corrections: one-sided via-in-pad 0201s were already accepted on Rev 2 (verifier's census 28); R26 also gained an in-pad via on Rev 4, but on its signal pad (JA1), not on a plane, so it is not the plane heat-sink case and is not named; JP3 alone is blocked on Top only by X3's shell edge (about 0.09 mm).
- Netlist: 0 pad-net differences across 902 pads and 200 nets between Rev 2 and Rev 4. The JP3 / JP4 ComponentDescription is stale as well (now in the open point with the NOTE).

**Line endings.** The release-build recheck claimed the edited tools are CRLF. Refuted: measured with Python on the
bytes, every tool edited by the release and by this re-issue is LF (0 CRLF): fab_notes.py, generate_jlcpcb_assembly.py,
package_fabrication_release.py and the others in "Tools changed". `tools/route_model.py` (86 CRLF lines) and
`tools/fab_facts.json` (6091) are CRLF, as their Rev 2 and Rev 3 copies are. The edits kept every file's line
endings, `.gitignore`'s mixed endings included (the new block is CRLF like the block before it).

**Tools and records changed in this re-issue** (pre-edit copies of the three release tools are the existing
`backups/*.pre-rev4-release` files; the previous packages are in `backups/rev4_review_reissue_prev/`):

| file | change |
|---|---|
| `tools/fab_notes.py` | REV2_BOARDS fallback (netlist-6); `jp_bottom_neighbours()` measures the JP3 / JP4 Bottom webs on the GBS / GBL / GBP and the pad-up webs (refuses if no pair drops below 0.10 mm, if the drawn webs are below it, if any JP pin has a Bottom track, or if pin 1 is not square and pins 2-3 round); `plane_short_edges()` measures the L2 / L5 plane margin and anything else within 0.50 mm of the short edges on G1 / G4 (refuses on any non-plane copper there); EQ 5 mentions the pull-back; new EQ 6; PANEL pull-back paragraph |
| `tools/generate_jlcpcb_assembly.py` | `flex_caps()` (MLCCs across a score line, marked in the short-edge list and named in the do-not-flex sentence), `one_sided_vippo()` (R90 / R93 measured on fab_facts), validate() requires both and the supported-cutter line |
| `tools/route/rev4/jtag/DECISION.md`, `jtag/APPLY.md`, `j1/APPLY.md`, `j1/DECISION.md` | APPLIED banners; stub correction (layout-1); L5-land correction (netlist-3); CPL counts (netlist-4); j1/APPLY.md sections 4 and 6 marked superseded |
| `.gitignore` | the patterns below |
| this record | Step 1 notes, Packages, Tools changed line endings, this section, Open points |

**Ignored, not deleted (netlist-6).** `tools/route/rev4/**/*.PcbDoc` (`j1/scratch/pre_jtag.PcbDoc`, 5139456 bytes,
md5 e7c1957d, the Rev 2 release board; `jtag/B/np/np_copy.PcbDoc`, 4901888 bytes, md5 fe2af4f7, the no-PMOD Rev 4
board), `tools/route/rev4/**/*.npz` (`jtag/B/pics/free.png.npz`, 3569851 bytes) and ten debug renders over 1 MB by
name: `jtag/A/work/` base_moved_west.png, jtag_mid.png, rip_mid.png, rip_west.png; `jtag/B/pics/` jtag_E.png,
jtag_final.png, s1_jtag.png; `jtag/C/work/` full_L3.png, full_L4.png, tck_vm6.png. No record refers to them except
the j1 native inventories and scripts, which name pre_jtag.PcbDoc as a scratch input. `git check-ignore` confirms all
13 ignored and the records beside them not.

**Leak scan (re-run after this re-issue).** 964 files under Rev_4 modified on 2026-12-11, 81 zip members and 8 PDF
texts (PyMuPDF), searched for the PCBWay order prefix, any e-mail address and credential patterns. Order prefix 0
hits, credentials 0 hits. E-mail hits are only the two kinds described under Leak scan: PCBWay's public service
mailbox 5 times (the current and previous assembly notes, inside and outside their zips, and the generator), and the
PcbDoc binary noise described there 11 times (the PcbDoc, its backup and History copies, the scratch board copy, and
this record and its backup, which quote the matched bytes once each).

## Recheck nits (2026-12-11)

The adversarial recheck of the independent-review fix found no blocker and six nits. The lead engineer's decisions
were applied the same day, again with **no layout change**: the PcbDoc is still 4ab7ce28, and the Gerbers, drills,
BOM, CPL and both drawings are byte-identical to the previous issue. Only the FAB NOTES and the assembly notes
changed. Both packages were rebuilt under the same names and date (the third same-day re-issue of the fabrication
package, the second of the assembly package), both PASS; see Packages. The superseded zips and every member that
changed were copied first to `backups/rev4_polish_prev/`, with the pre-edit tools and records
(`*.pre-polish`).

| # | nit | fix |
|---|---|---|
| N1 | The PANEL pull-back permission could leave plane slivers beside the west-edge clearance voids (X2-20, X2-40, JP4-1) | **Fixed (FAB NOTES).** fab_notes.py computes the strip left at each void from the measured void distance (plane margin + strip) minus the pull-back. The note says that at 0.40 mm the strips are left 0.011 mm (X2-20, X2-40) and 0.059 mm (JP4-1) wide, and that at 0.50 mm the voids reach the new plane edge. It asks CAM to remove any plane sliver narrower than 0.10 mm that a pull-back leaves beside a clearance void |
| N2 | EQ 6 quoted the ring on the finished hole only; PCBWay's CAM computes it on the drill | **Fixed (FAB NOTES).** EQ 6 adds that the CAM ring on the drill (finished hole + 0.10-0.15 mm, a 1.116-1.166 mm drill) is about 0.067-0.092 mm on the 1.30 mm Bottom land, and that this is accepted as well. The values are computed from JP_HOLE / JP_BOTTOM_LAND and DRILL_ALLOWANCE. "Accept it as drawn and do NOT enlarge" is unchanged and still opens the question |
| N3 | "C13 lies across the left score line" could be read as straddling the V-cut | **Fixed (assembly notes).** The short-edge list now says "(10 uF 0603 MLCC, its long axis perpendicular to the score line)". The flex clause now says "C13's long axis is perpendicular to the left score line, its pads 0.75 mm inboard of it". Both come from `flex_edge_mark()` / `flex_reason()` with flex_caps() values. validate() requires both from the same functions and refuses any "across the ... score line". "Depanel with a supported cutter, not by hand-snapping." is kept |
| N4 | jtag/DECISION.md's table said "pad centre to pad centre" but mixed methods (Rev 2 TCK 2.2 mm) | **Fixed (records).** New `tools/route/rev4/jtag/stub_lengths.py` (read-only, LF) measures every row pad centre to pad centre. Rev 2: TCK 3.0, TMS 5.2 mm, TDI / TDO in line. Rev 4: TCK 28.3 at U2-16; TMS 40.9, branch 9.1 mm from U2-19; TDI 46.1, branch 11.4 mm from U2-17; TDO 46.3, branch 7.1 mm from U2-18. The table and the layout-1 row above use these values. Net totals are unchanged |
| N5 | This section reduced the layout verifier's missed note to "nothing new" | **Fixed (record).** Its two facts are in "Verifiers' missed notes" and the layout-4 row, quoted with attribution: silk over 54 Top via lands on Rev 4 against 65 on Rev 2; close different-net laser via pairs 56 -> 62, a pattern PCBWay has built |
| N6 | fab_notes.py: stale "1.30 mm round Bottom land" comment; docstring "(tracked in git)" | **Fixed.** The comment says square on pin 1, round on pins 2-3; the docstring says "(tracked on master)" |

**Files changed** (LF kept, measured with Python on the bytes):
- `tools/fab_notes.py`: N1, N2, N6, plus a RECHECK NITS docstring paragraph.
- `tools/generate_jlcpcb_assembly.py`: N3 and the docstring.
- `tools/route/rev4/jtag/DECISION.md`: N4.
- `tools/route/rev4/jtag/stub_lengths.py`: new.
- This record.

**Leak scan (re-run after this re-issue).** The scan covered 977 files under Rev_4 modified on 2026-12-11, 109 zip
members and the text of 12 PDFs (PyMuPDF), 1098 items in all. It searched for the PCBWay order prefix, any e-mail
address and credential patterns. Order prefix: 0 hits. Credentials: 0 hits. E-mail hits are only the two kinds
described under Leak scan:
- PCBWay's public service mailbox, 8 times: the current notes and the two superseded issues' notes (each inside and
  outside its zip), the generator, and its pre-polish backup.
- The PcbDoc binary noise, 12 times: the PcbDoc, its backup and History copies, the scratch board copy, and this
  record and its two backups, which quote the matched bytes once each.

## Open points

- **Panel approval.** PCBWay approved the 1x4 panel for the 69.85 mm board. The notes say plainly that this board is
  1.27 mm shorter. The assembly notes ask for the panel drawing before production; the order needs that
  confirmation.
- **JP3 / JP4 Bottom ring.** The Bottom ring is 0.142 mm by design, below the usual 0.15 mm PTH ring (PCBWay's
  high-difficulty bin). ENGINEERING QUESTION 6 asks PCBWay to accept it as drawn, and also the about 0.067-0.092 mm ring their
  CAM computes on the drill size. The answer to any query is **accept as drawn**, NOT a larger Bottom land: the positions are DNS pogo / flying-lead holes, nothing is soldered there, and
  a pad-up removes the 0.14-0.16 mm Bottom mask dams to C11, C12, C13, C149 and R35, a solder-bridge risk (VCC3V3 to
  GND included) in the Bottom reflow. A larger land would need those parts moved first (a layout change).
- **Stale JP3 / JP4 design text (finding netlist-1, open for the next schematic touch).** The hidden NOTE parameter
  of JP3 and JP4 (zulu_a7_4.SchDoc and the PcbDoc) still places the rows "17.96 mm away on the far side of the Pmod"
  with "0.09 mm to a 1x3 strip's body", and their ComponentDescription (SchDoc and PcbDoc SOURCEDESCRIPTION) says "a
  1x3 body clears the Pmod shroud beside it by 0.09 mm". Both are untrue above X3. Nothing reaches PCBWay (the BOM
  carries only the SPEC text). Fix them in the schematic at its next edit and push them to the PcbDoc with a
  parameters-only ECO; they were not edited now (no schematic or PcbDoc write in this release).
- **JP4 near the west V-cut.** JP4 pin 1's Top land is 0.498 mm from the west edge, about the same as X3 (0.50 mm)
  and X2 (0.51 mm). The assembly notes list JP4 in the short-edge list. The fab notes give the west-edge copper
  minimum, 0.390 mm (C78), which did not change.
- **Planning scripts that read moved inputs.** `tools/route/rev4/j1/final/fab_predict.py` and
  `tools/route/rev4/jtag/A/prep.py` read `tools/route/illustration/base.json` as the pre-JTAG model, and fab_predict
  compares it with `tools/fab_facts.json`. Both inputs are now Rev 4's. The Rev 2 copies are
  `backups/illustration_rev2/base.json` and `backups/fab_facts.json.rev4-e7c1957d`. Re-running those planners needs
  them pointed there. The same precedent as Rev 3.
- **sync_altium_verify.py.** It verifies the 2026-11-20 no-PMOD sync and is not a release gate. On this board it
  reports 31 failures: the moved parts (C11-C13, J1, R26, R29, R32, R34, R35, R90, R93) plus differences that already
  existed on Rev 2 (LED port, X3 swap, BTN, U1 designator, U2-54/55 net).
- **Not committed.** Rev 4, its tools and its packages are not committed.
