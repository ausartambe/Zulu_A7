# Asar Rev 4 on four layers: routing capacity against demand (cut lines, no router)

Folder `Rev_5_fourlayer/four_layer/capacity/`, 2026-12-26. Input: `../rev4_model.json` (the released board, md5 4a2e0821), read only.
Nothing under `Rev_4` was written. Scripts: `capacity.py` (cut lines, regions, heat map) and `escape.py` (U1 escape max-flow).

## Verdict

- **A4 (Top / GND / VCC3V3 / Bottom, two signal layers): no.** The spine from U1 through U3 (x = 21 to 35 mm) does
  not have the copper. On the most favourable model (no vias at all, 3 mil everywhere), the worst cut x = 32 mm still
  needs 86 % of every free gap on Top and Bottom, or 96 % once Rev 4's own detour is added. With the plane-tie and signal
  vias a 4-layer board needs (variant V2), 6 of 72 cuts are over capacity on paper by up to 22 tracks, before any
  detour. Routing that cut at the utilisation Rev 4 really ran at would take 168 tracks of capacity; A4 offers 47 to 72.
  The physical reason is simple. At x = 32, Rev 4 carries 84 crossings, 48 of them on L3 and L4. A4 has to put those
  crossings onto Top and Bottom, and those two layers are already blocked by the BGA lands, the 0402/0201 rows and the
  kept outer copper.
- **C4 (Top / GND / L3 signal / Bottom, VCC3V3 routed): fits on paper, but outside anything this placement has shown it
  can route.** No cut overflows. With vias and Rev 4's detour, the worst full cut (x = 30) needs 0.61 utilisation; Rev 4
  peaked at 0.455. The U1-to-U3 corridor window (x = 30, y 6-17) needs 0.99 against Rev 4's 0.53 there. A capacity
  check cannot prove or refute C4. The router is the referee, and it has to win at 1.34 times the highest cut utilisation
  Rev 4 ever ran at. Separately from capacity, C4's stack has a physical flaw (see "Beyond capacity").
- **Conventional 4-layer with through vias only: no.** With the board's smallest through via (0.20/0.35) in the pads,
  26 of 75 U1 balls cannot escape on Bottom (`escape.py`). An interstitial through via would need a land of 0.305 mm or
  less, which is smaller than 0.35. And every through via blocks both signal layers, so this stack has strictly less
  capacity than A4, which already fails.
- **The U1 escape is not the wall for A4 or C4.** On the lattice max-flow both escape every ring-2/3 ball (with one
  exception, below). The wall for A4 is downstream, in the cuts across the U1-U3 band.

## Method (short)

| Step | What | Where |
|---|---|---|
| Demand | MST over each net's islands. GND is a plane in every case; VCC3V3 is a plane in R4 and A4 and a net in C4. A4/C4 use the harness start (`run4l.strip` logic copied): 122 nets stripped, the 50 outer-only nets keep their copper as obstacles. Weight = (w + c)/0.1662: default 1.0, SDRAM 0.1+0.10 = 1.20, power at the router's outer widths. VCC3V3 in C4 at 0.0762 (optimistic). | `capacity.py: edges()` |
| Cuts | Vertical every 1 mm in x (50 cuts), horizontal every 1 mm in y (22 cuts). | `CUTS` |
| Capacity | Free length per layer after removing every obstacle whose clearance-grown outline touches a band of +-0.25 mm around the line, so a 0.5 mm BGA row always counts. Obstacles: pads; NPTH 2.5 mm (0.25 mm to track inner, r 2.5 mm fastener keep-out outer); 0.30 mm edge keep-out and r 2.54 corners; the 13 X3 Bottom keep-out fills (`AsarX3Keepout_MX1.pas`). Each gap g holds floor((g + 0.09)/0.1662) tracks. | `free_gaps()`, `tracks_in()` |
| Via variants | V0 no vias; V1 = V0 + plane ties at Rev 4's sites mapped to the 4-layer layers (A4 GND from Bottom: Bottom only; C4: Bottom + L3); V2 = V1 + Rev 4's signal via columns mapped (A4: Top + Bottom stack; C4: by span). R4 uses its own vias. | `vias_for()` |
| Reference | Rev 4's real crossings per layer (every track segment that crosses the line). | `real_crossings()` |
| Escape | Max-flow on the CPG236 lattice per layer: vacant site 3 tracks, interstitial 2, gap between two lands 0 at 0.09 mm and 1 at 3 mil. | `escape.py` |

## Calibration on Rev 4 (the margin a real board needs)

| Measure | Value | Source |
|---|---|---|
| Real crossings above the modelled bare capacity, any cut, any layer | 0 of 288 (72 cuts x 4 layers) | `capacity.py`, check run |
| Detour, real crossings / MST crossings (signal nets, cuts with 10 or more) | 1.108 total, 1.085 median | `results.json` |
| Highest full-cut utilisation, weighted crossings / capacity with its vias | 0.455 (x = 32: 96.5 / 212); then x = 30 0.405, x = 23 0.385, x = 35 0.381, x = 21 0.373; 90th percentile 0.343 | `results.json` |
| Window utilisation: U1-U3 corridor / U1 north edge | 0.53 / 0.61 | `results.json` regional |
| 3 mm local cells: 90th / 97th / 99th percentile | 0.67 / 0.95 / 1.18 (31 of 1166 cells above 1) | `heat_cells` |
| U1 escape layers | 62 balls leave on Top (26 of them ring 2/3 through 3 mil necks), 26 on L3, 27 on L4; 163 Top-track-to-foreign-U1-pad gaps below 0.09 mm (minimum 0.0818) | inline check, recorded here |

**Margin.** Rev 4 closed with full-cut demand times detour of 0.455 or less of capacity, about 0.6 in the densest
windows, and it still needed a long staged routing effort; its wall was inside the U1 field, not on the cuts. So the
envelope this placement has demonstrated is **0.45 per full cut and 0.6 per window**. A cut that fits at 0.9 or 1.0 on
paper fails in practice: via lands, 45-degree detours, bus ordering and pin-1-to-pin-1 topology eat the rest. Holden's
density method carries the same idea as a layout-efficiency factor, the share of nominal capacity a design can actually
use ([Happy's Tech Talk #26](https://iconnect007.com/article/139960/happys-tech-talk-26-balancing-the-density-equation/139957/pcb)).
The article's typical values are in a table I could not read, so the board's own 0.455 is the number used here.

## Binding cuts (band 0.25 mm, clearance 0.09 mm)

Tracks are default-track equivalents. "Need at R4" = demand x 1.108 / 0.455.

| Cut | Rev 4 crossings T/L3/L4/B | R4 util. | A4 demand | A4 cap V0 / V2 (T+B) | A4 q V0 / V2 | A4 need at R4 | C4 demand | C4 cap V0 / V2 (T+L3+B) | C4 q V0 / V2 | C4 need at R4 |
|---|---|---|---|---|---|---|---|---|---|---|
| x 21 (U1 west) | 17/21/10/11 | 0.37 | 51.4 | 77 / 34 (14+20) | 0.67 / **1.51** | 125 | 56.4 | 188 / 114 | 0.30 / 0.49 | 137 |
| x 23 (U1) | 24/18/14/12 | 0.39 | 65.8 | 122 / 62 | 0.54 / **1.06** | 160 | 71.8 | 233 / 133 | 0.31 / 0.54 | 175 |
| x 24 (U1) | 24/19/13/10 | 0.34 | 62.9 | 121 / 61 | 0.52 / **1.03** | 153 | 66.9 | 232 / 137 | 0.29 / 0.49 | 163 |
| x 30 (U1-U3) | 22/28/24/9 | 0.41 | 75.4 | 101 / 67 | 0.75 / **1.13** | 184 | 76.4 | 212 / 139 (39+67+33) | 0.36 / 0.55 | 186 |
| x 31 (U1-U3) | 22/29/25/9 | 0.32 | 73.2 | 107 / 76 | 0.68 / 0.96 | 178 | 75.2 | 218 / 170 | 0.34 / 0.44 | 183 |
| x 32 (U3 west) | 23/25/23/13 | 0.46 | 69.0 | 72 / 47 (24+23) | 0.96 / **1.47** | 168 | 72.0 | 183 / 134 (28+78+28) | 0.39 / 0.54 | 175 |
| x 34 (U3) | 19/23/19/10 | 0.31 | 63.0 | 70 / 55 | 0.90 / **1.14** | 153 | 68.0 | 181 / 155 | 0.38 / 0.44 | 165 |
| x 35 (U3) | 19/21/18/10 | 0.38 | 58.1 | 82 / 59 | 0.71 / 0.98 | 141 | 60.1 | 193 / 140 | 0.31 / 0.43 | 146 |

- A4 V2 overflow on paper (demand minus capacity): x 32 **+22.0**, x 21 **+17.4**, x 30 +8.4, x 34 +8.0, x 23 +3.8,
  x 24 +1.9 tracks. With detour, 8 cuts are above 1; 30 cuts are beyond Rev 4's envelope, short by up to 121 tracks.
- C4: 0 cuts above 1 in any variant. Beyond Rev 4's envelope: V0 0 cuts, V1 1, V2 9 (x 30 short 47, x 23 42, x 32 41,
  x 24 26, x 21 23 tracks).
- Horizontal cuts never bind: worst A4 0.57 and C4 0.23 (y 16, V2). Traffic runs along the board, through the spine.

## Regional checks (windowed cuts, demand spread over each connection's span)

| Region (cut, window) | Rev 4 util. | A4 q V0 / V2 | C4 q V0 / V2 |
|---|---|---|---|
| U1-U3 corridor (x 30, y 6-17) | 0.53 | 1.14 / **2.03** | 0.51 / **0.89** (x 1.108 = 0.99) |
| U1-U3 corridor (x 31, y 6-17) | 0.36 | 1.05 / 1.31 | 0.49 / 0.60 |
| U1 north edge (y 17, x 19-30) | 0.61 | 0.68 / **1.46** | 0.29 / 0.66 |
| U1 south edge (y 6, x 19-30) | 0.13 | 0.14 / 0.20 | 0.09 / 0.13 |
| U1-U2 corridor (x 19, y 3-16) | 0.12 | 0.26 / 0.31 | 0.12 / 0.14 |
| X2 south strip band (y 2 / 3, x 3-48) | 0.06 / 0.06 | 0.09 / 0.11, 0.10 / 0.11 | 0.06 / 0.08, 0.06 / 0.07 |
| X2 north strip band (y 20 / 21, x 3-48) | 0.07 / 0.07 | 0.06 / 0.08, 0.11 / 0.12 | 0.04 / 0.04, 0.07 / 0.07 |
| U3-X3 (x 39, y 4-19) | 0.08 | 0.20 / 0.26 | 0.11 / 0.13 |
| X1-U2 (x 6 / 8, y 2-21) | 0.12 / 0.20 | 0.13 / 0.16, 0.16 / 0.24 | 0.08 / 0.09, 0.10 / 0.13 |

The X2 headers, the U1-U2 corridor, the USB end and the microSD end are not a problem on either stack. The hot zone is
the north half of U1 and the strip from U1's north-east corner to U3 (heat map).

## Heat map

`heat_demand_capacity.png`: on a 1 mm grid, each cell shows the worse of its two cut directions, over a 3 mm window
along the cut. Grey = no channel (under 3 tracks of capacity).

| | Cells | Above 1 | Above 1.5 | 97th percentile |
|---|---|---|---|---|
| Rev 4 (real crossings) | 1166 | 31 | 5 | 0.95 |
| A4 V2 | 1095 | 246 | 162 | 3.55 |
| C4 V2 | 1165 | 88 | 38 | 1.61 |

At cell level the model is stricter than reality inside U1, where Rev 4 uses 3 mil necks; that is why Rev 4 itself
shows 31 cells above 1. Compared with Rev 4, C4 has about 3 times the area above 1 and about 8 times the area above
1.5. A4 is saturated over the whole U1-U3 band.

`cuts_v.png` / `cuts_h.png`: demand, capacity and Rev 4's crossings per cut.

## U1 escape (max-flow, `escape.py`, `escape.json`)

| Stack, layer | Escapes / demand at 0.09 mm | At 3 mil |
|---|---|---|
| A4 Bottom, rings 2+3 + core feeds, Rev 4's 13 under-U1 capacitors in place | 74 / 75 (1 ring-2 ball short) | 75 / 75 |
| A4 Bottom, capacitors moved | 75 / 75 | 75 / 75 |
| A4 Top, rings 1+2 offered | 34 / 70 (ring 1 only) | 70 / 70 (as Rev 4) |
| C4 Top ring 1 / L3 ring 2 / Bottom ring 3 + core feeds (capacitors in place) | 38/38, 40/40, 48/48 | same |
| Non-HDI, through via-in-pad 0.20/0.35 on every netted ring-2/3 ball, GND/VCC3V3 ties | 49 / 75 (24 ring 3, 2 ring 2 short) | 49 / 75 |
| Calibration, Rev 4's real lands: L3 / L4 | 24/24, 20/20 | - |

Core power is fed from the empty moat as 3 lanes of VCC1V0 plus 1 of VCC1V8, plus 3 of VCC3V3 in C4. Assuming the
core balls merge in the moat for free is optimistic.

## Sensitivity (worst cut)

| Run | R4 max util. | A4 V0 / V2 q, x detour | C4 V0 / V2 q, x detour |
|---|---|---|---|
| Main: band 0.25, clearance 0.09 | 0.455 | 1.06 / 1.68 | 0.44 / 0.61 |
| Band 0.10 (`results_band010.json`) | 0.394 | 1.02 / 1.29 | 0.43 / 0.50 |
| Clearance 3 mil everywhere (`results_clr3mil.json`) | 0.416 | 0.96 / 1.47 | 0.41 / 0.55 |

A4 stays at or above about 2x Rev 4's envelope in every run. C4 stays between 1.0x and 1.35x of it.

## Why a board that fits on paper can still fail (adversarial list)

Things that make the real 4-layer worse than this model:

1. Power at outer widths: VCC1V0 0.15 mm, VU/USB5V0/VBATT 0.2 mm, against Rev 4's 0.5 to 1.1 mm inner copper. VCC3V3 in
   C4 is a 0.0762 track; at 0.3 mm the binding cuts rise by 2 % (x 30) to 12 % (x 21).
2. V2 assumes Rev 4's 403 layer changes. Two or three signal layers need more, and in A4 every change is a stacked
   Top>Bottom column that blocks both routing layers. V2 also gives A4 only Rev 4's via-in-pad columns, while A4 needs
   a Bottom land on all 69 ring-2/3 balls unless ring 2 uses 3 mil Top necks.
3. MST demand with a single global detour factor understates bus topology. The SDRAM must keep U1-to-U3 order and the
   DQ series resistors (R119-R134) sit in the corridor.
4. GND ties from Bottom pads in C4 pass through L3; only Rev 4's sites are modelled.

Things that would make it better: 3 mil clearance in the field (measured above, +9 %), moving the 13 under-U1
capacitors, FPGA pin swaps, and re-routing the 50 kept nets. None of them moves A4 near 0.45.

## Beyond capacity (engineering judgment, not measured here)

In the brief's 1+2+1 build, the buried L2>L3 via goes through the core, so the core sits between L2 and L3. In C4 that
puts L3 and Bottom one thin 1080 prepreg apart (about 0.07 mm) and about 1 mm of core away from the only plane (L2).
Bottom has no adjacent plane, and L3 and Bottom are broadside-coupled signal layers. The SDRAM, USB and clock nets on
them would have uncontrolled impedance, high crosstalk and no clean return path. VCC3V3 also loses its plane: the FPGA
I/O banks, the SDRAM, the flash and the FT2232H would be fed through tracks. A4 keeps every signal layer next to a plane
(Bottom next to the VCC3V3 plane), which is why A4 is the electrically sound 4-layer stack, and A4 is the one that runs
out of copper.

## Measured against assumed

- **Measured from the files:** every demand, capacity, crossing, utilisation and escape number above (scripts named).
  Rev 4 uses 3 mil necks in U1 (163 gaps below 0.09 mm, minimum 0.0818).
- **Assumed:** the 0.25 mm band and the 1 mm cut spacing; the floor() packing; the via mapping (V1/V2); the moat-fed
  core power lanes; VCC3V3 width 0.0762 in C4; Rev 4's 0.455 / 0.6 as the achievable envelope (demonstrated, not a
  proven maximum); the C4 stack physics paragraph follows from the brief's via structure, not from a field solver.

## Files

| File | Content |
|---|---|
| `capacity.py` | cut-line demand and capacity, regions, heat map (`CAP_BAND`, `CAP_CLR`, `CAP_TAG` env) |
| `escape.py` | U1 escape max-flow per stack and layer, Rev 4 calibration |
| `cuts.csv`, `cuts_band010.csv`, `cuts_clr3mil.csv` | every cut: demand, per-layer capacity per variant, Rev 4 crossings |
| `results.json`, `results_band010.json`, `results_clr3mil.json` | summaries, worst cuts, regional windows, heat-cell statistics |
| `escape.json` | escape results |
| `heat_demand_capacity.png`, `cuts_v.png`, `cuts_h.png` | pictures |
| `run_main.log` | console output of the main run |
