# Rev 4 finishing pass (2026-12-24)

**Status: applied in Altium and saved. Board md5 3e44a511, Altium DRC 0 violations, 0 warnings (48 rules checked), unrouted
connections 0.** No PCBWay release has been built for Rev 4.

Before this pass the board was the Rev 4 re-route, `b2df0b2c` (`rev4_layout.md`), and a copy of it is in
`backups/pre-finish_2026-12-24/` (not in git). Pictures, before and after: `rev4_finishing_pass.pdf`.

## Why

Six independent specialist reviews of the routed board (power, ground, signal, analog, manufacturing, layout craft;
75 findings, none a blocker) asked for the same things as on Fab B Rev 7. The owner approved the copper-only set,
plus two items: C38 next to Q1, and six fiducials. Left out by the owner:

- C149 turn, R25, C124, AIN15 skew, bulk-capacitor link widening, the 54 hidden side steps;
- items CR-07, CR-11, pi-9 and SI-06 (XDC);
- windowpane paste, X4 mounting-pad GND;
- three more 0201 capacitors at the FT2232H.

## What changed

| What | Before | After |
|---|---|---|
| Ground fill, Top / Bottom (GND_TOP, GND_BOTTOM) | none | 231.8 mm2 in 20 pieces / 135.3 mm2 in 14; every piece tied to L2 |
| VCC1V0 core supply on Bottom (V1_MID) | tracks only | 13.8 mm2 area from the U7 output side to the U1 core vias |
| L4 VCC1V0 jumper beside U2 | 0.40 mm | 0.60 mm |
| VCC1V0 drop U7 cannot see (sense pin U7-4 to the 8 core balls) | 23-25 mV/A | 17-19 mV/A (-25 %) |
| U8 (LTC3556) exposed pad: GND columns to L2 | 2 | 8 (six new, each laser-laser-buried-laser) |
| U8 exposed pad to ambient, still air (board model) | about 81 K/W | about 73 K/W |
| C113-2 | no column of its own | full GND column to L2 |
| C38 (10 nF 0201, bypass of the 12 MHz oscillator Q1) | Bottom, 16 mm of plane path from Q1 | Top, beside Q1 (rotation 180): mounting inductance about 2.8 -> 0.3 nH (with the capacitor's ESL 3.05 -> 0.54 nH) |
| Stitching vias | | 6 Top-L2 lasers, 3 through vias |
| Teardrops | none | on vias and drilled pads only (809, all layers) |
| Fiducials | none | FD1-FD3 Top, FD4-FD6 Bottom |
| Tracks / vias | 2564 / 1719 | 2562 / 1753 |
| Design rules | 72 | 87 |

Details:

- **Ground fill.** Gaps:
  - 0.20 mm to other copper, through vias included;
  - 0.25 mm to through-hole pins;
  - 0.30 mm to the USB pair, to the XADC and reference nets (AIN15/16, ANALOG-IO0/1, NODE_P0/P1, AREF, FT-REF, GNDADC,
    VCCADC), to the switch nodes (PWR_SW*, NetL3_1) and to the X2 header pads;
  - 0.40 mm to the board edge;
  - 0.40 mm by rule to the NPTH holes; in practice the fill stays 2.50 mm from their centres (1.25 mm from the walls);
  - 1.00 mm at the panel tab windows.
  - No fill goes inside the U1 and U3 ball fields, along the two X2 header rows, under the Bottom inductors L1, L2, L3,
    L8 and L9, or into the microSD keep-outs.
  - Every GND pad in the fill connects through thermal relief, so that small parts do not tombstone: 0.15 mm spokes across
    a 0.20 mm gap, up to 4 by rule and 2 on the 0201/0402 parts listed in `PolygonConnect_SMALL`.
  - Direct connection is used only for:
    - the GND exposed pads U2-EP and U8-29;
    - the SMD shell tabs of X1 (MP1-MP4), X5 (MP1/MP2) and X3 (G1-G4);
    - the GND pads of C149, C78, C85 and C86.
  - The fill came out smaller than the forecast (Top about 286 mm2, Bottom about 250 mm2). The forecast poured copper
    over the relief air gaps. Use the saved areas above for any copper-balance figure.
- **VCC1V0 area.** It runs from the east end of the L4 jumper (the VCC1V0 via at 9.925, 8.125, which the jumper joins to
  C84) past C85/C86 to the U1 core via at (21.35, 11.275). The direct connection applies only to VCC1V0 SMD pads.
- **Stitching vias.** The plan had 7 Top-L2 lasers. The one at (37.40, 2.55) was removed after the first DRC: the Top
  fill does not reach it there, so Altium flagged it as a net antenna.
- **New laser vias.** 27 were marked as Altium microvias after the save (`tools/mark_microvias.py`), 1334 in all.
- **C38.** Pad 1 (GND) is at (16.71, 16.80), strapped 0.30 mm wide to the GND via at (16.94, 16.365). Pad 2 (VCC3V3) is
  at (16.11, 16.80), on a short track to Q1-1. The old Bottom site left no stub.
- **Fiducials.** Each is a round 1.0 mm copper dot with no hole, no net and no paste, made as a free pad, so it is in
  neither the CPL nor the BOM. Coordinates are in mm from the board's lower-left corner, as in the CPL:

  | Fiducial | Side | x | y | Mask opening |
  |---|---|---|---|---|
  | FD1 | Top | 40.60 | 8.30 | 2.0 mm |
  | FD2 | Top | 16.56 | 18.00 | 1.6 mm |
  | FD3 | Top | 6.82 | 9.54 | 1.6 mm |
  | FD4 | Bottom | 3.15 | 6.35 | 2.0 mm |
  | FD5 | Bottom | 27.94 | 3.88 | 2.0 mm |
  | FD6 | Bottom | 43.18 | 19.78 | 2.0 mm |

  - Rules `Clearance_FIDUCIAL_*` keep copper away from the dots: 0.55 mm from FD1 and FD4-FD6, 0.35 mm from FD2/FD3.
    They keep the fill 0.55 mm (Top) and 0.75 mm (Bottom) away.
  - The free Top text 'A7' moved 0.90 mm east, to make room for FD1.
  - Neither triangle matches itself when the board is turned by 180 degrees: the nearest coincidence is more than 5 mm off.
- **New rules, 15.**
  - Fill clearances: `Clearance_GND_FILL`, `_TH`, `_SENS`, `_X2`, `_NPTH`, `Clearance_VCC1V0_AREA`, `_AREA_SENS`.
  - Connect styles: `PolygonConnect_GND_SOLID`, `PolygonConnect_SMALL`, `PolygonConnect_VCC1V0`.
  - Fiducials: five `Clearance_FIDUCIAL_*`.
  - Every old rule kept its value and scope; only priorities moved. Wherever a new and an old clearance rule apply to
    the same pair of objects, the new one is the stricter. The 0.20 mm fill rules rank above `Clearance_NPTH_Track`
    (0.25) but cannot overlap it, and fill to NPTH is held by `Clearance_GND_FILL_NPTH` (0.40).

## Checks on the saved file

| Check | Result |
|---|---|
| Altium DRC, 2026-12-24 21:15 | 0 violations, 0 warnings, 48 rules (36 before: the pass added 12 clearance rules). Unrouted 0 (`ConnRev4`) |
| Copper against the plan (`tools/route/finish/emit/x_final.json`) | tracks equal; vias equal except the dropped laser |
| `mark_microvias.py --expect 1334 --verify` | 1334 microvia records |
| Body gate (`release_body_gate.py`) | PASS: 0 fail, the same 5 warnings as before |
| Mating gate | PASS: 0 fail, 3 exemptions as before |
| Parameter sync | PASS: 201 designators, 2602 parameters |
| Floating copper (`float_gate.py`) | 0 groups |
| `check/fill_check.py` | every area at or above its own rule; edge, NPTH, keep-out fills and tab windows kept; no net split or joined; all 34 outer GND pieces reach L2; no piece under 1.5 mm2 |
| `check/elec_check.py` | see the list below |
| `check/fiducial_check.py` and `check/stream_diff.py` against the backup | six dots as listed; 32 streams changed, every change planned; L2 plane unchanged; L5 lost 2.2 mm2, all at the new vias |

What `elec_check.py` found:

- GNDADC copper is unchanged and still reaches GND only through the bead L6.
- Hole to hole is 0.24 mm or more for all 37 new vias.
- All teardrops are on vias or drilled pads; none is near the edge or in a tab window.
- No through via lands in a pad, so the no-plug via plan holds.

`tools/route/human_route/judge.py` belongs to the re-route and knows no poured areas. On this board it reports, all as
expected:

- the nine stitching vias and the old GND through via at the former C38 site (25.40, 2.388) as dead;
- the 0.30 mm C38-2 track as a width miss;
- with `--vias`, the frozen GND/VCC3V3 nets as changed and the seven new columns as stacks over a buried via.

Gate scripts changed: KiCad reads a free pad as a part without a name.

- `tools/comps_from_board.py` and `tools/mating_gate.py` now skip the six FD pads, as on Fab B Rev 7. Any other nameless
  part stays in: the body gate still fails on it (no body model), and the mating gate counts it as a tall body and warns.
- `tools/generate_pcbway_assembly.py` lists the fiducials in the assembly notes and no longer lists C38 among the Bottom
  0201s. `check_fiducials()` checks each one against the board: side, centre, 1.0 mm round dot, no hole, mask opening,
  no paste.
- `tools/package_fabrication_release.py`: the panel text says the boards carry fiducials of their own.

**Independent review of the saved board.** Two reviewers (power and thermal; manufacturing and assembly) and three
checkers each reported findings. Two verifiers then tried to refute every finding:

- **Blockers:** none. One finding was refuted: thin L5 copper at the new via beside X2-16.
- **Corrected:** the assembly-note texts above.
- **Confirmed, left as is:**
  - The Bottom fill piece beside X3 (5.4 mm2) has no via of its own. It is tied through one 0.15 mm relief spoke to the
    card-detect contact X3-B (GND), which has its own via column to L2.
  - Six fill pieces run 5-6.6 mm from their nearest tie, against 4.5 mm in the plan. Electrically negligible.
  - FD2 is crowded: other bare copper is about 1.0 mm from its centre.
  - With the loose header X2 fitted, its housing covers 0.46 mm of FD6's opening. This does not affect SMT assembly.
  - 24 via teardrops reach into the mask opening of a same-net SMD pad. They add negligible solderable copper.

## Limits to tell a user (both existed before this pass; the pass improved them)

- **FPGA core current.** The regulator U7 (SC189A) senses at its own pin.
  - Worst case: setpoint 0.965 V against VCCINT minimum 0.950 V leaves 15 mV for the copper.
  - At 17-19 mV/A, that holds the spec at the worst-case corner up to about 0.8 A with cold copper and about 0.7 A warm.
  - A typical board at 1.04 A ('heavy' design) sits near 0.98 V. Medium designs (0.40 A) have ample margin.
  - Moving U7's feedback to the balls was judged not worth the stability and open-sense risk on a fixed-output part.
- **Heat, still air, standalone** (no heat into headers or a host board).
  - Model: both faces at 12-15 W/m2K. The board mean rises about 29-36 K per watt.
  - At the 1.78 W typical budget (`ltc3556.md`): board mean about +50 to +64 K; U8 junction about +68 to +81 K above
    ambient.
  - From about 30 C ambient (12 W/m2K) to about 40 C (15 W/m2K) upward, U8 reaches its 110 C charger thermal
    regulation, and charging slows.
  - Designs above the typical budget need airflow, a host board or a heatsink on U1.
  - Measure U8 and U1 with a thermocouple at bring-up. `ltc3556.md` carries the corrected figure; the 22 C there before
    used the datasheet's JEDEC board value.

## Before the Rev 4 release

The release scripts are still set for Rev 3:

- `RELEASE_PREFIX`, `RELEASE_NAME` and `RELEASE_DATE` still name Rev 3.
- `EXPECTED_MICROVIA_TOTAL` (1386, from the Rev 3 drill files) needs re-pinning.
- The fab notes and the PCBWay enquiry give the number of stacked drill sites; the pass adds seven 4-deep stacks (the U8
  columns and C113-2).
- The Rev 3 moved-parts pin does not know C38's new place.

## How it was applied

Generators: `tools/route/finish/`.

- `plan.py` writes the part files; the fiducial sites in `parts/c_fid.json` were measured with `fid.py`.
- `stitch.py` places the stitching vias (`parts/d_stitch.json`).
- `emit_finish.py all` writes the Altium scripts `tools/AsarR4X_*.pas`, except `AsarR4X_Fix1.pas`, which was written by
  hand after the first DRC.

In Altium, on the open board, in this order:

1. `AsarR4X_Probe` (ProbeCutoutA)
2. `AsarR4X_Place` (PlaceFinish: C38)
3. `AsarR4X_Copper` (CopperFinish, which refuses unless C38 is placed)
4. Tools > Teardrops: vias and drilled pads only
5. `AsarR4X_Areas`: AreaRules, SupplyAreas, GroundFill
6. `AsarR4X_Silk` (SilkFinish)
7. `AsarR4X_Fid` (Fiducials)
8. `AsarR4X_FidRule` (FidRule)
9. Repour All
10. `AsarR4X_Fix1` (DropAntenna: the laser at 37.40, 2.55)
11. Repour All, DRC, save
12. `mark_microvias.py --expect 1334`, then reopen, DRC, save

Altium compiles a script unit once per session, so each script is loaded as its own `.PrjScr`
(File > Run Script > Browse > From file).

Check scripts: `tools/route/finish/check/`; the saved board's model is in `tools/route/finish/after/`.
