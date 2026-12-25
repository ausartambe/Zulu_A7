# HDI optimization study: a Zulu-style through-via pass on Asar (2026-12-09)

Question (owner, 2026-12-09): can Asar Feather get an HDI optimization like the one on
`Zulu_Altium_VS_Code_HDI_Optimized`?

**Verdict: no. Do not run it.** Under Asar's own rules only **9 of 895** HDI via sites on Rev 2 (6 of 906 on Rev 1) can
take an in-place through via. That removes 18 of 1368 lasers and 2 of 315 buried vias, and **no via span goes away**,
so the 2+N+2 build, its process steps and (as far as any evidence shows) PCBWay's price stay the same. Every one of the
9 would cut new holes in the L2 GND and L5 VCC3V3 planes, 4 of them merging with a neighbour's, and the change would
force a full re-release of the verified 2026-12-06 board.

This was a read-only study. Both boards are unchanged: Rev 2 MD5 `e9c20db0...`, Rev 1 MD5 `296763a9...`. The scripts
and outputs are in `tools/route/hdi_screen/` (see its README).

## What the Zulu pass was

Source: `../../Zulu_Altium_VS_Code_HDI_Optimized/HDI_OPTIMIZATION_NOTES.md`.

- It swapped 13 of 701 HDI transition sites in place for 0.20 / 0.35 mm through vias. No part moved and no net, width,
  layer or outline changed; L2 and L5 were repoured.
- Via objects went 1787 -> 1768 and laser records 1038 -> 1013. All six spans and their six round-hole drill files survived (the seventh drill file, the X1 slots, came later). The
  notes say the board "remains an HDI board".
- The script that chose the 13 sites is lost (not in any tools folder or in git). `zulu_method/rule_fit.py` rebuilds
  it and, run on the plan's own input, reproduces `through_conversion_plan.json` exactly: the same 13 sites in the same
  order and all eight rejection counts (`zulu_method/rule_fit_track.txt`).
- Its method, used unchanged here:
  - a site is every non-through via with the same net and XY (rounded to 0.0001 mm); its weight is the number of via
    objects there;
  - one through via is tested in place at the site XY (no offsets), against the board as saved with the site's own
    vias removed; the first failing test is the reason;
  - staggered stacks (same net, different XY) are separate sites.

## The screen on Asar

`tools/route/hdi_screen/screen.py` applies that method with Asar's values, read from the Rev 2 PcbDoc's Rules6:

| Test | Asar value |
|---|---|
| Through via (RoutingVias) | 0.20 mm hole, 0.35 mm land |
| Hole to hole (HoleToHoleClearance, any net) | 0.24 mm (9.4488 mil) |
| Copper clearance | 0.0762 mm (Clearance, 3 mil); 0.10 mm SDRAM_DATA/ADDR/CTRL on L3/L4 (Clearance_SDRAM_INNER); 0.20 mm SDRAM-CLK |
| NPTH / X1-X2 holes | 0.25 mm (Clearance_NPTH_Track) |
| No through via in or touching an SMD pad (NO-PLUG, `docs/thru_via_noplug.md`) | land >= 0.0762 mm from any SMD pad; hole edge >= 0.10 mm from its mask opening; land outside other-net openings (as `vip_tight.py`) |
| Release gates (`tools/route/x3_rot/gates_x3.py`) | edge 0.40 mm; mounting holes 2.50 mm; X3 Bottom keep-out fills; ANALOG 0.30 mm |

The L2/L5 pours are not obstacles, because they repour, but each new plane hole and its web to the neighbouring holes
is measured and flagged.

The screen passes all 107 (Rev 2) and 109 (Rev 1) existing through vias, so it is not over-strict. An independent
re-screen with its own reader and geometry (`check/myscreen.py`) agrees on every site: the same 9 pass, with 0
disagreements on any test (`check/rev2_check.txt`).

## Results

| | Rev 2 | Rev 1 |
|---|---|---|
| HDI sites | 895 | 906 |
| Pass | **9** | **6** |
| Via objects removed | 20 (18 lasers, 2 buried) | 12 lasers |
| Through vias added | 9 | 6 |
| Spans removed | **none** | **none** |

Rev 2 census (Top-Bottom / Top-L2 / L2-L3 / L3-L4 / L4-L5 / L5-Bottom):

- before: 107 / 398 / 327 / 315 / 307 / 336, total 1790;
- after: 116 / 393 / 322 / 313 / 303 / 332, total 1779.
- Laser-on-laser interfaces 536 -> 527; laser-on-buried 252 -> 250. The 509 via-in-pad lasers all stay.

Rev 1: 109 / 400 / 329 / 316 / 311 / 340 = 1805 -> 115 / 397 / 326 / 316 / 308 / 337 = 1799.

### Why so few pass

First failing test on Rev 2 (886 rejected):

| Reason | Sites |
|---|---:|
| via spacing (464 break the 0.24 mm hole rule; 8 only the land rule) | 472 |
| a laser in a Top SMD pad (NO-PLUG) | 251 |
| a laser in a Bottom SMD pad (NO-PLUG) | 114 |
| Top / L4 / L3 / Bottom track | 29 / 9 / 5 / 2 |
| X3 keep-out | 4 |

- A 0.20 mm through drill needs 0.39 mm centre to centre from a 0.10 mm laser and 0.415 mm from a 0.15 mm laser or
  buried hole under the 0.24 mm hole rule. Asar's stacks are packed tighter: at the 464 hole-rule failures the blocking
  hole is a median 0.376 mm away (10th-90th percentile 0.166-0.407 mm). 137 sites have a same-net (staggered) partner
  inside the hole rule.
- Even the five stacks that already run Top to Bottom fail the hole rule (0.2203-0.2320 mm against 0.24): GND
  (10.575, 16.5), PUDC_B (24.225, 13.45), FPGA-TMS (24.85, 16.0), GNDADC (27.925, 18.925), FLASH-D03 (29.975, 16.975).
  Four of them also have a laser in a pad.
- A through via cannot sit between U1's balls: the 0.354 mm interstitial distance is less than 0.175 + 0.125 + 0.0762.
  All 102 buried sites under U1 fail.

### The 9 Rev 2 sites

| # | Net | XY (mm) | Spans removed | Flags |
|---|---|---|---|---|
| 1 | BTN | (29.825, 5.975) | Top-L2, L2-L3, L3-L4 | new L5 hole; D14 (Top) over the enlarged L2 hole, SD-DAT0 (L4) over the new L5 hole |
| 2 | VCC1V0 | (7.575, 8.700) | L4-L5, L5-Bot | new L2 hole; L5 web 0.032 mm (holes merge) |
| 3 | SD-CMD | (37.645, 12.620) | L3-L4, L4-L5, L5-Bot | inside U3's centre gap (0.103 mm to ball H7); L2 web 0.026 mm to the A0 laser (merges); FLASH-D02 (L4) over the enlarged L5 hole |
| 4 | VBATT | (13.050, 18.900) | Top-L2, L2-L3 | new L5 hole overlapping a GND through via's hole |
| 5 | VCC1V8 | (15.375, 20.050) | L4-L5, L5-Bot | new L2 hole |
| 6 | N$LD0R | (43.300, 5.450) | Top-L2, L2-L3 | new L5 hole |
| 7 | VCC1V0 | (21.350, 11.275) | L4-L5, L5-Bot | U1 depopulated ring (0.176 mm to ball K17); new L2 hole overlapping the UART_FT_TXD laser's; SD-DAT0 (Bottom) over the enlarged L5 hole |
| 8 | BTN | (40.550, 8.375) | Top-L2, L2-L3 (0.10 mm lasers) | new L5 hole |
| 9 | A5 | (39.075, 9.200) | Top-L2, L2-L3 | SDRAM address, 0.52 mm land gap to U3-J2 (0.89 mm centre to centre); A4 (Top) over the enlarged L2 hole; adds a ~1.3 mm stub from L3 to Bottom |

None is a GND or VCC3V3 site, so each puts a new 0.70 mm hole (0.35 land + 2 x 0.175 Clearance_Plane_ThruVia) in one
plane and enlarges the existing 0.40-0.45 mm laser hole in the other. The screen counts about 1.26 mm of other-net
track newly over holes: SDRAM A4 0.31 and D14 0.16, SD-DAT0 0.36 + 0.08, FLASH-D02 0.34 (re-checked by the review).

### Sensitivities

The `--h2h-diff 0.25`, `--sdram track` and `--relaxed` outputs are `tools/route/hdi_screen/rev?_*.txt`; the Q5 and X3-grow
runs are `check/rev2_q5.txt` and `check/rev2_ko005.txt` (commands in the folder README).

- PCBWay's 0.25 mm different-net hole rule: 9 (Rev 1: 6).
- SDRAM clearance applied only to the existing track's net: 9.
- PCBWay's Q5 hole limits (through to blind 0.2032, mechanical different-net 0.25, same-net 0.20): still 9.
- X3 keep-out with only the gate's 0.05 mm grow, not 3 mil around the fill: 10. FLASH-D00 (42.25, 9.325) then passes;
  it misses the stricter reading by 0.0012 mm.
- Relaxed upper bound (resin-plugged via-in-pad allowed, edge, mounting and ANALOG gates dropped): 63 sites. Even then
  370 / 309 / 297 / 275 / 301 vias remain in the five HDI spans.

**Can a whole span be removed this way? No.** Sites that fail the hole or land spacing rule alone leave at least
185 / 167 / 178 / 158 / 179 vias in the Top-L2 / L2-L3 / L3-L4 / L4-L5 / L5-Bottom spans on Rev 2 (162 / 129 / 138 /
111 / 128 with PCBWay's Q5 hole limits), before any pad, track or gate test. Removing a span needs a re-route.

## Value

**Price.** HDI price follows the build: lamination cycles, laser drill and copper-fill steps, the buried drill, plug
and cap. It does not follow the hole count.
- The project's itemised JLCPCB quote for a Zulu-size 6-layer board (2026-09-29) shows an HDI structure fee of
  $66.92 for one step and $167.30 for two, and no priced line that scales with via count (the buried-via and
  lamination lines were "Manual Quote") (`../../Zulu_Altium_VS_Code/docs/hdi_fab_facts.md:37-40`).
- PCBWay's online quote prices only 1+N+1; 2+N+2 cannot be priced online (same file, line 55).
- Sierra Circuits says laser-drilled vias add little cost ("One laser drill costs the same as 10,000 laser drills")
  and ties HDI cost to the number of sequential laminations
  (https://www.protoexpress.com/blog/hdi-considerations-manufacturability-cost/).
- Zulu's JLCPCB comparison image (`jlcpcb_hdi_optimized_cost_vs_regular.png`) shows two orders still in JLCPCB's file
  review, which is where HDI charges are added; the HDI-optimized one was about 27% lower. That gap cannot be put down
  to 13 vias, and what caused it is not recorded.
- So: no evidence the 9 conversions would change PCBWay's price; any effect would be marginal. PCBWay has not yet
  priced the three Q10 builds of the FAB NOTES (`tools/package_fabrication_release.py:989`, commit f42a2af; open item
  in `docs/release_2026-12-06.md:569`), so this stays unconfirmed.

**Reliability.** At most two microvias stack on each side of this stack-up, which is within the usual "no more than
two" practice. The real IPC concern is lasers stacked on filled buried vias: 252 interfaces at 188 sites, 75 of those sites
in the U1 box. IPC-2226 recommends staggering rather than stacking on filled vias (relayed by ZVEI, 2021; the standard
itself was not read). The through-via pass reaches 2 of those 252 interfaces.

**Electrical.** Through-via stubs do not matter here: about 1.3 mm from L3 to Bottom, a quarter-wave resonance near
28 GHz and about 0.3-0.4 pF. USB has no vias. Plane holes do matter: the SDRAM SI was signed off with ideal reference
planes and no plane-gap crossings (`docs/sdram_si.md:206`), and three of the 9 sites put SDRAM or SD tracks over new or
enlarged holes.

**Re-release.** Any copper change means a repour, DRC, fab outputs, every release gate (fab_facts, vip, mounting, X3
mating, body, leak scans), both PCBWay packages and new via counts in the FAB NOTES. The Rev 2 release is still
PROVISIONAL pending PCBWay's confirmation of Q1-Q10 (`docs/release_2026-12-06.md:569`), so a re-issue may come anyway; the decisive arguments are the plane damage and the lack of any
price or reliability gain.

## What would move cost or reliability

1. **PCBWay's Q10 prices** for (a) the build as drawn, (b) as if no microvia were stacked and (c) one-step 1+N+1 with
   L2-L5 core vias. They are the only data that can justify an HDI layout change.
2. **1+N+1** (Q10 c) is the only option that removes a laser cycle and the inner copper fill. Only 366 of the 691 inner
   sites fit in place (82 of 199 in the U1 field; commit f42a2af), so it is a Rev 3 re-layout, not an optimization.
3. **Staggering** lasers off the filled buried vias is the industry fix for the reliability concern, but the
   2026-12-01 study (commit f42a2af) found no cost gain and 45 stacks with no legal position. Worth doing only
   selectively, in a future re-route.
4. **Test what is already built.** The Zulu HDI boards received in 2026-12 use the same stacked-on-buried
   construction: a bring-up, a boundary-scan continuity test or a cross-section of a spare is the cheapest reliability
   evidence. Alternatively ask PCBWay for IPC-TM-650 2.6.27 reflow-simulation coupons. Keep assembly to two reflows
   with no U1 rework.

The biggest PCBWay price terms on this board, 3/3 mil tracks and the small holes, are forced by U1's 0.5 mm ball pitch,
not by the via layout.

## Review corrections

An independent review re-ran the census and the screen and re-checked 9 selected and 13 rejected sites by hand. It
confirmed the headline numbers. It corrected:

- via-spacing detail counted independently of loop order: 464 hole-rule failures and 8 land-only (the first-hit counts
  were 456 / 16); 137 sites with a same-net via inside the hole rule (not 125);
- full-column hole gaps 0.2203-0.2320 mm (not 0.220-0.235);
- enlarged laser holes 0.40-0.45 mm (not 0.45-0.53);
- the "cannot be converted by any rule waiver" wording: under PCBWay's Q5 hole limits the spacing floor drops (figures
  above), but those sites still fail other tests, so the result stays at 9.

These corrections are in this record. `screen.py` itself still prints the first-hit breakdown; `check/spacing.py`
gives the order-independent one.

A second review of this record (2026-12-10) re-ran every figure and corrected citations and wording only: the Q10
reference, the hole-pitch sentence, two site flags, the price sources and the saved variant outputs.
