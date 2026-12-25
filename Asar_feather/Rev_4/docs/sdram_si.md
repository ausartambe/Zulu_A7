# SDRAM DQ signal integrity, Asar Feather Rev_1 (2026-11-28)

Analysis only. The PcbDoc, schematics and library were not edited. The board analysed is
`Asar_feather.PrjPcb/asar_feather.PcbDoc` md5 `6169774b4ead5c026696c608dab7d9af` (the 2026-11-28 release board),
read from a snapshot in `si/board/`. Tools, inputs and raw results are in `si/` (see `si/README.md`).

## Verdict

**Reads fail without series resistors, just as on no-PMOD, and by about the same margin. Writes pass.**

- **Read (U3 drives, U1 receives), R = 0.** At the max corner and with the nominal FBGA package, **13 of the 16 DQ
  nets fail DS181 Table 4 at U1's ball**: D0, D2-D10, D12, D14 and D15. Only D1, D11 and D13 pass. Ball undershoot
  reaches -0.58 to -1.06 V. **D6 reaches -1.06 V, which is past the last row of the table (0.95 V), so no duration is
  allowed at that level.** At U1's die every net passes except **D6, which uses 105 % (typ) to 128 % (max) of the
  budget for every package assumption**. That die failure is marginal and depends on rounding: the -0.57 V peak is
  rounded up to the 0.60 V row as conservative practice, which allows 4.77 % of UI; interpolating instead would give
  about 70 %. Either way, Asar fails under both readings of where DS181 applies, at the die or at the ball. On no-PMOD,
  only the ball reading failed.
- **No package assumption rescues it.** Every FBGA case from 1.0 to 3.0 nH and from 0.4 to 1.0 pF fails 12-15 of the
  16 nets at the ball. As a reference, the TSOP-II package on the same Asar copper fails 10 of 16. The FBGA makes the
  result slightly worse, as expected from a lower-inductance package with a faster edge at the ball. The root cause is
  the one found on no-PMOD: U3's full-strength DQ driver, which has no drive-strength register, with a 0.30-0.37 ns
  edge into U1's 3.2-6.9 nH ball package.
- **A series resistor at the U3 end is needed, and it works.** 15, 22 and 33 ohm all clear every net at the die and
  the ball, typ and max, at 1.0 and 1.5 nH. **22 ohm is recommended**, the same value and part as on no-PMOD
  (RC0201FR-0722RL). It leaves 0 % of the budget used at the ball and the die, the worst ball Vmin is -0.18 V, there
  is no ringback into the 0.8-2.0 V band, and the read edge is 0.54-1.06 ns. 15 ohm leaves up to 0.69 % used and a
  -0.26 V ball Vmin. 33 ohm slows the read edge to 1.0-1.4 ns.
- **Put the resistor at the U3 end, not at the U1 end.** 22 ohm at U1's ball keeps the die clean, but the ball still
  fails on D3, D4, D5 and D7 (max corner, up to 292 %). This differs from no-PMOD, where R133 and R134 at the U1 end
  worked because they sit some way along the route. Positions between the two ends were not simulated.
- **Placing them is a real layout job.** A screen of every existing Top and Bottom DQ segment found **no spot to drop
  a 0201 in line, without moving other copper, on any of the 13 failing nets**. Only D11, D13 and D15 have such a
  spot, and D11 and D13 already pass. Section 4 lists where the resistors could go.

## 1. Method

The engine is the no-PMOD Rev_2 cross-check, copied unchanged into `si/spice/`: `bus_sim.py`, `ibis2spice.py`,
`fieldsolve.py`, `ngs.py` and `ds181_check.py`. It uses KiCad 10's ngspice, IBIS behavioural buffers at both ends,
and T-lines or pi sections from a 2D field solve of every track. Each via is a ladder through its span, so via stubs
are modelled. L2 and L5 are treated as ideal planes. Edges fall at 1.0, 8.5, 16.0 and 23.5 ns in a 32 ns window,
which is 133 MHz data. **Control:** on the no-PMOD board, the copied engine with this study's budget code reproduces
`Zulu_A7_no_pmod/Rev_2/si/series_r/r0_pernet.json` to four digits (`si/spice/control_nopmod.py`).

**Inputs specific to Asar:**

| Item | Value |
|---|---|
| Board | `tools/route_model.py` on the snapshot gives `si/board/model.json`. U3 is on Top, 3 mm east of U1. DQ routes are 3.8-25.8 mm, with 0-14 vias each (table in §2). |
| Stack | The PCBWay construction in `fabrication/Asar_Feather_PCBWay_FAB_NOTES.txt` (3313 0.1016 / 1080 0.071 / core 1.065). This is the same `fab` stack as no-PMOD to 0.0004 mm, and L3/L4 come out at 43.4 ohm. A sensitivity run with the PcbDoc-stack constants (inner layers about 49 ohm) gives the same 13 failures (§3). |
| U1 | Vivado `write_ibis` for XC7A35T-2CPG236. The Asar XDC sets the same DQ I/O as no-PMOD (LVCMOS33, DRIVE 8, SLEW SLOW), so the model is `LVCMOS33_S_8_HR`. Each Asar ball's package R/L/C comes from the file's `[Define Package Model] xc7a35t_cpg236` diagonal, which lists every ball. The DQ balls range from 3.24 nH (U4, D2) to 6.88 nH (U7, D7). |
| U3 buffer | AS4C32M16SB-7TCN IBIS, model `DQ_100%`. It is the only drive the part has: there is no drive-strength register. |
| U3 package | **ASSUMPTION.** Alliance publishes no IBIS for the -7BIN 54-ball FBGA. The TSOP-II per-pin package (3.6-7.0 nH, 0.7-1.5 pF) is replaced by the FBGA values **R 0.30 ohm, L 1.5 nH, C 0.6 pF** (nominal for a 0.8 mm pitch, 8 x 8 mm wire-bond TFBGA). The sweep covers L 1.0 / 2.0 / 3.0 nH at 0.6 pF, and C 0.4 / 1.0 pF at 1.5 nH. The TSOP per-pin values are kept as a reference. |
| Rail | One VCC3V3 rail for both parts: 3.30 V typ, 3.465 V max. Corners are IBIS typ and max (fast/strong). |
| Read limit | DS181 Table 4, HR banks, at U1's die and at its ball. The UI is 7.5 ns. The peak is rounded up to the next table row. Usage is the time beyond -0.20 V (or VCCO + 0.20 V) as a % of UI, divided by the allowed %. 100 % is the limit. |
| Write limit | AS4C32M16SB absolute maximum: 4.6 V / -1.0 V for pulse widths up to 3 ns, at U3's ball and die. |

Case counts: 352 for R = 0 (`si/results/results_all.json`) and 256 for the series-R study
(`results_series*.json`). There were no errors, and every transient reached 32 ns.

## 2. Read at R = 0, per DQ net (nominal FBGA package, fab stack)

| Net | U3 ball | U1 ball | Route mm | Vias | typ ball Vmin / Vmax | typ ball budget | max ball Vmin / Vmax | max ball budget | max die budget | verdict |
|---|---|---|---:|---:|---|---:|---|---:|---:|---|
| D0 | A8 | V2 | 3.8 | 6 | -0.46 / 3.53 | 32 % | -0.61 / 3.81 | 715 % | 22 % | FAIL |
| D1 | B9 | U1 | 4.4 | 4 | -0.32 / 3.48 | 4 % | -0.52 / 3.72 | 93 % | 5 % | PASS |
| D2 | B8 | U4 | 8.6 | 6 | -0.53 / 3.57 | 67 % | -0.57 / 3.80 | 298 % | 39 % | FAIL |
| D3 | C9 | W2 | 6.9 | 6 | -0.61 / 3.63 | 425 % | -0.73 / 3.94 | 3616 % | 54 % | FAIL |
| D4 | C8 | U5 | 7.5 | 6 | -0.67 / 3.62 | 669 % | -0.85 / 3.89 | 26516 % | 49 % | FAIL |
| D5 | D9 | W3 | 11.6 | 10 | -0.68 / 3.70 | 1015 % | -0.86 / 3.98 | 39301 % | 57 % | FAIL |
| D6 | D8 | V3 | 25.8 | 14 | -0.81 / 3.74 | 8342 % | **-1.06** / 4.11 | beyond table | **128 %** | FAIL (die too) |
| D7 | E9 | U7 | 9.8 | 6 | -0.71 / 3.70 | 1944 % | -0.82 / 3.97 | 11767 % | 62 % | FAIL |
| D8 | E1 | L1 | 8.1 | 0 | -0.53 / 3.58 | 79 % | -0.69 / 3.84 | 1703 % | 19 % | FAIL |
| D9 | D2 | K3 | 7.5 | 0 | -0.46 / 3.52 | 24 % | -0.64 / 3.82 | 732 % | 11 % | FAIL |
| D10 | D1 | K2 | 7.2 | 0 | -0.46 / 3.49 | 27 % | -0.58 / 3.77 | 291 % | 11 % | FAIL |
| D11 | C2 | J1 | 5.0 | 0 | -0.36 / 3.43 | 4 % | -0.47 / 3.77 | 38 % | 4 % | PASS |
| D12 | C1 | J3 | 6.0 | 6 | -0.49 / 3.52 | 27 % | -0.68 / 3.86 | 1494 % | 24 % | FAIL |
| D13 | B2 | H1 | 3.9 | 0 | -0.35 / 3.43 | 3 % | -0.46 / 3.70 | 42 % | 6 % | PASS |
| D14 | B1 | A14 | 10.7 | 4 | -0.52 / 3.52 | 78 % | -0.64 / 3.83 | 659 % | 61 % | FAIL |
| D15 | A2 | A15 | 11.0 | 4 | -0.70 / 3.69 | 679 % | -0.84 / 3.94 | 12316 % | 50 % | FAIL |

How to read the table:
- The budget % jumps between rows because Table 4 is a step table. A peak 0.05 V deeper costs 2-5x in allowed
  duration. Use the Vmin column as the robust measure.
- Every failure is undershoot on the falling edge. Overshoot stays under VCCO + 0.65 V.
- The receiver die never rings back into the 0.8-2.0 V band, so there are no logic errors. The issue is long-term
  stress on the I/O clamp, which is what Table 4 limits.
- The ball waveform has a fast ring at the U1 package resonance, and the die waveform is smooth
  (`si/results/read_waves.png`).
- D6 is the outlier in route length: 25.8 mm, 44 Bottom segments and 14 vias. It is the only net that fails at the
  die.

![read waveforms](../si/results/read_waves.png)

## 3. Package and stack sensitivity (read, R = 0)

Worst DS181 usage at the U1 ball over the typ and max corners. The die figure is in brackets. Bold means fail.

| Net | L 1.0 nH | **L 1.5 (nominal)** | L 2.0 | L 3.0 | C 0.4 pF | C 1.0 pF | TSOP-II per pin |
|---|---:|---:|---:|---:|---:|---:|---:|
| D0 | **827 %** (23 %) | **715 %** (22 %) | **254 %** (42 %) | **1650 %** (49 %) | **4358 %** (20 %) | **481 %** (26 %) | 18 % (24 %) |
| D1 | 81 % (5 %) | 93 % (5 %) | 45 % (8 %) | **133 %** (19 %) | **111 %** (5 %) | 12 % (5 %) | 9 % (18 %) |
| D2 | **1518 %** (20 %) | **298 %** (39 %) | **157 %** (37 %) | **122 %** (44 %) | **1474 %** (42 %) | **11128 %** (21 %) | **236 %** (45 %) |
| D3 | **6739 %** (67 %) | **3616 %** (54 %) | **7627 %** (42 %) | **6249 %** (**125 %**) | **3290 %** (57 %) | **1321 %** (52 %) | **1062 %** (53 %) |
| D4 | **2822 %** (57 %) | **26516 %** (49 %) | **12175 %** (55 %) | **3746 %** (57 %) | **3551 %** (44 %) | **541 %** (54 %) | **1599 %** (52 %) |
| D5 | **1090 %** (58 %) | **39301 %** (57 %) | **7693 %** (55 %) | **19557 %** (51 %) | **7732 %** (56 %) | **15894 %** (56 %) | **34758 %** (65 %) |
| D6 | **beyond** (**118 %**) | **beyond** (**128 %**) | **beyond** (**138 %**) | **beyond** (**136 %**) | **beyond** (**110 %**) | **3105 %** (**140 %**) | **102819 %** (**140 %**) |
| D7 | **278 %** (62 %) | **11767 %** (62 %) | **38822 %** (63 %) | **19780 %** (51 %) | **188 %** (61 %) | **15088 %** (63 %) | **8188 %** (58 %) |
| D8 | 49 % (8 %) | **1703 %** (19 %) | **3710 %** (20 %) | **680 %** (49 %) | **320 %** (19 %) | **241 %** (20 %) | **1837 %** (49 %) |
| D9 | **294 %** (7 %) | **732 %** (11 %) | **316 %** (24 %) | **358 %** (42 %) | **1801 %** (10 %) | **1244 %** (10 %) | **106 %** (48 %) |
| D10 | **699 %** (7 %) | **291 %** (11 %) | **335 %** (25 %) | **350 %** (46 %) | **4087 %** (13 %) | **528 %** (10 %) | 16 % (50 %) |
| D11 | 35 % (4 %) | 38 % (4 %) | **312 %** (4 %) | **153 %** (16 %) | 43 % (5 %) | 74 % (4 %) | 19 % (44 %) |
| D12 | **3242 %** (11 %) | **1494 %** (24 %) | **108 %** (43 %) | **681 %** (48 %) | **639 %** (25 %) | **5659 %** (23 %) | 41 % (20 %) |
| D13 | 11 % (4 %) | 42 % (6 %) | 49 % (5 %) | 58 % (21 %) | **120 %** (5 %) | 29 % (4 %) | 24 % (44 %) |
| D14 | **735 %** (28 %) | **659 %** (61 %) | **734 %** (48 %) | **4008 %** (49 %) | **1563 %** (65 %) | **12945 %** (55 %) | **210 %** (32 %) |
| D15 | **298 %** (65 %) | **12316 %** (50 %) | **32680 %** (43 %) | **640 %** (**107 %**) | **1477 %** (59 %) | **56989 %** (49 %) | **7810 %** (67 %) |
| **ball fails** | **12/16** | **13/16** | **14/16** | **15/16** | **15/16** | **13/16** | **10/16** |

"beyond" means the peak is past the last Table 4 row (0.95 V).

**PcbDoc-stack constants** (inner layers about 49 ohm, nominal package): the same 13 nets fail at the ball. The worst
is D6, beyond the table. The die is worst on D6 at 137 %.

## 4. Series resistors

### 4.1 Value and end (read, all 16 nets, typ + max)

| Variant | Worst ball usage | Worst die usage | Ball Vmin | Die Vmin | Ringback into 0.8-2.0 V | Read edge 10-90 % |
|---|---:|---:|---:|---:|---:|---:|
| 15 ohm at U3, 1.5 nH | 0.69 % (D4 max) | 0 % | -0.26 V | -0.14 V | 0 | 0.44-0.95 ns |
| 15 ohm at U3, 1.0 nH | 0 % | 0 % | -0.13 V | -0.11 V | 0 | 0.45-1.00 ns |
| **22 ohm at U3, 1.5 nH** | **0 %** | **0 %** | **-0.18 V** | **-0.005 V** | **0** | **0.54-1.06 ns** |
| 22 ohm at U3, 1.0 nH | 0 % | 0 % | -0.05 V | 0.00 V | 0 | 0.55-1.07 ns |
| 33 ohm at U3, 1.5 nH | 0 % | 0 % | -0.17 V | -0.005 V | 0 | 1.00-1.34 ns |
| 33 ohm at U3, 1.0 nH | 0 % | 0 % | -0.04 V | 0.00 V | 0 | 1.01-1.38 ns |
| 22 ohm at **U1**, 1.5 nH | **246 %** (D7, D5 max) | 0.77 % | -0.58 V | -0.22 V | 0 | 0.50-0.96 ns |
| 22 ohm at **U1**, 1.0 nH | **292 %** (D3, D4, D7 max) | 0 % | -0.57 V | -0.17 V | 0 | 0.51-0.99 ns |

The resistor is modelled as ideal. On no-PMOD, the 0201 parasitics (ESL 0.5-1.0 nH, pad C) changed nothing that
mattered (`Zulu_A7_no_pmod/Rev_2/si/series_r/parasitic_sim.py`). 22 ohm adds about 0.1 ns to a read, which costs
nothing at 133 MHz.

**Recommendation: 16 x 22 ohm 0201 (RC0201FR-0722RL, the part already used on no-PMOD R119-R134), one per DQ, as
close to U3's balls as the layout allows.** Fitting only the 13 failing nets would leave D1, D11 and D13. They pass at
1.5 nH, but D1 fails at 3.0 nH and 0.4 pF, D11 at 2.0-3.0 nH, and D13 at 0.4 pF. Because the FBGA package is an
assumption, fit all 16.

### 4.2 Where they could go (screen only, nothing placed or proven)

`si/spice/site_scan.py` slid a 0201 (this board's R0201: 0.30 x 0.30 mm pads at 0.60 mm centres) along every
existing Top and Bottom segment of each DQ net. It required 0.09 mm to other-net copper, 0.15 mm to other parts, and
no pad under the U1 (10 x 10 mm) or U3 (8 x 8 mm) body on Top. **On the 13 failing nets there are no sites.** D11,
D13 and D15 each have one: D15 on Bottom at (28.5-29.6, 7.0-8.0), and D11 and D13 on Top in the U1-U3 gap at
x 30.0-30.3. What blocks each net:

- **D0, D1, D4, D7, D12** have 0-0.5 mm of outer-layer copper. They leave U3's ball through a microvia stack straight
  to L3/L4. A resistor needs a new Top pad and a new via on that net.
- **D8, D9, D10** run on Top across the 1.6 mm gap between the U1 and U3 bodies (x 29.4-31.0). The tracks are about
  0.25 mm apart there, too close for a 0.30 mm pad.
- **D2, D3, D5, D6, D14** are blocked by U1/U3 bodies, neighbouring DQ and SD tracks, and the Bottom decoupling under
  U3 (C140-C143, C146).

Candidate zones, from `si/results/region_map.png`:

1. **Bits 8-15 (U3's south ball rows, y 8.2-9.0): Top, in the U1-U3 gap and just south of U3 (x 29.5-31.0,
   y 6.5-10).** These are the U3-end positions for these bits: within 1-2 mm of the balls. It means re-spreading the
   D8-D11/D13 Top bundle so the 0201s can be staggered along the gap. D12, D14 and D15 come up from L3 there.
2. **Bits 0-7 (U3's north ball rows, y 13.8-14.6): Top, in the strip between U3's body edge (y 15.4) and the
   R6-R14 row (y 16.9).** That is about 1.2 mm deep and 6 mm wide. Each bit needs its microvia moved out of the ball
   area to a Top pad: ball, stub, R, new via, then the existing L3/L4 route. Eight 0201s at 0.6-0.7 mm pitch fill
   the strip.
3. **Fallback: two or four 4-element 0201 arrays** (for example a 1.4 x 0.6 mm 0201x4 convex array). These are
   denser than single 0201s and were studied on no-PMOD (`si/series_r/design_arrays*`). Check the assembler's
   capability first.

**Effort: about the size of the no-PMOD R119-R134 job.** That covers a schematic change, an ECO, rip-up and reroute of
the DQ bus at both ends of U3, new microvias and possibly VIPPO, a DFM proof (route_check, body gate, DRC), a
re-simulation of the placed copper, and a new release. No other mitigation is available:
- The AS4C32M16SB has no drive-strength setting.
- Artix-7 HR LVCMOS33 inputs have no IN_TERM.
- VCCO cannot change.

**Minimum fallback, if die-referenced compliance is accepted (needs your decision).** Only D6 fails at the die, and
only marginally. Re-routing D6 alone to about the length of the others (it is 25.8 mm with 14 vias, against 4-12 mm
for the rest) would probably clear the die. This was not simulated. The ball readings would still fail on about 12
nets.

## 5. Write (U1 drives with DRIVE 8 SLOW, U3 receives)

All 16 nets pass at every package and corner. The limit is 4.6 V / -1.0 V.

| Package | Corner | Vmax | Vmin | Result |
|---|---|---:|---:|---|
| FBGA 1.5 nH | typ | 3.44 V (D6) | -0.40 V (D7) | PASS |
| FBGA 1.5 nH | max | 3.66 V (D5) | -0.49 V (D6) | PASS |
| FBGA 1.0 nH | max | 3.66 V (D5) | -0.47 V (D6) | PASS |
| TSOP per pin | max | 3.65 V (D6) | -0.54 V (D6) | PASS |

A 22 ohm resistor at U3 only adds damping on writes (seen on no-PMOD). The write direction was not re-run with R on
Asar.

## 6. Limits of this analysis

- **The U3 package is assumed (§1).** A real -7BIN IBIS from Alliance would replace the sweep, and should be
  requested. Every swept value fails at R = 0 and passes with 15-33 ohm, so the conclusion does not depend on it.
- The reference planes are ideal: no plane-gap crossings and no SSN/ground bounce. Coupling between adjacent DQ lines
  is not modelled; D8-D11 run about 0.25 mm apart on Top for about 3 mm.
- The resistor positions in §4.1 are only the two ends. Positions in between were not simulated, and no placed
  layout was simulated.
- Table 4 is applied with the UI at 7.5 ns (133 MHz). At 100 MHz (10 ns UI) every usage figure scales by 0.75.
  That turns the marginal die failures into passes: D6 105-128 % becomes 79-96 %, and the PcbDoc-stack D6 137 %
  becomes 103 %, which is still a fail. The ball failures do not change, since they are 2.9x to beyond-table.
