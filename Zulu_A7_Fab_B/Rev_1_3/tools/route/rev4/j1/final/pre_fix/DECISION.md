# Fab B Rev 4: J1 1.27 mm west, board cut to 2.70 in, title ZULU A7 + Bottom REV 2.7 -- judge decision (2026-12-11)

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
- **Title rewrite.** It depends on Altium's text-box readback, which was 0.085 mm off the model on Rev 3. The check is
  relative to the measured readback.
- **DRC = 0 is a prediction.** It comes from the model gates, not from an Altium run. APPLY.md lists the tight spots.

**Recommendation.** Apply plan B v6 after the JTAG step is saved (`jtag/final/APPLIED.txt`), using `APPLY.md`.

## Candidates (three planners, all re-gated by me in `final/gates/{A,B,C}` and checked independently)

All three are judged on the same harness and the same base:

- **Base:** the post-JTAG model `jtag/final/gates/final3/result_model.json` (md5 `024ff3fc`; 902 pads, 5733 tracks,
  2070 vias).
- **Placement:** J1 moves 1.27 mm west; R26, R29, R32, R90 and R93 are re-placed.
- **Outline and planes:** the outline becomes 68.58 x 25.40, and the plane pullback stays 0.25.
- **Silk:** title "ZULU A7" at (40.30, 3.77) on Top; "REV 2.7" mirrored at (49.00, 15.20) on Bottom, 1.00 / 0.15.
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
  | REV | 1.5 | 0.22 (C123-2 opening) | 1.5 | 0.07 (R134-2 opening) |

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
- That Altium's mirrored-text box matches the model within the margins above. The post-checks catch it if not.

## Process notes

- **Live file read.** Earlier in this stage I once ran `md5sum` on the live PcbDoc, against the brief's
  "never read it directly". It was read-only and printed `e7c1957d`: the JTAG step is not saved yet. Nothing else
  read the live file. Every native read used a scratch copy of `backups/zulu_a7_fab_b.PcbDoc.pre-jtag`.
- **Not run.** Nothing in Altium was run. The PcbDoc, SchDocs, PrjPcb, docs/, fabrication/, assembly/ and jtag/ were
  not modified, and there were no git writes.
