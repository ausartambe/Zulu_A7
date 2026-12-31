# Zulu A7 Fab B Rev 6: X3 is the push-push Molex 503398-1892 (applied 2026-12-16)

**Status: applied in Altium and saved, DRC 0 violations / 0 warnings with all 32 rules, Component Clearance included
(`docs/drc_rev6.drc`). Not released:** Gerbers, drills, BOM, CPL and notes are still to be made, and
nothing has been tried on hardware.

**2026-12-18: the DONE LED LD5 is blue** (LTST-C191TBKT-5A, R135 140R; `docs/ld5_blue.md`). That was a parameters-only
edit: the board is now md5 5109fff4, copper unchanged, DRC 0/0 again (`docs/drc_ld5_blue.drc`). The md5 and SHA-256 below
are those of the 2026-12-16 save.

**2026-12-18: schematic sheets redrawn where texts overlapped** (`docs/sheet_tidy.md`). Drawing only: netlist and
board are unchanged. The schematic PDF was exported from these sheets on 2026-12-19 (7 pages, md5 904f10b7).

Rev 6 is the Rev 5 board (PcbDoc md5 5884f3b7) with one change: the microSD socket X3 goes from the 3M 2908-05WB-MG to the
Molex 503398-1892, the socket of Asar Feather Rev 3. Both are push-push. The Molex is lower (1.28 mm against 1.85 mm), and a
card pushed fully in still stands 1.10 mm past the board edge, where the 3M's ended 0.10 mm inside it.

![Rev 6, Top layer in Altium](rev6_layout_top.jpg)

![West end: X3 with the card mouth at the board edge](rev6_layout_west.jpg)

Board: `Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc`
- md5 838bc35d77a5d24f177718f391fa8e20, 5137408 bytes, saved 2026-12-16 20:22
- SHA-256 80924C91B4D18706458B2D206689A02C56485EF22F67B846DF9EFF47B49A754C
- 68.58 x 25.40 mm as Rev 5; 211 components, 916 pads (the Molex has 14, the 3M 12), 200 nets, 5523 tracks, 2051 vias

## What changed against Rev 5

Positions are in mm from the south-west corner.

| | Rev 5 | Rev 6 |
|---|---|---|
| X3 | 3M 2908-05WB-MG, Top, (8.90, 12.70) r90 | Molex 503398-1892, Top, (7.825, 11.580) r270 |
| Card mouth | west | west |
| Housing front, inside the west edge | 0.80 | 0.80 |
| Card end past the edge: ejected / locked / pushed in | 4.60 / not recorded / -0.10 | 5.40 / 2.00 / 1.10 |
| Tracks / vias | 5592 / 2007 | 5523 / 2051 |
| Laser / buried / through | 1296 / 387 / 324 | 1334 / 408 / 309 |
| Top keep-out fills at X3 | 9 | 9 (the Molex no-copper areas) |
| Bottom label | REV 2.8 | **REV 2.9**, same place |

- **No other part moved**, and no FPGA pin changed. The pin file of Rev 5, `vivado/zulu_a7_fab_b_rev5_pins.xdc`, is valid here.
- Contacts 1 to 8 carry the same signals in the same order, contact 1 (DAT2) at the south end. The shell pads G1-G4 and the
  detect lever B are on GND. The detect switch A is not used and has no net, so firmware detects a card by trying it, as before.
- Copper: 166 tracks and 86 vias out, 97 tracks and 130 vias in, on 13 nets. Both planes were poured again.
- The rotation number differs (270, was 90) because the Molex footprint is drawn the other way round. The mouth still faces west.

### Power around X3

The open card mouth must stay free of live Top copper, so the 5 V line now runs on L3 there. The Li-ion / USB power chip U8
sits under X3, and its supply copper was joined better on the way. Copper resistance, computed from the layout:

| Path | Rev 5 | Rev 6 |
|---|---|---|
| USB 5 V, X1 to U8-25 | 107 mOhm | 56 mOhm |
| VU, U8-24 to U8-5 / U8-18 / U8-11 (regulator inputs) | 10.0 / 14.2 / 18.0 | 8.2 / 9.7 / 8.4 |
| VU, U8-24 to U7-1 (1.0 V regulator) | 19.3 | 17.0 |
| U8-18 to its input capacitor C160 | 22.5 | 6.8 |
| U8-11 to its input capacitor C148 | 6.5 | 4.8 |

The exposed pad of U8 now has five ground via stacks instead of one.

### SD lines, FPGA ball to card contact

Along the track centre lines, without the via barrels; these add 2.5 to 10 mm per line.

| Net | Rev 5, mm | Rev 6, mm |
|---|---|---|
| SD-CLK | 47.7 | 50.4 |
| SD-CMD | 66.7 | 68.2 |
| SD-DAT0 | 61.4 | 64.6 |
| SD-DAT1 | 50.0 | 52.9 |
| SD-DAT2 | 46.0 | 53.0 |
| SD-DAT3 | 50.9 | 55.5 |

With the barrels the longest line is about 75 mm, 0.5 ns, small against a 20 ns clock period at 50 MHz.

## Schematic and library

- Sheet 3: X3's part fields, footprint, pins A and B, and its note. Sheet 4: the notes at JP3 and JP4. Nothing else.
- `zulu_a7.PcbLib` gained the footprint MOLEX-503398-1892 with its 3D body, byte for byte that of Asar Rev 3.
- **Do not run Update From PCB Libraries on JP3 or JP4:** their 1.30 mm Bottom land is on the board only. Do not run the schematic
  Update From Libraries on X3: its symbol still links to the old Hirose library part. The X3 footprint on the board equals the library one.
- `GCT MEM2080-00-128-00-A` fits the same pads. It is **not approved**: 5,000 cycles against 10,000.

## Checks on the saved board

| Check | Result |
|---|---|
| Altium DRC, 32 rules, the same list as Rev 5 | 0 violations, 0 warnings |
| Open connections after the rebuild in Altium | 0 |
| `compare_rev6.py --stage final` (saved board against Rev 5 plus the plan) | MATCH |
| `harness.py final2 --saved` (own check of clearance, joints, planes, power, card mouth) | 31 PASS, 0 WARN, 0 FAIL |
| Microvia marks | 1334 of 1334 |
| `param_sync_gate.py` (schematic against board fields) | PASS, 211 parts |
| `mating_gate.py` | 0 fail, 0 warnings; X3 mates west |
| `release_body_gate.py` | 0 fail, 18 warnings (Rev 5: 18), none at X3 |

## Independent check of the saved board (2026-12-16)

Three reviewers read the saved file (md5 838bc35d) with their own code: copper, part and mechanics, schematic and record. A fourth
tried to refute what they reported. **No fault on the board, in the schematic or in the library.**

- **Copper:** all 200 nets are one island each with the stored pours, no shorts, no pair of nets under 0.0895 mm. Every new track
  end lies inside the copper it joins, so no joint is a corner touch. No stale void at a removed via; thermal spokes unchanged.
  Outside the job, only the REV text and the X3 texts differ from Rev 5.
- **Part:** checked against the Molex drawing SD-503398-003 itself: all 14 pads, not mirrored, contact 1 to 8 on the right card
  signals through to the FPGA balls and the pin file, no Top copper in the prohibited areas, nothing in the zone a reversed card
  reaches, pin-1 dot at contact 1.
- **Schematic:** own netlist of the seven sheets against the board: 0 differences. Only sheets 3 and 4 changed.
- **Found in the texts, corrected:** the stencil step (below), the Update From Libraries warning, the SD length heading, a
  wrong pointer and a missing note in `docs/component_validation.md`, and an outdated working note.

## Use

- **Do not pull a locked card.** Push it in until it clicks and let go; it then stands 5.40 mm out.
- An enclosure needs 5.40 mm free past the west edge for the ejected card.
- Do not solder a pin strip into JP4: its body would reach the board edge. Use flying leads or pogo pins, as on Rev 5.

## First article

1. Scope 5 V at C150 while plugging in a short, thick USB cable. The lower line resistance damps the plug-in ringing less; an
   estimate with a stiff source gives a peak near the 7 V limit of U8. Rev 5 is only slightly better. If it is too high, add a
   TVS diode or an RC damper in the next revision.
2. Try the card: insert, lock, push, eject. Check that a fingertip pushes it fully in at the 1.6 mm board edge.
3. Inspect the eight contact joints of X3. Its leads may be 0.10 mm out of plane.
4. Scope VCC1V0 at power-on. Its regulator U7 (SC189A) feeds about 165 uF of capacitors; the data sheet (p. 19) advises 30 uF at
   most to avoid start-up problems. Never add bulk to this rail.

## Open points for the release

1. **Assembly texts still describe the 3M.** Update `tools/generate_jlcpcb_assembly.py` (REFLOW_LIMITS, stencil text, LCSC
   tables, PACKAGE_NAMES, STALE_MPNS, EDGE_LINE_NOTES, DESCRIPTION_OVERRIDES), X3_PATTERN in `tools/fab_notes.py` and the X3
   rows of `tools/bom_audit.py`. Take the process text from Asar Rev 3 (`docs/x3_molex.md` there): no washing, 20 to 50 s above
   220 C, peak 250 C, Bottom first and Top last, no card in X3 during reflow, thermocouples at U1 and X3.
   **Stencil: on this board X3 is on the TOP, beside U1.** Keep U1's thickness (0.08 mm or PCBWay's value) over the Top and step
   up to 0.12 mm only round X3, with 100 % apertures; the nearest other Top pads are BTN at 1.95 mm and C158 at 2.89 mm. Never
   0.12 mm for the whole Top: U1's 0.225 mm apertures would starve. Do not copy the Asar sentence about the Bottom stencil.
2. U1 and X3 are on the same side and pull against each other: U1 wants at least 60 s above 217 C, X3 allows at most 50 s
   above 220 C. PCBWay has to measure both on the first article.
3. 55 sites now have lasers on both sides of a buried via (Rev 5: 51). Give PCBWay the new number, and keep "fill and cap all
   microvias and buried vias" as a requirement.
4. The open points of `docs/rev5_layout.md` still hold: the east edge at X5 and the release tools.
5. West edge: the housing stays 0.80 mm inside the V-scored edge as on Rev 5, but X3's contact pads now start 1.65 mm from it
   (Rev 5: 4.35). Give PCBWay both numbers with the depanel notes.
6. `docs/component_validation.md` was not generated again: only its X3 rows were edited, and X5, R137, R138 and C169 (Rev 5)
   are missing from it.
7. `docs/drc_rev6.drc` holds the absolute path of the board, as the DRC logs of Rev 4 do.
8. LD5 is blue since 2026-12-18: the BOM needs the -5A part, R135 on the 140R line, the handling note (port Asar's
   LED_LINE_NOTES append, LD5 in the moisture/ESD list) (`docs/ld5_blue.md`, "For the Rev 6 release").

## Files

- `tools/route/x3_molex/final2/`: the plan, its results (`gates.txt`, `gates_saved.txt`) and the run order in Altium.
- `tools/route/x3_molex/`: footprint data, check harness, the three designs it was chosen from (A, B, C) and the superseded
  first choice (`final/`). `altium/`: script emitter, proof and comparison.
- `tools/FabB6_{Place,Copper,Keepout,Conn}`: the Altium scripts, each run once in that order, repour before the last.
- `tools/x3_molex_{sch,lib,sch_proof}.py`: the schematic and library edits and their proof.
- Rollback: `backups/*.pre-x3-molex` (not in git) are the Rev 5 files.
