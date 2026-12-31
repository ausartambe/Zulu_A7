# Fab B Rev 5 study: Pmod J1 south, STEMMA QT connector X5 in the north-east corner (2026-12-16)

**Status: applied in Altium on 2026-12-16, DRC 0 / 0 (board md5 ae71de29). The record is `docs/rev5_layout.md`.** The text
below is the study as written before that. "Live board" and "today" mean the plan D board, md5 a904386f.

## Verdict

**It fits, and it is the better of the two layouts. Build this one.**

- Move J1 to one pin pitch (2.54 mm) south of its Rev 4 place. A 2x6 Pmod module then ends flush with the south edge.
- Put X5 in the freed north-east corner, mouth east.
- **I2C becomes two parallel tracks of 27 mm on the Top layer, with no via at all.** Plan D needs 12 via objects for it.
- The FPGA pins stay as they are on the board today, so the netlist, the XDC and the FPGA designs do not change.

**The price:** two 0201 resistors (R29, R33) move next to the FPGA and four ordinary Pmod signals are re-routed. The change
is a second round of scripts, repour and DRC in Altium.

**Independent check: no blocker and no major problem.** It found two small improvements, and the plan below includes both:
more room between C169 / R138 and X5's pads, and one through via in place of two lasers on PMOD-4.

![Recommended plan, Top view](stemma_ne_study.png)

## Placement

Coordinates are in mm from the south-west corner. "Today" is the live Rev 5 board.

| Part | Side | Rev 4 | Today (plan D) | This plan |
|---|---|---|---|---|
| J1, 2x6 Pmod socket | Top | (65.13, 12.70) r90 | (65.13, 15.24) r90 | **(65.13, 10.16) r90** |
| X5, STEMMA QT | Top | - | (65.80, 3.80) r90 | **(65.80, 21.60) r90**, mouth east |
| R137, 4.7K, SDA pull-up | Top | - | (62.20, 4.75) r90 | (61.52, 21.80) r90 |
| R138, 4.7K, SCL pull-up | Top | - | (61.95, 8.89) r0 | (61.95, 23.40) r90 |
| C169, 100 nF | Top | - | (61.35, 2.30) r90 | (62.10, 21.25) r90 |
| R26, 200 ohm (JA1 / PMOD-1) | Bottom | (63.15, 22.59) r0 | (63.15, 24.05) r0 | (63.15, 22.59) r0, its Rev 4 place |
| R29, 200 ohm (JA4 / PMOD-4) | Bottom | (61.10, 9.85) r180 | same as Rev 4 | **(54.45, 9.55) r0** |
| R33, 200 ohm (JA10 / PMOD-10) | Bottom | (59.05, 14.17) r0 | same as Rev 4 | **(56.05, 9.80) r180** |

- **J1:** pin 1 at y 16.51, pin 6 at y 3.81, body y 2.54 to 17.78. Pin order and the 12 nets are unchanged.
- **Gaps:** X5 to J1 body 0.82 mm. Bottom hand-solder gap at J1 1.37 mm, as on Rev 4. C169 to X5's pads 0.38 mm, R138
  0.53 mm, R137 to C169 0.28 mm body to body (rule 0.254).
- **R93 and R94** (UART pull-ups) stay. Moving them is an option, see below.

## Pins

| X5 pin (pads at x 63.405) | y | Signal | FPGA ball |
|---|---|---|---|
| 1 (south end) | 20.1 | GND | - |
| 2 | 21.1 | VCC3V3 | - |
| 3 | 22.1 | I2C-SDA | P19 |
| 4 | 23.1 | I2C-SCL | M19 |

LED2 stays on M18 and the button on N19. No pad changes its net against the live board. Swapping SDA and SCL was tried and
gives nothing.

## I2C wiring

| | I2C-SDA | I2C-SCL |
|---|---|---|
| Length | 26.9 mm | 26.8 mm |
| Layer / vias | Top / 0 | Top / 0 |
| Smallest track gap | 0.103 mm (C144-1) | 0.102 mm (LED0_R via) |

- Each line leaves the FPGA through an existing Top lane between the decoupling capacitors: SCL takes the old JA4 lane
  (y 11.65), SDA the old JA7 lane (y 9.97, then y 8.35).
- They meet near (60.8, 10) and run side by side, straight north between R4 and J1 (x 61.44 and 61.68), with one short jog
  at y 19.5. They enter X5-4 and X5-3 through the pull-up pads, without crossing.
- Width is 0.076 mm near the FPGA and 0.102 mm on the pair, with 0.138 mm between the lines.
- Nothing runs between J1's or X5's pads, or along the east edge.

**Why it is the best found.** Zero vias cannot be beaten. At 100 to 400 kHz the extra 6 to 8 mm of track against plan D add
only about a picofarad, while every laser stack is a yield and cost item. The straight lane was closed by one net, PMOD-10 on
Top. With R33 beside the FPGA, PMOD-10 runs to J1 on L4 and the lane opens. R29 does the same for PMOD-4.

## Nets disturbed against Rev 4

- **Re-routed:** JA4 (8.3 mm shorter), JA7 (same length and via count), JA10 (6.2 mm shorter), JA9 (one Bottom track moved
  0.2 mm), PMOD-4 (+13.5 mm, on L4) and PMOD-10 (+5.8 mm, on L4).
- **Re-laid to the moved J1:** PMOD-1, -2, -3, -7, -8 and -9, by 2.54 mm or less.
- **As on the live board:** LED2 from M18, FT-PWREN# and UART_FT_DTR# removed.
- **Local ties only:** VCC3V3 and GND.
- **Not touched:** SDRAM, USB, flash, configuration, JTAG, clocks and the button. BTN, CHAN-CLK and JA1, which plan D
  nudged, go back to their Rev 4 copper.

## Vias

| | Rev 4 | Today (plan D) | This plan | Option with R93 / R94 |
|---|---|---|---|---|
| Laser | 1328 | 1312 | **1296** | 1276 |
| Buried L3-L4 | 406 | 390 | **387** | 383 |
| Through | 321 | 324 | **324** | 325 |
| Total | 2055 | 2026 | **2007** | 1984 |

No new via type, no new through via in a pad, no new microvia in a pad.

## Tight spots (rule 0.09 mm)

On the whole board, gaps under 0.10 mm fall from 1033 on the live board to 1002. The plan removes 36 of them and adds five:

| Gap | Where | Note |
|---|---|---|
| 0.0947 (2 rows) | BTN to CHAN-CLK at (52.0, 10.5) | the released Rev 4 copper comes back |
| 0.0947 (2 rows) | JA10 on L4 to the CFG-M2 and JA2 vias | Rev 4 track, only shortened |
| 0.0988 | JA10 to JA9 on L4 | same track |

- No newly drawn route is below 0.10 mm. LED2 between balls L17 and M17 stays at 0.0994 mm, the limit of the ball pitch.
- At the FPGA, existing copper passes the two I2C balls at 0.091 mm (M19) and 0.0995 mm (P19), as on Rev 4 and today.
- Smallest new hole gap 0.251 mm (rule 0.24), between two GND vias.
- The mask edge at C144-1 and C143-1 is only 0.033 mm from SDA. This is inside the rules, but leave that jog as drawn.
- New signal track over plane voids: 3.45 mm in total. The planes stay whole, and J1 pins 5, 6, 11 and 12 keep four spokes.

## Comparison with the applied plan D

| | Plan D, south-east (live) | **This plan, north-east** |
|---|---|---|
| J1 against Rev 4 | 2.54 mm north | 2.54 mm south |
| SDA length / via objects | 20.7 mm / 4 | **26.9 mm / 0** |
| SCL length / via objects | 18.6 mm / 8 | **26.8 mm / 0** |
| I2C layers | Top, L3, L4 | Top only |
| Smallest I2C track or via gap | 0.0947 mm | **0.102 mm** |
| Plan gaps under 0.10 mm against Rev 4 | 18 | **5** |
| Smallest gap in the plan | 0.0947 mm | 0.0947 mm (Rev 4 copper) |
| Kept nets re-laid | 12, with BTN and CHAN-CLK | 13, all Pmod signals or LED2 |
| Existing parts moved besides J1 | R26 | R29, R33 |
| Board vias | 2026 | **2007** |
| Smallest new hole gap | 0.257 mm | 0.251 mm |
| FPGA pins (SDA, SCL, LED2, BTN) | P19, M19, M18, N19 | the same |
| Pmod module past the edge | 0, flush with the north edge | 0, flush with the south edge |
| Cable | leaves east, plug beside the module | the same, mirrored |
| Pad centres C169-2 to X5-2 / R138-1 to X5-4 | 2.17 / 4.00 mm | **1.38 / 1.45 mm** |
| Status | applied, DRC 0 | study only |

Cable access is the same in both. The module overlaps the plug by 1.2 mm in y (2.2 mm over the plug's side protrusions), about
5.6 mm above it. **Plug the cable in before the module.**

## Optional: also move R93 and R94

Both are UART pull-ups on the Bottom. R93 to (40.45, 14.85) r90 and R94 to (52.55, 14.90) r270 puts them beside their own
nets. It removes 31 mm of track and 23 more vias, 20 of them lasers, for two more nets and two more moved parts. It is
electrically harmless and passes the same checks. Take it if you accept the moves; it is not in the plan above.

## What was disproven

| Idea | Result |
|---|---|
| Moving only R26, R93 and R94 out of the corner | Not enough. The pinch is the FPGA's east exit. The best I2C found this way needed 12 to 14 via objects. |
| Plan A: SDA on Top and L4, SCL on L3 | Passes, 6 I2C via objects, on opposite sides of R4. |
| Plan B: both lines Top, L3, Top | Passes, 22 mm long, but 8 I2C via objects, all lasers. It nudges BTN, CHAN-CLK, LED0_R and CHAN22. |
| Plan C: both lines on Top, around the south and east of J1 | Passes with 0 vias, but 38 to 41 mm long, between J1's lands and 0.67 mm from the east edge. It led to this plan. |
| PMOD-10 kept at the old R33 site, crossing under the pair | Blocked on L3, L4 and the Bottom. |
| J1 only 1.27 or 2.04 mm south of Rev 4 | X5 and J1 collide. |
| J1 3.05 or 3.81 mm south | Fits, but the module overhangs the south edge. No routing benefit. |
| X5 mouth north | Fits with J1 at this position. Not routed as a full plan; the cable would leave over the X2 header edge. |
| X5 on the Pmod pins | Costs the Pmod two signals and puts its 200 ohm resistors in the I2C bus. |

The searches were greedy, so the board via total is the best found, not a proven minimum.

## Risks and limits

1. **Not run in Altium.** Planes, voids and thermal spokes come from models. The repour and the DRC decide.
2. **East edge.** X5 (2.95 mm high) still sits 0.60 mm inside a V-scored edge. Ask PCBWay to rout that edge, or to confirm a
   cutter that clears the part.
3. **Cable under the module** is cleared by calculation only. Try it with real parts.
4. **Series resistors.** R29 and R33 now sit at the FPGA, with 13 mm (PMOD-4) and 16 mm (PMOD-10) of L4 track to J1. That suits series
   termination. They still limit current in a fault at the connector.
5. **R29** straddles the static PUDC_B signal on the Bottom, 0.11 mm each side.
6. The 3V3 and GND vias at (64.65, 21.1) and (64.65, 20.1) lie under X5's housing. Keep them tented.
7. Unchanged from plan D: 3.3 V only, no fuse on X5-2, about 100 mA in total for X5, J1 and X2-18 on USB alone.

## Steps to apply on the live Rev 5 board

**Already done, skip:** the new parts, nets and pins in the schematic, the library footprint, the XDC and top file, the
netlist ECO, the title REV 2.8, the TCK joint fix and the LED2 route. REV 2.8 was never released, so it can stay.

1. **Decide** between this plan and the option with R93 / R94. The option has its own `addon_` files.
2. **Back up** the PcbDoc and schematic sheet 2. Check that the live md5 is still a904386f.
3. **Write new Altium scripts** from `final2/delta_vs_live.json`. The `FabB5_*` scripts on disk hold plan D and cannot be
   used again. Give the new ones new names, and give `compare_rev5.py` a matching new stage.
4. **Remove copper:** 153 tracks and 42 vias. Expect 5463 tracks and 1984 vias after it.
5. **Move the 8 parts** to the "This plan" column: J1, X5, R137, R138, C169, R26, R29, R33. Their pin-1 dots and 3D bodies
   move with them (J1's dot to (62.13, 16.51)).
6. **Add copper:** 128 tracks and 23 vias. Expect 5591 tracks and 2007 vias.
7. **Repour all polygons** and rebuild the connections. Expect 0 open. Save and close.
8. **Compare** the saved file with the plan.
9. **Mark the 14 new lasers as microvias:** `mark_microvias.py ... --expect 1296`, then `--verify`.
10. **DRC** with all 32 rules, **Component Clearance ticked**. The target is 0 / 0.
11. **Schematic text only:** two notes on sheet 2 say "south-east corner" (X5's NOTE and the free note beside it). Change them
    to north-east, then run one parameter-only ECO for X5's NOTE.
12. **Gates:** `param_sync_gate.py`, `release_body_gate.py`, `mating_gate.py`. Correct the old X5 coordinates in the notes of
    `body_mech.json` and `mating.json`.
13. **Records:** update `rev5_layout.md` and its picture, then export a new schematic PDF.
14. **Release** as already listed in `rev5_layout.md`, with the east-edge request in the FAB and assembly notes.

## How far the proof goes

- `gate_ne.py`: PASS, 0 FAIL, 1 WARN of 26 checks. The WARN is the list of gaps under 0.10 mm. The option passes the same way.
- `judge/refute.py`, separate code that reads the PcbDoc itself: the live board with the delta and the Rev 4 board with the
  full plan both end at 5591 tracks and 2007 vias. All 200 nets are in one piece, with no new dead copper.
- `delta_vs_live.py`: every removal is an object of the live file. All 914 pads match in place, size and net.

## Files

All under `tools/route/rev5/ne/`:

- **`final2/`: the plan of this record.** `spec.json` (md5 b3543ebe), `plan.json` (3a255a52), `gate.txt`,
  `delta_vs_live.json` (259bc1a8), `picture.py`, and the `addon_` files of the option.
- `final/`: the plan before the two improvements, with `build.py`. `final2` is that plan plus `judge/improved/`.
- `A/`, `B/`, `C/`, `judge/live_map/`: the other plans. `judge/`: the independent checks.

To repeat the gate from that folder, with `NE_SCRATCH` set to the scratch folder that holds the board copies:
`python -B gate_ne.py final2 final2/spec.json final2/plan.json <output folder>`.
