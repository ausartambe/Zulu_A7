# Asar Feather Rev 2: DONE LED LD5 orange -> blue (2026-12-16)

Owner's change. LD5 becomes a blue LED and its series resistor R135 drops from 1K to 140R with it. No copper, mask,
paste, silkscreen, drill or placement change: the Gerbers and drills are those of the 2026-12-11 release, byte for byte.

| Part | Was | Now |
|---|---|---|
| LD5 | Lite-On LTST-C191KFKT, orange 605 nm, VF ~2.0 V | Lite-On **LTST-C191TBKT-5A**, blue InGaN, 470-475 nm, VF 2.8 V typ, 2.65-3.05 V at 5 mA |
| R135 | Yageo RC0201FR-071KL, 1K | Yageo **RC0201FR-07140RL**, 140R (already on the BOM as R12, R16) |

Source: Lite-On data sheet BNS-OD-C131/A4 (LTST-C191TBKT-5A). Same C191 package as the orange part: 1.60 x 0.80 x 0.55
mm +/-0.10, same terminals and cathode end, so the LED0603 land, the 3D body, the silkscreen dot and pad K stay. Iv 11.2
mcd min / 15 typ at 5 mA, IF 20 mA max, VR 5 V, operating -20 to +80 C.

## Why R135 changes

```
VCC3V3 (3.34 V) - R4 G+H 200R - FPGA-DONE (U1 U12) - R4-B 100R - DONE (U2-22) - R135 - LD5 blue - GND
```

At its operating point the blue LED drops about 0.9 V more than the orange one (2.66 V against 1.75 V), which leaves it roughly 0.7 V of headroom for the three
resistors. LED modelled as the data sheet's VF at 5 mA with about 40 ohm slope below it; worst cases over the VF bins
(+/-0.1 V tolerance), the resistor tolerances and the 3.3 V rail, at 25 C (the data sheet's VF temperature; at 80 C the
worst DONE is about 2.6 V).

| R135 | LED current typ (min-max) | DONE typ / worst | FPGA-DONE worst |
|---|---|---|---|
| 1K (old value) | 0.55 mA (0.22-0.81) | 3.17 / 3.04 V | 3.11 V |
| 330R | 1.10 mA (0.45-1.61) | 3.01 / 2.83 V | 2.97 V |
| **140R** | **1.54 mA (0.63-2.25)** | **2.88 / 2.66 V** | **2.86 V** |
| 100R | 1.68 mA (0.68-2.45) | 2.84 / 2.61 V | 2.82 V |

- With the old 1K the LED would get about a third of the current: dim. The board-to-board spread (about
  3.6:1 over the VF bins) comes from the 3.3 V headroom and is the same at any of these values; fine for a status LED.
- 140R gives about 5 mcd, close to the orange LED at 1.2 mA, and keeps DONE 0.66 V above the 2.0 V VIH of the FPGA and the
  FT2232H in the worst case. (The orange/1K design had 0.82 V.) 100R gains little light and costs margin.
- The R4 G+H pull-up stays mandatory: on the FPGA's internal pull-up alone (~0.1 mA) the LED would barely glow and
  clamp DONE near 2.5 V. R4's NOTE says so now (it said 1.9 V, for the orange LED).

## What was edited

`tools/route/ld5_blue/ld5_blue.py --apply` (both documents closed in Altium; backups `*.pre-ld5-blue`):

- `asar_a7_4.SchDoc` (MD5 `9c445c1b` -> `ce892a8e`): 17 text fields: Comment, MANF#, SPEC, NOTE of LD5; Comment, MANF#,
  NOTE of R135; NOTE of R4 (8 part records); two caption lines. Netlist identical (`sch_netlist.build`).
- `asar_feather.PcbDoc` (MD5 `1eee72ef` -> `9f45232b`, SHA-256 `18615981...983DF65`): the same parameters (LD5 MANF#, SPEC,
  NOTE; R135 MANF#, NOTE; R4 NOTE) and the two hidden Comment strings. 102 of 105 OLE streams are byte-identical; only
  `PrimitiveParameters/Data`, `Texts6/Data` and `WideStrings6/Data` differ.
- `tools/generate_pcbway_assembly.py`: LD5 description and handling note (order the -5A, ESD 300 V HBM, 168 h floor
  life), CHANGES section, `check_against_2026_12_11()`.
- `tools/package_fabrication_release.py`: change entry (7); `parameters_only_base()` (the PcbDoc must be the 2026-12-11
  board apart from these strings, else the old Gerbers are refused; the DRC must have run on the edited file) and `cam_identical_to_2026_12_11()`.
- `tools/body_heights.json` (the new MPN, same 0.65 mm max), `tools/board_pictures.py` (blue; both board pictures redrawn), `docs/led_port.md`.

## Checks

| Check | Result |
|---|---|
| Schematic netlist before / after; `sch_vs_board.py` | identical; MATCH (201 parts, 872 pins) |
| KiCad import, old board vs new | 7733 objects, 0 geometry or net differences; values changed only on LD5 and R135 |
| `fab_facts.json` regenerated | identical |
| Body gate, mating gate | 0 fail |
| New gate, mutation test | a moved via, a moved text, another Comment, a lone wide string and another parameter are each refused |
| Fabrication package | PASS; 23 CAM files and the via-in-pad table byte-identical to 2026-12-11 |
| Assembly package | PASS; CPL identical (194 rows); BOM differs only in LD5's line and R135's move to the 140R line; 72 unique parts |
| `leak_scan.py` | 0 hits |

Altium, 2026-12-16 06:51: the edited PcbDoc and sheet 4 open without a message and show the blue LED and 140; batch DRC
on the edited board 06:51:02: **0 violations, 0 warnings, 36 rules** (`docs/drc_ld5_blue.drc`; rule for rule the same as
2026-12-11). Nothing was saved from Altium (MD5 still `9f45232b`).

`Asar_feather.PrjPcb/asar_feather_schematic.pdf` re-exported 2026-12-16 06:56 (Smart PDF, the 7 sheets, no board page; MD5
`1d625077`; the old one, `71ca8ff0`, is in `backups/`). Page 5 is the only page that differs: LD5 blue and R135 140, and
U2's EP ground pin from 2026-12-11. The board pictures `docs/pin_labels_*.png` are of board `9f45232b` (LD5 blue).

## Release 2026-12-16 (replaces 2026-12-11; old zips in `backups/*_ld5-blue_superseded.zip`)

| File | SHA-256 |
|---|---|
| Asar_Feather_Rev2_PCBWay_Fabrication_2026-12-16_PROVISIONAL.zip | `D4AFD4E2F82745DC067F19DDF5571CC4F10BB2AE6F762A549523148F14ACC785` |
| Asar_Feather_Rev2_PCBWay_FAB_NOTES.txt | `782E9ACDFAE9D197EFBAD90940C94E44B571D30B6B0D3CCBE32DC995E6B63079` |
| Asar_Feather_Rev2_VIA_IN_PAD.csv (unchanged) | `EDD00135DE0098EFDF4965D1EB57D17474898A297B43E66ADEDF97C134608C9E` |
| Asar_Feather_Rev2_PCBWay_Assembly_2026-12-16_PROVISIONAL.zip | `98A455950019F8517E3E4217C168D5EE185D7522FBA8062D9D273DAEDEA18DA1` |
| Asar_Feather_Rev2_PCBWay_BOM.csv | `6E55EFE9EEA2C63097443094E9513E64124D9A4CF6AAB4A2FDDF196794DA16B1` |
| Asar_Feather_Rev2_PCBWay_CPL.csv (unchanged) | `BBCEA12242EEE39E5D5BE585EEF9017B6518A6ECB2B15C53C5DEF9736F8F0F9D` |
| Asar_Feather_Rev2_PCBWay_Assembly_Notes.txt | `42D2DE42F99B8BAA0F4EC97C6BB42ABDA7AB47A1F34A32798711680272CFBFF2` |
| Asar_Feather_Rev2_PCBWay_Assembly_Drawing_Top.pdf (release date only) | `185FEAA66D3040BD6FE08E7A2468985F97A02E708A5E0EA14A6CACDED9587382` |
| Asar_Feather_Rev2_PCBWay_Assembly_Drawing_Bottom.pdf (release date only) | `674E3B3B2E86B8DACFCC3D335C2C865C032629F4FEC99E2F344B7E96C93D9AF2` |

If the 2026-12-11 files were already uploaded: only the BOM, the two notes files and the release date printed on the two
drawings differ.

## Review (workflow wf_20199ca5-2cb, 3 reviewers + verifiers)

No blocker or major. Design files: no finding. Fixed before this issue:

- R135's NOTE and this record said the blue LED drops 0.65 V more; at the operating points it is about 0.9 V (minor).
- The fabrication notes' change entry (7) left out R4's NOTE and the hidden comments (minor).
- This record said only the BOM and notes differ; the drawings' printed date does too (minor).
- The assembly notes' sensitive-parts box and moisture list now name LD5; the picture captions give the last
  Altium save; the generator warns when the older comparison is skipped (nits).

Fix check (wf_62dd6972-750): every fix verified on the files; one nit, a clipped picture caption, fixed.

Rev 1, Fab B and no-PMOD keep their orange DONE LED.
