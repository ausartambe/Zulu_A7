# Fab B Rev 2: DONE LED, UART activity LED, LED colour swap and R4 note (2026-11-28)

**Rev 6, 2026-12-18: the DONE LED LD5 is now blue (LTST-C191TBKT-5A) and R135 is 140R; see `ld5_blue.md`.** The circuit
below is unchanged otherwise; Rev 1 to Rev 5 keep the orange LED and 1K.

The owner asked: "For fab b Rev_2 as well, make the changes we made on zulu no pmod: done led, uart traffic led,
swapping LEDs color...". Ported in their final state (as on the Asar Feather, `Asar_feather/Rev_1/docs/led_port.md`),
plus the R4 SPEC/NOTE correction made on no-PMOD Rev 4 the day before. Not done: the no-PMOD LED silk labels and
routing clean-up (not asked; labels can be studied separately).

Board: `zulu_a7_fab_b.PcbDoc` MD5 `a30f7951` (SHA-256 `6A891857...D5434484`), saved 2026-11-28 15:54:51 after the
review's LD1/LD2 NOTE-date fix (parameters only; copper as the 12:37:52 save, laser vias marked 12:38:17, MD5
`e94caacb`); 1309 microvias verified. DRC 15:55:10: 0 violations, 0 warnings, Component Clearance included
(`docs/drc_led_port.drc`). Before: MD5 `0fafba3d` (2026-11-24 release; backup `backups/zulu_a7_fab_b.PcbDoc.pre-led-port`).

## Circuits (as no-PMOD Rev 4)

```
DONE LED:  VCC3V3 - R4 G+H 200R - FPGA-DONE (U1 U12) - R4-B 100R - DONE (U2-22) - R135 1K - LD5 orange - GND
UART LED:  VCC3V3 - R136 1K - LD6 yellow (A -> K) - FT-RXTX-LED = U2-54 (BCBUS3 RXLED#) + U2-55 (BCBUS4 TXLED#)
```

LD5 LTST-C191KFKT (orange), LD6 LTST-C191KSKT (yellow), R135/R136 RC0201FR-071KL (the existing 1K 0201 line).
LD1/LD2 red -> green LTST-C191KGKT, LD3/LD4 green -> red LTST-C191KRKT. Same cautions as no-PMOD: openFPGALoader's
`digilent` cable drives ADBUS5 (= DONE) high, use `-c ft2232`; channel B must stay in UART mode for RXLED#/TXLED#.

## Schematic

- `tools/led_port_sch.py` (port of the Asar script; sheet 4 is record-for-record no-PMOD's pre-LED sheet 4, per
  `tools/sch_recdiff.py`): the two No-ERC crosses on U2-54/55 deleted (as no-PMOD), R135/LD5 and R136/LD6 cloned at
  no-PMOD's coordinates with the DONE / FT-RXTX-LED / GND / VCC3V3 labels and caption; colour-swap parameters on
  zulu_a7_2 (LD1/LD2) and zulu_a7_1 (LD3/LD4). Backups `backups/*.before_led_port`.
- `tools/r4_note_fix_sch.py` + `tools/r4_note_fix2_sch.py` (the no-PMOD Rev 4 passes): R4 SPEC/NOTE x8 now say G+H
  are the 200 ohm DONE pull-up (backups `backups/zulu_a7_4.SchDoc.before_r4_note*`).
- Netlist diff (`Asar_feather/Rev_1/tools/sch_netlist.py`): only DONE +R135-1, GND +LD5-K, VCC3V3 +R136-1, new
  FT-RXTX-LED (LD6-K, U2-54, U2-55), N$LD5-A, N$LD6-A; the singletons N$U2-54/55 gone.

## PCB

1. **Site search** (`tools/route/led_port/sites.py`, whole Top side; `eval_site.py` for explicit layouts):
   - LD5 rot 0 (cathode east like LD1-LD4) in the LED column's empty slot between LD3 and LD2: A (21.40, 14.185)
     K (23.00, 14.185); the column is now LD4/LD3/LD5/LD2/LD1 at a uniform 1.6 mm pitch (no-PMOD's LD5 sits in the
     same slot). R135 rot 90 west of the anode: 1 DONE (20.53, 13.885), 2 (20.53, 14.485); 0.78 mm body gap to BTN.
   - LD6 rot 180 (cathode west, towards U2-54/55) between U2's north-east corner and X1: A (36.00, 20.40)
     K (34.40, 20.40); R136 rot 90 under the anode: 1 VCC3V3 (36.00, 18.75), 2 (36.00, 19.35). 0.33 mm copper gap
     to X1-MH2's round land (0.245 mm to its bounding box), 0.31 mm body gap to X1.
2. **Routing** (`add_parts.py` -> `tools/router.py`, board rule 0.09 mm): LD5-A sits on LD2's anode feed (N$LD2A:
   one Top track and the Top>L2>L3>L4 stack at (23.15, 14.65)), ripped and re-routed. The first route put a THROUGH
   via inside LD2-A; Bottom keep-outs under every Top SMD pad of the work area were added to the router model, and
   the re-route has no through via at all (lasers in pads only: LD2-A, LD5-K, U2-22 edge). Signal nets first, then
   the GND / VCC3V3 ties seeded on them. `gloss_new.py` rebuilt the 13 off-45 chains (43 -> 28 segments).
   Final `plan.json`: remove 2 tracks + 3 vias, add 32 tracks + 20 vias, 0 off-45.
   - `tools/route_check.py` PASS (0 violations, 0 open); `newpad_gate.py` PASS (min 0.100 mm to other-net copper).
3. **Apply**: ECO (Design > Import Changes) with only this change's 19 rows (4 comments, 5 parameters incl. R4,
   4 parts, 3 pins, 3 nets; the 15 design-item-ID swaps, net-class / diff-pair removals, class members and
   supply-net rules left off), `tools/FabBLedPlace.pas` (8 pads within 0.005 mm), `tools/FabBCopper_LedPort.pas`
   (removed 2 tracks + 3 vias, placed 20 vias + 32 tracks, no missing net), Repour All, `FabB_RebuildConnR2.pas`
   (0 connections left), save, close, `tools/mark_microvias.py --expect 1309` (18 marked), reopen, DRC.
4. **Cathode dots**: the Fab B LED0603 footprint carries its own 0.40 mm dot at K + (0.95, 0.575) (rotated with the
   part), so LD5's dot is at (23.95, 14.76) in line with LD1-LD4's and LD6's at (33.45, 19.825), 0.275 mm from
   U2-50/51 and 0.30 mm from LD6-K. `tools/FabBLedDots.pas` refused ("already has a dot"), nothing added.

## Verified on the saved file

| Check | Result |
|---|---|
| Saved board re-extracted vs placed model + plan (`compare_saved.py`, now applying the plan's removals) | MATCH: 904 pads, 5684 tracks, 2042 vias |
| DRC | 0 / 0, Component Clearance included |
| `fab_facts.py` vs the 2026-11-24 board | vias 2025 -> 2042: Top-L2 344 -> 350, L2-L3 307 -> 312, L3-L4 403 -> 404, L4-L5 312 -> 315, L5-Bottom 330 -> 332; through 329 unchanged; via-in-pad 133 -> 136 sites (laser); through vias in SMD pads unchanged |
| Gerbers vs 2026-11-24 (aperture-resolved) | bottom mask / paste / silkscreen and outline identical (text differs only by aperture renumbering); top mask / paste +8 pads; top silk +2 dots |
| Body gate | 0 fail, 15 warnings (all pre-existing bottom X2 / U7) |

## Release (2026-11-28)

- `tools/fab_notes.py`: RELEASE_DATE, SUPERSEDED_PACKAGE 2026-11-24, a new THIS ISSUE paragraph (counts measured
  against `tools/fab_facts_rev2_2026-11-24.json`), EXPECTED_CHANGED (the measured set of changed exports), LED_PORT_PARTS,
  ORDER / CHANGES text. `tools/package_fabrication_release.py`: hashes, drill table (TX3 404, TX6 350, TX7 312, TX9 315,
  TX10 332; TXT unchanged), microvias 1309. `tools/generate_jlcpcb_assembly.py`: dates, LCSC + descriptions for
  KFKT/KSKT, LD5 out of STALE_REFS, LED polarity text per facing (LD6 faces west). Pre-edit copies
  `backups/*.pre_led_port`.
- Final, after the LED labels CHRG / LD0 / LD6 were added (`docs/led_labels.md`; board MD5 `f3a2a8a8`):
  `fabrication/Zulu_A7_Fab_B_Rev_2_PCBWay_Fabrication_2026-11-28.zip` PASS, 23 entries, SHA-256 `4E4BDC6A...44F63A4FD`
  (Gerbers 18:25, NC drill 18:26 with G85; the a30f7951 build was `9EC1D01B...`).
- `assembly/Zulu_A7_Fab_B_Rev_2_PCBWay_Assembly_2026-11-28.zip` PASS, SHA-256 `624B2D4A...490084FF3`: 71 BOM lines (69
  placed + J1 and X2 loose), 199 fitted (39 top / 160 bottom). BOM: LD1/LD2 green, LD3/LD4 red, new LD5 orange and
  LD6 yellow lines, R135/R136 on the 1K 0201 line; CPL +4 rows.
- The 2026-11-24 zips are in `backups/*_led-port_superseded.zip`.
- Board illustrations re-rendered (`tools/board_illustration.py`: LED colours, RELEASED_MD5).

## Review (wf_5fa73c0d-d63)

Four lenses (schematic records, board, release, text), each finding verified separately. Confirmed clean: the
record-level schematic edits (2 No-ERC deleted, OwnerIndex renumbering, Weight, fonts, UniqueIDs), the netlist delta,
saved board == plan (no through via added; nearest new copper 0.112 mm to other nets), polarity, positions, dots,
the release diffs and BOM colours. Fixed after the review:
- the LD0 BOM line said its anodes face "opposite to LD1-LD6"; LD6 (rot 180) faces the same way as LD0 -> "opposite to
  LD1-LD5; LD6, turned 180 degrees, faces the same way as LD0" (`generate_jlcpcb_assembly.py`);
- LD1/LD2 NOTE carried the Asar date (2026-11-27) -> "Green since 2026-11-28 (... as on Zulu A7 no-PMOD Rev 4 since
  2026-11-26 ...)" (`tools/ld12_note_date_sch.py`, ECO of the two NOTE rows, board re-saved and re-released);
- this record's LD6-K to X1-MH2 figure (bounding box) -> the 0.33 mm copper gap;
- `board_illustration.py` docstring named the 2026-11-24 board.
Refuted: LD5-K's in-pad GND microvia (same as LD1-LD3's). Noted, not changed: R4's ComponentDescription still says
"six used" on every board (pre-existing; SPEC/NOTE are the corrected fields).

## Not done / open

- The schematic PDF `zulu_a7_fab_b_schematic.pdf` predates this change.
- Same pre-existing caution as Asar: with a blank EEPROM, channel A's DTR# (ADBUS4) drives PROGRAM_B through R4-A.
