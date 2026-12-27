# Four-layer Asar: signal and power integrity (2026-12-25)

Analysis only. Nothing under `Rev_4` was changed. All board facts come from `../rev4_model.json` (the released board,
md5 4a2e0821), read by the scripts in this folder:

| Script | What it does | Output |
|---|---|---|
| `measure.py` | Measures the Rev 4 board: VCC1V0 path, power nets, SDRAM layers and vias, USB pair, switch nodes, XADC nets, reference changes, stitching-capacitor proxy | `measure.json`, `measure_out.txt` |
| `sipi_calc.py` | Stacks, closed-form impedances next to a 2D field solve, crosstalk, IR drop, return path, switch-node coupling, hot loops, EMI, a lumped DQ ringing estimate | `sipi_calc.json`, `sipi_calc_out.txt` |
| `plane_perf.py` | How much of L2 the via antipads remove, Rev 4 against 1+2+1 | `plane_perf.json`, `plane_perf_out.txt` |
| `fs2d.py`, `selftest_fs2d.py` | The 2D multi-conductor field solver and its check against exact results | `selftest_out.txt` |

The field solver agrees with exact results to 1-2 %. Stripline with w/b 0.4 and er 4: 55.6 ohm here against Cohn's
exact 56.5 ohm. Microstrip with w/h 1 and er 4: 73.3 ohm against Hammerstad-Jensen's 74.1 ohm.

## Verdict

**A4 (Top / L2 GND / L3 VCC3V3 plane / Bottom) has no signal-integrity or power-integrity blocker.** Electrically it
is Rev 4 without its two inner signal layers:

- Top sees L2 GND at 0.071 mm, as in Rev 4.
- Bottom sees a VCC3V3 plane at 0.071 mm, as in Rev 4, where L5 plays that role.
- The GND-to-VCC3V3 cavity is 1.0-1.3 mm thick, against 1.24 mm in Rev 4.
- The bucks sit over the same 0.071 mm VCC3V3 image plane.

Rev 4 already lives with these conditions: 213 signal sites change between a GND reference and a VCC3V3 reference, 42
of them on the SDRAM. So A4 adds no new kind of physics. Its risks all come from moving the inner routing outward:

- **VCC1V0 has to keep Rev 4's copper.** That means the Bottom V1_MID area plus an outer replacement for the L4
  jumper, at least 0.3 mm of 1 oz.
- **The DQ nets must stay on Top.**
- **Stitching capacitors** are needed where SDRAM nets change layer.
- **Islands in the L3 plane must be few.**
- **Build it at 1.2 mm (S12).** At 1.6 mm (S16) the buried via must grow to 0.20/0.35 mm. Its antipads then merge in
  110 places on L2, and no copper webs are left between neighbouring U1 vias.

Whether A4 works is decided by routability, not by SI or PI.

**C4 (Top / L2 GND / L3 SIG / Bottom) is not a three-signal-layer board.** L3 and Bottom are 0.071 mm apart and
1.0-1.4 mm from the only plane, so each one is the other's reference:

| Effect | C4 figure | Comparison |
|---|---|---|
| Impedance, L3 or Bottom with nothing above or below | 127-149 ohm | 52-54 ohm with copper there |
| Backward crosstalk at 0.09 mm gap | 0.32 | 0.11 on Top |
| Gap needed to match Top crosstalk | 1.0 mm | 0.09 mm |
| L3 trace directly under a Bottom trace (broadside) | 0.36 | |
| Switch-node edge coupled into PWR_PROG | 0.17-0.6 V per edge | servo point 1.0 V |
| Switch-node edge coupled into PWR_FB2 | 17-69 mV per edge | servo point 0.8 V |
| Hot-loop inductance without an L3 pour | 4.8x | A4 |
| Radiated field of an unreferenced trace | +24-26 dB | a plane-referenced trace |

On top of that, VCC3V3 loses its plane. C4 can only be made safe by pouring most of L3 back into copper:

- GND under the whole power block, which is 219 mm2, about 19 % of the board.
- VCC3V3 under U1, U3 and U2.
- L3 signals only where Bottom carries a GND fill.

Done that way, C4 becomes A4 with a few L3 jumpers. **C4 at 1.6 mm cannot escape U1 on L3 at all**: 0.35 mm buried
lands at 0.5 mm pitch leave a 0.15 mm channel. Recommendation: **A4 on the 1.2 mm S12 stack.** If A4 does not route,
use an "A4+" variant, with short L3 signal slots in the VCC3V3 plane where no Bottom trace crosses them. Do not use C4.

## 1. Stacks (sipi_calc.py §1)

PCBWay publishes no four-layer HDI stack, and its online quote prices only 1+N+1 structures. The materials are taken
from PCBWay's laminated-structure page:

- 1080 RC68 %: Dk 4.21, 0.081 mm before pressing.
- Core: Dk 4.6. Listed thicknesses include 0.93, 1.03 and 1.43 mm.
- Shengyi 1080 RC69 %: Dk 3.99 (Shengyi library, in the project's `hdi_fab_facts.md`).

Copper follows Rev 4: outer 0.5 oz plated to about 1 oz (0.035 mm), inner 0.5 oz (0.018 mm). The outer prepreg is 1080
pressed to 0.071 mm, as in Rev 4. Lasers run Top to L2 and Bottom to L3. The buried via runs L2 to L3 through the core.

| Stack | Core | Finished (pressed / with mask) | Buried drill for AR <= 7.1 | Buried via (hole / land) | AR (dielectric / with Cu) |
|---|---|---|---|---|---|
| **S16, 1.6 mm** | 1.30 | 1.548 / 1.59 | >= 0.183 | **0.20 / 0.35** | 6.5 / 6.7 |
| S16-alt, PCBWay standard core | 1.43 | 1.678 / 1.72 | >= 0.201 | 0.25 / 0.40 | 5.7 / 5.9 |
| **S12, 1.2 mm (recommended)** | 1.00 | 1.248 / 1.29 | >= 0.141 | **0.15 / 0.27** (same as Rev 4) | 6.7 / 6.9 |
| S12-alt, PCBWay standard core | 0.93 | 1.178 / 1.22 | >= 0.131 | 0.15 / 0.27 | 6.2 / 6.4 |
| S13, Rev 4's own core | 1.065 | 1.313 / 1.35 | 0.150 | 0.15 / 0.27 | 7.1 / 7.3 |

Land is drill + 0.12 mm for 0.15 (Rev 4's buried land) and drill + 0.15 mm above that (ring 0.075).

A 1+2+1 board at 1.6 mm needs a thick core, because the laser layers must stay at or below 0.1 mm. That forces the
0.20 mm buried drill. What the buried land does inside U1's 0.5 mm field:

| | S16 (0.20/0.35) | S12 (0.15/0.27) | Rev 4 |
|---|---|---|---|
| L3 channel between two buried lands | 0.150 mm: **no track** | 0.230 mm: one 0.0762 track at 0.077 mm clearance (none at 0.09) | same as S12 on L3/L4 |
| L2 antipad. Larger of: hole + 2 x 0.152 (PCBWay hole-to-inner-copper rule), land + 2 x 3 mil | 0.504 mm: orthogonal web gone | 0.454 mm: 0.046 mm web (sliver) | laser land 0.25/0.30 + 2 x 3 mil |
| L2 removed inside the U1 field (plane_perf.py) | 25.4 mm2, 27.5 % | 21.5 mm2, 23.3 % | 18.5 mm2, 20.0 % |
| Webs under 3 mil / antipads merged | 13 / **110** | 79 / 38 | 18 / 33 |

The new fact is that in 1+2+1 the buried via passes through L2, and in A4 through the VCC3V3 plane too. In Rev 4 it
never touches a plane. At 1.2 mm this costs about 3 points more of L2 under U1 than Rev 4. At 1.6 mm the U1 signal rings
are left with diagonal webs only.

## 2. Impedance (sipi_calc.py §2)

Formulas used:

- **IPC-2141 microstrip:** Z0 = 87/sqrt(er+1.41) · ln(5.98h/(0.8w+t)), valid for 0.1 < w/h < 2.
- **Hammerstad-Jensen:** Z0 = Z01(ur)/sqrt(eeff(ur)), with Z01(u) = (eta0/2pi) ln(f(u)/u + sqrt(1+4/u²)) and Wheeler's
  thickness correction (Wadell, *Transmission Line Design Handbook*, 3.1).
- **IPC-2141 offset stripline:** Z0 = 80/sqrt(er) · ln(1.9(2h1+t)/(0.8w+t)) · (1 − h1/(4h2)).
- **IPC-2141 edge-coupled pair:** Zdiff = 2Z0(1 − 0.48 e^(−0.96 s/h)).
- **FD** is the 2D field solve, with 20 um of solder mask (Dk 3.8), 1080 at Dk 4.1 and the core at Dk 4.6. FD is the
  value to use. The closed forms bracket it: HJ is computed without mask, and IPC is outside its range for narrow
  lines on a thick core.

| Line | IPC | HJ | **FD** |
|---|---|---|---|
| Top or Bottom, w 0.0762, over the adjacent plane (1080, 0.071) | 55.1 | 61.7 | **54.3** (61.1 without mask) |
| Top or Bottom, w 0.10, 1080 0.071 | 48.4 | 54.7 | **48.9** |
| w 0.0762 / 0.10 at 1080 0.080 (the maximum allowed) | 59.5 / 52.8 | | **57.6 / 52.1** |
| w 0.0762 / 0.10 on 106 at 0.050 | 42.8 / 36.0 | | **45.9 / 40.7** |
| C4 L3, w 0.0762, **nothing on Bottom above** (S16 / S12) | invalid | 162 / 152 | **142 / 133** |
| C4 L3, w 0.10, nothing above (S16 / S12) | | 154 / 144 | **136 / 127** |
| C4 L3, w 0.0762, **solid Bottom GND fill above** | 51.0 (offset stripline) | | **52.2** |
| C4 L3, w 0.0762, Bottom fill with a 0.20 mm clearance slot over the trace | | | **85.8** |
| C4 Bottom, w 0.0762, nothing on L3 below (S16 / S12) | | | **149 / 141** |
| C4 Bottom over an L3 pour | 55.1 | | **54.3** |
| Rev 4 L3/L4 (sdram_si.md) | | | 43.4 |

**What C4's L3 is referenced to:** whatever copper is on Bottom 0.071 mm above it, not to L2. With Bottom GND fill
above it, L3 is a 52 ohm offset stripline. Under a 0.20 mm slot in that fill it is 86 ohm. With nothing above it, it is a
133-142 ohm microstrip over a plane 1.0-1.3 mm away. If a Bottom trace runs above it, the two lines form a coupled pair
with Kb 0.36 (§3). Along one route the impedance swings between about 50 and 140 ohm, depending on what lies on Bottom.

**USB pair.** Rev 4 runs it on Top only: w 0.10, gap 0.20, 6.35 mm coupled, no vias. A4 and C4 do not change it.

| Prepreg | FD Zdiff | Note |
|---|---|---|
| 1080 | **90.1 ohm** | Zodd 45.0, Zcm 26.3. IPC gives 93.7. |
| 1080 at 0.080 | 94.8 ohm | |
| 106 | **77.1 ohm** | at the -15 % edge of the USB 2.0 HS spec, 76.5 ohm |

Keep 1080 under the pair, or re-size the pair if the fab uses 106.

## 3. Crosstalk (sipi_calc.py §4)

The case is two 0.0762 mm lines with a 0.09 mm edge gap and a 3.3 V aggressor. NEXT = Kb · min(1, 2L·td/tr) · V.
FEXT = |kf| · L·td/tr · V, with kf = (kC − kL)/2.

| Case | Z0 | Kb | NEXT / FEXT, 10 mm, tr 0.5 ns | 20 mm, tr 0.5 ns |
|---|---|---|---|---|
| Top, over L2 at 0.071 (A4, C4 and Rev 4) | 52 | **0.109** | 91 / 6 mV | 182 / 12 mV |
| C4 L3 under solid Bottom GND fill | 51 | 0.099 | 92 / 2 mV | 183 / 4 mV |
| **C4 L3, nothing above, L2 at 1.30** | 106 | **0.318** | **354 / 14 mV** | **707 / 27 mV** |
| C4 L3, nothing above, L2 at 1.00 (S12) | 102 | 0.306 | 334 / 12 mV | 669 / 25 mV |
| C4 Bottom, nothing on L3 | 111 | 0.325 | 334 / 3 mV | 667 / 6 mV |
| C4 L3 at a 0.30 / 0.50 / **1.00 mm** gap, nothing above | | 0.220 / 0.170 / **0.100** | 207 / 152 / 85 mV | |
| **C4 broadside**: L3 directly under a Bottom trace (offset 0 / 0.2 / 0.4 mm) | 91-128 | **0.359** / 0.274 / 0.202 | **463** / 283 / 187 mV | 926 mV |

The LVCMOS33 noise margin is about 0.4 V. Two neighbours on an unreferenced C4 L3 already exceed it at 10 mm, and
the SDRAM bus has neighbours on both sides. **To get back the Top-layer coupling, C4 L3 needs a 1.0 mm gap, eleven
times the Rev 4 clearance**, which cancels the routing density L3 was meant to add. Parallel L3/Bottom overlap is
worse still: 77 fF per mm. An orthogonal crossing is only about 3-9 fF, so C4 would need a strict rule: Bottom and L3
at right angles, and no parallel overlap.

## 4. SDRAM (measure.py §3, §8, §9; sipi_calc.py §6, §9)

Edge rates, not the clock, set the risk:

- The SoC runs the SDRAM at 50 MHz today. The part is a -7, and the Rev 4 study used a 133 MHz UI.
- U3's read edge is 0.30-0.37 ns at the driver, and 0.54-1.06 ns after the 22 ohm series resistor at U3
  (`Rev_4/docs/sdram_si.md`, `dq_series_resistors.md`).
- The FPGA drives LVCMOS33 at DRIVE 8 SLOW. The clock is DRIVE 8 FAST (`Rev_4/vivado/asar_feather_pins.xdc`).

Rev 4 measured, by driver group:

| Group | Nets | Length | On L3/L4 | Vias |
|---|---|---|---|---|
| DQ, U3-driven reads with fast edges | 32 | 160 mm | 43 mm (27 %) | 42 |
| Address, control and clock, FPGA-driven | 23 | 265 mm | 172 mm (65 %) | 136 |

The fast DQ edges already run mostly on Top: D0, D2, D8-D11, D13, D14 and SDRAM-CLK have no vias. What A4 moves
outward is mostly the slow address and control bus.

**A4: Bottom traces over the VCC3V3 plane.** VCC3V3 is the SDRAM's own VDD/VDDQ and the FPGA's VCCO, so it is a valid
reference once it is decoupled. At each Top-to-Bottom via, the return current must cross from L2 to L3 through the
nearest VCC3V3-GND capacitor. Cavity inductance is L ≈ (mu0·d/pi)·ln(D/r), plus capacitor ESL and mounting of about
0.6 nH:

| Via-to-capacitor distance D | Return inductance, core 1.30 mm | core 1.00 mm |
|---|---|---|
| 0.5 mm | 1.44 nH | 1.24 nH |
| 1.57 mm (Rev 4 SDRAM median) | 2.03 nH | 1.70 nH |
| 2.85 mm (Rev 4 SDRAM maximum) | 2.34 nH | 1.94 nH |

- **Per line,** this is a small discontinuity: L/(2·Z0·tr) gives 2.7-7.7 % reflection.
- **Many lines on one capacitor** is the danger. With V = n·L·I/tr and I = 37 mA per DQ (3.3 V into 22 + 18 + 50
  ohm), one DQ on 1.5 nH at 0.55 ns gives 0.10 V. Eight DQ through the same capacitor give 0.8 V of cavity noise,
  shared by every via in that area.

The rules are mandatory, not optional:

1. Keep the DQ nets on Top, where they are now.
2. Any DQ that must use Bottom gets one transition only, with a VCC3V3-GND 0201 within about 1 mm, and at most two DQ
   per capacitor.
3. Address and control nets can use Bottom, with a capacitor within 2 mm of each transition cluster.

**Stitching capacitors.** As a proxy, take Rev 4's 93 SDRAM via sites, each a likely Top-Bottom change in A4. Of these,
24 are more than 2 mm from any of the 51 VCC3V3-GND capacitors, in 8 clusters of 2 mm:

- (26.3, 11.1)
- (27.8, 6.2)
- (29.9, 14.2)
- (33.3, 16.4)
- (33.5, 13.6)
- (35.7, 13.8)
- (37.2, 9.1)
- (38.1, 15.4)

So budget **about 8-16 extra 100 nF 0201s on Bottom**. On Bottom, each costs one laser to the L3 VCC3V3 plane and a
laser plus a buried via to L2 for GND. The real count must come from the routed A4 vias, not from Rev 4.

**Crosstalk in A4** is the Top/Bottom figure: Kb 0.11 at 0.09 mm, 91 mV at 10 mm and 0.5 ns. That is acceptable, but it
leaves less margin than Rev 4's spread routing. Use 0.15 mm or more between DQ on Top where space allows.

**C4.** SDRAM on L3 under the U1-U3 area sees Bottom decoupling pads and fill pieces, so its impedance swings from 52 to
142 ohm. A lumped estimate gives the relative ringing. It assumes R 40 ohm, U3 package 1.5 nH, U1 ball package 5 nH
and a 4 pF input; these values are not DS181 results.

| 10 mm DQ segment | Added line inductance | Ring |
|---|---|---|
| Rev 4, 43 ohm | | 17.5 % |
| 52 ohm | 3.6 nH | 19.7 % |
| **142 ohm** | **9.0 nH** | **32 %** |

The extra 5.4 nH is as large as U1's ball package, the cause of the read-undershoot failure that the 22 ohm resistors
fixed. Unreferenced C4 segments would bring that failure back. Any four-layer DQ route needs the Rev 2 ngspice engine
re-run (`Rev_2/si/spice`).

## 5. FPGA core VCC1V0 without an inner plane (measure.py §1, sipi_calc.py §5)

Current: Vivado `report_power` on synthetic XC7A35T loads (`Rev_4/docs/ltc3556.md`) gave VCCINT + VCCBRAM of:

| Load | Typical | Worst case |
|---|---|---|
| Light | 92 mA | 118 mA |
| Medium | 365 mA | 397 mA |
| Heavy | 993 mA | 1.04 A |

A small RISC-V SoC sits at about 0.2-0.6 A.

Path: C84 (U7's output capacitor) to U1's 8 VCC1V0 balls, at (23.9-24.4, 9.93-12.93):

- **Rev 4 routing:** 19.2-20.5 mm, of which 14.6-14.9 mm on Bottom and 3.9-4.6 mm on the L4 jumper.
- **Geometry:** 17.7 mm straight, 19.6 mm Manhattan.
- **Rev 4 result:** U7 senses at its own pin (U7-4). The finishing pass measured 17-19 mV/A from that pin to the balls,
  with the 13.8 mm2 V1_MID Bottom area.
- **Budget:** worst-case setpoint 0.965 V, which leaves 15 mV for copper against VCCINT's 0.950 V minimum. The task's
  ±30 mV budget is shown as well.

R = rho·L/(w·t), with rho 1.72e-8 ohm·m and +20 % for copper at 70 C. L = 20 mm.

| Copper | w 0.15 | w 0.25 | w 0.50 | w 1.0 | w 2.0 |
|---|---|---|---|---|---|
| 1 oz outer (0.035), drop at 0.6 A, 20 / 70 C | **39 / 47 mV** | 24 / 28 | 12 / 14 | 5.9 / 7.1 | 2.9 / 3.5 |
| 0.5 oz C4 L3 (0.018), drop at 0.6 A | 76 / 92 | 46 / 55 | 23 / 27 | 11.5 / 13.7 | 5.7 / 6.9 |
| 1 oz outer, drop at 1.0 A | 66 / 78 | 39 / 47 | 20 / 24 | 9.8 / 11.8 | 4.9 / 5.9 |

Minimum equivalent width for 15 mV of copper (70 C):

| Current | 1 oz | 0.5 oz |
|---|---|---|
| 0.4 A | 0.31 mm | 0.61 mm |
| 0.6 A | 0.47 mm | 0.91 mm |
| 1.0 A | 0.78 mm | 1.52 mm |

A laser-buried-laser stack per ball adds only 0.26 mOhm across the 8 balls (filled laser 0.16 mOhm, buried 1.8 mOhm
each).

**A4 verdict.** A 0.15-0.25 mm outer track fails: 39-47 mV at 0.6 A. A4 must keep Rev 4's Bottom V1_MID area and
replace the 4.5 mm L4 jumper with outer 1 oz copper at least 0.3 mm wide, which is no worse than the 0.6 mm L4 jumper
at 0.5 oz.

- With that, A4 keeps 17-19 mV/A, and the worst-case spec holds to about 0.8 A, as in Rev 4.
- Necked to 0.15 mm over those 4.5 mm, it adds about 7.5 mOhm, giving 25-27 mV/A. The worst-case limit then drops to
  about 0.55 A.
- Putting VCC1V0 as an island in the L3 plane instead is worse. In Rev 4, 23 Bottom/L4 track crossings would cut its
  edges, including CLK-12M-SHARED, the JTAG lines and SD-DAT1, and each is a split-plane crossing.

**C4 verdict.** VCC1V0 can be an L3 pour, but at 0.5 oz it must be at least 0.9 mm wide (0.6 A) to 1.5 mm wide (1.0 A).
That pour blocks the L3 channel it crosses.

## 6. The VCC3V3 plane in A4: islands

In Rev 4 these power nets run as inner tracks, and all of them leave L3/L4 in four layers: VCC1V0 13 mm, VCC1V8 13,
VCCADC 6, VU 7, VBATT 5, USB5V0 18, FT-VCORE 17, FT-VPHY 11, FT-VPLL 13. That is about 100 mm of 0.15-0.8 mm copper.
Recommended placement:

- **Under the U1 core (rings 7-9):** small L3 islands for VCC1V0 (8 balls, C89-C92), VCC1V8 (3 balls, C95/C96) and
  VCCADC (1 ball, C123), cut from the VCC3V3 plane. This is acceptable because Bottom there holds decoupling, not
  routing. No Bottom signal may cross an island edge. Where one must, put a 0201 across the split (VCC3V3 to the island
  net) at the crossing.
- **The long VCC1V0 feed:** on Bottom (§5), not in L3.
- **VU, USB5V0 and VBATT:** on Top and Bottom, as Rev 4 already does with 17 mm of VU on Top. Make L3 under the whole
  power block (219 mm2, bounding box x 0.95-16.9, y 8.8-22.6) **one GND island** rather than a patchwork of VU, USB5V0
  and VBATT islands. The converters' hot loops and U8's exposed pad then see GND at 0.071 mm, reached by one laser.
- **FT-VCORE, FT-VPHY and FT-VPLL:** short outer tracks near U2.

## 7. LTC3556 and SC189A hot loops and switch nodes (measure.py §5, sipi_calc.py §7)

The switch nodes sit on Bottom, with their areas: PWR_SW 4.53 mm2, PWR_SW1 2.73, PWR_SW2 2.79, PWR_SWAB3 2.72,
PWR_SWCD3 2.72, NetL3_1 3.75. At 0.51 pF/mm2 across 0.071 mm of 1080, each has 1.4-2.3 pF to the layer beneath. A
4.5 V edge in 2 ns then injects 3.1-5.2 mA peaks into that layer.

- **A4.** That layer is the VCC3V3 plane, exactly as Rev 4's L5. Hot-loop inductance is the same: a 0.5 mm strip over
  the plane at 0.071 mm gives 0.121 nH/mm, about 0.49 nH for a 4 mm path. No change from Rev 4.
- **C4, without an L3 pour:**
  - The nearest plane is L2, 1.09-1.39 mm away. The strip becomes 0.54-0.58 nH/mm, about **2.2-2.3 nH** for 4 mm.
  - At 2 A in 3 ns that gives **about 1.5 V** of spike, against 0.33 V with a plane. VBUS is 5 V and the LTC3556
    absolute maximum is 6 V.
  - Any L3 trace under switch copper picks up 78 fF/mm. **PWR_PROG** has no capacitor (about 1 pF of node) and would
    see 0.17-0.6 V per edge for 0.5-2 mm of overlap, against its 1.0 V servo point. That directly corrupts the charge
    current. **PWR_FB2** (10 pF of node) sees 17-69 mV against 0.8 V.
  - Rev 4 routes PWR_FB2, PWR_PROG, PWR_PGOODALL, CLK-12M-SHARED, EE-CLK, FPGA-DONE and FPGA-TDI on L3/L4 within
    0.3 mm of PWR_SW. In Rev 4 the L5 plane shields them; in C4 nothing would.
  - **Mandatory: a solid L3 GND pour under the whole power block (219 mm2), with no L3 routing there.**
- **Both stacks.** The VIN bypass weaknesses found in Rev 4 are not fixed by going to four layers: C148 is 2.7 mm away
  through two through vias, C160 3.4 mm, and C167 5.7 mm by a 19 mm path (`ltc3556.md`). Fix them in the same respin.

## 8. XADC

In Rev 4 the XADC nets run on all four signal layers: AIN15/16 P/N, ANALOG-IO0/1, NODE_P0/1 and GNDADC, about 229 mm
in total, of which about 140 mm on L3/L4, with up to 24 vias per net. GNDADC alone is 42 mm with 31 vias, and reaches
GND only through the bead L6.

- **A4.** Route them on Top over L2 GND. On Bottom they are referenced to VCC3V3, which carries VCCO and SDRAM
  switching current. P and N see it equally, so it is mostly common mode, but any asymmetry becomes differential error,
  and one 12-bit LSB is 0.24 mV.
- **C4.** Never route them on L3 or Bottom without solid copper on the adjacent layer. With Kb 0.3 to a digital
  neighbour, a 5 mm parallel run with 1 ns edges couples about 70 mV. The filter capacitors at the pins help, but an
  aggressor edge that coincides with sampling still costs hundreds of LSB.
- **Both.** Moving about 140 mm of analog routing onto a congested Top is a real routing cost.

## 9. EMI (sipi_calc.py §6, §8)

- **A4.** Every signal layer is 0.071 mm from a plane, as on Rev 4's outer layers. The L2-L3 cavity has 36-47 pF and
  resonates at TM10 1.38 GHz and TM01 3.06 GHz, the same as Rev 4's L2-L5 cavity (37 pF, 1.39 / 3.09 GHz). The 49
  Bottom VCC3V3-GND capacitors keep damping it. A4 loses only the shielding of inner routing, which at 0.071 mm is
  small.
  - The 20H rule cannot apply: it would need 26 mm of pull-back.
  - Keep the edge GND stitching and the distributed decoupling.
- **C4.** A trace with no adjacent plane has its return 1.09-1.39 mm away instead of 0.071 mm. That is **+23.7 to
  +25.8 dB** of differential-mode field for the same current, on every unreferenced L3 or Bottom segment, plus the
  stronger common-mode coupling from §3.

## 10. Mandatory mitigations

**A4.** Cost: mostly routing area. About 8-16 extra 0201s. No fab adder beyond 1+2+1.

1. Use the S12 stack: 1.0 mm core (or PCBWay's 0.93), buried 0.15/0.27, lasers 0.10/0.25 and 0.15/0.30 on 1080 at
   0.071 mm. Not S16.
2. Optionally 1 oz on the L2/L3 core. It helps PI and heat spreading, since A4 has no 3-mil routing on the planes, but
   confirm the core with PCBWay.
3. DQ D0-D15 stay on Top. Any Bottom excursion gets one transition only, with a VCC3V3-GND 0201 within 1 mm, and at
   most two DQ per capacitor. Address and control get a capacitor within 2 mm of each transition cluster. Keep the 22 ohm
   resistors at U3.
4. VCC1V0: keep V1_MID on Bottom (at least the 13.8 mm2 of Rev 4) and replace the L4 jumper with outer copper at least
   0.3 mm wide (1 oz). Check that the copper stays at or below 19 mV/A from U7-4.
5. L3: one GND island under the power block. Only small VCC1V0, VCC1V8 and VCCADC islands under the U1 core. No Bottom
   signal crosses an island edge; where one must, a 0201 across the split.
6. XADC nets on Top. Nothing sensitive on Bottom within about 1 mm of switch-node copper.
7. Re-run the Rev 2 ngspice SDRAM engine on the routed A4 board: read and write, typical and max.

**C4.** The cost is large. These rules remove most of what L3 was supposed to add.

1. Use the S12 stack only. At S16, L3 cannot pass between U1's buried lands.
2. Solid L3 GND under the power block (219 mm2, 19 % of L3).
3. VCC3V3 pour on L3 under U1, U3 and U2, to keep a VCCO/SDRAM PDN. Without a plane, each of the 51 VCC3V3-GND
   capacitors needs about 1 mm of track. That adds about 1 nH and lifts its 100 MHz impedance from about 0.4 to
   1.0 ohm.
4. L3 signals only under a solid Bottom GND fill. Bottom signals only over an L3 pour. L3 and Bottom orthogonal, with no
   parallel overlap.
5. Without overhead fill, an L3 parallel spacing of at least 1.0 mm.
6. No XADC, FB, PROG, CLPROG or clock nets on unshielded L3 or Bottom.
7. VCC1V0 as an L3 pour at least 1-1.5 mm wide.

## Measured facts and assumptions

**Measured** (scripts above on the Rev 4 model):

- Path lengths, track lengths per layer and widths.
- Via counts and spans.
- The USB geometry.
- Switch-node areas and their Rev 4 neighbours.
- SDRAM layer use by group.
- The 213 and 42 reference-change sites.
- Capacitor positions and distances.
- The L2 antipad union areas.

**Computed:** the field solves (checked to 1-2 %) and the closed forms.

**Assumed:**

- Dk 4.1 for 1080, 4.6 for the core, 3.8 for the mask.
- A 20 um planar mask model, which reads about 3 % low against a conformal coat.
- 0.035 mm outer and 0.018 mm inner copper.
- The PCBWay 6-mil hole-to-inner-copper rule applied to buried vias.
- Capacitor ESL plus mounting of 0.6 nH.
- U3 driver about 18 ohm and U1 input 4 pF (the lumped ring estimate is relative only).
- Switch edges of 2-3 ns and 1-2 A.
- XADC 12-bit with a 1 V range.
- The Rev 4 SDRAM via sites standing in for A4's transitions. The routed A4 board must replace that proxy.
