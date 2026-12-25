# Asar Feather Rev 3: X3 is the push-push Molex 503398-1892 (2026-12-16)

**Verdict: applied, DRC 0 violations and 0 warnings.** Rev 3 is Rev 2 (board `9f45232b`) with one change: the Hirose
DM3D-SF microSD socket (push-pull) is replaced by the Molex 503398-1892 (push-push). Press the card to lock it, press
again to eject it. The 3M 2908 of the Zulu boards was asked for first and does not fit this board
(`docs/x3_3m_fit.png`). The PCBWay packages are recorded in
`docs/release_2026-12-16.md`.

## Board

| | Rev 2 | Rev 3 |
|---|---|---|
| PcbDoc MD5 | `9f45232b` (`backups/asar_feather.PcbDoc.pre-x3-molex`) | `cb7d230ac1dd933e5c51a880638880d2`, saved 2026-12-16 09:29:39 |
| X3 | Hirose DM3D-SF, Bottom, rot 270, (44.075, 11.455) | Molex 503398-1892, Bottom, rot 270, (43.975, 11.430) |
| Mouth | east, 1.00 mm inside the edge | east, housing front 0.20 mm past the edge |
| Card end past the board edge, locked / ejected / pushed in | 3.35 / - / - | 3.00 / 6.40 / 2.10 mm |
| Pads / tracks / vias | 880 / 4803 / 1799 | 880 / 4744 / 1809 |
| Laser / buried / through | 1377 / 315 / 107 | 1386 / 321 / 102 |
| Bottom keep-out fills under X3 | 2 | 13 (the Molex no-copper areas) |
| Silk | REV2 | REV3, and a pin-1 dot at X3 |

Moved out from under the larger housing, all on the Bottom:

| Part | From | To |
|---|---|---|
| C3 | (36.95, 11.43) | (33.29, 7.23), lay under the new housing; now at U3's south edge between C9 and C12 (turned) |
| C9 | (31.18, 7.23) | (31.11, 7.23), makes room for C3 |
| C12 | (35.98, 7.23) | (35.47, 7.23), clear of X3 pad B |
| C146 | (35.25, 17.90) | (34.96, 17.90), overlapped X3 pad G4 |
| R80 | (40.85, 3.80) | (41.40, 3.50), clear of the housing at its worst-case size (turned) |

114 tracks and 46 vias were removed, 55 tracks and 56 vias added. No other part, rule, stack-up entry or outline changed.

## Schematic

Sheet 3 only: X3's symbol, part fields and note, and two notes on U3's capacitors (now "under or beside U3"). Same 8 contacts in the same order. Shell pads G1-G4 and the detect
lever B are on GND (Molex drawing note 7). The detect switch A is not used and has no net; it carries a No-ERC mark.
The software must detect a card by trying it, as before.

`GCT MEM2080-00-128-00-A` fits the same pads. It is **not approved**: 5,000 cycles against 10,000.

The same update brought three old text fields on the board in step with the schematic (NOTE of JP3 and JP4, GATE of
U1). `tools/param_sync_gate.py` is new in this project and both release tools run it.

## SD lines, FPGA ball to card contact

| Net | Rev 2, mm | Rev 3, mm |
|---|---|---|
| SD-CLK | 41.48 | 41.78 |
| SD-CMD | 35.21 | 36.03 |
| SD-DAT0 | 47.33 | 48.62 |
| SD-DAT1 | 44.00 | 45.77 |
| SD-DAT2 | 39.08 | 40.08 |
| SD-DAT3 | 34.57 | 35.68 |

Along the track centrelines, without the via barrels (`tools/route/x3_molex/gates_mx.py`; its earlier log `final/gates.txt`
reads 0.7 to 2.8 mm low). The longest line is 0.32 ns, the spread about 85 ps. That is small against a 20 ns clock period at 50 MHz.

Other nets that were re-routed: SDRAM A10 17.59 to 14.40 mm, CHAN-CLK 31.36 to 31.29 mm, N$LD0B 2.00 to 2.25 mm.
FLASH-D02 and GNDADC each had one through via replaced by a laser and buried via stack.

## Accepted

- **Mounting holes C and D, Bottom:** X3's GND shell pads are 2.10 and 2.06 mm from the hole centres, so no M2.5 head,
  washer or spacer fits there. Put head and spacer on the Top (`docs/mounting_holes.md`).
- **C3:** the nearest capacitor to SDRAM ball J9 is now C4 at 3.50 mm (C3 at 2.84 mm before). L2 and L5 planes feed the
  ball directly.
- **Housing tolerance:** with all of the depth tolerance at the rear, the housing covers the edge of the lands of C98-2
  and C142-2 by 0.10 mm. Nominal and centred-maximum positions clear them. Check it on the first article.
- **Card supply:** the nearest VCC3V3 capacitor to X3-4 is C11 (Top, 4.9 mm); C12 is 14.4 mm away. Same as Rev 2; the
  L5 plane supplies the card.
- **CHAN-CLK laser at (36.86, 8.22)** is 0.065 mm from the Molex no-copper area beside lever pad B, and 0.0805 mm from
  the keep-out fill, which is trimmed by 0.0155 mm there.
- Sites with a laser stacked on a buried via: 188 before, 194 now.

## Assembly

- No washing: the Molex specification forbids it. So no-clean paste and flux only, on both sides.
- Reflow at X3's joints: peak 250 +5/-10 C, 20-50 s above 220 C, preheat 150-190 C for 60-120 s. Bottom first, Top last:
  X3 sees both passes, the number Molex tests, so no third pass. Afterwards only an iron: 350 C, 3 s, at most twice.
- Never reflow with a card in X3 or the slider locked. Check the card lock and eject after the last reflow.
- X3 needs 0.12 mm of paste through 100 % apertures: step the Bottom stencil up from 0.10 to 0.12 mm around it. Its leads
  may be 0.10 mm out of plane, so thinner paste can leave a contact open.
- Top pass: U1 and X3 pull against each other. U1's balls need at least 60 s above 217 C and 235 C (AMD UG475, table 5-2),
  X3 allows at most 50 s above 220 C and 255 C. In that pass X3 has no minimum peak; PCBWay measures both on the first
  article and runs the lower zones cooler.
- U3, U4, X5, BTN, LD0 and C11 sit on the other side of the board behind X3: hot-air rework of them, or of U1, heats X3,
  so PCBWay asks first.
- `tools/generate_pcbway_assembly.py` prints all of this for PCBWay. Sheet numbers: `tools/route/x3_molex/drawing_check.md`.

## Using the card

- **Do not pull a locked card**, as Rev 2's socket allowed: it can damage the mechanism. Push it in until it clicks (its
  end 2.10 mm past the board edge) and let go.
- The contacts of the card face the board. It is pushed with a fingertip from below. The STEMMA QT connector X5 is on
  the other side of the same edge, behind 5.94 of the card's 11.0 mm width: unplug its cable or bend it up if it is in
  the way.
- The socket holds a card with only 0.8 N at least, so a knock can release it. In an enclosure, put a lid or stop 0.3 mm
  or less from the locked card's end (3.30 mm or less past the board edge).
- The enclosure needs 6.40 mm past the edge for the ejected card.

## Library

`asar_feather.PcbLib` (`d74e92bd`) holds the footprint MOLEX-503398-1892 with its 3D body (13.10 x 14.05 x 1.40 mm, added
after the review). `tools/route/x3_molex/altium/check_lib_mx.py final` PASS; the other 53 footprints are unchanged.
Do not run Update From Libraries on X3: the schematic symbol still links to the old Hirose library part.

## Checks on the saved board

| Check | Result |
|---|---|
| Altium DRC, 36 rules with Component Clearance (`docs/drc_x3_molex.drc`) | 0 violations, 0 warnings |
| Connection rebuild | 175 nets, 0 open |
| Saved board against the plan (`tools/route/x3_molex/altium/post_apply_mx.py`) | 880 pads, 4744 tracks, 1809 vias: none missing, none extra |
| Microvia marks | 1386 of 1386 |
| Schematic against board (`sch_vs_board.py`) | MATCH, 201 parts, 872 pins |
| Part fields against the schematic (`param_sync_gate.py`) | PASS, 201 parts, 2602 fields |
| Body gate / mating gate / floating copper | 0 fail / 0 fail / 0 |
| Altium project validation | no errors; 28 warnings, none on X3 |

**Independent review (2026-12-16):** three reviewers checked the copper, the mechanics and the files of the saved board
with their own tools, and three more tried to refute every finding. They found no open, short or clearance violation, and
nothing to change on the board or in the schematic. Their findings were text in this record and the PCBWay notes, and the
missing 3D body in the library; all are corrected.
Two more checkers then compared this record and the PCBWay texts with the saved files. They corrected the SD lengths
above and added the U1 / X3 reflow conflict and the rework rule.

`Asar_feather.PrjPcb/asar_feather_schematic.pdf` was exported again (MD5 `4192f2c2`, 7 pages; newer export 2026-12-19, see `sheet_tidy.md`); only page 4 differs from
Rev 2. The board pictures `docs/pin_labels_*.png` are of this board.

Plan, scripts and run order: `tools/route/x3_molex/final/` and `tools/Asar*_MX1.pas`, `tools/FeatherCopper_X3Molex_MX1.pas`.

## Not done

- PCBWay's answers on the provisional packages (`docs/release_2026-12-16.md`).
- The schematic title blocks show no revision (the REV box is empty, as on Rev 2).
- The GCT second source stays unapproved.
