# Asar Feather: DONE LED, UART activity LED and LED colour swap (2026-11-27)

The owner asked for the Zulu A7 no-PMOD Rev 4 changes "done led, uart traffic led" on the Asar Feather and chose the
LED colour swap as well (not the silk labels, not the routing clean-up). The circuits are the no-PMOD ones in their
final state (`Zulu_A7_no_pmod/Rev_4/docs/done_led.md`, `rxtx_led.md`, `led_colour_swap.md`).

**Rev 2, 2026-12-16: the DONE LED LD5 is now blue (Lite-On LTST-C191TBKT-5A) and R135 is 140R; see `ld5_blue.md`.
The orange / 1K figures below are the 2026-11-27 design, which Rev 1 keeps.**

Board: `asar_feather.PcbDoc` MD5 `5692230e` (SHA-256 `D72DB5AD...0742FAFF`), saved 2026-11-27 19:45:18 after the R4
note fix below (parameters only). DRC 19:45:36: 0 violations, 0 warnings on all 36 rules, Component Clearance
included (`docs/drc_r4_note.drc`). Copper as saved 15:50:28 (MD5 `d1127c45`, SHA-256 `B897B49A...0790A5E3`, DRC
15:50:47 `docs/drc_led_port.drc`). 1369 laser microvias verified. Before: MD5 `2d0736f2` (2026-11-23).

## Circuits

```
DONE LED:  VCC3V3 - R4 G+H 200R - FPGA-DONE (U1 U12) - R4-B 100R - DONE (U2-22) - R135 1K - LD5 orange - GND
UART LED:  VCC3V3 - R136 1K - LD6 yellow (A -> K) - FT-RXTX-LED = U2-54 (BCBUS3 RXLED#) + U2-55 (BCBUS4 TXLED#)
```

| Part | MPN | Notes |
|---|---|---|
| LD5 | Lite-On LTST-C191KFKT (orange 605 nm) | ~1.2 mA; FPGA-DONE ~3.07 V, DONE at the FT2232H ~2.95 V (worst 2.95 / 2.82 V, VIH 2.0 V) |
| R135 | Yageo RC0201FR-071KL, 1K | the existing 1K 0201 BOM line |
| LD6 | Lite-On LTST-C191KSKT (yellow 591 nm) | ~1.3 mA while RXLED#/TXLED# pulse low; channel B must stay in UART mode in the EEPROM |
| R136 | Yageo RC0201FR-071KL, 1K | same line |
| LD1, LD2 | LTST-C191KRKT red -> LTST-C191KGKT green | user LEDs, R83/R84 330R: 3.9 mA |
| LD3, LD4 | LTST-C191KGKT green -> LTST-C191KRKT red | power good (R107 680R), charging (R108 1K from VU) |

DONE is tapped on the FT2232H side of R4-B, as on no-PMOD. Toolchain caution carried over: openFPGALoader's
`digilent` cable profile drives ADBUS5 (= DONE) high; use `-c ft2232`. With FT2232H channel B in UART mode (a blank
EEPROM defaults to it), pins 54/55 are RXLED#/TXLED#; the Cmod A7 ties them to one LED cathode the same way.

## Schematic

`tools/led_port_sch.py` (one run; backups `backups/*.SchDoc.before_led_port`):
- sheet 4 `asar_a7_4.SchDoc` (FT2232HQ/JTAG/clock), which has the same U2 and R4 drawing as no-PMOD's sheet 4:
  R135 (clone of R24) + LD5 (clone of LD3) at no-PMOD's coordinates with the DONE label and a 3-line caption;
  R136 + LD6 cloned from those; U2-54/55 tied by a short wire labelled FT-RXTX-LED (Asar had no No-ERC marks there).
  LD3's designator font (sheet 2 #9, Courier 6 rotated) maps to sheet 4 #3, as no-PMOD did. Header Weight rewritten.
- sheets 2/3: LD3/LD4 and LD1/LD2 Comment, MANF#, SPEC (and the LD1/LD2 NOTE) in place.
- Netlist diff (`tools/sch_netlist.py`): only DONE +R135-1, GND +LD5-K, VCC3V3 +R136-1, new FT-RXTX-LED (LD6-K,
  U2-54, U2-55), N$LD5-A and N$LD6-A; the singletons N$U2-54/55 gone.

## PCB

1. **ECO** (Design > Import Changes): Disable All, then only the 22 rows of this change: 4 comment rows and 4
   parameter rows (LD1-LD4), add LD5/LD6/R135/R136, LD5-K / R135-1 / R136-1 to their nets, add nets FT-RXTX-LED,
   NetLD5_A, NetLD6_A. Left off (pre-existing, not ours): 15 footprint design-item-ID swaps (C160-C167, C78, C80,
   R113-R118), U1 GATE / JP3 / JP4 NOTE parameters, 10 net-class and the USB diff-pair removals, component-class
   members. (The first ECO run was lost when Altium dropped to Viewer mode; it was redone after the licence came back.)
2. **Site search** (`tools/route/led_port/sites.py`, whole Top side, 0.1 mm grid, 4 rotations, resistor beside the
   anode): pads >= 0.15 mm from every Top/through pad, bodies >= 0.26 mm, clear of printed silk, rips counted. The only
   0-rip room is the west pocket between X1, LD3/LD4 and U2, which also groups the status LEDs by the USB connector.
   A pair search then picked the tidy layout:
   - LD5 rot 0 (cathode east like LD3/LD4) in LD3/LD4's column: A (4.73, 6.76), K (6.33, 6.76);
   - LD6 rot 0 in the same row, 2.75 mm west: A (1.98, 6.76), K (3.58, 6.76);
   - R135 / R136 rot 90 under each anode: pad 1 at y 5.21, pad 2 at y 5.81.
   y 6.76 (not 6.80) keeps a 0.12 mm mask web to X1-MP2 (0.20 mm copper gap).
   Gates on the placed model: `newpad_gate.py` (min 0.22 mm to other-net copper), `tools/pad_gate.py` (0 under the
   0.10 mask sliver), `tools/body_check.py` (0 findings at 0.26 mm).
3. **Routing** (`add_parts.py` -> `tools/router.py --clear 0.077`): signal nets first (DONE, FT-RXTX-LED, NetLD5_A,
   NetLD6_A; `router_sig.json`), then the GND / VCC3V3 ties seeded on them (`router_all.json`). The anode links were
   put on the pad centre lines by hand and `gloss_new.py` (no-PMOD's gloss, limited to tracks flagged new) made every
   new segment 0/45/90 deg (`gloss.json`). Final `plan.json`: 20 tracks, 15 vias, nothing removed.
   - DONE: Top from R135-1 east to a through via (7.45, 5.575), L4 east, buried L3-L4, Top-L2-L3 stack onto the
     existing DONE copper at (10.6, 5.85).
   - FT-RXTX-LED: Top link across the inner ends of U2-54/55, laser stack in U2-55, L3/L4 west under U2 with two
     buried vias, laser stack in LD6-K.
   - LD5-K: Top-L2 laser in the pad to the GND plane. R136-1: Top>L2>L3>L4>L5 column at the pad to the VCC3V3 plane.
   - Checks: `tools/route_check.py --clear 0.0762` PASS (0 violations, 0 open), no off-45 segment,
     `vip_check` / `vip_tight` (no through via in or near an SMD pad) PASS, `tools/hole_gate.py` PASS.
4. **Apply**: `tools/AsarLedPlace.pas` (all 8 pads within 0.005 mm, designators/comments hidden),
   `tools/FeatherCopper_LedPort.pas` (15 vias, 20 tracks, no missing net), Repour All, `tools/AsarRebuildConn.pas`
   (159 nets, 0 connections left), save, close, `tools/mark_microvias.py --expect 1369` (10 marked), reopen, DRC 0.
5. **Cathode dots** (owner rule 2026-11-20): `tools/AsarLedDots.pas`, 0.40 mm Top Overlay dots owned by the parts.
   LD5: K + (0.975, -0.375) as on LD3/LD4, 0.275 mm to its mask opening. LD6: 1.01 mm south of K (its east side is
   LD5's anode, 0.25 mm away), 0.31 mm to the opening. `tools/route/led_port/dot_check.py` PASS; DRC 0 after the save.

## Verified on the saved file

| Check | Result |
|---|---|
| Saved board re-extracted (`route_model.py`) vs placed model + plan (`compare_saved.py`) | MATCH: 848 pads, 4913 tracks, 1794 vias |
| DRC (36 rules, Component Clearance, silk) | 0 / 0 |
| `fab_facts.py` vs the 2026-11-23 release | through 109 -> 110, buried 311 -> 315, lasers 1359 -> 1369; 4 new in-pad lasers (LD5-K, LD6-K, R136-1, U2-55); no new mask-to-via contact, no other change |
| Through vias in SMD pads | 0 |
| Gerbers vs 2026-11-23 (aperture-resolved) | bottom mask / paste / silk unchanged, one new through-via land on Bottom, 8 new pads in top mask / paste, 2 dots on top silk; inner layers changed only by the new vias / tracks |
| Body gate (release) | 0 fail, 5 warn (pre-existing) |

## Release (PROVISIONAL, pending PCBWay's via-in-pad answers)

- Rebuilt after the R4 note fix (see below); the zips first built for the LED port are in
  `backups/*_r4-note_superseded.zip`.
- `fabrication/Asar_Feather_PCBWay_Fabrication_2026-11-27_PROVISIONAL.zip` PASS (25 entries; notes 385 lines; via-in-pad
  CSV 506 rows). `package_fabrication_release.py`: board hashes, drill table (TXT T03 110, TX3 315, TX6 0.15 224, TX7
  0.15 205, TX9 0.15 242), microvia total 1369, release-history paragraph.
- `assembly/Asar_Feather_PCBWay_Assembly_2026-11-27_PROVISIONAL.zip` PASS: 71 BOM lines (69 placed + 2 ship-loose),
  178 fitted (50 top / 128 bottom). BOM changes: LD1/LD2 green, LD3/LD4 red, new LD5 orange and LD6 yellow lines,
  R135/R136 on the 1K 0201 line; CPL +4 rows. `generate_pcbway_assembly.py`: LD5 removed from STALE_REFS (the old Zulu
  charger LED designator is reused), orange/yellow descriptions, "two groups face opposite ways".
- 2026-11-23 zips moved to `backups/*_led-port_superseded.zip`.
- Board pictures redrawn (`picture_dump.py`, `board_pictures.py`, which now colours orange/yellow LEDs).

## Not done / open

- `asar_feather_schematic.pdf` predates this change (it was already older than the 2026-11-17 sheet edits).
- FIXED 2026-11-27 (R4 note): R4's SPEC said "six elements used, two spare" and its NOTE "TWO ELEMENTS ARE SPARE
  (pads 7-10) ... Leave the spare pads unconnected", but G+H have been the DONE pull-up since the Zulu import (review
  wf_994061f6-e94, confirmed). See "R4 note fix" below. Zulu A7 no-PMOD Rev_4 got the same fix the same day
  (`Zulu_A7_no_pmod/Rev_4/docs/rev4_release.md`); the stale text is still on sheet 4 of no-PMOD Rev_1-Rev_3 and Fab B
  Rev_1/Rev_2.
- Pre-existing, not from this change: U2-21 (ADBUS4) drives FPGA PROGRAM_B (RST#, U1-V10) through R4-A 100R. With the
  blank EEPROM PCBWay fits, channel A is a UART and ADBUS4 is its DTR# output, so opening channel A's COM port holds
  the FPGA in PROG reset (LD5 dark) until the port closes. Program U10 with channel A as non-UART (e.g. Vivado
  program_ftdi) before boards reach users, or open only channel B's port. (Review wf_994061f6-e94, confirmed.)
- Review wf_994061f6-e94 otherwise clean: release packages (0 findings), board geometry (one finding refuted: the 4
  new buried vias use the board-wide 0.27 mm land, which the open PCBWay land question covers), schematic netlist and
  records.
- The ECO's pre-existing unrelated proposals (footprint design-item IDs, JP3/JP4 notes, net classes) stay unapplied.

## R4 note fix (2026-11-27, owner: "Yes, fix the note")

- `tools/r4_note_fix_sch.py` (text-matched, all 8 R4 part-record copies on sheet 4; backup
  `backups/asar_a7_4.SchDoc.before_r4_note`): SPEC now ends "all eight elements used"; NOTE says A-F are the six series
  resistors and G AND H (pads 7-10) ARE NOT SPARE -- the 200 ohm FPGA DONE pull-up, VCC3V3 - pad 8 - H - pad 9
  (DONE-PU) - pad 10 - G - pad 7 - FPGA-DONE, which LD5 also lights through; TCK's other neighbour is G (static once
  configured); pad nets 7 FPGA-DONE, 8 VCC3V3, 9/10 DONE-PU. Schematic netlist byte-identical before/after.
- ECO: only "2 parameter change(s) (NOTE, SPEC) In R4" (everything else disabled). Board saved 19:19:15 (MD5
  `3dce1706`), DRC 0/0 19:19:37.
- Review wf_9127feb0-c1f (schematic records, engineering, board scope, release; each finding verified separately)
  confirmed the records, gate letters (G = pads 7/10, H = 8/9) and every pad/net claim, and found three sentences of
  the NOTE still written for spare G/H. Second pass `tools/r4_note_fix2_sch.py` (backup
  `backups/asar_a7_4.SchDoc.before_r4_note2`; same text on no-PMOD Rev_4):
  - why the pull-up is needed: DONE has only a ~10k internal pull-up (UG470 calls an external one optional), and LD5
    (R135 1K) loads DONE through element B, so with the internal pull-up alone DONE would sit near 1.9 V, below the
    2.0 V VIH, and startup could stall;
  - dissipation: "63 mW per element is twenty times the worst case" now applies to the series elements only; G and H
    carry 16.5 mA, about 27 mW each, whenever DONE is held low (continuously on an unconfigured board), a 2.3x margin;
  - the 6-element substitute paragraph is marked moot (a substitute needs 8 elements or a separate 200-330 ohm DONE
    pull-up) and "six discretes" became "eight discretes".
  Netlist byte-identical; ECO only "1 parameter change(s) (NOTE) In R4"; board saved 19:45:18 (MD5 `5692230e`), DRC
  0/0 19:45:36 (`docs/drc_r4_note.drc`); `route_model.py` of the saved board equals that of d1127c45 (848 pads, 4913
  tracks, 1794 vias); `fab_facts.json` differs only in the source hash/size.
- Gerbers 19:47:03 / NC drill 19:47:50 regenerated; against the LED-port zips (`backups/*_r4-note_superseded.zip`)
  only the Gerber `TF.SameCoordinates` UUID, the DRR date, the notes' board hash / DRC time and the assembly PDFs'
  trailer IDs differ; drill files, LDP, via-in-pad CSV, BOM and CPL byte-identical.
- Fabrication zip SHA-256 `8D44C060...B6CB3380` PASS; assembly zip `3A3FC2FC...6F155EC4` PASS (each built once; the
  hashes are those of the files on disk -- an earlier version of this line recorded the hashes of a build that a
  re-run then replaced).
