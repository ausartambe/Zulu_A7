# Fab B Rev 3: LD6 move, judge's decision (2026-12-10)

**Owner's request:** "LD6 only, keep U2."

**Winner: planner C** (`C/plan_twin.json`, md5 `39a5951b`). It is copied unchanged to `final/final_plan.json`. No graft.

**The change:**

- **LD6** (LED0603, Top, the UART RX/TX LED) moves from (35.50, 19.97) rot 180 to **(27.875, 20.525) rot 0**, west of
  X1's shell.
  - K (cathode, FT-RXTX-LED) is at (28.6751, 20.525). A (NetLD6_A) is at (27.0749, 20.525).
- **R136** (R0201, Top) moves from (35.60, 19.10) to **(27.30, 21.42) rot 0**, above LD6-A.
- **U2, the schematic and the netlist do not change.**
- **Copper:**
  - Removed: 5 tracks and 6 vias. Those are LD6/R136's old FT stub and the old VCC3V3 four-via stack at (35.575, 19.60).
  - Added: 24 tracks and 4 vias, all on the three nets FT-RXTX-LED, NetLD6_A and VCC3V3.
  - FT leaves U2's existing L3 escape at (34.15, 19.40) and runs on L3 around the U2-side LED2/UART vias. It drops
    through two buried L3-L4 vias to hop CHAN11 (L3; the nearest L4 neighbour is CHAN9 at 0.127), comes back up on L3, and enters LD6-K through a Top-L2 + L2-L3
    microvia stack in the K pad, fully inside it with a 0.30 mm margin.
  - R136-1 joins the VCC3V3 copper at (25.70, 20.575) on Top.
- **Silk:**
  - The free "LD6" label goes west of LD6-A, at (24.07, 20.92).
  - The cathode dot goes north of K, at (28.675, 21.475). Where it would ride with the part, it sits beside X1-MH1.

## Engineering verdict

**Physics.** C is the most manufacturable of the three routes, and its only weak point is electrically harmless.

**Why C over A.** C and A are the same topology: 4 vias, Top only, no through via, no side flip. C carries more
margin everywhere a fab or assembly house can hurt it:

- copper 0.127 mm against A's 0.102;
- drill-to-drill 0.372 mm against 0.283, and no disjoint-span plan-view hole pair against A's 0.123;
- silk-to-pad 0.346 mm against 0.256. A's 0.256 is 2 um over the 0.254 rule, which is a likely DRC flake on rounding.

**C's one trade-off.** C's LD6 pads sit **0.150 mm** from USB_D_P over about 1.8 mm. That equals the pair's own
0.15 mm gap. A has 0.275 mm.

- The aggressor is a current-limited LED line that toggles at UART activity rates. The victim is a 480 Mb/s pair
  whose ~0.5 ns edges span roughly 75 mm of FR-4.
- A 1.8 mm pad edge is a lumped capacitance of a few hundredths of a pF on D+ only. That is far below the FT2232H pin
  and ESD capacitance.
- The impedance blip and the P/N skew are invisible at that edge rate.
- This is a judgement, **not simulated**. If the owner wants USB-IF-style "0.5 mm keep-away", only B meets it (0.725).

**Why not B.** B costs 10 vias instead of 4. It puts three microvias in 0201 pads (VIPPO, via-in-pad 151 -> 154). It
also needs a Top-to-Bottom side flip of R136, an API never run on this board.

## Ranking (the task's order; every number below was measured by `gate_ld6.py` or `final/indep_check.py`)

| # | Criterion | A (`twin_A3`) | B (`column`) | **C (`plan_twin`)** |
|---|---|---|---|---|
| 1 | gate_ld6, all checks (edge 0.40 for new copper) | PASS | PASS | **PASS** |
| 1 | indep_check (own geometry, connectivity, mask, silk, bodies) | PASS | PASS | **PASS** |
| 2 | USB hash `5d6a7101`, P = N = 14.7263, new L2 voids within 0.10 | same, 0 | same, 0 | **same, 0** |
| 3 | only FT-RXTX-LED / NetLD6_A / VCC3V3 copper changed | yes | yes | **yes** |
| 4 | LD6 Top; X1 datasheet shell to LD6 pads / body | 0.150 / 0.603 | 0.220 / 0.670 | **0.197 / 0.623** |
| 4 | mated-plug overmold (y >= 26.1085, off-board) to the LD6 body | 5.059 | 4.609 | **5.184** |
| 5 | unproven API / new through via | none / 0 | **side flip** / 0 | **none / 0** |
| 6 | vias added (lasers 1337 ->) | 4 (1334) | 10 (1339) | **4 (1334)** |
| 6 | microvia-in-SMD pairs (151 ->) | 151 | 154 (3 in 0201 pads, 0.0 inside margin) | **151** (0.30 inside LD6-K) |
| 7 | min new-copper gap (rule 0.09, aim 0.10) | 0.1019 | 0.1219 | **0.1269** |
| 7 | min hole gap on a shared layer / disjoint-span pairs < 0.24 | 0.2829 / 1 (0.1231) | 0.2829 / 1 (0.1231) | **0.372 / 0** |
| 7 | mask web min (sliver rule 0.10) | 0.120 | 0.200 | **0.125** |
| 7 | silk label worst (rule 0.254) / to the LD6 body | 0.2566 / 0.7067 | 0.3550 / 0.8117 | **0.3190 / 0.7967** |
| 7 | cathode dot worst / lead of K over the next pad | 0.260 / 0.640 | 0.280 / 0.120 | **0.300 / 0.425** |
| 7 | X1 mech body (body_mech) to the LD6 pads | 0.1248 | 0.1948 | **0.1557** |
| 7 | LD6-R136 component clearance (rule 0.254) | 0.300 | 0.645 (LD6-X1) | **0.345** |
| 7 | LD6 pads to USB_D_P (edge to edge) | 0.275 | 0.725 | **0.150** |
| 8 | added track length (mm) | 17.895 | 16.404 | **18.524** |

Every plan has edge min 2.94 mm, body_check 15 -> 15 (0 new), sliver 0 < 0.10 and 27 < 0.11 (0 new), silk findings
0 -> 0 copper and 15 -> 15 opening, drc_sdram 31 -> 31 (0 new), judge drc_new 0, prune 0 dead, route_conn 0 open.

A and C tie on criteria 1-6. On criterion 7, C beats A on 7 of the 8 rows; A wins only the LD6-pad gap to USB_D_P.
B drops out at criterion 5 and again at 6.

## The final files and their re-gate (measured)

| file | md5 |
|---|---|
| `final/final_plan.json` (twin, `moves []`; copy of C) | `39a5951b6a7e2bc8abbeceff0bbd8428` |
| `final/base_moved.json` (place_ld6.py on spec, CURRENT = `fix2/model_saved_eco.json`) | `f86cc90edd899aaf90c8a292ab406a17` (= C) |
| `final/spec.json` (C's numbers plus a comment) | `581030624c52d5368d5eb3b6571fe005` |
| `final/spots.json` (copy of C) | `4177eec3feecb312782312523cd390d7` |
| `final/placement.json` | `d931932e22cc7fa5420231a9a9b8c7b7` |
| `final/comps_ld6.json` | `9b4a44b84b87cf4f83ad69b2c7a01b73` (= C) |

- **gate_ld6** on the final files: `final/gates/final/gate.txt` PASS, 24 of 24 checks.
- **indep_check:** PASS. Composed model: pads 902, tracks 5677 -> 5696, vias 2076 -> 2074.
- **Mating gate.** `final/mating/mating_ld6.py` runs the release mating gate's own `judge()` on the board dump (KiCad
  reader, read-only) with LD6/R136 moved. Result: PASS, 0 fails, 0 warns, X1 0 hits. The current board also gives 0/0.
- **fab_facts via-site arithmetic** uses fab_facts' own set logic on the models. It is calibrated: the current model
  reproduces fab_facts.json's 53 / 30 / 300 / 115 / 127 / 308. Result:
  - stacked L2-L5 sites 53 -> 52;
  - physical HDI sites 901 -> 902;
  - via_stacks 300 / 115 / 127 / 308 -> 299 / 114 / 126 / 308.

## Measured versus guessed

**Measured** (model and file level):

- every number in the table above;
- the gate and indep results;
- the mating judge on the moved dump;
- the via and drill arithmetic;
- the generated scripts' read-back against `final_plan.json` / `placement.json`;
- the PcbDoc md5 `5482fda2` and mark_microvias `--verify` = 1337 on it.

**Guessed (not measured):**

- Altium DRC = 0 with the 32 rules. This is a prediction from the model gates (drc_sdram new 0, route_check 0).
- That Altium rotates the owned cathode dot with LD6 to (29.65, 20.55). This is standard Altium behaviour. FabB3_Fix1's
  translation of the dot is proven on this board, but a 180-degree rotation of an owned arc has not been run here.
  PlaceLD6L checks it and says DO NOT SAVE otherwise.
- Altium's BoundingRectangle for the moved label. SilkLD6 / CheckLD6 accept left/bottom within 0.10 and right/top
  within 0.30 of the planned ink box.
- The USB SI impact of the LD6 pad at 0.150 mm. This is an engineering estimate, not simulated.
- The first number in RebuildConnLD6's log ("removed n ...").
