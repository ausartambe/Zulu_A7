# Can Asar Rev 4 be built on four layers? (study, 2026-12-26)

Board studied: Asar Rev 4 as released (`Rev_4/Asar_feather.PrjPcb/asar_feather.PcbDoc`, md5 4a2e0821), 50.8 x 22.86 mm,
6-layer 2+N+2 HDI: Top / L2 GND / L3 SIG / L4 SIG / L5 VCC3V3 / Bottom. Nothing under `Rev_4` was changed. All the work
is in this folder.

## Verdict: no. Keep six layers.

No four-layer stack carries this board, in the released placement or with the parts between U1 and U3 re-placed. The three candidates fail for different physical reasons:

| Option | Stack | Why it fails |
|---|---|---|
| **A4** (the only electrically sound 4L) | Top / GND / VCC3V3 / Bottom, 1+2+1 HDI | **Routing capacity.** Rev 4 runs 116 of its 174 multi-pad nets on L3/L4; A4 has only Top and Bottom for them. The router leaves **152 opens against 59** for the 6-layer control under the same rules (93 with no path at all), and a full rip-up pass still leaves **140 against 47**. On signal nets alone A4 leaves about 1.8x the control's opens. The excess sits at the west end (JTAG, FT2232H and PMIC nets across the power block) and in the power feed into the U1 core. It is not the U1-U3 spine: with every cap there deleted, A4 still leaves 140 against 53 (section 5). |
| **C4** | Top / GND / SIG / Bottom | **Stack physics.** In a 1+2+1 build, L3 and Bottom are 0.071 mm apart and 1.0-1.4 mm from the only plane. Each layer references the other, not the plane: 127-149 ohm, backward crosstalk 0.32 at 0.09 mm, broadside coupling 0.36, switch-node edges of 0.17-0.6 V into PWR_PROG, and 4.8x the buck hot-loop inductance. VCC3V3 also loses its plane. It routes better than A4 (87 opens) only because it breaks the reference rules. |
| **B4** | Top / SIG / GND / Bottom (AMD UG1099 CPG236 example) | The same physics as C4, mirrored: Top and L2 couple to each other, and VCC3V3 is routed. It also routes worse than C4: 104 opens. |
| **Non-HDI 4L** | through vias only | **Fab class.** Under PCBWay's standard rules (4/4 mil, 0.15 ring, 0.50 land) the 36 ring-2 signals of U1 are trapped. At 3/3 mil with filled 0.20/0.35 vias it escapes, but that is HDI-class fabrication with A4's capacity problem on top. Every through via also blocks both signal layers. |

The saving is small and uncertain (section 7). A four-layer Asar is a new layout plus a new prototype lot, with no
electrical gain, so it is not worth doing for this board.

## 1. Method

1. **Demand.** Rev 4's copper measured per layer (`demand.py`). Track length: Top 705 mm on 125 nets, L3 714 mm / 96,
   L4 724 mm / 87, Bottom 467 mm / 74. Of the 174 multi-pad nets, 116 use L3 or L4. U1 (XC7A35T, CPG236, 0.5 mm) has
   103 signal balls on rings 1-3, an empty moat on rings 4-6 and the power core on rings 7-9 (`u1_rings.py`).
2. **Router.** The Rev 4 router (`Rev_4/tools/router.py`, A* on a 0.025 mm grid) re-routes the board on each stack
   (`run4l.py`). Placement is kept as released. The 122 nets that touch L3/L4, and every GND and VCC3V3 via, are
   stripped; the 50 outer-only nets are kept. Every stack starts with the same **568 open connections**. The 6-layer
   control (CTRL6) is the same board re-routed by the same router. The router is weaker than the hand finish of Rev 4,
   which closes at 0, so **compare each stack with CTRL6, not with zero**.
3. **Four specialists** worked in parallel: escape (`escape/`), capacity by cut lines (`capacity/`), SI/PI
   (`sipi/`) and industry evidence and cost (`evidence/`). **Three adversarial verifiers** re-derived their numbers
   (`verify/`). Section 6 lists what the verifiers corrected.
4. Every four-layer stack is 1+2+1 HDI with Rev 4's vias:
   - lasers 0.15/0.30 and 0.10/0.25;
   - buried L2-L3 0.15/0.27, assuming a ~1.0 mm core and a ~1.2 mm board;
   - through 0.20/0.35.

   The rules are Rev 4's: 3 mil clearance (`drc_rev4.drc`), with Rev 4's inner widths on the inner signal layer.

## 2. Router results

Open connections left out of 568. "No path" means no route exists at all, rather than the search running out of
budget.

| Run | Clearance | Rip-up | Routed | Open | No path | Power-net opens | Open vs CTRL6 |
|---|---|---|---|---|---|---|---|
| CTRL6 (6L control) | 0.09 | yes | 524 | **44** | 3 | 0 | 1.0x |
| A4 | 0.09 | yes | 422 | **146** | 87 | 44 | **3.3x** |
| C4 | 0.09 | yes | 491 | **77** | 17 | 14 | 1.8x |
| CTRL6 (6L control) | 3 mil | yes | 521 | **47** | 0 | 3 | 1.0x |
| A4 | 3 mil | yes | 428 | **140** | 64 | 43 | **3.0x** |
| C4 | 3 mil | yes | 497 | **71** | 14 | 16 | 1.5x |
| CTRL6 (6L control) | 3 mil | no | 509 | **59** | 11 | 7 | 1.0x |
| C4 | 3 mil | no | 481 | **87** | 22 | 21 | 1.5x |
| A4 | 3 mil | no | 416 | **152** | 93 | 57 | **2.6x** |
| B4 | 3 mil | no | 464 | **104** | 32 | 38 | 1.8x |

Opens by region (`failmap.py`, `runs/failmap.png`), counted at the midpoint of each open connection. The island
count reproduces the router's own failed count exactly:

| Run | Power block + U2 (x < 19.9) | U1 | U1-U3 spine | U3 | East |
|---|---|---|---|---|---|
| CTRL6, 3 mil, no rip-up | 11 | 13 | 20 | 13 | 2 |
| C4, 3 mil, no rip-up | 24 | 25 | 20 | 16 | 2 |
| B4, 3 mil, no rip-up | 31 | 36 | 18 | 17 | 2 |
| A4, 3 mil, no rip-up | **60** | **47** | 24 | 17 | 4 |
| CTRL6, 0.09, rip-up | 3 | 11 | 16 | 13 | 1 |
| A4, 0.09, rip-up | **58** | **45** | 18 | 24 | 1 |
| C4, 0.09, rip-up | 20 | 21 | 19 | 15 | 2 |
| CTRL6, 3 mil, rip-up | 5 | 13 | 13 | 14 | 2 |
| A4, 3 mil, rip-up | **51** | **48** | 18 | 21 | 2 |
| C4, 3 mil, rip-up | 19 | 19 | 15 | 17 | 1 |

Reading the A4 failures:
- **Power rails, 57 opens:**
  - VCC1V0 22 and VCC1V8 7, from the regulators into the U1 core.
  - VU 12: the LTC3556/U7 input, across the power block.
  - FT-VCORE 6, at the FT2232H.
  - Then GNDADC, VCCADC and FT-VPLL.

  In Rev 4 these rails ride L3/L4. In A4 the only inner layer is the VCC3V3 plane, so they must cross the power block,
  the FT2232H and the BGA field on Top and Bottom.
- **Signals:** JTAG (TDI/TDO/TCK/TMS), RST#, PROG#, the analog pairs AIN16, and the SDRAM control lines that Rev 4
  carries on L3/L4.

The A4 excess over CTRL6 is **93 connections**, and A4 has 8x the control's no-path failures. Rip-up barely helps A4:
the full rip-up pass (about 10 h) closed only 6 more connections at 0.09 (146 open) and 12 at 3 mil (140 open), while
the same pass took the control down to 44 and 47, with no no-path failure left at 3 mil. The copper is not there.
The excess sits in the power block and the U1 core feed, not at the U1-U3 spine the cut lines in section 3 pointed
to (the re-placement trial, section 5, shows this).

Earlier Zulu A7 study (2026-10-07, different board, same method): the same verdict, 4L HDI A 98/230 and B 252/362
against a 6L control of 186/230.

## 3. Why A4 fails (verified numbers)

- **Escape is not the wall.**
  - At 3 mil one 0.0762 track fits between two U1 lands with 0.0869 mm clearance, so all 71 ring-2/3 signals escape
    (46 through Top gaps, 25 by full stack to Bottom).
  - At 0.09 mm, 9 balls collide with the 0201 caps under U1 (C107-C110, C113); none collide once those caps move.
- **Capacity is the wall.**
  - Cut x = 32 mm: Rev 4 carries 84 crossings (Top 23, L3 25, L4 23, Bottom 13).
  - A4 demand there is about 68-69 tracks. Capacity is 70-72 with no vias at all and 45-47 with the vias a 4L board
    needs; at 3 mil, utilisation with vias is 1.28.
  - The U1-to-U3 corridor window needs 1.9-2.0x A4's capacity. C4 needs 0.83-0.99, and Rev 4 runs at 0.51-0.53.
  - Eleven movable Bottom caps at x 31.8-32.6 mm cause much of the overflow: C3, C7, C8, C9, C13, C101, C103, C105,
    C141, C143, C145. With them moved, A4 still needs about 0.7-0.8 utilisation. The most Rev 4 has shown routable is
    0.42-0.455.
  - **Corrected by the re-placement trial (section 5):** the cut at x = 32 mm overstates the spine. With the 11 caps
    and the 5 U1 0201s deleted, A4 routes as many nets across x = 31 mm as the control (42 against 43), and its
    spine + U3 signal opens match the control's (29 against 31). A4's real shortfall is at the west end and in the
    U1 core feed, where the cut lines were not drawn.
- **SI/PI is not a blocker for A4**, provided all of these hold:
  - DQ stays on Top.
  - 8-16 stitching caps where the SDRAM nets change reference.
  - Few islands in the L3 plane (small VCC1V0/VCC1V8/VCCADC islands under the U1 core).
  - VCC1V0 keeps the V1_MID Bottom area and replaces the L4 jumper with at least 0.3 mm of 1 oz copper. A plain
    20 mm feed needs at least 0.47 mm at 0.6 A; a 0.15 mm track drops 39-47 mV against a 15 mV budget.
  - The board is 1.2 mm thick. At 1.6 mm the buried via must grow to 0.20/0.35: its antipads then merge in 110 places
    on L2, and the L3 channel under U1 closes.
  - Outer impedance stays 54-58 ohm at 0.0762 mm and 49-52 ohm at 0.10 mm; USB stays 90-93 ohm.

## 4. What would make four layers possible, and what it costs

The re-placement trial (section 5) ruled out the local fixes: moving or deleting the caps between U1 and U3 and
rotating U3 do not help. What is left, all at once:

1. Re-floorplan the west end: the power block (U7, U8 and their inductors), the FT2232H (U2), and the small parts
   Rev 4 reaches over L3/L4 (the R4 JTAG array, JP3/JP4, the U8 sense resistors). Not tested; it is a new layout of
   half the board.
2. Small VCC1V0/VCC1V8/VCCADC islands in L3 under the U1 core, and a VCC1V0 feed of at least 0.3 mm (section 3).
   That feed takes more of the same west-end Bottom copper.
3. If still short, free copper by cutting I/O: fewer header CHAN/analog pins.
4. An "A4+" stack: short L3 signal slots in the VCC3V3 plane where no Bottom trace crosses.

The Feather outline is fixed, so a bigger board is not an option. Even with all four steps A4 is unproven; a
reviewer's best estimate is C4's level, about 1.4-1.6x the control. Each step gives up something Rev 4 already does
right, for a cheaper bare board.

Open fab question: whether PCBWay applies its 7 mil inner hole-to-copper rule to buried vias. If it does, the plane
webs between U1 vias vanish on any 1+2+1 stack.

## 5. Re-placement trial (2026-12-26)

Question: does A4 close if the parts between U1 and U3 move? `replace.py` builds variants of the released board. A
gate refuses a variant with kept copper inside 3 mil of a moved pad, floating plane copper, or a body collision
(nominal and maximum-tolerance bodies). Each variant runs one pass at 3 mil with no rip-up, against a 6-layer control
built from the same variant.

- **UB** (upper bound): delete the 11 spine bulk caps and the 5 U1 0201s (C107-C110, C113). Electrically
  unacceptable; it bounds what moving them could gain.
- **MV**: move the same 16 parts to legal spots. There is little room: four bulk caps go to Top and several move
  8-20 mm (C101 under U2, C141/C143 east of U3), so MV no longer decouples U1. It is a pessimistic case, bounded by UB.
- **UB_r90 / UB_r270**: UB plus U3 and R119-R134 rotated as a group about U3's centre. Rev 4 already points all 16
  DQ balls at U1, so this lever is weak by design.

| Variant | Start | A4 open | CTRL6 open | All nets | Without VCC1V0 | Signal nets only |
|---|---|---|---|---|---|---|
| Released placement | 568 | 152 | 59 | 2.6x | 2.2x (130/58) | 1.8x (92/50) |
| UB: 16 caps deleted | 539 | 140 | 53 | 2.6x | 2.3x (120/53) | 1.7x (82/47) |
| MV: 16 caps moved | 571 | 147 | 57 | 2.6x | 2.2x (125/57) | 1.8x (91/51) |
| UB + U3 turned 90 deg | 567 | 155 | not run | | | |
| UB + U3 turned 270 deg | 567 | 155 | not run | | | |

Reading it (`trial_table.py`, `runs/failmap.json`):
- Deleting every cap between U1 and U3 closed 12 A4 connections; the control gained 6. Two of the 12 are
  bookkeeping (VCC1V0 connections deleted with the caps), and one routing pass churns by 5-7 opens in regions nobody
  edited. The real gain is about 10 signal connections, all next to the edit.
- With the spine clear, A4 routes as many nets across x = 31 mm as the control (42 against 43), and its spine + U3
  signal opens match the control (29 against 31). **The spine is not what limits A4.**
- A4's signal excess in UB is 35 opens: 25 in the power block + U2 (TDI, TDO, TCK, TMS, PROG#, RST#, PWR_FB2,
  PWR_PGOODALL, PWR_PROG, UART_FT_CTS#, FT-RXTX-LED) and 10 at U1. Its power excess, another 52, is the U1 core
  rails (VCC1V0 20, VCC1V8 7, VCCADC 3) and the power-block rails (VU 12, FT-VCORE 6). No variant touched the west
  end.
- VCC1V0 fails 100% in every A4 run. That is partly a harness artefact: the router joins each island to one seed
  island (U7 pin 4, which is boxed in), and the model gives L3 no VCC1V0 island. Hence the last two columns; the
  verdict holds on either.
- The rotations re-route 28 more signal connections (U3's and the DQ nets' kept copper is stripped as well) and have
  no 6-layer control. Per connection they leave 52% of the signal set open against 49% for UB: no gain.

Conclusion: re-placing or deleting the parts between U1 and U3, or rotating U3, does not rescue A4. A four-layer
Asar would need the west end re-floorplanned (section 4), which this study did not test.

## 6. Verifier corrections (applied above)

- The escape specialist's "A4 traps 33 signals at 0.09" was wrong: 9 are trapped, all by cap collisions, and 0 once
  the caps move.
- The capacity specialist's A4 overflow is partly caused by the 11 movable Bottom caps. With them moved, A4 is still
  about 2x Rev 4's proven envelope, so the verdict stands.
- The evidence specialist's cost table was inconsistent. Also, the 675 USD on the cart is PCBWay's online 1+N+1 price,
  not a reviewed 2+N+2 quote. The real saving is unknown, about 45-235 USD on a lot of 4.
- The escape specialist flagged that the first router passes ran at the router's default 0.09 mm, not Rev 4's 3 mil.
  All the passes compared in section 2 run at 3 mil, and the CTRL6 0.09 row is shown only for reference.
- Re-placement trial: the first variant builder was refused by its verifiers (kept tracks crossed the rotated U3
  balls, R119-R134 did not rotate, floating GND stubs under U1, caps under the X3 housing and on fiducials). It was
  rebuilt with the gate described in section 5 before any result was used. Its three verifiers then confirmed the
  verdict and corrected the reading: the U1-region excess is core power, not escape; the multiplier is about 1.8x on
  signal nets, not only 2.6x; MV is pessimistic; the rotations are confounded; and the cut-line spine diagnosis in
  section 3 was wrong.

## 7. Cost

| Build | Bare board, 4 pcs | Status |
|---|---|---|
| Rev 4, 6L 2+N+2 HDI | ~675 USD (online price; reviewed quote pending) | uploaded |
| 4L 1+2+1 HDI, filled via-in-pad, 3/3 mil | ~45-235 USD less | estimate, no quote |
| Plain 4L, 3/3 mil, via-in-pad | ~245-275 USD less | estimate; not routable (section 3) |

At 0.5 mm pitch the 3/3 mil line class and via-in-pad set the price class, not the layer count. A 4L board also needs
a new layout and a qualification lot (about 540 USD bare plus assembly), so the saving would take 3-6 lots to repay.

## 8. Industry evidence (`evidence/report.md`, with sources)

- **AMD UG1099:** at 0.5 mm, recommends via-in-pad microvias. Its table gives about 3 signal layers for a fully used
  CPG236, counting the FPGA alone.
- **OrangeCrab:** same Feather outline, a 0.5 mm ECP5 and DDR3L x16. It is **6 layers**.
- **TinyFPGA EX:** tried 4L, then published a 6L design.
- **Lattice FPGA-TN-02024:** fully used I/O at fine pitch needs 6 layers.
- **The one 4L board with a 0.5 mm FPGA found** (an ECP5 with HyperRAM) uses about 12 signals, so it does not compare.

## 9. Limits of this study

- The router is a model, not a layout engineer. It under-routes the 6L control as well (44-59 opens). The comparison
  is relative and made under identical rules, placement and search budget.
- The four-layer via set assumes a 1+2+1 build at ~1.2 mm. No PCBWay 4L HDI quote was taken.
- Placement: the trial (section 5) moved only the 16 caps between and under U1/U3 and rotated U3. The west end
  (power block, U2) was not re-placed; doing that is a new layout, not a layer-count change.
- One routing pass churns by about 5-7 opens in regions that did not change, so differences under ~10 are noise.

## Files

| Path | What |
|---|---|
| `run4l.py` | Harness: strips Rev 4, maps it to each stack, sets the vias and plane ties, runs the Rev 4 router |
| `failmap.py` | Open connections per pass, by region; writes `runs/failmap.png` and `runs/failmap.json` |
| `replace.py`, `replace/` | Re-placement trial: builds the UB, MV, UB_r90 and UB_r270 variants behind a clearance/floating/body gate (`replace/summary.json`, build logs) |
| `trial_table.py` | Trial summary: opens by net class (all, without VCC1V0, signal only) and by region |
| `demand.py`, `u1_rings.py` | Rev 4 layer use, via spans, U1 ring map |
| `rev4_model.json`, `rev4_model_fixed.json` | Router model of the released board (use the `_fixed` copy, or override `planes`) |
| `runs/` | `start_*.json` start models, `plan_*.json` routes, `log_*.txt`, `ckpt_*.json` checkpoints |
| `escape/`, `capacity/`, `sipi/`, `evidence/` | Specialist reports (`report.md`) and their scripts and plots |
| `verify/` | Verifier scripts and outputs. `verify/evidence/*.txt` are local text extracts of vendor documents for checking only: do not commit them. |

Run any script with `python -B <script>` from this folder. The router needs `Rev_4/tools/`.
