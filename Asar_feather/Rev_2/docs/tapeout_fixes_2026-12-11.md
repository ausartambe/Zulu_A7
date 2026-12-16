# Asar Feather Rev 2: tape-out fixes and PCBWay release 2026-12-11 (PROVISIONAL)

The pre-upload fixes from the 2026-12-10 readiness review, applied to Rev 2 only. The release is still
PROVISIONAL: PCBWay must answer Q1-Q10 in writing before production (see "Still open").

## What changed and why

| # | Change | Why |
|---|---|---|
| 1 | U2 (FT2232HQ) exposed pad EP on GND, nine 0.15 / 0.30 mm Top-L2 laser vias in it to the L2 GND plane | FTDI's current datasheet (`Datasheet/DS_FT2232H.pdf`, 2025-11-21, p57 section 8.1 note 2): "The bottom side central solder pad must be connected to the ground of the system." A floating 4.2 mm pad also gives no thermal path and leaves the QFN's centre joint to the paste alone. |
| 2 | C165 MPN `GRM0335C1H331JA01D` -> `GRM0335C1E331JA01D` (330 pF C0G 0201, 25 V) | The old number is not in Murata's catalogue; its 330 pF C0G 0201 parts are GRM0335C1H331JE01D / GE01D (50 V) and GRM0335C1E331JA01D (25 V) (`tools/body_heights.json`). The 25 V part was chosen because the node (PWR_VC3_RC / PWR_FB3) is at most 6 V; JE01D is the 50 V drop-in. |
| 3 | U1 alternates in the BOM note and SOURCING, in order: XC7A35T-2CPG236I (BOM), -2CPG236C, -1CPG236I, -1CPG236C; authorized distributors only, one part number for the whole order (no mixed grades), named in the quote | Thin stock; same die, package, pinout and bitstream. A -1 part needs the design to close timing at -1, and a C part is 0-85 C. |
| 4 | Panel: routed outline only, no V-cut; tabs only in corner windows (bottom x 2.6-5.2 and 45.6-48.2; top x 2.6-6.0 and 45.6-48.2; optional left y 2.6-5.2); nothing on the top edge x 6.0-15.7; perforations fully outside the outline; supported router or punch depanel | C80 (0805 22 uF, bottom side, perpendicular) 0.66 mm, X4's fixing tabs 0.36 mm, L1 0.31 mm and R115 0.485 mm from the top edge; the L2/L5 planes run to 0.25 mm of the edge. A V-cut or a hand snap there cracks MLCCs. Gaps measured by both packagers from the board; the fabrication packager also checks that no pad, via land or free track lies within 1.0 mm of an edge inside a tab window. |
| 5 | FAB NOTES Q2: every pressed 1080 dielectric (L1-L2, L2-L3, L4-L5, L5-L6) 0.080 mm max (1080 at about 65 % resin or less, or 106 on the outer two); all four STACK lines say so | 0.080 / 0.10 = 0.8:1, exactly PCBWay's laser limit. A resin-rich 1080 can press to about 0.09 mm. The 415 0.10 mm lasers are 224 outer (L1-L2, L5-L6) and 191 inner (L2-L3, L4-L5), so the cap covers all four (review finding: the first build capped only the outer two). |
| 6 | "Rev2" in the zip, notes, CSV, BOM, CPL and drawing names; top silkscreen "REV2"; notes titles "ASAR A7 FEATHER REV 2" (fab) and "ASAR FEATHER REV 2" (assembly) | Rev 1's packages use the same base names; the boards were otherwise indistinguishable in hand. |
| 7 | U2 notes: EP on GND with nine filled, capped lasers, windowpane paste (about 50-60 %), X-ray on the first article (voiding about 30 % or less, no perimeter bridge or open; also in the X-ray field, QUALITY AND TEST, first-article images and order review), FT2232HQ-TRAY = same part | Assembly needs to know the pad now solders to vias, and a QFN centre joint can only be judged by X-ray. |

## Board

- `Asar_feather.PrjPcb/asar_feather.PcbDoc`: MD5 `1eee72ef34d6ee3b6072f69336c3bd52`, SHA-256
  `DC8D43EEFE8CA54327D28CB0CAE1F470C9971755804B28C375B88902DD14FEAD`, 4532224 bytes, saved 2026-12-11 14:51:41.
- Before it, the 2026-12-06 release board (MD5 `e9c20db0`), kept as `backups/asar_feather.PcbDoc.pre-tapeout-fix`.
- Sequence:
  1. `tools/route/tapeout_fix/sch_fix.py --apply`: sheet 4 U2 gets pin EP on GND (one new wire to the GND bus),
     sheet 1 C165 MANF# and SPEC. Backups `backups/asar_a7_4.SchDoc.pre-tapeout-fix` (61ae2df4),
     `backups/asar_a7_1.SchDoc.pre-tapeout-fix` (d5a568f7). New MD5: asar_a7_4 `9c445c1b`, asar_a7_1 `a289ec28`;
     the other five sheets are unchanged. Netlist before/after: the only change is U2-EP joining GND.
  2. `tools/route/tapeout_fix/pcb_params.py`: the same C165 and U2 parameter texts patched in the PcbDoc's
     PrimitiveParameters stream (same lengths), e9c20db0 -> ee7ee9ae, copper untouched.
  3. Altium (owner said "Yes, drive Altium"): `tools/AsarTapeoutFix.pas` (U2-EP net GND + `GND.AddPCBObject`; nine
     vias 0.30 / 0.15, Top to L2, GND, at x 12.600 / 13.900 / 15.150 by y 5.700 / 6.850 / 9.000; text REV2 0.80 /
     0.15 mm at (5.450, 12.150)). Repour All, RebuildConnections ("175 nets re-analysed, 0 connection objects
     remain").
  4. First DRC: 10 violations. Nine Hole Size (Min=0.2)(All) on the new lasers, expected until they are marked
     microvias; one Silk-to-silk 0.221 < 0.254 mm: Altium measures the text's bounding box (x 5.300-8.532, y
     12.000-13.100), which came that close to U2's pin-1 arc at (8.525, 11.675). `tools/AsarRev2Nudge.pas` moved
     REV2 0.10 mm north (anchor 5.450, 12.250; box y 12.100-13.200). DRC: the nine hole-size hits only.
  5. Save (cfae1d5f, kept as `backups/asar_feather.PcbDoc.pre-microvia-tapeout-fix`), close,
     `tools/mark_microvias.py --expect 1377` ("marked 9 of 1377", verified 1377; 440932fa), reopen.
  6. Batch DRC 12/11/2026 2:50:42 PM, 36 rules incl. Component Clearance: **0 violations, 0 waived**
     (`docs/drc_tapeout_fix.drc`, path line made repo-relative, 4833 bytes, CRLF, SHA-256
     `9F278B46867EE548B211BEED0F7A8406EAD4807D1ABAA44009E072838CA8B4C3`). Save 14:51:41 (58 s later; the
     packager's DRC_BEFORE_SAVE window is 180 s). `mark_microvias` verify after the save: 1377.
  7. Gerbers 14:52:19-20 (UIA Apply on the export dialog, owner-approved), NC drill 14:53:01 (same settings as
     2026-12-06: 4:4 metric, suppress trailing zeros, relative origin). CAMtastic documents closed with Don't Save.
     The Altium project shows modified (`asar_feather.PrjPcb *`) and was not saved (never Save All).
- Measured on the saved board (`tools/fab_facts.json`, regenerated; the 2026-12-06 copy is
  `backups/fab_facts.json.pre-tapeout-fix`, SHA-256 `6A61D45B...9213CD8`):

| Figure | 2026-12-06 | 2026-12-11 |
|---|---|---|
| Vias | 1790 | 1799 |
| Laser microvias (0.15 mm) | 1368 (953) | 1377 (962) |
| Top-L2 0.15 / 0.30 (TX6 tool 02) | 218 | 227 |
| Through / buried | 107 / 315 | 107 / 315 |
| Via-in-pad contacts | 509 | 518 |
| Stacked HDI sites / depth 1 | 895 / 338 | 904 / 347 |
| Depth 2 / 3 / 4 / 5 | 395 / 98 / 59 / 5 | unchanged |
| Offset drill pairs | 238 | 238 |
| Top vias with land in a mask opening | 294 | 303 |

  The nine EP holes are at least 0.350 mm edge to edge (plan view) from any other hole (nearest: the TCK L4-L5 /
  L5-Bot stack at (12.9, 7.25)), so no new stacked or offset site. `tools/board_dump.json` refreshed (old copy
  `backups/board_dump.json.pre-tapeout-fix`); `sch_vs_board.py`: 201 parts, 872 pins, MATCH.

## Packages (`fabrication/`, `assembly/`; not tracked in git)

| File | Bytes | SHA-256 |
|---|---|---|
| Asar_Feather_Rev2_PCBWay_Fabrication_2026-12-11_PROVISIONAL.zip (25 members) | 159092 | `10727E255473C098FD8A5A6A8EB5636F94D390ED19A7A15CFB924432F4535994` |
| Asar_Feather_Rev2_PCBWay_FAB_NOTES.txt | 34562 | `74123784A55FDD9F0991960E6F3F6CA2D5A9BB9EC299703CA336BAB6FDB1B8A5` |
| Asar_Feather_Rev2_VIA_IN_PAD.csv (518 rows) | 57517 | `EDD00135DE0098EFDF4965D1EB57D17474898A297B43E66ADEDF97C134608C9E` |
| Asar_Feather_Rev2_PCBWay_Assembly_2026-12-11_PROVISIONAL.zip (5 members) | 361622 | `1B40DCBB713AE07606574DA4B9795B6D11622E4C7C20DF837D248FD0DDAA9C41` |
| Asar_Feather_Rev2_PCBWay_BOM.csv | 13779 | `AAB6B251C923C2999596298EAD3409E2282A3EEECF0B53280EC7A20D11506539` |
| Asar_Feather_Rev2_PCBWay_CPL.csv (194 rows) | 6510 | `BBCEA12242EEE39E5D5BE585EEF9017B6518A6ECB2B15C53C5DEF9736F8F0F9D` |
| Asar_Feather_Rev2_PCBWay_Assembly_Notes.txt | 24493 | `819F35CCAF299E19C80CB8D61E5F23EC37E9308E1D0CB8F3A94D0DE33ED07C1F` |
| Asar_Feather_Rev2_PCBWay_Assembly_Drawing_Top.pdf | 396314 | `2730FEC5F502C5A794173108CB3440B85C1F0F787936CA40A7338E54CC5FAB11` |
| Asar_Feather_Rev2_PCBWay_Assembly_Drawing_Bottom.pdf | 389848 | `3286AAAF9776A31A2A2662A51389D73C4E3FB9BA4CBB440E6AC41E873E5278F1` |

The fabrication zip's own SHA-256 changes on every rebuild (member mtimes); its members do not, apart from the notes
when their text changes. The assembly zip is reproducible.

Superseded and moved to `backups/` (hashes checked before the move, as in `docs/release_2026-12-06.md`):
`Asar_Feather_PCBWay_Fabrication_2026-12-06_PROVISIONAL_tapeout-fix_superseded.zip` (`6AF9DC77...`),
`Asar_Feather_PCBWay_Assembly_2026-12-06_PROVISIONAL_tapeout-fix_superseded.zip` (`B6EDB52B...`), and the old-named
loose files in `backups/loose_2026-12-06_tapeout-fix_superseded/`.

Against the 2026-12-06 fabrication zip, by image (each Gerber's operations with D-codes replaced by their aperture
definitions; Altium renumbered the copper layers' D-codes and wrote a new G04 line): only GTL (+18 ops, the nine
via lands), G1 (+18, the same lands; pour unchanged), GTO (+27 operations, 21 strokes: REV2), TX6 (+9 holes) and the DRR differ. G2, G3,
G4, GBL, GTS, GBS, GBO, GTP, GBP and GM are the same image; TXT, NonPlated, Slot, TX3, TX7, TX9, TX10 and the LDP are
byte-identical. The packager now checks this itself, primitive by primitive (`gerber_image`, `changed_since_2026_12_06`;
see "Review").

Against the 2026-12-06 assembly zip: the CPL is identical row for row (194 rows, 64 top / 130 bottom); in the BOM only
C165 (Mfg Part #, Description) and the U1 and U2 instruction cells changed (`check_against_2026_12_06`).

## Tool changes

- `tools/package_fabrication_release.py`: board hashes, RELEASE_DATE, DRC_BEFORE_SAVE ("12/11/2026",
  "2:50:42 PM"), TX6 (0.15, 227), microvia total 1377, Rev2 names. `WAS_2026_12_06` + `check_was_2026_12_06()`
  re-read the 2026-12-06 figures from the board and fab_facts backups; change entry (5) now prints them instead of
  the live counts. New entry (6) with live-measured figures and asserts (nine Top-L2 GND lasers in U2-EP, 0.24 mm
  minimum hole spacing, nothing else changed, REV2 present once). Q2 cap and STACK lines. PANEL rewritten with
  live edge gaps (C80, X4, L1, R115) and a tab-window clearance check. Files-changed paragraph checked against the
  superseded zip (`gerber_image`, `changed_since_2026_12_06`; `packaged_bytes` moved to module level).
- `tools/generate_pcbway_assembly.py`: Rev2 prefix and names, RELEASE_DATE, U1 alternates (`U1_ALTERNATES`) in the
  BOM note and SOURCING, U2 BOM note and special instruction (EP on GND, windowpane, TRAY), U4/U10 kept as no-net
  pads, panel bullets (live top-edge gaps), CHANGES FROM THE 2026-12-06 RELEASE, `check_against_2026_12_06()`, the
  2026-12-02 CPL check reads that zip's own member name (`CPL_2026_12_02_MEMBER`).
- After the review: `gerber_image` rewritten (flashes, draws with start points and arc offsets, region contours,
  LPD/LPC polarity, macro bodies; unknown words refused), `changed_since_2026_12_06` asserts the exact delta (GTL and
  G1 only the nine 0.30 mm flashes at the EP points, GTO only strokes inside REV2's box, TX6 only the nine 0.15 mm hits,
  nothing removed anywhere). Mutation tests (one EP point wrong, REV2 box shrunk, G4 polarity flipped, a GTO arc offset
  nudged, an extra TX7 hit) all stop the packager. Q3 prints the 2026-12-06 offset site as "Added in the 2026-12-06
  issue ...; this issue adds none", checked as a site set against the 2026-12-06 board. ep_gap includes pad holes. The
  tab-window check covers vias and free tracks on every layer as well as pads. The fab notes' first line carries REV 2.
- `tools/AsarTapeoutFix.pas` / `.PrjScr`, `tools/AsarRev2Nudge.pas` / `.PrjScr`: new (the first's header now records
  the nudge and the final anchor 12.250).
- Docs and source data: `README.md` (U2 row), `docs/ltc3556.md` (C165 row), `tools/apply_ltc3556.py` (C165 tuple),
  `tools/feather_map.py` (U2 SPEC), `tools/footprints.py` (EP note), `tools/body_heights.json` (C0201 reference MPN;
  mating gate re-run PASS).
- `tools/fab_facts.py` ignores its arguments: `fab_facts.py --help` regenerated `tools/fab_facts.json` without a
  backup. The 2026-12-06 copy was recovered from master into `backups/fab_facts.json.pre-tapeout-fix`.

## Checks run

- Fabrication packager: PASS (body gate 0 fail / 5 warn as before, mating gate 0 fail / 3 dated exemptions,
  WAS_2026_12_02 and WAS_2026_12_06 re-read, image diff as listed).
- Assembly generator: PASS (same gates, REFLOW_LIMITS re-read, CPL_2026_12_02 and the 2026-12-06 CPL/BOM checks).
- Leak scan (`tools/route/mount_fix/release_review/leak_scan.py`, 7 secret digests): 9 files, **0 hits** (re-run on
  the final packages).
- Private-identifier scan of both zips and the changed tools: clean.
- `sch_vs_board.py`: MATCH. DRC 0 / 0.
- `check_feather_schematic.py` was not run: it compares against `../Zulu_kicad/reports/kicad.net`, which does not
  exist from this folder (it predates the move under `Asar_feather/`). `sch_fix.py`'s own before/after netlist
  comparison covers this change.

## Review (2026-12-11, workflow wf_f5ac5583-0b5: 4 reviewers, each with an adversarial verifier)

No blocker. Confirmed and fixed:

| Finding | Severity | Fix |
|---|---|---|
| U2's centre joint not on any X-ray list ("X-ray or check"), while this record asks for it (3 reviewers) | minor | U2 X-ray on the first article with acceptance, in five places of the assembly notes |
| Q3 printed the 2026-12-06 offset site as "New in this issue" while entry (6) says none | minor | Reworded; "adds none" checked as a site set against the 2026-12-06 board |
| Q2's 0.080 mm cap covered only the outer prepregs; 191 of the 415 0.10 mm lasers cross the inner 1080 | minor | Cap on all four 1080 dielectrics, STACK lines too |
| `gerber_image` ignored polarity, macro bodies, arc offsets, start points; the delta inside changed files was unchecked | minor | Rewritten and exact-delta asserts (see Tool changes); the release itself was already correct |
| U1 alternates: nothing kept one grade per lot | minor (verifier, from major) | "one part number for the whole order (no mixed grades)" in the BOM note and SOURCING; consequences in Still open |
| ep_gap measured against vias only; tab-window check pads only | nit | Pad holes, vias and free tracks added |
| Fab notes title without REV 2 | nit | Added |
| C165 rationale "330 pF C0G 0201 is a 25 V part" is wrong (50 V JE01D exists) | nit | Corrected here, in `apply_ltc3556.py`, `docs/ltc3556.md`; `body_heights.json` MPN updated |

Accepted as is (nit): the REV2 legend's "E" crosses a tented, unplugged 0.20 mm GND through via at (6.400, 12.275).
Four other legend strokes on this board already cross tented vias; a CAM clip at the hole would nick the E's lower left and
leave "REV2" readable. Moving it means another Altium session for no electrical gain. U2's paste stays 1:1 in GTP
with the windowpane asked for in text (out of scope by the owner's list; PCBWay confirms the aperture in the order
review). Refuted: "106 drops the USB pair to ~70 ohm" (2D field solve: 81-88 ohm with 106, inside 90 ohm +/-15 %),
"a missing backups/ zip should fail the build" (documented WARNING design).

### Fix check (workflow wf_02681794-7b5, 2 agents)

No blocker or major; every fix above verified on the files (hashes, BOM/CPL diff, the Gerber delta re-derived with an
order-keeping parser, 598 Gerbers from 46 Altium zips parsed without error). Found and fixed:

- minor: `gerber_image` ignored the order of dark and clear layers (moving G1's last dark block ahead of the antipads
  compared equal) -> primitives keyed by polarity block.
- minor: a macro aperture was keyed by its name, which Altium derives from the D-code (ROUNDEDRECTD21), so a pure
  renumber would have stopped the packager -> keyed by the %AM body.
- nits: % commands now whitelisted (FS, MO, AD, AM, LP; %IPNEG etc. refused); GTO additions must be dark 0.15 mm
  straight strokes with their ink inside REV2's box; the 2026-12-06 board's MD5 is checked before the Q3 site-set
  check; "106" carried into the two outer STACK lines, "nominally 0.71:1" and CONTROLLED IMPEDANCE (81-88 ohm);
  U2's X-ray also in CHANGES and its BOM cell; "4.20 mm land; the package pad is 4.35 mm"; this record's row 4 and
  first Still-open bullet.
- Mutation tests after the fixes: a same-image macro renumber passes; a wrong EP point, a shrunk REV2 box, a flipped
  G4 polarity, G1's dark block moved before the clear block, a nudged GTO arc, a 3 mm stroke inside the REV2 box,
  %IPNEG and an extra TX7 hit all stop the packager.

## Still open

- **U2-EP is a first-article item.** Nine filled and capped lasers under a QFN centre pad with windowpane paste: review
  PCBWay's first-article X-ray of U2 against the notes' acceptance (voiding about 30 % or less, no perimeter bridge or
  open).
- **PCBWay's written answers to Q1-Q10** on this data, now including the Q2 0.080 mm dielectric cap (their pressed
  thickness in the stack-up file), the panel drawing (corner tabs, top edge x 6.0-15.7 free, perforations outside
  the outline), and which U1 part number they buy.
- **First-article acceptance (not testable before boards exist):** LTC3556 power section never built; SC189A output
  capacitance 165 uF total; VBUS hot-plug transient; operation with no battery fitted.
- **Not fixed here, same bad C165 MPN** (`GRM0335C1H331JA01D`): Asar Rev 1, Zulu_A7_Fab_B Rev 1-4 and
  Zulu_A7_no_pmod Rev 2-4 (schematics, BOM CSVs, docs/ltc3556.md). Fab B and no-pmod already carry GND vias in U2's
  exposed pad; Asar Rev 1 has the same no-net U2-EP as Rev 2 had.
- **U1 grade.** If PCBWay buys a -1 part, every Vivado project for these boards (now `xc7a35tcpg236-2`) must be
  retargeted to `xc7a35tcpg236-1` and timing re-closed, SDRAM I/O included; a -2 bitstream loads on a -1 part without
  any error (the speed grade is not in the IDCODE). A C part limits the board to 0-85 C junction.
- ~~**Stale views:** the schematic PDF and the board pictures predate REV2 and U2-EP; re-export when convenient.~~ Both
  redone 2026-12-16 (`docs/ld5_blue.md`).
- **Pre-existing, found by the review, not fixed:** R115's SPEC (sheet 1, the PcbDoc parameter copy and
  `tools/apply_ltc3556.py`) still says 324k/104k = 3.29 V; R116 is 102k, so VCC3V3 = 3.34 V (`docs/ltc3556.md:19` says
  105k / 3.269 V). `tools/feather_map.py` still describes X1 as the old USB-C part, and X1's schematic Comment (also
  in the PcbDoc) carries a distributor part number; neither reaches the release files (scanned).
- **Out of scope, noted by the review:** stencil windowpane apertures drawn in the paste layer (left to PCBWay's
  reduction), a VBUS damping capacitor, an equivalence rule for the DRC, I2C pull-ups, fiducials (asked for on the
  rails).
