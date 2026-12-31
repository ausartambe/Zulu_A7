# Final plan: X3 = Molex 503398-1892 at XF 0.80, YC 11.58

**Verdict.** Plan B is the base. Its southern position leaves the copper north of the socket in place, puts VU on one wide L3 strip 0.07 mm from the
L2 ground plane, moves no part, and leaves 1.4 mm (A and C: 0.08 mm) between the largest housing and a 2.54 mm strip on JP3 / JP4. The better points of
A and C were added and B's weak points repaired. `python -B harness.py final`: exit 0, 30 PASS, 0 WARN, 0 FAIL.

## Judging (harness re-run on copies of all three; each reproduces its designer's report)
| | A | B | C | final |
|---|---|---|---|---|
| gates | 2 WARN | 0 WARN | 3 WARN | **0 WARN** |
| XF / YC | 0.80 / 12.90 | 0.80 / 11.60 | 0.80 / 12.90 | 0.80 / 11.58 |
| VU to U8-5 / U8-18 / U8-11, mOhm (base 10.0 / 14.2 / 18.0) | 8.1 / 11.8 / 12.2 | 8.9 / 10.4 / 11.0 | 9.2 / 8.1 / 10.3 | **8.2 / 9.7 / 10.3** |
| output of U8-24: parallel vias | 2 through | 2 stacks | 2 through | 3 stacks |
| USB5V0 X1 to U8-25, mOhm (base 107) | 70.8 | 98.2 | 71.5 | **66.2** |
| ground stacks in the exposed pad of U8 (base 1) | 2 | 3 | 1 | **5** |
| VU over FB / VC3 / PROG / CLPROG, mm | 2.80 | 0.66 | 0.48 | 0.66 |
| longest SD line / SD-CLK, mm | 64.6 / 53.3 | 68.1 / 50.3 | 70.0 / 51.3 | 68.2 / 50.4 |
| smallest gap of new copper / hole web, mm | 0.10 / 0.277 | 0.10 / 0.2405 | 0.092 / 0.251 | 0.10 / 0.253 |
| vias (base 2007) / parts moved | 2015 / R35 | 2025 / none | 2023 / none | 2040 / none |
| strip on JP3 / JP4 to the largest housing, mm | 0.08 | 1.38 | 0.08 | **1.40** |

* A has the shortest SD lines, but VU runs 2.8 mm over FB2 / FB3 / CLPROG, the ground via of the VIN1 capacitor moves 0.8 mm away from U8, R35 moves,
  and USB5V0 squeezes past pads A and B at 0.30 mm.
* C has the lowest VIN2 path, but all VU passes one 0.55 mm neck on the Top under the socket, SD-CMD is 2 mm under its limit and gets two more vias.

## What was changed on plan B
1. **USB5V0** north of the socket: 0.60 mm instead of the old 0.20 mm, at y 19.40 (0.5 mm from the JP3 / JP4 lands), its diagonal 0.40. 98 -> 66 mOhm
   without a via. This takes over A's gain without A's narrow lane.
2. **TDI** goes from the through pad JP4-1 down x 1.26 on L3 under the socket and comes up at (6.40, 4.60). In B it lay on the Top 0.51 mm from the
   V-scored edge, in front of the housing, where a finger pushes the card. Two lasers more.
3. **Output of U8 (U8-24)**: a third L3-to-Bottom stack at (5.90, 8.79). Two stacks carried the whole VU current, about 1 A.
4. **Exposed pad of U8**: five ground stacks, at (7.70, 8.20), (8.25, 9.05), (8.275, 8.275) old, (10.50, 8.20), (10.60, 10.17). The pad is the power ground of the three
   converters and the only heat path of the chip; the base had one stack.
5. **VIN2**: the Top link from U8-18 to C160 is 0.80 instead of 0.40 mm and has a second laser pair up from L3 at (9.40, 7.02).
6. **Spacing**: YC 11.58 gives VU at C160 and TDI at G3 0.11 mm each to the Molex areas and pads; contact lasers sit 0.10 mm or more inside the pads; DAT2 and DAT3 are 0.24 instead
   of 0.10 mm apart on their parallel run on L4; DAT2 next to FPGA-TCK 0.260 instead of 0.2405 mm hole web; small shifts of DAT0, CLK, LD4_A and PWR_CHRG for the same reason.

Not taken: A's move of R35. It would shorten the pull-up branch of SD-CMD from 5.8 to about 1 mm (33 ps, invisible to a 50 MHz card bus) at the price of a
moved part. C's Top band for VU: L3 does the same job without copper under the sprung terminals.

## Supplies (mOhm, gate model)
| path | base | final | change |
|---|---|---|---|
| VU U8-24 to U8-5 (VIN1) | 10.026 | 8.183 | -18.4 % |
| VU U8-24 to U8-18 (VIN2) | 14.241 | 9.681 | -32.0 % |
| VU U8-24 to U8-11 (VIN3) | 17.955 | 10.296 | -42.7 % |
| VU U8-24 to U7-1 | 19.256 | 16.971 | -11.9 % |
| VU U8-24 to X2-22 | 131.520 | 129.245 | -1.7 % |
| VU U8-24 to L8-2 / C147-2 / C78-2 | 1.199 / 2.720 / 3.448 | 1.201 / 2.722 / 3.451 | +0.2 / +0.1 / +0.1 % |
| USB5V0 X1-1 to U8-25 | 106.963 | 66.237 | -38.1 % |
| VBATT X4-1 to U8-23 | 61.909 | 61.909 | 0 |
| VIN1 U8-5 to C167-2 | 0.949 | 0.932 | -1.8 % |
| VIN2 U8-18 to C160-2 | 22.494 | 6.834 | -69.6 % |
| VIN3 U8-11 to C148-2 | 6.510 | 6.454 | -0.9 % |
| VBUS U8-25 to C150-2 | 9.107 | 7.206 | -20.9 % |
| U7-1 to C149-2 / U8-23 to C151-2 | 0.927 / 1.856 | 0.927 / 1.856 | 0 |

## SD lines (FPGA ball to card contact)
| line | base mm | final mm | via sites | branch to the pull-up |
|---|---|---|---|---|
| SD-CLK | 47.72 | 50.42 | 10 -> 10 | none |
| SD-CMD | 66.74 | 68.19 | 12 -> 10 | 4.96 -> 5.81 (R35) |
| SD-DAT0 | 61.36 | 64.60 | 12 -> 14 | 4.16 -> 4.16 (R34-1); dead 2.4 mm end removed |
| SD-DAT1 | 49.95 | 52.93 | 7 -> 8 | 2.53 -> 2.53 (R34-2) |
| SD-DAT2 | 45.98 | 52.98 | 12 -> 10 | 2.94 -> none (R34-3 sits on the line) |
| SD-DAT3 | 50.89 | 55.51 | 3 -> 4 | 4.17 -> 1.14 (R34-4) |

Spread 17.8 mm = 119 ps. No new signal track crosses a void of its reference plane (L3 over L2 ground, L4 over L5 3V3).

## For the person who applies it in Altium
* X3: footprint MOLEX-503398-1892, Top, origin **(7.825, 11.580)**, rotation **270**, card mouth WEST. Right after the ECO it stands at rotation 90 with the mouth
  into the board: never save that state as a result. X3-B on GND, X3-A without a net. No other part moves.
* Copper: remove **166 track objects and 84 vias**, add **98 tracks and 117 vias** on 13 nets. Board 5592 -> 5524 tracks, 2007 -> 2040 vias.
* **5 of the removed tracks exist twice** (161 different ones): USB5V0 Bottom (16.375,7.275)-(16.9,7.8) and Top (14.85,5.8)-(14.9,5.825), (14.9,5.825)-(14.925,5.85),
  (14.925,5.85)-(14.95,5.85), (14.95,5.85)-(16.375,7.275). The kill counter counts objects: 166.
* Removed vias: 15 through, 27 Top-L2, 19 L2-L3, 13 L3-L4, 5 L4-L5, 5 L5-Bottom. Added: 20 Top-L2, 21 L2-L3, 31 L3-L4 (0.27/0.15), 23 L4-L5, 22 L5-Bottom, no through via.
* Scripted vias are not microvias yet: 86 new lasers give hole-size marks in the first DRC. Then `mark_microvias.py --expect 1326` and DRC again, 0 wanted.
* Keep-outs: delete the 9 Top keep-out fills of the 3M, add the 9 `fills` of keepouts.json (Molex areas pulled back 0.10 from X3's own pads).
* Repour L2 and L5 after the copper; 0 connection lines must remain.
* `altium/emit_all.py` takes this plan, and `altium/prove_rev6.py --quick` on its output (both written to a scratch folder only) ends in PROOF PASS. The scripts in `tools/` still have to be written.
* <<X3-POS>> in body_mech.proposed.json: (7.825, 11.580).

## Weak points that stay
* USB5V0 runs 0.40 mm wide on the Top under the front edge of the housing (x 0.77 .. 1.17), with solder mask as its only insulation. Molex allows copper there; it is
  0.77 mm from the V-score. The way round the back of the socket needs TCK, LD4_A, PWR_CHRG and the VIN2 link moved and gains nothing in resistance.
* 9.2 mm of USB5V0 between (23.175, 21.05) and X1 stay 0.20 mm wide, as on the base.
* U8-25 (VBUS) and U8-18 / U8-11 keep one stack to the Bottom each, as on the base.
* 33 vias more than the base, 5 more sites with lasers on both sides of a buried via (51 -> 56), the point PCBWay asked about on the HDI order. All lasers in pads need fill and cap.
* The laser of SD-DAT2 in R34-3 reaches 0.065 mm over the pad edge, like other lasers of this board.

## Not checked
Altium DRC on a real PcbDoc, field solver, current density and temperature, SI of the SD bus, the Molex drawing itself, PCBWay's answer.

## Files
build.py writes design.json and plan.json; harness.py writes the gates and models; render.py the pictures.
