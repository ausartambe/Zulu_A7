# Zulu A7 Fab B Rev 6: DONE LED LD5 orange -> blue (2026-12-18)

The owner asked for this change. LD5 becomes a blue LED and its series resistor R135 drops from 1K to 140R with it. It is
the same change as Asar Feather Rev 2's of 2026-12-16 (`Asar_feather/Rev_2/docs/ld5_blue.md`): Fab B Rev 6 has the
identical DONE LED circuit, the same 3.34 V VCC3V3 (R116 102k, `docs/ltc3556.md`) and the same part texts, so the edit
script is a port of Asar's and its electrical numbers hold here unchanged.

No copper, mask, paste, silkscreen, drill or placement change: the PcbDoc is the board of 2026-12-16 (md5 838bc35d,
`docs/rev6_layout.md`) apart from parameter and hidden-comment strings. Only Rev 6 changes; Rev 1 to Rev 5 keep the orange
LED.

| Part | Was | Now |
|---|---|---|
| LD5 | Lite-On LTST-C191KFKT, orange 605 nm, VF ~2.0 V | Lite-On **LTST-C191TBKT-5A**, blue InGaN, 470-475 nm, VF 2.8 V typ, 2.65-3.05 V at 5 mA |
| R135 | Yageo RC0201FR-071KL, 1K | Yageo **RC0201FR-07140RL**, 140R (already on the BOM as R12, R16) |

The blue LED comes in the same Lite-On C191 package as the orange one (Lite-On data sheet BNS-OD-C131/A4): 1.60 x 0.80 x
0.55 mm +/-0.10, with the same terminals and the same cathode end. The LED0603 land, the 3D body and the cathode dot
therefore stay as they are. Ratings: IF 20 mA max, VR 5 V, -20 to +80 C.

## Why R135 changes

```
VCC3V3 (3.34 V) - R4 G+H 200R - FPGA-DONE (U1 U12) - R4-B 100R - DONE (U2-22) - R135 - LD5 blue - GND
```

At its operating point the blue LED drops about 0.9 V more than the orange one: 2.66 V against 1.75 V. With 1K it would get
about a third of the current and look dim. The table is Asar's: same circuit, same rail. The worst cases cover the VF bins,
the resistor tolerances and the rail, at 25 C.

| R135 | LED current typ (min-max) | DONE typ / worst | FPGA-DONE worst |
|---|---|---|---|
| 1K (old value) | 0.55 mA (0.22-0.81) | 3.17 / 3.04 V | 3.11 V |
| 330R | 1.10 mA (0.45-1.61) | 3.01 / 2.83 V | 2.97 V |
| **140R** | **1.54 mA (0.63-2.25)** | **2.88 / 2.66 V** | **2.86 V** |
| 100R | 1.68 mA (0.68-2.45) | 2.84 / 2.61 V | 2.82 V |

- 140R gives about 5 mcd, close to what the orange LED gave at 1.2 mA.
- It keeps DONE 0.66 V above the 2.0 V VIH of the FPGA and the FT2232H in the worst case. The orange/1K design had 0.82 V.
- At 80 C the worst DONE is about 2.6 V.
- The board-to-board spread in brightness (about 3.6:1 over the VF bins) comes from the small headroom under 3.3 V, and it is
  the same at any of these values. That is acceptable for a status LED.
- 100R gains little light and costs margin.
- The R4 G+H pull-up is still mandatory. On the FPGA's internal pull-up alone (~0.1 mA) the LED would barely glow and would
  clamp DONE near 2.5 V. R4's NOTE now says so; before, it gave 1.9 V, the figure for the orange LED.

## What was edited

`tools/route/ld5_blue/ld5_blue.py --apply` ran with both documents closed in Altium. It refuses any input but the Rev 6 files
of 2026-12-16. Backups are in `backups/*.pre-ld5-blue`, which git ignores.

- **Schematic, `zulu_a7_4.SchDoc`** (md5 `517789c0` -> `0c14b405`): 17 text fields.
  - LD5: Comment, MANF#, SPEC, NOTE.
  - R135: Comment, MANF#, NOTE.
  - R4: NOTE, in all 8 part records.
  - Two caption lines.

  The netlist is identical (`sch_netlist.build`), and the record count and every owner stay as they were.
- **Board, `zulu_a7_fab_b.PcbDoc`** (md5 `838bc35d` -> `5109fff4`):
  - Full md5 5109fff43ad393e84435890bf394cd22, SHA-256 6715055590BA9B823939BA51797868E7BD6612D113D3871BD52E6E6FE5BFECDD,
    5137920 bytes (one 512-byte sector more than before: the parameter stream grew by 134 bytes).
  - It carries the same parameters: LD5 MANF#, SPEC, NOTE; R135 MANF#, NOTE; R4 NOTE.
  - The two Comment strings change too. They are hidden (COMMENTON FALSE), so no silkscreen changes.
  - Only `PrimitiveParameters/Data`, `Texts6/Data` and `WideStrings6/Data` differ; the other 102 of the 105 OLE streams are
    byte-identical.
- `tools/generate_jlcpcb_assembly.py`: DESCRIPTION_OVERRIDES gains the blue LED; comments note the change. No LCSC code is
  claimed for it. Only the JLCPCB and neutral BOMs would mark that line for sourcing review; the PCBWay BOM buys by MPN and
  carries the -5A grade and ESD rating in its description.
- `tools/board_illustration.py`: LD5 is drawn blue, and RELEASED_MD5 is the new board. `docs/board_illustration_top.png` was
  redrawn; the bottom picture came out byte-identical (no LED on the Bottom).
- `docs/component_validation.md`: the LD5 row is now the blue LED. R135 moves from the 1K line (now 6) to the 140R line
  (now 3).

## Checks

| Check | Result |
|---|---|
| Netlist before / after | identical |
| PcbDoc streams | 3 of 105 changed (parameters, comment texts); copper and everything else byte-identical |
| `param_sync_gate.py` | PASS, 211 designators, 2494 parameters |
| Altium, 2026-12-18 | the board opens without a message, and LD5 shows "blue (LED0603)". Sheet 4 shows "R135 140" and the new caption. Nothing was saved from Altium (md5 still `5109fff4`) |
| DRC 08:28:53 | **0 violations, 0 warnings, 32 rules** (`docs/drc_ld5_blue.drc`) |

## For the Rev 6 release

- BOM: LD5 = LTST-C191TBKT-5A. R135 joins the RC0201FR-07140RL line (R12, R16, R135); the 1K line loses it.
- Order the **-5A** part, which is graded at 5 mA, not the plain LTST-C191TBKT. The part is ESD-sensitive (300 V HBM), so
  handle it on an ESD-safe line. Port the handling text from Asar Rev 2's `tools/generate_pcbway_assembly.py`, not just the
  words. Fab B's `pcbway_rows()` overwrites every LED line's note with the polarity note, so an entry in PCBWAY_LINE_NOTES
  would be lost. Port Asar's LED_LINE_NOTES, which are appended to the polarity note, and add LD5 to the moisture/ESD list
  of the assembly notes (it now names U1, U2, U3, U4 and U8).
- The schematic PDF shows the blue LD5 and R135 140R since the export of 2026-12-18 (now 2026-12-19, md5 904f10b7).
- CPL, Gerbers and drills are unaffected by this change.

## Independent review (workflow wf_bd48ed77-2f7, 2 reviewers + verifiers)

No blocker or major finding.
- The design files hold exactly the 17 schematic text fields and the 3 PcbDoc streams above, and every PcbDoc value equals
  the schematic's.
- The netlist is identical (237 nets).
- No other part changed.
- The electrical numbers recompute as recorded. The worst DONE is 2.66-2.68 V, or 2.63 V if the rail is taken as 3.3 V
  +/-5 %.

Fixed before this record was closed:
- The new board's size (5137920 bytes) was given as the old size (minor).
- The sourcing-review sentence applied only to the JLCPCB BOM (nit).
- The release to-do now says how to port the LED handling note (nit).
- `led_port.md` now points here (nit).
