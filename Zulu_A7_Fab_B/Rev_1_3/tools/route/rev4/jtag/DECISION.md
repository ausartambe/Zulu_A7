# Fab B Rev 4: moving JP3 / JP4 beside X3 (judged 2026-12-11)

> **APPLIED 2026-12-11 - see `final/APPLIED.txt`; the pre-apply text below is historical.** Corrections made after the
> independent review of 2026-12-11 (workflow wf_f5461d16-e1a) are marked "Correction (review 2026-12-11)".

**Request:** "On the Rev_4 folder, take the Rev_2 design (X1 between pins 10 and 11) and move the JP3 and JP4 headers
to the side of X3, as on no-PMOD."

**Decision: plan C.** Its files are in `final/`:

| file | md5 |
|---|---|
| `final/final_plan.json` | `ae140a8b4ca6228a419a72fcbb9aba01` |
| `final/base_moved.json` | `273f5f2c0312ccc36f14b3bfea72df2a` |

**Fallback: plan A.** Use it if the owner wants every bottom part on its exact no-PMOD site.

Nothing has been applied. The PcbDoc is still `e7c1957dae58028baa9ffde699cb468b`, the 2026-12-07 Rev 2 release
copied to Rev_4. `APPLY.md` gives the run order.

## Engineering verdict

**The headers.** Moving them to the X3 side is electrically harmless. JP3 and JP4 land exactly on the no-PMOD sites:

| header | origin | pins |
|---|---|---|
| JP4 | (3.80, 21.00) | TDI / TDO / 3V3 |
| JP3 | (11.42, 21.00) | TCK / TMS / GND |

Both get no-PMOD's local pad stack: a 1.30 mm Bottom land and a 0.142 mm Bottom ring on the 1.016 mm hole.

**Why C.** It is the smallest change to the released copper:

| change | count |
|---|---|
| tracks removed / added | 62 / 100 |
| vias removed / added | 9 / 20 |
| net new vias | +11, all lasers |
| buried vias | unchanged |
| through vias | net 0 |

**The one through via C adds** is TDI's 0.35/0.20 at the old JP4-1 hole, (61.76, 3.72). It is forced in every plan:

- TDI used the JP4-1 barrel as its layer change.
- Once the header leaves, a via has to take the barrel's place.

C also removes the GND through via at (1.75, 22.25). Plan A adds four through vias and plan B six. Every one of
those punches both planes and costs plane area for no electrical gain.

**The JTAG stubs are not a signal-integrity issue at any plan's length** (guess, not measured):

- **Lengths.** TCK 27-30 mm, data 32-45 mm.
- **Delay.** About 6.5 ps/mm on FR-4 (typical), so 0.18-0.3 ns one way, 0.6 ns round trip at most.
- **Edges.** The FT2232H MPSSE edges are at least 1 ns and TCK runs at 30 MHz at most. The stub stays lumped:
  under a sixth of the edge time.
- **Load.** About 0.1 pF/mm plus about 1 pF of header, so 3-6 pF. That is negligible for the FT2232H output.
- **TCK.** It is the only clock and the one that could double-clock the TAP if it rang. In C its new branch runs
  straight into U2-16, the driver pin itself. A stub at the low-impedance source end is the benign place for it.

**Correction (review 2026-12-11, finding layout-1).** The conclusion holds, the reason above does not: 0.3 ns one way
is more than a sixth of a 1 ns edge (0.17 ns), so the long stubs are not lumped, and TDO's stub sits at the receiver
end, not the source end. Measured on the applied board (`j1/final/model_saved_j1.json`) against Rev 2
(`backups/illustration_rev2/base.json`) by `stub_lengths.py` (this folder), one method for every row: net graphs
**pad centre to pad centre** (a pad joins the copper inside its land at that copper's distance from the pad centre),
stacked vias joined; the stub runs from the tee to the JP pad centre, and a tee inside the land of U2 or R4 is taken
at that pad's centre (recheck N4, 2026-12-11):

| net | Rev 2 stub | Rev 4 stub | branch point on Rev 4 | net total Rev 2 -> Rev 4 |
|---|---|---|---|---|
| TCK | 3.0 mm (JP3-1 to R4-6) | 28.3 mm | at U2-16, the FT2232H driver | 63.9 -> 88.3 mm |
| TMS | 5.2 mm (JP3-2 to R4-5) | 40.9 mm | 9.1 mm from U2-19 (driver) | 49.8 -> 84.7 mm |
| TDI | 0 (JP4-1 in line) | 46.1 mm | 11.4 mm from U2-17 (driver) | 58.5 -> 104.2 mm |
| TDO | 0 (JP4-2 in line) | 46.3 mm | 7.1 mm from U2-18, the FT2232H **receiver** | 62.9 -> 105.3 mm |

The first version of this table (the independent-review fix) mixed methods: its Rev 4 stubs and branch points
(27.3 / 40.1 / 45.3 / 45.6 mm, TDO branch 6.7 mm) excluded pad entry, its Rev 2 TCK figure (2.2 mm) was neither
method, and its heading said pad centre to pad centre. The values above agree with the reviewer's (28.3 / 40.9 /
46.1 / 46.3 mm, TDO branch 7.1 mm, Rev 2 TCK 3.0 mm); excluding pad entry, the same graphs give 2.9 / 5.2 / 0 / 0 mm
on Rev 2 and 27.3 / 40.2 / 45.3 / 45.6 mm on Rev 4. Net totals are track length only and do not depend on the
method. Why they are harmless: JP3 / JP4 hang on the FT2232H side of R4 (742C163101JP, 8 x 100 ohm; pads 3-6
TDI / TDO / TMS / TCK, pads 11-14 the FPGA side). On TCK, TMS and TDI the stubs sit at or near the driver and the far
end reaches the FPGA through 100 ohm. On TDO the FPGA drives through R4's 100 ohm, more than the line impedance of
these 0.0762-0.10 mm inner tracks, so the line charges as an over-damped RC and does not ring. TDO's stub adds about
5-6 pF (about 0.12 pF/mm), which slows its edge at U2-18 by about 1 ns (10-90 %). That is irrelevant at TCK up to
about 15 MHz; it is worth noting only for 30 MHz MPSSE read-back, where the 7-series TCK-to-TDO delay already uses
much of the 16.7 ns half period. If 30 MHz read-back is ever marginal, lower TCK first. No copper change.

**What the owner gives up with C:**

- **Bottom parts off the no-PMOD sites.** Four parts sit beside the headers but not on their no-PMOD sites:

  | part | C versus no-PMOD |
  |---|---|
  | C11, C12 (0.1 uF) | 0.65 mm west |
  | R35 (SD-CMD pull-up) | 0.67 mm east and turned 180 deg |
  | C13 (10 uF) | same origin, turned 180 deg |

  None of this matters electrically:
  - C11, C12 and C13 are VCC3V3 bulk/bypass capacitors next to X2 and the plane.
  - R35 is a DC pull-up.
- **Longer C13 path.** C13's VCC3V3 terminal reaches its via over a 0.3 mm strap 1.84 mm long. That adds roughly
  1-2 nH (guess) in series with a 10 uF bulk capacitor. That is irrelevant at the frequencies a 10 uF capacitor
  serves.

## Score table

Every number was measured on 2026-12-11 by:

- the re-run of `gate_jtag.py` in `final/gates/<A|B|C|final>/`;
- my independent checker `final/indep_jtag.py` in `.../indep/`;
- `final/fab_predict.py` and `final/mating/mating_rev4.py`.

Numbers marked *guess* are not measurements.

| # | criterion | A | B | **C** | kind |
|---|---|---|---|---|---|
| 1 | gate_jtag | PASS, 28 PASS + 2 WARN | PASS, 28 + 2 WARN | **PASS, 26 + 4 WARN** | measured |
| 1 | indep_jtag (clearance, union-find opens, edge, USB/SDRAM, vias, mask, census) | PASS | PASS | **PASS** | measured |
| 1 | new-copper edge minimum (rule 0.40) | 0.425 (new GND through via at (0.60, 18.75)) | 0.425 (new GND through via at (0.60, 18.60)) | **1.150** | measured |
| 1 | moved JP4-1 pad to the edge | 0.498 | 0.498 | 0.498 | measured |
| 2 | USB_D_P/N | hash 8e4660cf, P = N 12.1863 | same | same | measured |
| 2 | SDRAM nets (529 tracks / 112 vias) | 55 identical | 55 identical | 55 identical | measured |
| 3 | non-JTAG nets with new copper outside the row area | 0 | **1** (VU, 3.75 mm) | **0** | measured |
| 4 | unproven Altium API | none | none | none | proven by the read-back |
| 4 | new / removed through vias | 4 / 5 | 6 / 5 | **1 / 1** | measured |
| 5 | vias 2059 -> | 2086 (+27) | 2073 (+14) | **2070 (+11)** | measured |
| 5 | lasers / buried / through after | 1349 / 411 / 326 | 1330 / 415 / 328 | **1334 / 409 / 327** | measured |
| 5 | copper removed / added | 66 t + 17 v / 213 t + 44 v | 70 + 18 / 114 + 32 | **62 + 9 / 100 + 20** | measured |
| 6 | copper minimum gap to other nets (rule 0.09, aim 0.10) | 0.1068 | 0.1000 | 0.1014 | measured |
| 6 | hole-to-hole minimum, shared layer (rule 0.24) | 0.2508 | 0.2743 | **0.3803** | measured |
| 6 | mask web minimum / sliver < 0.10 / < 0.11 | 0.14 / 0 / 27 | 0.14 / 0 / 27 | 0.14 / 0 / 27 | measured |
| 7 | JTAG branch TCK / TMS / TDI / TDO, gate (mm) | **25.84** / 32.06 / 42.67 / 32.87 | 29.18 / 33.36 / 41.52 / 38.50 | 27.06 / 39.82 / 44.13 / 44.63 | measured |
| 7 | same, indep Dijkstra (mm) | 26.73 / 33.11 / 44.71 / 33.55 | 30.22 / 33.96 / 42.35 / 39.11 | 28.06 / 40.48 / 44.21 / 45.35 | measured |
| 7 | JTAG copper added (sum of the 4 nets, mm) | +128.6 | +134.9 | +147.2 | measured |
| - | bottom parts on the owner's no-PMOD target sites | 7 / 7 | 7 / 7 | **3 / 7** (JP3, JP4, R34 exact) | measured |
| - | off-45 / < 0.06 mm segments added | 35 / 66 | 3 / 5 | 45 / 1 (**1 / 0 after the octilinear round**, below) | measured |

**How the ranking falls out:**

1. All three pass every gate. C's two extra WARNs are explained under "Every WARN" below.
2. All three leave USB and SDRAM untouched.
3. A and C tie on criterion 3. B is out: it adds VU copper outside the row area.
4. C wins: one forced through via, net 0, against four and six.

Criteria 5 and 6 then confirm C. A beats C only on criterion 7 (TCK 25.8 against 27.1 mm). At these edge rates a
1.2 mm difference is electrically meaningless (see the verdict).

**No graft was made.** Plan C is used as gated, `moves: []`. `final/final_plan.json` is byte-identical to
`C/plan.json`. `final/base_moved.json` is byte-identical to `C/place/base_moved.json`. The final gate re-run
(`final/gates/final/`) passed on these files.

## Every WARN on C, and what it means

- **placement.** C11, C12, C13 and R35 are off the owner's target sites (table above). JP3, JP4 and R34 sit exactly on
  the no-PMOD sites. The placement is Components6-calibrated over 112 pads, worst 0.00012 mm.
- **via_in_smd_new.** The microvia-in-SMD-pad count goes 141 -> 138, with 3 new pairs:
  - an L5-Bottom laser 0.2 mm inside C11-2;
  - one 0.1 mm inside R34-7;
  - the kept SD-DAT3 L5-Bottom laser at (13.25, 19.45), which now overhangs R34-4 by 0.04 mm. It is the same net.

  The board already carries 141 such pads (73 on L5-Bottom). This is the released practice, not a new process.
- **body_check.** Findings go 15 -> 18. The three new ones are X2[11-20]'s body to C11-2, C12-2 and R35-2 at
  0.070 mm. A and B have the same three: the y 22.34 row is common to all plans and to no-PMOD. The Altium rule
  for X2 is 0.05.
- **silk, opening metric.** Findings go 19 -> 20. U7's pin-1 dot is 0.205 mm from the JP3-1 Bottom opening. A and B
  have the same finding.
  - The board's Silk To Solder Mask rule measures to exposed copper. On that metric the dot is 0.255 mm from JP3-1's
    1.30 mm Bottom land, against 0.254. The copper metric gives 0 new findings.
  - No-PMOD has the same geometry. Its NoPmodJtagFix header records 0.255, and its release DRC (`drc_x3_ko.drc`,
    2026-12-03) is 0.

## Measured facts the scripts depend on

**Pad stack.** Today the JP3/JP4 Pads6 records are FULL-STACK (mode byte 2):

| layer | pin 1 | pins 2-3 |
|---|---|---|
| L2, L3, L4 | 1.408 round | 1.524 round |
| L5 | 0 | 0 |

- No-PMOD's identical records (its Rev_3 board and backup `.jtag-pre-microvia`) became mode 1 under
  NoPmodJtagFix's writes:
  - Top 1.524 (pin 1 square);
  - Mid 1.408 round on pin 1, 1.524 round on pins 2-3;
  - Bottom 1.30 in the Top shape.
- PlaceJtag4 makes the same writes, and CheckRev4 expects that record.
- The task text said "others 1.524". Pin 1's inner land stays 1.408, as stored and as on no-PMOD. It is smaller
  copper, so every clearance the gate computed with 1.524 on all inner layers is conservative.
- In mode 1, L5 gets a real land where the full-stack table had 0:
  - JP4-3 (VCC3V3) gets the 4-spoke relief the gate modelled;
  - the other five pads get plane clearance.
- **Correction (review 2026-12-11, finding netlist-3).** The released Rev 2 G4 (L5) already flashed lands at the
  JP3 / JP4 sites (C1.408 on pin 1, C1.524 on pins 2-3, as on L2-L4), although the stored table read 0, so mode 1 did
  not give L5 a land where there was none. The mode change altered only the Bottom land (1.524 -> 1.30 mm; Rev 4's
  G1-G4 flash the same apertures as Rev 2's at the new sites).

**Title.** The title "ZULU A7 2.2" becomes "ZULU A7 2.7". Its box is x 37.61..51.657, y 3.68..5.16. Before any
neighbour comes within 0.254 mm, each edge can move:

| edge | room | nearest neighbour |
|---|---|---|
| west | 0.051 | C20 text |
| down | 0.140 | C19 text |
| east | 0.289 | C140-1 opening |
| up | 0.141 | U1 label |

SilkRev4 and CheckRev4 hold the box inside x 37.564..51.941, y 3.545..5.296. The gate assumed the box does not
change, since the digits are the same advance (guess). The scripts measure it.

**Fab facts** (`final/fab_predict.json`). These use fab_facts' own set logic on the models. On the current board the
logic reproduces `tools/fab_facts.json` (e7c1957d) on all 16 predicted facts.

| fact | before | after |
|---|---|---|
| via_total | 2059 | 2070 |
| physical_hdi_sites | 887 | 891 |
| stacked_L2_L5_sites | 53 | 53 (31 full) |
| different-net projected hole overlaps | 6 | 7 |
| via_in_pad entries | 141 | 138 |
| through_vias_in_smd_pads | [] | [] |

The new projected overlap is TCK (Top-L2 + L2-L3) against SD-CLK (L4-L5 + L5-Bottom) at (25.24, 12.30): 0.125 mm
apart, 0.025 overlap. It is in the same class as the 6 released rows (0.15 / 0.066 / 0.038 / 0.025 / 0.023 / 0.018)
and is separated by the L3-L4 core.

**Mating.** `final/mating/mating_rev4.py` runs mating_gate's `judge()` on the board dump with the seven movers moved.
Result: PASS, 0 fails, 0 warns. X3's card mouth is at the west edge, with 0 hits.

## Rejected

- **A.** +27 vias, 4 new through vias: three GND at (0.60, 18.75), (3.90, 22.40) and (7.61, 21.50), plus the forced TDI one, +2 buried. It keeps the exact
  no-PMOD bottom sites. It is the fallback, already gated: `final/gates/A/`.
- **B.** VU copper outside the row area. 6 new through vias, including TDO at (11.425, 5.025) and at
  (26.7, 1.825), and TMS at (15.95, 14.125). Its tightest gap is exactly 0.100: the new VU Bottom track at x 8.65 against the L3-1 pad.

## Fix round 2026-12-11

Two adversarial verifiers reviewed plan C and asked for three geometry fixes and five script fixes. The owner also
took the title out of this step: "ZULU A7" (Top) / "REV 2.7" (Bottom) comes later, with the J1 move and the board
shortening. This section supersedes the Title paragraph and the projected-overlap row above. Plan C as first gated
is kept as `final/final_plan_v1.json` (md5 `ae140a8b`); `final/fix_round.py` turns
it into `final/final_plan.json` (md5 `6a7741f2`). `final/fix_checks.py` measured both plans. (Since the octilinear
round below, fix_round.py writes this plan to `final/final_plan_v2.json`, and `final/final_plan.json` is the
octilinear plan.)

**Verdict.** The three fixes are small and all electrical or fab-yield improvements at no measurable cost: the TCK
microvia pair no longer projects onto the SD-CLK pair, the C11-1 decoupling return strap is fatter and shorter, and
the 38 deg acid trap on VU is gone. Every gate still passes with the same four WARNs as plan C.

**G1. TCK Top-L2 + L2-L3 pair moved 0.10 mm west.** At (25.175, 12.30) its 0.15 holes projected 0.025 mm onto the
SD-CLK L4-L5 + L5-Bottom pair at (25.30, 12.30). That is not a short (the L3-L4 core separates the spans), but it was a
seventh different-net projected overlap on a board whose release has six, and a drill-registration risk on a clock
net for nothing.

| measure | plan C | fix round |
|---|---|---|
| TCK pair centre | (25.175, 12.30) | (25.075, 12.30) |
| projected hole gap to SD-CLK (25.30, 12.30) | -0.025 | +0.075 |
| different-net projected hole overlaps (fab_predict) | 6 -> 7 | 6 -> 6, no new row |
| TCK Top approach | 45 deg + one off-45 leg | (24.825, 11.425) 45 deg -> (25.075, 11.675) 90 deg -> (25.075, 12.30) |
| TCK new copper, minimum gap to other nets | - | 0.1093 Top (via to an FT-VPHY track), 0.1211 L3 (to FPGA-TCK) |
| TCK JP3-1 branch / net length | 27.0598 / 88.16 mm | 27.1693 / 88.27 mm |

**G2. C11-1 GND strap 0.30 -> 0.50 mm.** The 0.30 x 0.68 diagonal (3.9999, 22.34)-(4.6499, 22.15) became a 0.50 mm
horizontal (3.9999, 22.15)-(4.5749, 22.15) into the GND through via at (4.65, 22.15). Its east end stops 0.075 inside
the via land, so the round cap ends at x 4.8249, the via land's own east edge. The gap to C11-2 (VCC3V3) is 0.125,
the same as the via's own gap; no GND copper comes nearer C11-2 than before. A 0.40 strap ending at the via centre
would have given exactly 0.100, which is the aim line, so I did not use it. Shorter, wider strap = lower loop
inductance for the 0.1 uF decoupler.

**G3. VU acute junction and the TMS sliver.** The new 0.40 VU branch left the released trunk end (9.325, 18.30) at
38.2 deg. The trunk (8.775, 13.7)-(9.325, 18.3) is released copper tilted 6.8 deg off vertical, so no octilinear branch
can meet it at 90 deg or more, and re-drawing the trunk would put VU copper outside the row area, which is the census
criterion that ranked C over B. The branch now leaves the trunk body at Q = (9.2975, 18.07) along the trunk's exact
perpendicular to R = (9.0675, 18.0975) (a 0.23 mm off-45 segment, 90.0 deg to both trunk directions), then
(8.15, 18.0975) -> (7.95, 18.2975) -> (7.95, 19.10) into U7-1. The 0.0559 mm TMS L4 stub (10.8, 20.775)-(10.85, 20.8)
was dropped: both its ends lie inside JP3-2's 1.524 L4 land, so the topology is unchanged.

| measure (added tracks) | plan C | fix round |
|---|---|---|
| junctions under 90 deg | 2 (38.182 at (9.325, 18.30); 0.000 artefact at (9.125, 18.10) inside the trunk) | 0 of 82 (VU T at Q 90.000) |
| tracks shorter than 0.06 mm | 1 (TMS L4 0.0559) | 0 |
| off-45 tracks (my count) | 47 | 45 |
| VU new copper minimum gap | 0.175 | 0.1775 (to the GND via at (8.575, 18.65)) |

**Counts.** Removed 62 tracks + 9 vias (unchanged); added 99 tracks (was 100) + 20 vias (unchanged); result 5728 tracks
(was 5729), 2070 vias, 902 pads. Lasers 1323 -> 1334 (Top-L2 361, L2-L3 319, L4-L5 320, L5-Bottom 334; buried 409,
through 327), all unchanged by the fix round.

**Gates** (`final/gates/final2/`, gate_jtag tag final2, PASS in 17.8 s; result_model md5 `728ece3e`):

- the same 4 WARNs as plan C: placement; via_in_smd_new (141 -> 138, 3 new, 1 partial: SD-DAT3); body_check
  15 -> 18 (X2 body to C11-2 / C12-2 / R35-2 at 0.070, 0 overlaps); silk opening 19 -> 20 (U7's Bottom pin-1 dot:
  0.205 to the JP3-1 mask opening in the gate's opening metric, 0.255 to the 1.30 land);
- widthcheck 0 of 99; judge drc_new 0, open 0, dup 23/0; prune 0 dead; route_conn 0 open; route_check (official and
  edge 0.40) 0; drc_sdram 34 -> 34, new 0;
- copper_margin min 0.1014 over 171 items (plan C 172); edge_new 0.498; hole_hole shared-layer min 0.3803;
- SDRAM 55 nets identical; USB hash 8e4660cf, P = N 12.1863;
- sliver 0 < 0.10, 27 < 0.11, 0 new (unchanged); planeweb L2 1441.79 -> 1440.57, L5 1414.94 -> 1414.57 mm2; relief 4;
- silk: title "ZULU A7 2.2" unchanged, box [37.61, 3.68, 51.6567, 5.16] before == after; all other silk rows
  identical to the plan C run.
- `final/indep_jtag.py` (final2/indep): PASS; clearance min 0.1014; one island per net; disjoint-span projected
  minimum now +0.0268 (the other TCK via at (26.725, 11.625) to N$LD1A, unchanged); mask min web 0.14.
- `final/fab_predict.py`: calibration OK on all 16 facts; prediction in APPLY.md section 5 (overlaps 6 -> 6).
- `final/mating/mating_rev4.py`: PASS, 0 fails, 0 warns (unchanged).

`gate_jtag.py` now accepts a spots title equal to the released one and then FAILs if the title text or box changes
(previous version kept as `gate_jtag_v1.py`); `final/spots.json` names "ZULU A7 2.2" (plan C's 2.7 spots file is
`C/spots.json`).

**Scripts.**

- **S1.** `tools/FabB4_Silk.pas` / `.PrjScr` deleted; the emitter no longer writes them. CheckRev4 now proves,
  read-only, exactly one free Top Overlay "ZULU A7 2.2" at (37.70, 3.77) (1.30 / 0.18) and no free "ZULU A7 2.7".
- **S2.** StackOk's parameter `Local` (a Delphi directive) is now `IsLocal` in PlaceJtag4 and CheckRev4.
- **S3.** PlaceJtag4's preconditions now also require JP3, JP4 and R34 designators SHOWN with comments hidden, and
  X3 at its Components6 origin (8.9000, 12.7000) rot 90 Top with 12 pads, designator shown, comment hidden; all of them
  run before the refusal block, which runs before the first write. The after-checks are unchanged.
- **S4.** `FabBCopper_Rev4Jtag.pas` regenerated (`5832241c`). `final/prove_scripts.py` proves its RT / RV / T / V
  tables equal the plan as multisets (62 / 9 / 99 / 20); every removal key selects exactly one object on base_moved and
  exactly one free object in an olefile parse of a scratch copy of the e7c1957d PcbDoc (5691 tracks, 2059 vias, origin
  0, 0); no added key exists in either; CheckRev4's AT / AV / RT / RV tables equal the plan and its 20 ViaCount sites
  equal the final2 result model (0 x 8, 1 x 4, 2 x 8).
- **S5.** API corpus scan with comments and strings stripped: every .member and every identifier a script does not
  declare occurs in the 190 proven scripts (Rev_4 FabB* except the five JTAG scripts, Rev_3 FabB3_* and
  FabBCopper_LD6, no-PMOD Rev_4 tools). 0 unproven members or identifiers in all four scripts; no `Local` identifier;
  the ENDS-WITH Rev_4 guards, refusal-before-write order, PlaceJtag4's DO NOT SAVE and CheckRev4's read-only status
  hold. A negative test (Local, an invented member and an invented routine planted in a copy) was caught.

| script | md5 before | md5 after |
|---|---|---|
| FabB4_JtagPlace.pas | afa6493f | e0b49bd0 |
| FabBCopper_Rev4Jtag.pas | b3ad339e | 5832241c |
| FabB4_Silk.pas | 0af8e90d | deleted |
| FabB4_Conn.pas | 295d06c6 | 2e070140 |
| FabB4_Check.pas | 7f0ede0c | b13e46ab |

The Altium order is now Place, Copper, Repour All, Conn, Check, Save, close (APPLY.md).

## Octilinear round 2026-12-11

The verifier found 45 of the 99 added tracks drawn at any angle (19 of them more than 10 deg off 0 / 45 / 90), against
the octilinear routing rule. They came from `C/simplify.py`'s any-angle shortcuts. Asked to fix it or to record a
waiver, I fixed it. This section supersedes the "off-45" row of the score table, the fix-round counts (99 tracks,
5728) and the fix-round md5s of `FabBCopper_Rev4Jtag.pas` and `FabB4_Check.pas`. The title is not touched.

**Verdict.** Every added track is now 0 / 45 / 90 deg except one 0.23 mm VU interface stub, which cannot be made
octilinear without an acute junction or changing released copper (below). The re-draw costs +1.3 mm of added copper
in total (188.18 -> 189.46 mm) and changes no via, no placement, no USB or SDRAM object, and no net outside the row
area. The tightest new clearance falls from 0.1093 to 0.1045 (rule 0.09, aim 0.10), and every gate passes with the
same four WARNs. Electrically this is neutral: JTAG at FT2232H speeds does not care about a few 45 deg corners, but
octilinear copper with no acute junction is what the fab's DFM and the house rule expect.

**Method.** `final/octi_round.py` (md5 `df83da73`) reads `final/final_plan_v2.json` (the fix-round plan, `6a7741f2`)
and `final/base_moved.json` (`273f5f2c`). It groups the added tracks into chains (same net and layer, joined end to
end) and re-draws every chain that holds an off-45 track with an octilinear A* router:

- 0.025 mm grid anchored on a fixed chain end; 8 directions; 45 and 90 deg turns only; every run >= 0.10 mm;
- exact distance field to all other-net copper (aim 0.10; SDRAM 0.10, SD-CLK 0.20), the board edge (0.40 + w/2) and
  the X3 keep-outs; non-JTAG nets stay inside the row area (x <= 17.5, y >= 15.0, the census box);
- a soft keep-away: a step within 0.50 mm (edge to edge) of USB_D_P / USB_D_N on its layer costs 3x per mm;
- chain ends on pads may land anywhere inside the pad; ends on vias or released copper are fixed, and every junction
  must stay >= 90 deg;
- each new chain is re-checked exactly (judge.gap) before it is accepted; any problem exits 1 and writes nothing.

It writes `final/final_plan.json` (md5 `136bf037`) and its report `final/octi_round.json` (md5 `e46ec690`). A second
run reproduced both byte for byte.

| net | layer | width | before (tracks / off-45 / mm) | after (tracks / mm) | new min gap to other nets |
|---|---|---|---|---|---|
| VCC3V3 C12-2 strap | Bottom | 0.20 | 1 / 1 / 0.960 | 1 / 0.625 | no other-net object in the check window |
| GND C12-1 strap | Bottom | 0.30 | 1 / 1 / 0.680 | 1 / 0.450 | 0.150 (C12-2) |
| SD-CMD | Bottom | 0.0762 | 1 / 1 / 1.856 | 2 / 1.752 | 0.1122 |
| VCC1V0 | Bottom | 0.40 | 5 / 4 / 7.204 | 5 / 7.093 | 0.1093 (JP3-3) |
| SD-DAT0 | Bottom | 0.0762 | 3 / 2 / 2.617 | 4 / 2.536 | 0.1119 |
| SD-DAT1 | L4 | 0.0762 | 2 / 1 / 4.809 | 3 / 4.263 | 0.1121 |
| SD-DAT2 | Bottom | 0.0762 | 3 / 1 / 2.691 | 3 / 2.497 | 0.1168 |
| TCK main | Top | 0.0762 | 10 / 3 / 18.610 | 11 / 18.778 | 0.1051 (FT-VPHY via) |
| TCK U2-16 tail | Top | 0.0762 | 3 / 1 / 0.917 | 2 / 0.860 | 0.1104 |
| TCK | L3 | 0.0762 | 4 / 2 / 5.816 | 4 / 5.691 | 0.1051 |
| TMS | Bottom | 0.0762 | 9 / 4 / 29.017 | 7 / 29.236 | 0.1119 |
| TMS | L4 | 0.0762 | 6 / 3 / 10.805 | 6 / 10.922 | 0.1051 |
| TDI | Top | 0.0762 | 7 / 6 / 34.167 | 9 / 35.759 | 0.1051 |
| TDI | L3 | 0.0762 | 1 / 1 / 1.858 | 2 / 2.011 | 0.2774 |
| TDO west | L4 | 0.0762 | 6 / 5 / 20.442 | 6 / 20.837 | 0.1045 (USB5V0 via) |
| TDO east | L4 | 0.0762 | 1 / 1 / 3.605 | 2 / 3.809 | 0.2488 |
| TDO | Bottom | 0.0762 | 22 / 7 / 20.698 | 22 / 20.924 | 0.1049 (X2-34) |

17 chains re-drawn, 0 problems. Added tracks 99 -> 104; off-45 (> 0.01 deg, and > 0.05 deg) 45 -> 1.

**USB keep-away.** The first octilinear draw ran TCK 2.09 mm within 0.50 mm of the HS pair (closest 0.337 mm to
USB_D_P's x = 24.80 run). With the soft keep-away it is 0.71 mm, less than the fix-round plan's 0.92 mm; the closest
edge-to-edge distance, 0.337 mm, is the same in all three because TCK must pass U2's west side there. Measured on the
same layer (Top, over the L2 GND plane); no USB copper changed (hash 8e4660cf, P = N 12.1863 mm).

**The one exception: the VU interface stub.** (9.2975, 18.07)-(9.0675, 18.0975), Bottom, 0.40 wide, 0.2316 mm,
6.818 deg off 45. It leaves the released VU trunk (8.775, 13.7)-(9.325, 18.3), which is itself drawn 6.8 deg off
vertical, along the trunk's exact perpendicular: a 90.0 deg T with no acute angle. `octi_round.json` "vu_probe"
measured every place an octilinear branch could join:

| join point | released directions (deg) | octilinear direction >= 90 deg from both | best octilinear junction |
|---|---|---|---|
| Q on the trunk (9.2975, 18.07) | 83.18 / 263.18 | none | 83.18 deg |
| trunk end (9.325, 18.30) | 63.43 / 263.18 | none | 83.18 deg (heading 180) |
| next bend (9.50, 18.65) | 67.38 / 243.43 | none | 71.57 deg (heading 315) |

A 135 deg exit from the trunk end would also hit the GND through via at (8.575, 18.65) (gap -0.0922). Re-drawing the
trunk to make it octilinear would change released VU copper outside the row area, which is the census criterion that
ranked C above B. So the stub stays and is recorded here as the one deviation (ACCEPTED 2026-12-11 by the engineering
review: the octilinear rule came from the planning brief, not from the owner, and a perpendicular T on an off-angle
released trunk has no acute pocket). The
octilinear alternative is (B): an octilinear branch meeting the trunk at 83.2 deg. That is an acute junction (an
acid-trap pocket, the defect G3 removed), so I recommend keeping the perpendicular stub.

**Measured on the new plan** (`final/fix_checks.py`): 87 junctions at added-track ends, 0 under 90 deg (the VU T at Q
90.000); tracks under 0.06 mm 0, minimum run 0.1000 mm; off-45 1 (the VU stub). The fix-round fixes hold: G1 TCK via
pair projected gap to SD-CLK +0.075 (the other TCK pair +0.0268 to N$LD1A: positive, so not an overlap row; same as the fix round), G2 strap to
C11-2 0.125, G3 VU minimum 0.1775. Projected-overlap rows 6, unchanged.

**Counts.** Removed 62 tracks + 9 vias (unchanged); added 104 tracks (was 99) + 20 vias (unchanged); result 5733
tracks, 2070 vias, 902 pads. Lasers 1323 -> 1334 (Top-L2 361, L2-L3 319, L4-L5 320, L5-Bottom 334; buried 409,
through 327), unchanged.

**Gates** (`final/gates/final3/`, gate_jtag tag final3, PASS, rc 0; result_model md5 `024ff3fc`):

- the same 4 WARNs: placement; via_in_smd_new (141 -> 138, 3 new, 1 partial: SD-DAT3 -0.04); body_check 15 -> 18
  (X2 body 0.070 to C11-2 / C12-2 / R35-2, 0 overlaps); silk opening 19 -> 20 (U7 dot 0.205 opening metric);
- widthcheck 0 of 104; judge drc_new 0, open 0, dup 23/0; prune 0 dead; route_conn 0; route_check official and
  edge 0.40: 0; drc_sdram 34 -> 34, new 0;
- copper_margin min 0.103 over 176 items, 0 below the 0.10 aim (fix round 0.1014 over 171); edge_new 0.498;
  hole_hole 0.3803 (7 disjoint-span pairs listed); through_over_smd 0; keep-outs 0 (nearest 0.288);
- SDRAM 55 nets identical; USB hash 8e4660cf, P = N 12.1863, L2 voids new 0;
- lasers 1323 -> 1334; planeweb L2 1441.79 -> 1440.57, L5 1414.94 -> 1414.57 mm2; relief 4 / 4; sliver 0 < 0.10,
  27 < 0.11, 0 new; title 'ZULU A7 2.2' unchanged;
- JTAG branches (gate): TCK 27.26, TMS 40.06, TDI 45.87, TDO 45.57 mm; net changes +24.32 / +34.92 / +45.34 /
  +45.57 mm. TCK stays under 30 mm.

**indep_jtag** (`final/gates/final3/indep/`): PASS. Tracks 5691 -> 5733, vias 2059 -> 2070; clearance min 0.1030
(JP3-1 pad to the VCC3V3 through via at (9.92, 21.38), a placement pair, unchanged) and 0.1045 for the new tracks;
one island per touched net; 0 hanging ends; new-copper edge 1.1501, moved pads 0.498; USB and SDRAM identical; mask
min web 0.14; Dijkstra TCK 28.33, TMS 40.88, TDI 46.05, TDO 46.29 mm, total +150.15 mm; non-JTAG nets changed
outside the row area 0.

**fab_predict** (`final/fab_predict.json`, md5 `c68e8722`): all 16 facts calibrate OK; the prediction is the same as
the fix round (via_total 2070, physical HDI sites 891, stacked 53 (31), via_in_pad 138 (70), projected overlaps 6 with
no new row). **mating_rev4:** PASS, 0 fails, 0 warns (`mating_rev4.json` unchanged, `d881d41b`).

**Scripts.** Regenerated with `final/emit_rev4_copper.py` (md5 `c8c7b6ac`) and `final/emit_rev4_scripts.py`
(`bb82b62f`), which now pin the new plan and gate final3; `final/prove_scripts.py` (`3a711a5c`) reads final3.
prove_scripts PASS (`final/prove_scripts.json`, md5 `3071afe1`): S4 copper tables RT 62 / RV 9 / T 104 / V 20 equal
the plan; CheckRev4 tables equal the plan, 20 via sites (0 x 8, 1 x 4, 2 x 8); a native olefile parse of a scratch
copy of the e7c1957d PcbDoc finds every removal key once, 0 misses; S5 0 unproven members or identifiers in all four
scripts (190-file corpus); FabB4_Silk gone. The PcbDoc is still `e7c1957d`.

| script | fix round | octilinear round |
|---|---|---|
| FabB4_JtagPlace.pas | e0b49bd0 | e0b49bd0 (unchanged) |
| FabBCopper_Rev4Jtag.pas | 5832241c | b48ed839 ("placed 20 vias and 104 tracks") |
| FabB4_Conn.pas | 2e070140 | 2e070140 (unchanged) |
| FabB4_Check.pas | b13e46ab | a6495b47 ("104 added tracks + 20 added vias present once") |

The PrjScr files are unchanged. The Altium order is unchanged (APPLY.md); the expected dialogs and the saved-board
counts there now say 104 tracks and 5733.
