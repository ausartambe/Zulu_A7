# Fab B Rev 5 study: Pmod J1 north, STEMMA QT connector X5 in the south-east corner (2026-12-15)

**Status: plan D was applied in Altium on 2026-12-16 with the label REV 2.8, DRC 0.** The result is in
`docs/rev5_layout.md`. The text below is the study as written on 2026-12-15, before the apply; its "not started" and "later"
notes are history.

## Verdict

**It fits and it routes. Use plan D.**

- Move J1 north by 2.54 mm, exactly one pin pitch. A fitted 20.32 mm Pmod module then ends flush with the north edge.
- Put a side-entry STEMMA QT connector, X5, in the freed corner with its mouth facing east.
- Give X5 its own FPGA pins, so it works whatever Pmod is fitted: SDA = P19, SCL = M19.
- **The button stays on N19.** LED2 moves from M19 to M18. None of the four SoC projects in `SoC/vivado` uses M18, M19 or
  P19 (three of them use the button on N19), so their existing bitstreams run on Rev 5 unchanged.
- Besides J1, only one existing part moves (R26). The board ends with 29 fewer vias and needs no new via type.

**The price:** two FT2232H status signals, UART_FT_DTR# and FT-PWREN#, are lost, and a design that drives LED2 needs one
XDC line changed.

![Recommended plan, Top view](stemma_study.png)

## How far the proof goes

Every plan passes the study gate (`gate_rev5.py`, 24 checks). Each was then checked with separate code that reads the
PcbDoc directly (`judge/check.py`). That check found no short, open connection, stub or pin error. Plans A, B and C went
through the planner and judge rounds. Plan D was built afterwards from plan A's copper, to keep the button where it is.

This is a model, not Altium. **Altium's DRC and polygon pour have not been run.** Plane and thermal-spoke results come
from the gate's raster model only.

## Comparison

| | **D (recommended)** | A | B | C, Pmod pins 3/4 | C, Pmod pins 9/10 |
|---|---|---|---|---|---|
| J1 move north | 2.54 mm | 2.54 mm | 3.81 mm | 2.54 mm | 2.54 mm |
| Pmod module past the north edge | 0 (flush) | 0 (flush) | 1.27 mm | 0 (flush) | 0 (flush) |
| X5 housing to J1 body | 0.82 mm | 0.82 mm | 2.09 mm | 0.82 mm | 0.82 mm |
| X5 signals | own FPGA pins | own FPGA pins | own FPGA pins | shared with the Pmod | shared with the Pmod |
| SDA / SCL | P19 / M19 | P19 / N19 | P19 / N19 | PMOD-4 / PMOD-3 | PMOD-9 / PMOD-10 |
| FPGA function moved | LED2 to M18 | button to M18 | button to M18 | none | none |
| Existing SoC bitstreams | **run unchanged** | most stay in reset | most stay in reset | run unchanged | run unchanged |
| DTR#, PWREN# | lost | lost | lost | kept | kept |
| Existing parts moved besides J1 | R26 | R26 | R26 (far, to x 57.4) | R26 | R26 |
| Tracks removed / added | 243 / 132 | 216 / 117 | 233 / 157 | 26 / 55 | 27 / 55 |
| Vias removed / added | 58 / 29 | 46 / 27 | 52 / 32 | 3 / 9 | 3 / 8 |
| Board vias (Rev 4: 2055) | 2026 (-29) | 2036 (-19) | 2035 (-20) | 2061 (+6) | 2060 (+5) |
| Smallest new clearance (rule 0.09) | 0.0947 mm | 0.0947 mm | 0.0963 mm | 0.1005 mm or more | 0.1005 mm or more |
| Gate | PASS, 1 WARN | PASS, 1 WARN | PASS, 1 WARN | PASS, 0 WARN | PASS, 1 WARN |

- **A** has the same placement as D but puts SCL on the button's ball. The button is active high and most SoC bitstreams
  use it as a reset, so SCL's pull-up would hold those in reset (not `blinking_LED1` or the RV32 Linux builds, which
  ignore the button). D removes that problem at no cost.
- **B** gives more finger room at the cable. Choose its J1 position only if plugging in the cable with a Pmod fitted matters
  more than a flush module. It would need D's pin choice and a new route.
- **C on pins 3/4** keeps every FPGA pin, but X5 then conflicts with any non-I2C Pmod that uses those pins. Its SDA track
  also runs on the Bottom, the hand-solder side, only 0.110 mm from the J1-6 VCC3V3 land, and must move first.
- **C on pins 9/10** collides with the PmodCLP and RV32 projects, which drive Pmod pins 7-10.
- No plan adds a via span or a lamination, so no meaningful price difference is expected. This is not quoted.

## Recommended plan D

Coordinates are in mm from the south-west corner.

### Placement

| Part | Side | Rev 4 | Rev 5 plan |
|---|---|---|---|
| J1, 2x6 Pmod socket | Top | (65.13, 12.70) rot 90 | **(65.13, 15.24) rot 90**, body y 7.62-22.86 |
| R26, 200 ohm 0201 | Bottom | (63.15, 22.59) rot 0 | (63.15, 24.05) rot 0 |
| **X5, STEMMA QT** | Top | new | **(65.80, 3.80) rot 90**, mouth east |
| R137, SDA pull-up | Top | new | (62.20, 4.75) rot 90 |
| R138, SCL pull-up | Top | new | (61.95, 8.89) rot 0 |
| C169, 100 nF at X5-2 | Top | new | (61.35, 2.30) rot 90 |

- **J1** keeps its pin order and all 12 nets. The Bottom hand-solder gap to SMD parts stays 1.37 mm. The nearest
  other-net Bottom track is 0.21 mm from a J1 land (pin 3), against 0.28 mm on Rev 4. In the model, pins 5, 6, 11 and 12
  keep all four plane spokes.
- **X5** is JST **SM04B-SRSS-TB(LF)(SN)**, footprint `JST-SM04B-SRSS-TB`. It mates with an SHR-04V-S plug. The housing is
  6.00 x 4.25 mm and 2.95 mm high. Its mouth face is 0.60 mm inside the east edge and its tab lands are 0.40 mm inside.
- **Pull-ups** are 4.7K 0201, RC0201FR-074K7L, a value already on the BOM. They go to VCC3V3.

### Pins

| X5 pin | Signal | y (pads at x 63.405) | FPGA ball | Ball's use on Rev 4 |
|---|---|---|---|---|
| 1 (south end) | GND | 2.3 | - | - |
| 2 | VCC3V3 | 3.3 | - | - |
| 3 | I2C-SDA | 4.3 | **P19** | FT-PWREN# |
| 4 | I2C-SCL | 5.3 | **M19** | LED2 |

- **LED2 moves to ball M18**, which was UART_FT_DTR#. The LED itself (LD2) does not move.
- **BTN stays on N19.**
- All three balls are ordinary bank 14 I/O at 3.3 V. None has a role in SPI configuration.
- U2-60 (PWREN#) and U2-43 (DTR#) are FT2232H outputs, so they can be left open.
- The pin order and the pin 1 position were checked against the JST drawing and the Adafruit and SparkFun pages.

### Copper

- **I2C-SDA:** 20.7 mm, 4 via objects. Top, L3, L4, then one through via back to Top.
- **I2C-SCL:** 18.6 mm, 8 via objects (4 laser stacks). Top, L3, Top, a short L3 hop, Top.
- **LED2:** re-laid from M18 to its existing resistor R84, 30.2 mm instead of 40.7 mm, 9 via objects instead of 19.
- **Removed nets:** FT-PWREN# (35.0 mm) and UART_FT_DTR# (18.3 mm).
- **Extended with J1:** PMOD-1, -2, -3, -4, -7, -8, -9 and -10 change by -1.1 to +5.0 mm, and JA1 by +1.5 mm.
- **Nudged on L3:** CHAN-CLK (same vias) and BTN (one laser stack moves 0.58 mm; length +0.07 mm).
- **Added ties only:** VCC3V3 and GND. X5 uses four through vias beside its lands: one for 3V3 and three for GND. The
  two at the tab lands are under the housing.
- **Vias by type, Rev 4 to plan:** laser 1328 to 1312, buried 406 to 390, through 321 to 324.
- USB and all 55 SDRAM nets are unchanged. No flash, configuration or JTAG copper is touched. There is no new via in a
  pad. The smallest hole gap is 0.257 mm against a rule of 0.24 mm.

## What is given up

- **LED2 in old designs.** A bitstream built for LED2 on M19 leaves the LED dark and drives SCL instead. Only the pin-map
  example (`vivado/zulu_a7_top.v`) does this today. Change LED2 to M18 and rebuild it before plugging in an I2C module.
- **UART_FT_DTR#:** no automatic reset from a terminal program. RXD, TXD, RTS# and CTS# stay.
- **FT-PWREN#:** the FPGA can no longer see USB suspend.

## Risks and open points

1. **East edge.** X5 sits on a V-scored panel edge. A wheel cutter may hit the 2.95 mm high housing, and flexing the
   score loads the tab joints. Ask PCBWay to rout that edge, or to confirm a cutter that clears the part.
2. **Cable access.** J1 is a vertical socket, so a 12-pin module stands upright just outside the east edge. It overlaps
   the plug by 1.2 mm in y, about 5.6 mm above it. The cable fits by calculation, but finger space is tight, so plug it in
   before the module. Not tried with real parts.
3. **Tight spot.** SCL, BTN and SDA fill the L3 gap beside the VCC1V0 trunk near (53, 11.8), at 0.097 mm spacing. Any
   later change there needs a new route. Eighteen gate rows are below the 0.10 mm aim, all above the 0.09 mm rule.
4. **3V3 supply.** X5 pin 2 ties straight to VCC3V3, with no fuse. C169 (100 nF) sits beside it. On USB alone with a light
   FPGA design, allow about 100 mA in total for X5, J1 and X2-18. A heavy design can leave nothing; more needs a charged
   battery. This is an estimate, not a measurement: measure the 3V3 and VBUS current on a real board.
5. **3.3 V only.** The STEMMA QT standard allows 3-5 V. The FPGA pins do not tolerate 5 V, so no module may pull SDA or
   SCL to 5 V. State this in the board documentation.
6. **Not started:** the schematic, the library footprint in Rev 5, the mating-table entry, and silkscreen for the new
   parts.

## What was disproven, and why

| Idea | Result |
|---|---|
| J1 up by only 2.04 mm | X5's tab land goes under the J1 body, and J1-5 loses a plane spoke. |
| J1 up by 2.29 mm | No benefit. J1-5 loses a spoke and R26 still has to move. |
| J1 up by 5.01 mm | The geometric limit: lands exactly 0.40 mm from the edge, with no tolerance left. |
| SDA = P19, SCL = M18, button left on N19 | No path for the second wire while JA1's FPGA-side copper stays. With JA1 re-laid it does pass the gate, but with 29.4 mm of SDA, 17 more vias and 57 tight spots. It is not release quality. |
| I2C route with no kept net nudged | The second wire is blocked, or needs 13-14 via objects. Nudging CHAN-CLK and one more net cuts that to 8. |
| GND via of X5-1 at (62.2, 2.3) (plan A) | X5's printed pin-1 dot would land on it. Plan D puts the via at (62.2, 1.6). |

The three J1 rows come from the harness geometry study. The judge did not re-check them. J1 moves of 3.05 and 4.17 mm fit
but were not routed. A south-facing X5 also fits but was not routed as a full plan.

## Steps to apply later

1. **Decide.** Confirm the LED2 move, the loss of DTR# and PWREN#, and the new revision label.
2. **Back up** the PcbDoc, SchDocs and PcbLib.
3. **Library.** Copy `JST-SM04B-SRSS-TB`, with its 3D body, from the sister board's `zulu_a7.PcbLib` (no-PMOD Rev 3).
   Adapt that board's `tools/lib_add_x5.py`. Do not run Update From PCB Libraries on JP3 / JP4: it would undo their
   smaller Bottom lands.
4. **Schematic.**
   - Add X5, R137, R138 and C169, with I2C-SDA and I2C-SCL. Tie tabs MP1 and MP2 to GND.
   - On the FPGA sheet (`zulu_a7_5`): P19 = I2C-SDA, M19 = I2C-SCL, M18 = LED2.
   - Each FPGA pin block also prints a visible `GATE` text separate from the net label (P19 "FT_PWREN_N", M19 "LED2", M18
     "UART_FT_DTR_N"). Change those three too.
   - Remove FT-PWREN# and UART_FT_DTR#, and put No-ERC marks on U2-60 and U2-43 (`zulu_a7_4`).
   - The sister board's `add_stemma_qt.py` and `stemma_sheet5.py` are models to adapt. Their NOTE text
     (SDA U19, SCL R19, no pull-ups) is wrong for this board.
   - Validate, compare the netlist, and export a new PDF.
5. **XDC.** Make a Rev 5 pin file: LED2 to M18, add SDA on P19 and SCL on M19, delete the FT_PWREN_N and UART_FT_DTR_N
   lines. Remove those two ports and their use from `vivado/zulu_a7_top.v` as well, or Vivado will not write a bitstream. The SoC projects need no change unless they are to use the new port.
6. **Update the PCB by ECO,** then check every changed pad net in the saved file.
7. **Placement.** Place J1, R26, X5, R137, R138 and C169 at plan D's positions. J1's pin-1 dot moves with
   it to (62.13, 21.59).
8. **Copper.** Remove and add the plan's tracks and vias with a generated script, as in the Rev 4 J1 step. Save, then mark
   the new laser vias as microvias.
9. **Repour** the polygons and check the planes and the J1 spokes.
10. **DRC** with all 32 rules, **Component Clearance included**. The target is 0 violations and 0 open connections.
    Compare the saved board with the plan.
11. **Silkscreen.** Check the pin-1 dots on X5 and J1 and hide the designators of the new parts, like the
    existing ones: the sister board's "X5" text would land on R138 and J1. Add X5 pin names if there is room.
12. **Title revision.** The Bottom prints REV 2.7 today. REV 2.8 is the proposed next label; the owner decides.
13. **Release.**
    - Retarget the copied tools; several still name Rev 4.
    - Add X5 to `mating.json` (the no-PMOD Rev 4 file has the entry), `body_heights.json` and `body_mech.json`.
    - Run the body, mating and parameter gates.
    - Regenerate the fab facts, Gerbers, drills, BOM and CPL.
    - Add X5 and the east-edge depanelling request to the FAB and assembly notes.

## Files

All under `tools/route/rev5/stemma/`:

- `D/spec.json`: placement, md5 06cfc2ac. `D/plan.json`: copper, md5 d29641ac. `D/gate.txt`: gate report.
- `D/build.py` rebuilds both files; it imports `A/build.py`.
- `A/`, `B/`, `C/`: the other plans.
- `judge/`: the independent checks.

To repeat the gate, run this from that folder with `PYTHONDONTWRITEBYTECODE=1`:
`python -B gate_rev5.py D D/spec.json D/plan.json <output folder>`.
