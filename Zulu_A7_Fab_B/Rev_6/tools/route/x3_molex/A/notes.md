# Design A: Molex 503398-1892 at XF 0.80, YC 12.90

`python -B A/build.py` writes design.json and plan.json; `python -B harness.py A` exits 0: 28 PASS, 2 WARN, 0 FAIL.
Plan: -209 tracks, -67 via steps, +100 tracks (209.9 mm, all 0 / 45 / 90 degrees), +75 via steps. Board: 2007 -> 2015 vias,
lasers 1296 -> 1304 (`mark_microvias --expect 1304`), through vias 324 -> 315.

## Power
* **VU** leaves the Top. A 1.10 mm L3 strip over the L2 plane starts at the two base through vias (5.325,9.425) / (5.85,8.85), passes
  U8-1/28 and C167-2 (two stacks in the pad of the capacitor, 0.28 mm hole to hole) and runs down x 9.40 to the U8-18 stack; a branch at
  y 9.35 takes in U8-11 and joins the base strip to C148 and the through via of the U7 / X2 feeder (12.875,9.05).
* A 0.40 mm Top link (9.40,7.45)-(9.40,5.75) ties VIN2 (U8-18) straight to its capacitor C160. On the base that current went round the
  chip: 22.5 mOhm, now 7.7 mOhm.
* To make room two ground stacks moved: U8-10 (DVCC, strapped to ground) is tied to the exposed pad by 0.25 mm on the Bottom and the stack sits
  in the exposed pad (10.60,10.17); the stack of C167-1 sits in the far corner of its pad (8.00,12.35).
* **USB5V0 stays on the Top: this departs from the strategy.** A 1.10 mm L3 strip would have to cross all six SD lanes and the VCC1V8 hook on L3 (x 15.3 and
  x 13.5), and it would run over FB2 / FB3 / PROG; the Bottom is closed by VCC1V0, VU and L1. On the Top there is a free lane outside every
  Molex area: down x 15.38 between the socket and BTN (0.30 mm wide), then west at y 7.37 / 8.75 (0.40 mm) to U8-25 and C150. No new via, 45.0 -> 38.9 mm,
  107 -> 71 mOhm. The dead USB5V0 loop of the base (31 tracks that carry nothing) is gone.

## Signals
* The lanes SD-CLK, SD-CMD, SD-DAT3, LD4_A, SD-DAT2 (y 12.67 .. 14.40) and DAT0, DAT1 run west to east on L3 over the L2 plane.
  CLK, DAT2 and DAT3 change their order in the free Top column x 2.84 .. 4.01 between the contacts and the no-copper areas.
* **R35 moves** (10.57,22.34) -> (16.60,8.95), quarter turn, ties in its pads. SD-CMD loses the detour to (10.1,20.55); with R35 left in place
  the new lane would carry an 11 mm stub. R34, C148 and C167 stay.
* PWR_CHRG is all Top beside USB5V0 (no inner layers any more); LD4_A takes over its old L4 lane. TDI is all Top round the west side.
  TCK gets a through via at (16.30,18.67) outside the housing.
* A dead 2.4 mm Bottom stub of SD-DAT0 at (23.85,18.40)-(24.725,16.85), left over from the base, is removed.

## The two WARNs
* **broadside 2.80 mm** (aim 1.0): a strip of 1.10 mm that crosses a track at a right angle already counts 1.18 mm. CLPROG 1.31 mm and FB2 0.18 mm are
  crossings. FB3 1.30 mm is the end of its own L4 track (via (12.4,9.33)) under the place where the strip joins the base strip, which already passes
  over it. L3 and L4 are separated by the 1.065 mm core and L4 lies 0.071 mm above the L5 plane, so the plane takes the field; the plate
  capacitance of the 1.3 mm is about 4 fF against the 10 pF of C164. CLPROG carries 1 uF (C161).
* **sd_lengths**: the branch of SD-DAT3 to its pull-up R34-4 is 6.41 mm (base 4.17), 43 ps one way, far below the edge time of a 50 MHz card bus.
  It can be shortened by 0.95 mm only by making the main path 0.9 mm longer.

## Weak points
* USB5V0 is 0.30 mm at x 15.38, 0.10 mm from pads X3-A / X3-B and from PWR_CHRG; there is no room for 0.40 mm there.
* USB5V0, PWR_CHRG, TDI, the VU link and the three SD tracks of the column lie under the housing, in places where Molex does not forbid copper, with solder mask
  as the only insulation.
* C167-1 (VIN1 capacitor) returns to L2 about 0.8 mm further out than on the base. Still one stack; the gates measure the VU side only.
* Longest SD path 64.6 mm (DAT0), CLK 53.3 mm, spread 12.6 mm = 85 ps.
* 5 of the removed tracks exist twice on the board: the remove list has one line per object, Kill.Count = objects.

## Not checked
Altium DRC, loop inductance and EMI, temperature, SI simulation, the PCB library footprint, the PCBWay rules beyond the harness limits.
