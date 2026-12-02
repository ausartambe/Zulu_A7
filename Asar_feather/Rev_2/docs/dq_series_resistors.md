# Asar Feather Rev 2: SDRAM DQ series resistors R119-R134 (2026-11-30)

**Verdict: the layout is electrically and fabrication-wise sound and is APPLIED to the board. The release is NOT built
and nothing is committed.** Sixteen 22 ohm 0201 resistors now sit at the U3 (SDRAM) end of every data bit D0-D15. They
turn U3's full-strength read edge into a source-terminated edge, which removes the clamp-diode undershoot at U1's balls
that failed DS181 Table 4 on 13 of 16 bits. The placed copper simulates clean on every bit (reads 0 % die budget, worst
ball 5.0 % at the nominal package), and the board passes batch DRC with 0 violations. Still to do: build the release
(Gerbers, NC drill, via-in-pad table, fab notes with the new mask rule, BOM/CPL) and commit.

Board (FINAL): `Asar_feather.PrjPcb/asar_feather.PcbDoc` MD5 `267a1388ce2ffa5a3c4044813b5153c6`, saved 2026-11-30
18:46:59 after `tools/AsarSeriesRMask2.pas` set SolderMaskExpansion_SeriesR to 0.035 mm (§5) and a batch DRC ran BEFORE
the save, so the file carries no violation records (the stale `TMinSolderMaskSliverViolation` stream of the 18:11 save,
MD5 `ea45bf14`, is gone). Its copper, parts, class, silk and bodies equal the `ea45bf14` save (`post_apply.py` PASS again);
the only change is the rule value. Batch DRC 18:45:59: 0 violations, 0 waived, 36 rules, Component Clearance and Minimum
Solder Mask Sliver included
(`docs/drc_series_r.drc`, byte-identical to `Project Outputs for asar_feather/Design Rule Check - asar_feather.drc`).
1357 laser microvias verified. Start board: `backups/asar_feather.PcbDoc.pre-series-r`, MD5 `6169774b` (the 2026-11-28
release board). The 18:03 save before microvia marking is kept as `Asar_feather.PrjPcb/asar_feather.PcbDoc.pre-microvia`
(MD5 `95b9d044`).

Machine-readable plan (all in `tools/route/series_r/r3_final/`): `plan.json` (MD5 `a069e148`), `parts.json` (`6bd8e93a`),
`model_parts.json` (`85ddb7b9`), `model_placed.json` (`bcd338a5`), `moves.json` (`24d9b1df`), `altium_apply.json`,
`silk_edits.json`, `apply/silk_final.json` (MD5s from `r3_final/gates.txt`).

## 1. Why (docs/sdram_si.md)

The 2026-11-28 SI study of the start board (ngspice + IBIS, U3 FBGA package assumed at 1.5 nH / 0.6 pF nominal) found:

- **Reads fail without series R.** At R = 0, max corner, nominal FBGA package, 13 of the 16 DQ nets fail DS181 Table 4 at
  U1's ball (D0, D2-D10, D12, D14, D15). D6 reaches -1.06 V at the ball, beyond the last row of the table, and fails at
  the die too (105-128 % of budget). Writes pass.
- **No package assumption rescues it**: every FBGA case from 1.0 to 3.0 nH fails 12-15 of 16 nets at the ball.
- **Root cause**: U3's DQ driver is full-strength only (the AS4C32M16SB has no drive-strength register), with a 0.30-0.37
  ns edge into U1's 3.2-6.9 nH ball package. Artix-7 HR inputs have no IN_TERM and VCCO cannot change.
- **Fix**: 22 ohm at the U3 end leaves 0 % of the budget used at ball and die, worst ball Vmin -0.18 V, no ringback, read
  edge 0.54-1.06 ns. The same 22 ohm at the U1 end still fails the ball (up to 292 %), so the U3 end is mandatory.
- **All 16 bits get a resistor**, not only the 13 failing ones, because D1, D11 and D13 fail at some package values and
  the FBGA package is an assumption.
- The study's site screen found no spot to drop an 0201 in line on any of the 13 failing nets without moving other
  copper: this was a real re-layout job, not a part drop-in.

## 2. Part and schematic

| Item | Value |
|---|---|
| Parts | R119-R134, one per bit (R119 = D0 ... R134 = D15) |
| MPN | Yageo RC0201FR-0722RL, 22 ohm 1 %, 0201 (same part as Zulu A7 no-PMOD Rev 2 R119-R134) |
| Footprint | R0201 from `asar_feather.PcbLib`: two 0.30 x 0.30 mm pads at 0.60 mm centres, 3D body on Mechanical 13, 0.26 mm |
| Pin/pad 1 | **SDRAM-Dn** (U3 side). Pin/pad 2: **Dn** (U1 side; the XDC/HDL names are unchanged) |
| Parameters | Comment 22, MANF Yageo, MANF# RC0201FR-0722RL, SPEC "thick film +-1%, 1/20W, 0201", hidden NOTE "series R on the SDRAM data net (U3 end); position is SI-critical, see docs/sdram_si.md and docs/dq_series_resistors.md" |

Schematic change, 2026-11-28, `tools/dq_series_r_sch.py` (port of the no-PMOD tool), backup
`backups/asar_a7_3.SchDoc.pre-series-r` (MD5 `9f7849b3`):
- sheet `asar_a7_3.SchDoc` (U3): 16 clones of R24 (sheet `asar_a7_4`, R-US_SMALLR0201) in the empty window x 990..1330,
  y 560..1010 east of U3, column A (D0-D7) at cx 1080 and column B (D8-D15) at cx 1240, each row
  label SDRAM-Dn - pin 1 - R - pin 2 - label Dn, plus a 2-line caption;
- the 16 net labels on U3's DQ stubs (x 905) changed text Dn -> SDRAM-Dn; sheet `asar_a7_5` (U1) untouched;
- append-only: 17402 -> 17900 records, header Weight 17401 -> 17899 (re-read 2026-11-30 from the backup and the
  current sheet).
- Netlist check (2026-11-30, `tools/sch_netlist.py` on the project with the backup sheet vs the current one): 214 -> 230
  nets; the only differences are the 16 Dn nets, which each split into `Dn = Rn-2 + U1 ball` and
  `SDRAM-Dn = Rn-1 + U3 ball`. No other net changed.

Schematic redraw, 2026-12-01, `tools/dq_series_r_inline.py`, backup `backups/asar_a7_3.SchDoc.pre-inline-r` (MD5
`8434dd87`, the sheet as `dq_series_r_sch.py` left it). The grid above sat outside the sheet's frame (x 1020) and the
sheet itself (x 1063), so the first Smart PDF printed it off the sheet; the owner asked for the resistors "connected to
U3, like you did on fab b and no pmod" (`Zulu_A7_no_pmod/Rev_2/tools/sheet3_u3_layout.py`, same U3 box):
- each U3 DQ pin (hot end x 895) is wired to pin 1 of its resistor (centre x 975), the SDRAM-Dn label on that wire at
  x 901; pin 2 (x 985) carries a stub and the Dn label at x 995; LDQM / UDQM are wired out to labels at x 995;
- the resistors are translated only; each "22" comment is hidden (at 20-unit pitch it ran into the next row) and the
  designator moved 4 units left; a 3-line caption under the C3-C9 note gives the value, MPN, pin-1 rule and SI pointer;
- deleted: the 18 old 10-unit stubs and their labels, the grid's 32 wires and 32 labels and its 2-line caption (102
  records); added 71; 17900 -> 17869 records, Weight 17868; frame and sheet size unchanged; MD5 `d6ee5324`.
- Sheet nets identical (the tool's own check) and the project netlist from `tools/sch_netlist.py` byte-identical before
  and after. The assembly BOM, CPL and notes regenerate byte-identical (the hidden comment still carries "22").
- `asar_feather_schematic.pdf` re-exported 2026-12-01 20:40 (Smart PDF, the 7 sheets; the board page was left out
  because Altium's PCB printout raised an access violation in ADVPCB.DLL twice that session).

## 3. Layout story

### 3.1 Rounds

All round folders are in `tools/route/series_r/`. Every candidate was judged by the same gate set (route_check at 0.0762
and 0.077 mm, strict connectivity, hole_gate, vip_check / vip_tight, newpad_gate, pad_gate, body gates, silk gate,
octilinear check, independent exact clearance `judge/jcheck.py`), recorded in each folder's `gates.txt`.

- **Round 1** (`south_A`, `south_B`, `north_A`, `north_B`, `merged`). South: resistors on 6 of the 8 south bits
  (D8, D11-D15; the round-1 merge reverted the D9/D10 balls and all eight north balls to Dn). North: neither approach
  closed: `north_A` left 5 opens on 5 nets (LDQM, RAS#, WE#, A3, SD-CMD), `north_B` 7 opens on 6 nets (SD-CMD 2, CHAN20,
  RAS#, WE#, BS1, A3).
- **Round 2** (`r2_south_A`, `r2_south_B`, `r2_north_A`, `r2_north_B`, `r2_merged`, `r2_review`). **South done**: both
  south strategies closed all 8 bits; `r2_merged` takes `r2_south_B` (pad, track and via sym-diff 0 against it).
  North still blocked: `r2_north_A` closed no legal layout (empty plan), `r2_north_B` left 13 opens on 12 nets.
  `r2_merged/merge.py` recorded the north as "blocked, owner decision needed". `r2_review` found one leftover: a dead
  FPGA-CCLK Top-L2-L3 laser stack at (27.4, 5.925) (`r2_review/fix_cclk_dead_stack.json`), removed in round 3 as the
  "S1 fix" (2 vias).
- **Round 3, after the owner approved re-routing the north corridor** (rip list in `r3_north_C/rip.py`: D0-D7, A0-A3,
  BS1, LDQM, RAS#, WE#, the two corridor branches of SD-CMD, the corridor part of CHAN20, FLASH-D01's Top detour and the
  C143-2 GND hop). `r3_north_A` reached hand structures only (corridor not routed); `r3_north_B` was a rip study.
  **Design C won** (`r3_north_C`): a negotiated-congestion (PathFinder) router (`negotiate_c.py`) routed every ripped
  connection at once, with no through vias, CHAN20 restricted to one via-less L3 track, and the C143-2 GND tie as one
  full stack. Gates: 0 violations at 0.0762 and 0.077 mm, 0 opens, 0 new dangling ends, 0 new dead copper. Placement
  variant P9 was chosen in `r3_north_C/compare.txt`: R119/R121 at rot 90 in the U1-U3 gap at x 30.30 leave via room for
  every U1 east-column Top exit (0 blocked exits against 1 for the other three variants).
- **r3_final** (`r3_final/merge3.py`, gates 2026-11-30 11:07) = `r2_merged` south + S1 fix + `r3_north_C` north.
  Plan: remove 503 tracks / 97 vias, add 353 tracks / 84 vias, on 50 nets. `model_placed.json` equals the judged
  `r3_north_C` board exactly (4763 tracks, 1781 vias, 880 pads, multiset diff 0). `r3_review/` re-ran the gates
  independently (`evidence.txt`: the generated `FeatherCopper_SeriesR3.pas` adds 84 vias / 353 tracks equal to the plan,
  removes 503 / 97).

### 3.2 Placement and lengths per bit

All parts Top, designators and comments hidden. rot 90 = pad 1 south (north row), rot 270 = pad 1 north (south row).
SDRAM-Dn = U3 ball centre to R pad 1 centre along copper, Top only, 0 vias on every bit. "Before" = original U3 ball to
U1 ball path with no R. Via counts are via objects (sites in brackets). Source: `r3_final/gates.txt`, section
"per bit + ripped nets (lengths3.py)"; positions re-read from the saved board by `apply/post_apply.py`.

| Bit | Ref | U3 ball | U1 ball | Centre x, y (mm) | Rot | SDRAM-Dn mm | Dn before mm, vias | Dn after (pad 2 -> U1) mm, vias | Total after mm |
|---|---|---|---|---|---:|---:|---|---|---:|
| D0 | R119 | A8 | V2 | 30.300, 13.900 | 90 | 1.595 | 3.988, 6 (4) | 2.930, 0 (0) | 5.125 |
| D1 | R120 | B9 | U1 | 31.520, 16.030 | 90 | 1.547 | 4.638, 4 (2) | 15.420, 6 (4) | 17.567 |
| D2 | R121 | B8 | U4 | 30.300, 15.020 | 90 | **2.669** | 8.815, 6 (4) | 3.461, 0 (0) | 6.729 |
| D3 | R122 | C9 | W2 | 32.760, 16.030 | 90 | 1.365 | 7.170, 6 (3) | 4.496, 4 (2) | 6.461 |
| D4 | R123 | C8 | U5 | 32.140, 16.030 | 90 | 2.422 | 7.538, 6 (3) | 6.340, 6 (2) | 9.362 |
| D5 | R124 | D9 | W3 | 34.000, 16.030 | 90 | 1.183 | 11.719, 10 (5) | 7.343, 8 (4) | 9.126 |
| D6 | R125 | D8 | V3 | 33.380, 16.030 | 90 | 2.240 | 25.965, 14 (8) | 9.451, 4 (2) | 12.291 |
| D7 | R126 | E9 | U7 | 34.620, 16.030 | 90 | 1.257 | 9.888, 6 (3) | 10.053, 6 (3) | 11.911 |
| D8 | R127 | E1 | L1 | 35.375, 6.840 | 270 | 1.245 | 8.316, 0 (0) | 10.331, 0 (0) | 12.177 |
| D9 | R128 | D2 | K3 | 34.060, 6.840 | 270 | 2.097 | 7.729, 0 (0) | 9.875, 0 (0) | 12.573 |
| D10 | R129 | D1 | K2 | 34.680, 6.840 | 270 | 1.289 | 7.450, 0 (0) | 10.777, 0 (0) | 12.665 |
| D11 | R130 | C2 | J1 | 33.020, 6.840 | 270 | 2.047 | 5.268, 0 (0) | 7.989, 0 (0) | 10.636 |
| D12 | R131 | C1 | J3 | 33.560, 5.920 | 270 | 2.076 | 6.208, 6 (3) | 8.882, 6 (3) | 11.558 |
| D13 | R132 | B2 | H1 | 32.140, 6.840 | 270 | 2.081 | 4.136, 0 (0) | 6.930, 0 (0) | 9.611 |
| D14 | R133 | B1 | A14 | 32.600, 5.778 | 270 | 2.152 | 10.965, 4 (2) | 10.779, 0 (0) | 13.531 |
| D15 | R134 | A2 | A15 | 30.360, 8.730 | 270 | 1.440 | 11.281, 4 (3) | 9.537, 2 (2) | 11.577 |

- Worst SDRAM-Dn stub 2.669 mm (D2). The working target was 2 mm with a 3 mm hard limit: 8 stubs exceed 2 mm, none
  exceeds 3 mm. This is not an SI issue: 2.67 mm of Top microstrip is about 16 ps (review estimate) against U3's
  0.30-0.37 ns edge, so the resistor still acts as a source termination (simulated: §6). The meaningful target is electrical (stub delay
  under about t_r/6), not 2 mm.
- D6, the outlier at 25.965 mm and 14 via objects, is now 12.291 mm in total with 4. D1 is the opposite case
  (4.638 -> 17.567 mm in total, see §3.3).

### 3.3 Collateral nets (before -> after)

Path = copper path between the named pads; via counts are via objects. Source: `r3_final/gates.txt`, "ripped
command/address + collateral nets" and "south collateral nets".

| Net | Path measured | Path mm | Net copper mm | Via objects |
|---|---|---|---|---|
| A0 | U1-T2 -> U3-H7 | 9.273 -> 9.708 (+0.434) | 9.111 -> 9.546 | 4 -> 6 |
| A1 | U1-T3 -> U3-H8 | 9.677 -> 9.676 | 9.515 -> 9.515 | 6 -> 6 |
| A2 | U1-U2 -> U3-J8 | 10.537 -> 10.505 | 10.414 -> 10.345 | 6 -> 4 |
| A3 | U1-T1 -> U3-J7 | 11.210 -> 10.147 (-1.063) | 11.051 -> 9.914 | 4 -> 4 |
| BS1 | U1-V8 -> U3-G8 | 14.325 -> 14.441 | 14.184 -> 14.294 | 4 -> 4 |
| LDQM | U1-U8 -> U3-E8 | 11.521 -> 12.520 (+1.000) | 11.405 -> 12.452 | 6 -> 6 |
| RAS# | U1-V4 -> U3-F8 | 8.822 -> 9.644 (+0.822) | 8.660 -> 9.529 | 10 -> 10 |
| WE# | U1-V5 -> U3-F9 | 13.906 -> 12.412 (-1.494) | 13.655 -> 12.167 | 4 -> 8 |
| SD-CMD | U1-V16 -> X3-3 | 24.256 -> 23.238 | 22.594 -> 30.223 | 9 -> 14 |
| CHAN20 | U1-V13 -> X2-26 | 20.850 -> 20.936 (+0.086) | 20.192 -> 20.265 | 6 -> 6 |
| FLASH-D01 | U1-D19 -> U4-2 | 29.364 -> 28.966 | 28.863 -> 28.484 | 12 -> 12 |
| A4 | - | - | 19.523 -> 19.564 | 10 -> 10 |
| BTN | - | - | 33.753 -> 34.699 | 18 -> 24 |
| LED1 | - | - | 18.047 -> 13.527 | 14 -> 16 |
| N$LD1A | - | - | 0.933 -> 3.387 | 0 -> 0 |
| LED0_B | - | - | 22.097 -> 22.184 | 8 -> 8 |
| FPGA-CCLK | - | - | 29.073 -> 31.863 (+2.789) | 8 -> 8 |
| GND | - | - | 90.434 -> 90.034 | 387 -> 387 |

The command/address nets were re-simulated as writes on the final copper (`si/results/final/ca_table.md`, 108 cases,
0 errors): all PASS, worst U3 ball/die over 3 packages x 2 corners -0.55 / 3.66 V (Vmin / Vmax) against the -1.0 / 4.6 V limits.

**D1 detour.** D1 is the price of the north corridor: its Dn side now runs 15.420 mm with 6 via objects (new D1 lasers at
(29.625, 15.1) and (34.975, 15.375) among them) against 4.638 mm before. Read delay at typ is 402 ps against 161 ps on the
base copper (+241 ps, `si/results/final/tables.md`). The low-byte read spread is 116 ps (287-402 ps) against a 7.5 ns
UI at 133 MHz, and D1 passes read and write. If the north fan-out is ever re-routed, shorten D1 first.

**SD-CMD topology change.** On the start board R35 (4.7 k pull-up) was in line: U1-V16 -> R35-1 16.220 mm plus
R35-1 -> X3-3 8.037 mm equals U1-V16 -> X3-3 24.256 mm. Now U1 -> X3 is 23.238 mm, U1 -> R35 30.470 mm and R35 -> X3
8.893 mm, so R35 sits on a branch of (30.470 + 8.893 - 23.238) / 2 = 8.06 mm of track that tees off about 0.83 mm from
X3-3 (11.6 mm when via barrels are counted, `apply/review2_eng/topo2.py`). A DC pull-up on a stub of this size is
about 1-2 pF of load; the coupled simulation includes the R35 node and the SDCMD / SDCMDcard cases PASS with at least
773 mV of margin (`si/results/final/xt_table.md`). New SD-CMD coupling to the XADC nets is at most 0.54 mm at 0.199 mm
(AIN15_N, L4), and D6 no longer couples 0.97 mm to GNDADC on L4 (`apply/review2_eng/analog.py`).

**CHAN20 jog.** CHAN20 (XADC input) lost its corridor copper and was re-laid by `r3_north_C/chan20_fix.py` as one
0.0762 mm L3 polyline with no vias: (27.564, 15.736) - (29.614, 15.736) - (29.80, 15.55) - (30.50, 15.55) -
(30.95, 16.00) - (33.223, 16.00) - (33.823, 16.60) - (33.90, 16.60) - (35.30, 18.00), a jog south to y 15.55 and back
north that threads the new D-side vias. Length +0.086 mm, via objects 6 -> 6. Coupling changed partner: D1 -> CHAN20
2.69 -> 0.00 mm, D3 -> CHAN20 0.00 -> 1.93 mm, D5 -> CHAN20 0.00 -> 1.09 mm (gap <= 0.20 mm,
`r3_review/evidence.txt` sens_couple). Simulated crosstalk into CHAN20 (10 kohm source, read) at U1: 28 / 12 mV final
against 21 / 11 mV base, 757 mV margin to VIL/VIH (`si/results/final/xt_table.md`).

**C143-2 GND stack.** The old GND hop near C143 used two stacks and an L4 strap: L2-L3 + L3-L4 at (31.7, 15.2), a 0.25 mm
L4 track to (32.0999, 15.2), then L4-L5 + L5-Bottom. It blocked the corridor. It is replaced by one full
L2-L3-L4-L5-Bottom stack (0.30/0.15, 0.27/0.15 buried, 0.30/0.15, 0.30/0.15) at (32.4, 15.625), inside the
C143-2 Bottom pad (1.30 x 1.50 at (32.6, 15.8); via centre 0.200 mm west and 0.175 mm south of the pad centre, not
centred; hole fully in pad, `apply/review2_eng/vip2.py`). GND via objects stay
387; GND net track length falls by 0.400 mm (the strap). This is the one new site with 4 or more drills (65 -> 66 board-wide).

**R83 move.** R83 (R0402, LED1 user-LED resistor) sat at (34.2, 6.3) rot 180, where the south resistor rows go. It
moved to (29.25, 4.75) rot 0 (pad 1 LED1 at (28.6, 4.75), pad 2 N$LD1A at (29.9, 4.75)); LED1 was re-routed
(18.047 -> 13.527 mm, 14 -> 16 via objects) and N$LD1A grew from 0.933 to 3.387 mm on Top. Its body is 1.405 mm from U1.

**U3 silk trim.** U3's 0.15 mm Top Overlay outline crossed the new pads. South edge (30.85, 7.28)-(39.15, 7.28), 8.300 mm:
cut to (30.85-31.65, the pin-1 chamfer corner) and (35.87-39.15), 4.220 mm removed. North edge (30.85, 15.58)-(33.90,
15.58), 3.050 mm: **deleted entirely** (the plan left a 0.15 mm tick, which is below what prints; the owner accepted the
review's advice to delete it). West edge, east edge, the chamfer (30.85, 8.08)-(31.65, 7.28) and the pin-1 arc are kept,
so orientation stays unambiguous. New pads to silk: minimum 0.265 mm (R132-1, R134-1, R134-2) against the 0.26 mm gate.
**The PcbLib footprint (FBGA-54-8X8-P0.8) was NOT changed: never run Update-from-library on U3**, or the outline comes
back over the R pads (`tools/AsarSeriesRSilk.pas` header).

### 3.4 Gates on the final plan (`r3_final/gates.txt`)

| Gate | Result |
|---|---|
| route_check, all nets, 0.0762 and 0.077 mm | 0 violations, 0 open connections |
| Strict connectivity (EPS +1e-4 to -0.03) | 0 opens, base and final |
| Independent exact clearance (`judge/jcheck`) | 23553 pairs near changed copper, 0 under rule; minimum 0.0769 (D11 track vs R130-1, rule 0.0762) |
| L3/L4 SDRAM 0.10 rule | 9 pairs at 0.1000 mm (39370-39371 internal units against the 39370-unit rule; `r3_review/evidence.txt` zero_margin), 0 under |
| hole_gate 0.24 | 0 pairs |
| vip_check / vip_tight (through vias near SMD pads) | 109 through vias, 0 contacts |
| newpad_gate | minimum 0.0769 mm (R130-1 to D11) |
| Bodies | 0201 boxes >= 0.26 mm to every Top body (minimum 0.2600, R127-R130/R132 to U3); body_check 0 findings |
| Pad to other parts' pads | minimum 0.2010 (R128-2 / R131-1) against 0.15 |
| Octilinear | 353 plan tracks, 0 off 0/45/90; board-wide off-45 1187 -> 1037 |
| Dangling ends / dead copper | 0 new |
| L2 pour (north) | area 75.820 -> 76.514 mm2; DQ centreline over L2 voids 6.22 -> 4.26 mm (`r3_review/pour.txt`) |

The plan's mask gate (`tools/pad_gate.py`) reported PASS with minimum web 0.1010. It was wrong: see §5.

## 4. Apply sequence (2026-11-30)

1. **ECO** (Design > Update PCB) with exactly the 64 rows of this change. `altium_apply.json` eco_rows plans 64 rows
   in its own wording (per bit: Add Component, Add Net, Add pins Rn-1/Rn-2, Change U3 ball net); Altium's dialog
   showed them as 16 Remove pin (U3 DQ ball from Dn), 16 Add component R119-R134, 16 Add pin Rn-2 to Dn, 16 Add net
   SDRAM-D0..15 (the log's 48 pin additions are Rn-2 to Dn plus Rn-1 and the U3 ball to each new SDRAM-Dn).
   Left unticked
   (pre-existing drift, not this change): 15 design-item-ID changes, 3 parameter changes (U1 GATE, JP3/JP4 NOTE), 10
   net-class removals, the USB diff-pair removal, 21 component-class members. The ECO log
   (`Project Logs for asar_feather/asar_feather PCB ECO 11-30-2026 5-55-53 PM.LOG`) records 16 Removed Pin From Net,
   16 Added Component, 16 Added Net, 48 Added Pin To Net.
2. `tools/AsarSeriesRPlace.pas`: all 32 R pads within 0.005 mm of plan, designators and comments hidden.
3. `tools/AsarSeriesRClass.pas`: SDRAM_DATA = D0..D15 + SDRAM-D0..15 (32 members). Rule impact
   (`r3_final/apply/rules_impact.md`): all 40 SDRAM-Dn tracks are Top 0.0762 mm, none on L3/L4, so Width_SDRAM and
   Clearance_SDRAM_INNER add 0 violations.
4. `tools/route/series_r/r3_final/FeatherCopper_SeriesR3.pas`: moved R83, removed 503 tracks + 97 vias, placed 84 vias +
   353 tracks, no missing nets.
5. `tools/AsarSeriesRSilk.pas`: U3 outline as §3.3 (5 overlay tracks, north segment deleted).
6. `tools/AsarSeriesRBodies.pas`: nothing to do, the ECO brought the R0201 library bodies (16 on Mechanical 13, 0.26 mm).
7. Repour All; `tools/AsarSeriesRConn.pas`: 175 nets, 0 connections (`Project Logs for asar_feather/rebuild_conn.log`).
8. Save 18:03, close, `tools/mark_microvias.py --expect 1357`: 65 vias marked (the `.pre-microvia` copy still shows 65
   regular candidates with `--verify`), `--verify 1357` OK.
9. Reopen, DRC: **2 Minimum Solder Mask Sliver violations** (§5). Fix with `tools/AsarSeriesRMask.pas`, save 18:11
   (MD5 `ea45bf14`), DRC 18:11:37: 0 violations, 0 warnings.
10. `mark_microvias.py --verify 1357` OK; `apply/post_apply.py` PASS; `tools/release_body_gate.py` PASS.
11. After the review: `tools/AsarSeriesRMask2.pas` set the rule to 0.035 mm; batch DRC 18:45:59 0/0; save 18:46:59 (MD5
    `267a1388`); `--verify 1357` OK; `post_apply.py` PASS; no `*Violation` stream left in the file (olefile).

## 5. The DRC finding and the mask-rule fix

The first DRC after the apply flagged two Top-mask slivers, both diagonal corner webs at R133-1 (SDRAM-D14):
R133-1 vs R130-2 (D11) 0.065 mm and R133-1 vs R132-2 (D13) 0.086 mm, against the 0.10 mm Minimum Solder Mask Sliver
rule, with the board-wide 0.05 mm expansion.

**Why the gate missed them** (confirmed in `apply/review2_gates/test_gates_out.txt`, section A). `pad_gate.py` took the
true diagonal copper distance between the two pads and subtracted both expansions (web = g - e1 - e2). That is right only
if the mask openings grow with round corners. Altium grows a rectangular pad's opening as a sharp rectangle, so for two
pads diagonal to each other the web is hypot(gx - e1 - e2, gy - e1 - e2). R130-2/R133-1 (gx 0.120, gy 0.162): old
formula 0.1016 (PASS), sharp-rectangle 0.0651, Altium 0.065. R132-2/R133-1 (gx 0.160, gy 0.162): 0.1277, 0.0863,
Altium 0.086. The same corner-sliver class appeared on the no-PMOD Rev 2 board (U2-1/U2-64 at 0.085 mm).

**Moves were searched and rejected** (`r3_final/fix_r133/`, `tools/AsarSeriesRMask.pas` header): R130 east hits the D12
track (0.082 mm), R132 west hits the U3 chamfer silk (0.265 mm), R133 south hits the LD1-A web (0.103), and R130/R132
already sit at the U3 body limit. (`fix_r133/search.py` checks only pad geometry, mask web, pad-to-pad and track ends kept on the
moved pads, and reports 145 feasible shifts; the other-net track, silk and body limits that reject them are recorded only in the .pas header, and no
search output file is saved in `fix_r133/`.)

**Fix applied**: rule `SolderMaskExpansion_SeriesR`, first 0.025 mm (0.9843 mil), raised after the review to
**0.035 mm (1.378 mil, final)**; figures in this paragraph are for the first 0.025 mm value, see the sweep below for
0.035 mm; scope `InComponent('R130') Or
InComponent('R133')`, priority 1 (the other six SolderMaskExpansion rules moved down one, all 7 priorities unique). Same
method as `SolderMaskExpansion_C3` (0.02 mm) already on this board. Measured with the corrected geometry
(`apply/review2_gates/mask_gate_out.txt`): R130-2/R133-1 0.1321, R132-2/R133-1 0.1216, 0 failing pairs on the whole
board; the start board also has 0. The independent review (`apply/review2_board/mask.txt`) measured 115 Top pads in the
area, 0 webs under 0.10, no merged openings, tightest 0.1217.

Engineering notes on the fix:
- Both pads of R130 and of R133 have the reduced opening, so wetting stays symmetric; paste is 1:1 (PasteMaskExpansion
  0), so the paste volume does not change. With an LDI registration of 25-50 um, a 25 um expansion lets at most about
  25 um of one land edge become solder-mask-defined.
- **0.025 mm is tighter than needed.** Sweep (`apply/review2_gates/sweep_seriesr_exp.py`, output in
  `mask_gate_out.txt`): 0.030 -> worst web 0.1146, **0.035 -> 0.1047**, 0.036 -> 0.1020, 0.037 -> 0.0993 (sliver),
  0.050 -> 0.0651. 0.035 mm (the existing U2 value) leaves more registration margin on the 0.30 mm lands: **APPLIED**
  (`tools/AsarSeriesRMask2.pas`), webs R130-2/R133-1 0.1047 and R132-2/R133-1 0.1075; Altium DRC 18:45:59 0 violations.
- R128-2 (D9) / R131-1 (SDRAM-D12) sits at exactly 0.1000 mm web (axis-aligned, both 0.05), the same zero margin as
  several existing Bottom pairs (C151/C82, C161/R103). Altium passes at equality.

### 5.1 Gate fixes (2026-11-30, after the review2 gate audit)

The blind spots of §8 are fixed in the shared gate scripts. Pre-fix copies are kept in `tools/gate_tests/old/`; the
regression test `tools/gate_tests/test_gate_fixes.py` runs old and new gates by subprocess on probe models
(written to a temp folder each run) and on the current board. Log: `tools/gate_tests/test_gate_fixes_out.txt`, **37/37 as
expected, PcbDoc MD5 `267a1388` before and after** (read only; Altium not opened).

| Script | Change | Pre-fix case (must FAIL) | Current board (must PASS) |
|---|---|---|---|
| `tools/pad_gate.py` (rewritten from `review2_gates/mask_gate.py`) | Rect openings grow as SHARP rectangles, web = hypot(max(gx-e1-e2,0), max(gy-e1-e2,0)); round lands (circle, U1/U3, or 'round' in `pad_truth.json` at the same spot) grow their radius. e per pad from Rules6 SolderMaskExpansion (priority order, InComponent scopes, All default, IsVia skipped). Sliver limit and NETSCOPE read from MinimumSolderMaskSliver; same-net pairs judged (AnyNet), only merged same-net openings exempt; merged other-net openings FAIL. `--all` (whole board), `--no-rule NAME` (rebuild a pre-rule board). Now exits 1 on FAIL (the old script always exited 0). | `--no-rule SolderMaskExpansion_SeriesR` on `model_placed.json`: FAIL, exactly R130-2/R133-1 0.0651 and R132-2/R133-1 0.0863 (Altium 0.065 / 0.086), 2 on the whole board too. Old gate on the same copper: PASS (0.1016 / 0.1277). Probes: same-net diagonal 0.0990 FAIL, round lands 0.0800 FAIL, other-net merged FAIL, same-net merged exempt. | 17 parts and `--all`: 0 failing; R130-2/R133-1 0.1047, R132-2/R133-1 0.1075, tightest 0.1000 (R128-2/R131-1, C151/C82 ...) |
| `tools/hole_gate.py` | Drilled pads (34: PTH, NPTH, X1 plated slots as 0.50 x 1.20 stadiums per `docs/x1_microb.md`) are full-span holes against every via of any net. Pads come from the model or `--pads`; a pad-less model (`hole_in.json`) now stops with exit 2 instead of passing blind. Vias with only a `span` are handled. | GND laser 0.100 from the X2-4 (GND) drill: FAIL (old: PASS). Laser 0.200 from the MH1 slot end: FAIL. | `plan.json hole_in.json --pads model_parts.json`: 0 pairs. Whole board (1781 vias vs 34 drilled pads): 0 pairs. Slot-side laser at 0.260: PASS (a 1.2 mm circle model would have failed it). |
| `tools/route_check.py` | Via hole vs PTH/NPTH drill judged for the same net too (via `hole_gate.pad_hole_gap`, slot-aware). New rule `Clearance_NPTH_Track`: new tracks and vias keep 0.127 mm from the unnamed X1/X2 NPTH pads, any net, every layer of the object. | Same GND via probe: FAIL (old: PASS). Top track 0.100 from an X2 NPTH: FAIL (old: PASS). Buried GND via 0.110 from an X2 NPTH on L3/L4: FAIL. | `plan.json model_parts.json` at `--clear 0.0762` and `0.077`: 0 violations, 0 opens. Calibration: every board track/via vs the 4 NPTH pads, all layers, min 0.2399 mm. |
| `tools/route/led_port/newpad_gate.py` (the copy `r3_final/gates.sh` runs) | Endpoint/centre proximity pre-filter replaced by bounding boxes grown 0.5 mm; track-to-pad distance exact (segment vs rectangle, crossings = overlap) instead of 0.002 mm sampling. | 10 mm track 0.030 from R133-1 (ends 5 mm away): FAIL (old: PASS). 4.2 mm pad, edge 0.05 from R133-1: FAIL (old: PASS). 45-degree track crossing R133-1: FAIL. | 17 parts: PASS, min 0.0769 (R130-1 vs D11), identical to the old gate's answer. |
| `tools/float_gate.py` (new) | Lists copper groups with no pad and no plane (everything `route_conn.islands()` drops), flags closed loops; with a base model fails only on new groups. | Closed 3-track D11 loop on L3: FAIL "closed loop". Orphan track + buried via: FAIL. | `model_placed.json` vs `model_base.json`: 0 / 0 / 0 new. |

Not changed (follow-ups): `r3_final/gates.sh` still calls `hole_gate.py plan.json hole_in.json`, which now exits 2; a
re-run needs `--pads model_parts.json` added there. The per-round copies of `newpad_gate.py` under
`series_r/{north_A,north_B,south_B,r2_north_A,...}` are historical and keep the old pre-filter. Microvia lands inside
another net's SMD mask opening (§8, item E) are still not gated. Pad-to-pad hole pairs are not judged by hole_gate
(footprint geometry).

## 6. Verification on the saved board (MD5 `ea45bf14`; re-confirmed on the final `267a1388`: DRC 0/0, post_apply PASS, microvias 1357)

| Check | Result | Source |
|---|---|---|
| Batch DRC, 36 rules incl. Component Clearance, mask sliver, silk | 0 violations, 0 waived | `docs/drc_series_r.drc` |
| Copper vs plan | saved 880 pads / 4763 tracks / 1781 vias == `model_placed.json`, 0 missing, 0 extra | `apply/post_apply.py` (re-run 2026-11-30, PASS) |
| Components | 201 (start 185); R119-R134 at planned XY/rot, Top, R0201, NAMEON/COMMENTON FALSE; R83 at (29.25, 4.75) rot 0 | post_apply |
| Net class | SDRAM_DATA 32 members | post_apply |
| U3 silk | 5 overlay tracks == `apply/silk_final.json` | post_apply |
| 3D bodies | 198 (start 182); 16 R0201 boxes on Mechanical 13, h 0.26; R83 body moved | post_apply |
| Ratsnest | Connections6 0 bytes | post_apply |
| Microvias | 1357 records flagged; per pair Top-L2 398, L2-L3 327, L4-L5 303, L5-Bot 329 | `tools/mark_microvias.py --verify 1357` (re-run) |
| Release body gate | 0 fail, 5 warn (pre-existing U7/L3, X2 vs C101/C102/C139) | `tools/release_body_gate.py` (re-run) |
| Independent board diff vs backup | only the expected changes (nets +16, components +16, pads +32 and 16 re-netted, R83 moved, copper == plan) | `apply/review2_board/diff.txt` (diff.txt does not compare rules) |
| Rules | one new rule, SolderMaskExpansion_SeriesR at priority 1; the other six SolderMaskExpansion rules one lower, all 7 unique | `apply/review2_board/mask.txt`, Rules6 of both files |
| Independent clearance of changed copper (Rules6 precedence) | 2106 pairs, 0 violations; tightest default +0.0007 (D11 vs R130-1), SDRAM_INNER exactly 0 margin (D6 L3 vs FLASH-D03 via) | `apply/review2_board/clearance.txt` |
| Connectivity of 63 touched nets | 0 nets with more than one island | `apply/review2_board/conn.txt` |
| Through vias in SMD pads | 109 through vias, 0 contacts | `apply/review2_board/vip_saved.json` |

**Signal integrity** (`si/results/final/`, `placed_sim.py` on `r3_final/model_placed.json`, which is identical to the
saved copper: `apply/review2_eng/cmp.py` diff 0/0/0; `controls.txt` reproduces the earlier base and pin runs EXACTLY):

| Item | Result |
|---|---|
| Read, all 16 bits, U3 package 1.0 / 1.5 / 3.0 nH, typ + max | **0/16 fail** at every package. Die budget 0 % everywhere. Worst ball budget: 5.0 % (D12) at 1.5 nH, 23 % (D2) at 3.0 nH. Worst ball Vmin -0.40 V (D2), worst die Vmin -0.06 V |
| Read at R = 0 on the start board (same nets, max corner) | 38 % to beyond-table (D6), 13 of 16 failing (`tables.md`, last column) |
| Write, all 16 bits | PASS; worst over 3 packages Vmin -0.39 V (D7) / Vmax 3.54 V against -1.0 / 4.6 V |
| 0201 parasitics (ESL 0.5 nH, pad C) | no material change (D12 5.6 % ideal vs 5.0 % with parts) |
| Read delay spread | low byte 116 ps (287-402), high byte 57 ps (316-373); UI 7.5 ns |
| Crosstalk, coupled-line (43 victim-end cases) | all PASS; minimum margin 718.8 mV (D8 victim of D10, read, at U1) (`xt_summary.json`) |
| Run counts | 320 placed cases, 148 coupled, 108 C/A write; 0 errors |

Remaining SI assumptions: the U3 FBGA package is assumed (Alliance publishes no FBGA IBIS; swept 1.0-3.0 nH, all pass),
and L2/L5 are ideal planes. The review checked the plane assumption: Top Dn/SDRAM-Dn length over L2 antipads is
0-0.80 mm per net (worst D5) against 0-0.90 mm on the base board (worst D6) (`apply/review2_eng/ref.py`), and the L2
void clusters larger than 1.5 mm stay at 32 (`apply/review2_eng/l2void.py`).

## 7. Fab and assembly notes needed for the release

1. **Via-in-pad, 11 new contacts, all laser** (`altium_apply.json` via_in_pad_new, `apply/review2_eng/vip.py`):

   | Pad | Net | Via | Hole position |
   |---|---|---|---|
   | R122-2 | D3 | Top-L2 0.30/0.15 (32.65, 16.3) | centre in pad, hole runs 0.035 mm past the pad edge |
   | R123-2 | D4 | Top-L2 0.30/0.15 (32.2, 16.5) | centre 0.02 mm outside the pad, hole straddles the edge |
   | R124-2 | D5 | Top-L2 0.30/0.15 (33.925, 16.275) | centre in pad |
   | R125-2 | D6 | Top-L2 0.25/0.10 (33.275, 16.425) | centre in pad |
   | R126-2 | D7 | Top-L2 0.30/0.15 (34.55, 16.3) | hole fully in pad |
   | U3-E8 | LDQM | Top-L2 0.25/0.10 (34.9, 13.8) | hole fully in pad |
   | U3-F8 | RAS# | Top-L2 0.30/0.15 (35.725, 13.75) | hole fully in pad |
   | U3-H7 | A0 | Top-L2 0.30/0.15 (37.25, 13.075) | centre in pad |
   | U3-H8 | A1 | Top-L2 0.30/0.15 (37.1, 13.95) | land only (hole 0.048 mm outside the ball land; its edge reaches about 0.002 mm into the 0.25 mm-radius mask opening) |
   | R35-1 | SD-CMD | Top-L2 0.30/0.15 (32.975, 17.2) | pad edge (land only; hole 0.02 mm outside the pad copper, its edge up to 0.03 mm inside the mask opening) |
   | C143-2 | GND | L5-Bottom 0.30/0.15 (32.4, 15.625) | hole fully in pad (Bottom) |

   On the 0201 lands the extra exposed land is 15-21 % of pad area (`apply/review2_eng/exposed.py`), within the board's
   existing envelope (up to 24 % on R116 and R6, 23 % on C91, R16, R93 and others). These work only if every laser in a pad is
   **copper-filled and capped flat**: an open 0.15 mm laser would wick a large share of a 0201 pad's paste and invite
   voids and tombstoning. Extend the planarity request (dimple about 15 um or less), which Rev_1 FAB_NOTES Q9 asks only
   for the U1 field, to the 0201 lands. No through via is in or near an SMD pad (Rev_1 Q8 still holds).
2. **Via counts change** (re-read 2026-11-30 by `apply/review2_eng/stacks.py`): lasers 1369 -> 1357 (+65 / -77),
   through 110 -> 109 (the A2 through via 0.35/0.20 at (37.025, 14.35) is gone), buried L3-L4 315 -> 315 (+19 / -19).
   Sites with 4 or more drills 65 -> 66 (the C143-2 GND stack).
3. **0.25/0.10 lasers**: 12 added (6 Top-L2 + 6 L2-L3 at 6 sites: A3 (29.575, 14.45), WE# (29.925, 14.2),
   D5 (30.225, 15.875) and (30.8, 15.45), D6 in R125-2, LDQM in U3-E8) and 14 removed. Keep them at 0.10 mm, the board's
   existing small-laser class (Rev_1 FAB_NOTES Q2, "Laser hole size"; Q9 is the U1-field planarity question); regenerate the drill table (the TX classes) from the new NC drill.
4. **Mask rule**: list R130 and R133 (with the existing C3 0.02, U2 0.035, X3 0.04 and U1 1:1 openings) as
   intentional reduced mask openings, and state that the webs R130-2/R133-1 and R132-2/R133-1 must be kept, not ganged
   or removed. Ask PCBWay to confirm a mask registration of 25 um or better, or to state their minimum per-side
   clearance. The Rev_1 FAB_NOTES call out only U1's 1:1 openings.
5. **SI statement for the release notes**: SI was run on copper identical to board `ea45bf14`; the U3 package values are
   assumed.
6. **Assembly**: R119-R134 designators are hidden on silk, so the PCBWay assembly drawing or CPL must show their
   positions. The 0201 pad-1 edges are 0.15 mm (north, y 15.58) and 0.14 mm (south, y 7.29) from U3's 8 x 8 mm body
   (y 7.43-15.43); this passes Component Clearance, but U3 rework requires removing the neighbouring 0201s first, and
   AOI may be shadowed on the body-side fillets.

## 8. Review findings (independent reviews 2026-11-30, confirmed against the files)

Three reviews ran on the saved board: board-file diff (`apply/review2_board/`), engineering (`apply/review2_eng/`) and
gate audit (`apply/review2_gates/`). Board and engineering verdicts: **PASS, fit to fabricate**. Findings:

| Severity | Finding | Status |
|---|---|---|
| should-fix | **Stale DRC records in the PcbDoc.** Stream `TMinSolderMaskSliverViolation/Data` (688 bytes, 2 records, RULEINDEX 42, "[Top Solder] Mask Sliver [0.086mm]" and "[0.065mm]") exists in the saved file and not in the backup: the board was saved at 18:11 before the clean DRC ran and was not saved again. Anyone opening it sees 2 violations that are no longer true; online DRC will not clear them (rule 42 is not in ONLINERULESETTOCHECK). Gerbers are not affected. | Confirmed (olefile read of both files). DONE: DRC run before the 18:46:59 save; the final file (MD5 `267a1388`) has no `*Violation` stream; `--verify 1357` OK. |
| blocking (gate) | `tools/pad_gate.py` uses round-corner mask growth (§5). | Confirmed. OPEN: replace with `apply/review2_gates/mask_gate.py` (sharp-rectangle growth for rect pads, radius growth for round lands, expansions read from Rules6, same-net pairs judged because the sliver rule is AnyNet) and add a regression test for 0.065 / 0.086. |
| should-fix (gate) | pad_gate hard-codes the expansion (0.05, 0 for U1) instead of reading the six SolderMaskExpansion rules; same-net pairs skipped although the sliver rule is NETSCOPE AnyNet (closest same-net web on this board exactly 0.1000, not under). | Confirmed. Fixed in mask_gate.py. |
| should-fix (gate) | Hole-to-hole blind spot: hole_gate ignores drilled pads and route_check skips a via against a same-net PTH drill (rule is AnyNet). A probe GND via 0.100 mm from the X2-4 drill passed both; not exercised by this plan (nearest plan via hole to a pad drill 2.334 mm). | Confirmed (`test_gates_out.txt` B). OPEN. |
| should-fix (gate) | route_check does not model `Clearance_NPTH_Track` (0.127 mm to X1/X2 NPTH); not exercised (nearest new copper 8.672 mm). | Confirmed (C). OPEN. |
| should-fix (gate) | newpad_gate's proximity pre-filters hide long tracks and large pads; not exercised (unfiltered minimum 0.0769 = the reported value). | Confirmed (D). OPEN. |
| note (gate) | No gate counts closed same-net copper loops with no pad; 0 such objects on base and final. | Confirmed (F). OPEN. |
| note (gate) | No gate checks blind/microvia lands inside another net's SMD mask opening; 0 such overlaps on base and final. | Confirmed (E). OPEN. |
| should-fix (fab) | The reduced (0.035 mm final) openings on R130/R133 hold the webs only if PCBWay CAM keeps them. | Folded into §7 item 4. |
| should-fix (fab) | 11 new via-in-pad contacts and new via counts are in no release document. | Folded into §7 items 1-3. |
| note | `r3_final/silk_edits.json` no longer describes the board: it still maps the north edge to a 0.15 mm stub (`[30.85, 15.58, 31.0, 15.58]`), while the board and `apply/silk_final.json` delete it. | Confirmed (`r3_final/gates.txt` silk section). OPEN: note in r3_final (or the commit message) that `apply/silk_final.json` supersedes silk_edits.json, so a re-run of merge3.py / post_apply does not restore the stub. |
| note | Stub target missed on 8 nets, up to 2.669 mm; electrical, not SI. | §3.2. No action. |
| note | SD-CMD R35 on a branch; D1 detour +241 ps. | §3.3. No action. |
| note | 0201s 0.14-0.15 mm from U3's body; rework and AOI. | §7 item 6. |
| note (optional) | SeriesR expansion could be 0.035 mm instead of 0.025 mm. | §5. APPLIED (`tools/AsarSeriesRMask2.pas`), DRC 0/0. |

## 9. NOT DONE

- **Release package not rebuilt**: no Gerbers, NC drill, `fab_facts.py` (it cannot run: Rev_2 has no NC-drill/Gerber
  exports yet), `Asar_Feather_VIA_IN_PAD.csv`, FAB_NOTES (via classes, stack counts, via-in-pad list, mask rule), BOM
  (R119-R134 on the RC0201FR-0722RL line) or CPL (R119-R134 and R83's new XY). `Rev_2/fabrication/` and
  `Rev_2/assembly/` are empty; the Rev_1 packages describe the old board.
- **Stale violation stream** in the PcbDoc (§8): clear it, re-save, re-verify the microvias, record the new MD5.
- **Nothing committed**: `Asar_feather/Rev_2/` is untracked in git.
- **U3 PcbLib footprint not updated**: never Update-from-library U3 (§3.3).
- ~~`tools/pad_gate.py` still has the corner bug~~ gate fixes applied 2026-11-30 (§5.1); `r3_final/gates.sh` still needs
  `--pads model_parts.json` on its hole_gate line before a re-run.
- ~~`asar_feather_schematic.pdf` (2026-11-11) predates this change.~~ Re-exported 2026-12-01 with the resistors
  inline on U3 (§2); 7 pages, without the board page.
- The ECO's unrelated drift rows (design-item IDs, U1 GATE / JP3 / JP4 NOTE, net-class and diff-pair removals,
  component-class members) stay unapplied.
