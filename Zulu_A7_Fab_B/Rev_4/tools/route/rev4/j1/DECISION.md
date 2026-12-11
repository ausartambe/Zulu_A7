# Fab B Rev 4: J1 1.27 mm west, board cut to 2.70 in, title ZULU A7 + Bottom REV 2.7 -- judge decision (2026-12-11)

> **APPLIED 2026-12-11 - see `final/APPLIED.txt`; the pre-apply text below is historical.**

Owner request (2026-12-11): "regarding the silkscreen title, write ZULU A7 on top layer, and find a place at the bottom
layer to write REV 2.7. Also after JP3/JP4 placement look into move J1 pmod connector to the left and shorten the length
of the board. can the board be shortened to 2.7 inch?"

## Owner verdict

**Yes. The board can be 2.70 x 1.00 in (68.58 x 25.40 mm).** The physics allow it:

- **J1 keeps its edge relation.** It moves exactly 1.27 mm (one 0.05 in grid step) west. Its outer pin column stays
  2.18 mm from the new east edge, as on Rev 2, and its body stays 0.91 mm inside the edge, so a Pmod module plugs in
  as before (mating gate 0 fails, 0 warns).
- **Copper keeps its edge margin.** The nearest copper to the new edge is J1-12's pad at 1.2402 mm, the same as today;
  the rule is 0.40.
- **Both planes stay whole.** The L2 GND and L5 3V3 planes keep their 0.25 mm pullback. They lose only the 1.27 mm
  strip at the east end; the L2 main pour goes from 1440.6 to 1411.6 mm2, and no plane island appears.

**Cost.**

- **Electrical: none that matters.**
  - The change is a local re-route of the east end: 16 nets touched, nothing west of x 55 changed.
  - USB_D_P/N (hash `8e4660cf`) and all 55 SDRAM nets are bit-identical.
  - The longest added length is JA1 at +15.4 mm. That is about 0.1 ns on a Pmod-rate line with a series resistor,
    negligible below roughly 100 MHz edges.
- **Fabrication: slightly better.**
  - Vias go from 2070 to 2055 (through 327 to 321, buried 409 to 406, lasers 1334 to 1328).
  - Stacked Top-to-Bottom HDI sites go from 31 to 30, with no new projected hole overlap and no through via in an SMD
    pad.
- **Price: area -1.8 % (32.3 mm2).** On PCBWay's 6-layer HDI prototype pricing I expect **no price change** (guess:
  setup and HDI process charges dominate at this size; the panel is not modelled because no panel file exists in the
  project). Do this for the 2.70 in outline you asked for, not for cost.

**Risk: low to moderate, and procedural rather than electrical.**

- **Board-shape step.** It runs through `PCB:PlaceBoardOutline` plus polygon-vertex edits. That exact method ran on
  the no-PMOD boards (Rev_1 / Rev_2 / Rev_4) but never on Fab B, so the script checks everything before and after and
  says DO NOT SAVE on any miss.
- **Title rewrite.** It depends on Altium's text-box readback. The fix stage measured it: the box is the printed ink
  grown by w/2 on every side. On that readback the judged script would have ended in DO NOT SAVE twice. Both checks
  are fixed and the readback is replayed through the new scripts (see "Fix stage" below).
- **DRC = 0 is a prediction.** It comes from the model gates, not from an Altium run. APPLY.md lists the tight spots.

**Recommendation.** Apply plan B v6 after the JTAG step is saved (`jtag/final/APPLIED.txt`), using `APPLY.md`.

## Candidates (three planners, all re-gated by me in `final/gates/{A,B,C}` and checked independently)

All three are judged on the same harness and the same base:

- **Base:** the post-JTAG model `jtag/final/gates/final3/result_model.json` (md5 `024ff3fc`; 902 pads, 5733 tracks,
  2070 vias).
- **Placement:** J1 moves 1.27 mm west; R26, R29, R32, R90 and R93 are re-placed.
- **Outline and planes:** the outline becomes 68.58 x 25.40, and the plane pullback stays 0.25.
- **Silk:** title "ZULU A7" at (40.30, 3.77) on Top; "REV 2.7" mirrored at (49.00, 15.20) on Bottom, 1.00 / 0.15
  (judged spot; the fix stage moved it to (49.00, 15.125)).
- **Checks:** `gate_j1.py` (35 checks) plus my independent re-implementation `final/indep_j1.py`. It recomposes the
  plan onto base_moved, then measures clearance, connectivity, edges, vias, holes, mask webs, hand gap, plane
  relief and the per-net census itself.

| criterion (rank order of the brief) | A (minimal) | **B v6 (re-pack)** | C (via-minimal) |
|---|---|---|---|
| plan md5 | `08da7ba2` | **`3fb3ee95`** | `4475c6fa` |
| 1. gate_j1 verdict (my re-run) | PASS, 1 WARN | **PASS, 1 WARN** | PASS, 2 WARN |
| 1. indep_j1 verdict | PASS | **PASS** | WARN: J1-5 (GND) 3 of 4 L2 spokes; the -x spoke is cut -0.12 by a new JA4 through via at (62.45, 9.10) |
| 2. USB hash / 55 SDRAM nets identical | yes / yes | **yes / yes** | yes / yes |
| 2. J1 = current shifted (-1.27, 0), same pin->net map; outer column to the edge | yes; 2.18 | **yes; 2.18** | yes; 2.18 |
| 3. Bottom hand gap J1 to SMD copper (solder side; Rev 2 0.5902) | 0.6702 (R93-1) | **1.3704 (R99-2)** | 0.7702 (R26-1) |
| 3. Top hand gap J1 to SMD copper (Rev 2 3.5903) | 2.3203 (R4) | **2.3203 (R4)** | 2.3203 (R4) |
| 4. scripts: unproven API names | 0 | **0** | 0 (same script generator) |
| 4. new through vias (removed) | 4 (6) | **2 (8)** | 1 (4) |
| 5. vias total (2070 now) | 2069 | **2055** | 2067 |
| 5. tracks removed / added | 65 / 61 | **78 / 70** | 53 / 51 |
| 5. vias removed / added | 14 / 13 | **23 / 8** | 9 / 6 |
| 5. nets touched | 16 | **16** | 16 |
| 6. copper min to another net (rule 0.09, aim 0.10) | 0.1138 | **0.1124** | 0.1369 |
| 6. hole-to-hole min on a shared layer (rule 0.24) | 0.3565 | **0.8253** | 0.347 |
| 6. mask web min, moved pads (rule 0.10) | 0.2000 | **0.2000** | 0.1218 |
| 6. nearest body to a mover (Component Clearance 0.254, X2 0.05) | 0.5501 | **0.12 (R90/R93 to the X2 housings, rule 0.05)** | 0.34 |
| 6. same-net microvia in a moved SMD pad | 3 | **3** (R90-2, R93-2, R26-1) | 0 |
| 6. L2 / L5 main pour after (mm2) | 1409.49 / 1383.10 | **1411.56 / 1384.47** | 1410.07 / 1383.31 |
| 6. sliver: webs < 0.10 / new < 0.11 | 0 / 0 | **0 / 0** | 0 / 0 |
| 7. title / REV | same spots in all three | **same** | same |

All of these numbers are **measured** by my re-gate (`final/gates/<k>/gate.txt`) or by indep_j1
(`final/gates/<k>/indep/indep.txt`).

**Why B.** The brief ranks the criteria lexicographically.

1. All three pass the gate. C also carries an independent relief WARN.
2. Criterion 2 is equal for all three.
3. Criterion 3, the hand-solder gap on the side that is actually soldered, decides it.
   - J1 is a Top socket that is soldered from the Bottom.
   - B gives 1.37 mm against 0.77 (C) and 0.67 (A). That is 2.3x Rev 2's 0.59, so the iron tip has room.
   - B's five re-placed resistors are 1.4-3.4 mm from J1's lands, against 0.67-0.95 in A and C.
   - The Top gap is 2.32 in all three. It is set by the unmoved R4 array and does not limit soldering, because the
     iron works on the Bottom. The socket body to R4's body is 2.49 mm (rule 0.254).
4. B also has the fewest vias, so it wins criterion 5 outright, and it removes the most through vias (net -6).

**What B costs (all measured):**

- **Largest rip.** 78 tracks and 23 vias are removed, and 70 tracks and 8 vias added, all east of x 55.
- **Net length changes.** JA1 +15.41 mm, UART_FT_CTS# +4.85, PMOD-9 +3.04; PMOD-1 -14.16, PMOD-7 -6.45, JA9 -5.31.
- **R90 / R93 bodies are 0.12 mm from the X2[21-30] / X2[1-10] housings.** The rule is 0.05. After the JTAG step the
  board already has 0.070 from the X2[11-20] housing to C11-2, C12-2 and R35-2.
- **Three same-net microvias land in moved 0201 pads.** They are filled lasers, which the board already uses at 138
  sites; the count goes 138 -> 141.
- **More Bottom copper inside J1's pin field.** There are 8 tracks, 17.3 mm in all, against 4 tracks and 6.2 mm now.
  They are mask-covered, and their minimum gap to a J1 land is 0.292 mm, against 0.153 mm today.
- **Two new through vias.** JA4 at (62.45, 9.85) and PMOD-2 at (62.475, 10.875). Each sits 0.83 mm from the other's
  hole and away from every J1 relief; J1-5, -6, -11 and -12 keep 4 / 4 spokes.

**No graft.** I did not combine parts of the plans. Each plan was judged and emitted exactly as its planner left it
(B = `B/v6/plan.json`, byte-identical to `final/final_plan.json`).

## Measured vs guessed

**Measured** (by me, this stage):

- **Gate and independent check.** The gate verdicts and every number in the table above.
- **Fab prediction.** `final/fab_predict.json` uses fab_facts' own set logic, and it reproduced all 16 facts of
  `tools/fab_facts.json` on the pre-JTAG board.
  - Post-JTAG to J1: via_total 2070 -> 2055; TX6 361 -> 358; TX7 319 -> 316; TX3 409 -> 406; TX9 320 -> 319;
    TX10 334 -> 335; TXT 327 -> 321.
  - Stacked sites: L2-L5 53 -> 52, full 31 -> 30; HDI sites 891 -> 890.
  - via_in_pad entries 138 -> 141. Projected overlaps stay at 6 rows, with no new row.
- **Title and REV margins.** In `final/title_margins.json`, each value is how far Altium's box may sit outward before
  a 0.254 silk rule breaks:

  | text | W | S | E | N |
  |---|---|---|---|---|
  | title | 1.5 | 0.135 (text C19) | 1.5 | 0.14 (text U1) |
  | REV, judged (49.00, 15.20) | 1.5 | 0.22 (C123-2 opening) | 1.5 | 0.07 (R134-2 opening) |
  | **REV, fix stage (49.00, 15.125)** | 1.5 | **0.145** (C123-2 opening) | 1.5 | **0.145** (R134-2 opening) |

- **Scripts.** `final/prove_scripts.py` gave PASS (`final/prove_scripts.json`). It proved:
  - every table equals final_plan;
  - each of the 78 + 23 removal keys selects exactly one object in an olefile parse of the pre-JTAG backup with the
    JTAG plan composed on it. That parse equals the post-JTAG model key for key: 5733 tracks, 2070 vias;
  - no added key exists already;
  - the native outline, Mechanical 1, planes, movers and title match the scripts' preconditions;
  - the API names come only from a corpus of 300 scripts that ran;
  - every script has the ENDS-WITH guard, refuses before its first write, and shows DO NOT SAVE when a post-check
    fails; Check is read-only.
- **Outline check discriminates.** `final/saved_outline.py` on the pre-JTAG backup prints DIFFER on every outline
  record.

**Guessed** (not measured):

- PCBWay price after the cut: no change.
- The panel: not modelled.
- Altium's DRC: 0, predicted from the gates.
- Whether `PCB:PlaceBoardOutline` raises a dialog on Fab B: unknown; none is expected.
- That Altium's box for the new texts is grown by w/2 like the old title's (measured). The post-checks catch it if
  not; the margins are 0.06 at w/2 and 0.045 if REV grew by the title's 0.09.

## Fix stage (2026-12-11, after the verifier)

**Verifier finding ("scripts", minor): UPHELD, and confirmed by measurement.**

- **The finding.** FabB4_Title.pas accepted a title Top offset of up to +0.13, but the REV 2.7 post-check allowed only
  +0.06 above the model top (Top <= 16.335 against the model's 16.275). A readback in between would write, then end in
  DO NOT SAVE.
- **The measurement.** While this stage ran, the JTAG step was saved (`../jtag/final/APPLIED.txt`, PcbDoc `71aeb8df`).
  Its CheckRev4 read "ZULU A7 2.2" as x 37.520..51.526, y 3.590..5.250. The same text on the released Rev 2 GTO prints
  x 37.61..51.4356, y 3.68..5.1596.
- **What that means.** Altium's BoundingRectangle is the ink grown by w/2 = 0.09 on every side. The y ink equals the
  model exactly. Rev 3's REV 2.6 on its GBO prints y 15.825..16.9747 against the model's 15.825..16.975.
- **On that law, the judged REV 2.7 reads Top 16.350 > 16.335.** So the band was not hypothetical: the judged script
  would have stopped at DO NOT SAVE.

**Second finding (mine, same script): the title's Right relative check.**

- The judged check expected the new Right at 49.0567 + dR, within 0.15.
- The model box overstates the right end of the old title's last glyph '2' by 0.2211 and of the new '7' by 0.0028.
  Both were measured on the Rev 2 / Rev 3 GTO.
- So Altium would read 49.144 against an expected 48.926: off by 0.218. That would also have been DO NOT SAVE.
- Left / Bottom / Top coincide with the ink, and their relative checks hold to 0.0000.

**Fixes** (placement, outline, copper and the four other scripts are byte-identical):

1. **REV 2.7 anchor (49.00, 15.20) -> (49.00, 15.125), 0.075 S** (`final/spots.json` `cbc135bb`). This balances the
   two mask openings.
   - Ink gaps: R134-2 0.40 and C123-2 0.40 (were 0.325 / 0.475).
   - Allowances: 0.145 / 0.145 (were 0.07 / 0.22).
   - On Altium's w/2-grown box the gaps are 0.325 / 0.325.
   - Nothing else changes: it is still off every Bottom body, 13.85 mm from J1's pads, and 0 new silk findings.
   - Re-gated: `final/gates/B` PASS (35 checks, the same single hand_gap WARN). Only the silk numbers and the spots
     md5 differ from the judged run, which is kept in `final/gates/B_pre_fix`. `final/title_margins.json` was re-run.
2. **TitleRev4 pre-write coupling.** It refuses, with nothing changed, when the title's measured dT > +0.135 or
   dB < -0.135 (REV's own tolerance).
   - The emitter asserts that the title envelope (+0.13 / -0.125) sits inside that tolerance, so no accepted readback
     can fail the REV post-check by the same offset.
   - The REV post-check limits keep their physical meaning: Top <= 16.335 and Bottom >= 14.915 are both 0.265 from
     the openings.
3. **TitleRev4 title Right relative check.** It is now centred on 49.2750 + dR (model + the measured last-glyph
   correction 0.2183), still within 0.15. The emitter re-measures the two Gerbers (md5-pinned) each time it runs.
4. **CheckRev4J1** follows the new REV anchor and limits (read-only, as before).

**Proofs:**

- **Emitter read-back: OK.** No unproven API names (corpus of 300 scripts).
- **prove_scripts: PASS** on the pre-JTAG backup plus the JTAG plan (`final/prove_scripts.json`). It also PASSES on a
  scratch copy of the saved post-JTAG board, mode saved (`final/prove_scripts_saved.json`). Native copper is equal
  to the post-JTAG model (5733 / 2070), and every J1 removal key appears exactly once.
- **New S6 (band).** Parsed from the script itself: worst accepted title offset -> REV y 14.925..16.33, inside the
  post-check 14.915..16.335. The limits are 0.011 inside the 0.254 rule. S6 discriminates: a loosened coupling or
  limit fails it.
- **New S7 (readback dry run).** The measured readback runs through every TitleRev4 / CheckRev4J1 box check:
  - **New scripts: PASS.** Minimum margins: title envelope 0.035, coupling 0.045, relative checks exact, title
    absolute 0.035, REV 0.060 (0.045 at a 0.09 growth).
  - **Judged script: FAIL.** It is rebuilt byte-exact (`final/pre_fix/FabB4_Title.judged.pas`, md5 `b911318c`) and
    fails on title Right (-0.068) and REV Top (-0.015 at w/2, -0.030 at 0.09).
- **Saved-board gate.** `final/gates/B_saved`, gate_j1 with `--pcb` on a scratch copy of `71aeb8df`, gives PASS. Its
  result_model is `06e4dc73`, identical to gates/B, and its silk / sliver / body / mating outputs are byte-identical.

**New script md5s:**

| script | md5 | was |
|---|---|---|
| FabB4_Title.pas | `4cb1269d` | `b911318c` |
| FabB4_J1Check.pas | `5c27fd0b` | `07e2316c` |

The other four (`9526a2ac`, `96c4f9c1`, `9c0c0a94`, `062f0c60`) and all six .PrjScr files are unchanged.

## Process notes

- **Live file read.** Earlier in this stage I once ran `md5sum` on the live PcbDoc, against the brief's
  "never read it directly". It was read-only and printed `e7c1957d`: the JTAG step is not saved yet. Nothing else
  read the live file. Every native read used a scratch copy of `backups/zulu_a7_fab_b.PcbDoc.pre-jtag`.
- **Not run.** Nothing in Altium was run. The PcbDoc, SchDocs, PrjPcb, docs/, fabrication/, assembly/ and jtag/ were
  not modified, and there were no git writes.
- **Fix stage reads.** These came after `jtag/final/APPLIED.txt` appeared:
  - One `cp` of the live PcbDoc to a scratch file, whose md5 `71aeb8df` matches APPLIED.txt. Every board read used
    that copy.
  - One read-only `md5sum` of the live file afterwards, to confirm it had not changed (`71aeb8df`).
  - Read-only reads of the released Rev 2 / Rev 3 Gerbers.
  - Nothing outside `tools/route/rev4/j1/` and the six generated `tools/FabB4_*` / `FabBCopper_Rev4J1` script files
    was written.
