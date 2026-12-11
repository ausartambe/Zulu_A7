# Fab B Rev 3 -- LD6 move, planner C (free, minimal change) -- RESULT

Request: "LD6 only, keep U2". LD6 (UART RX/TX activity LED) goes to the west side of X1, R136 goes with it. U2 and the
schematic/netlist do not change. Gate: `gate_ld6.py C4` = **PASS, 24 of 24 checks**. Altium was not opened. No file outside
`C/` was written, and there are no git writes.

## Verdict

- **LD6:** rot 0 (K east) at (27.875, 20.525), in the free band between the USB pair and USB5V0, west of the X1 shell.
- **R136:** rot 0 above the LED at (27.3, 21.42). It is fed on Top from the existing VCC3V3 Top..L5 stack at (25.7, 20.575)
  that already ties C155-2, so R136 needs no new via.
- **FT-RXTX-LED:** keeps its U2-54 microvia source and its first four L3 tracks. It runs on L3 around the east end of
  CHAN19 and crosses the CHAN11 "cup" on L4, through two buried L3-L4 vias. It drops into LD6-K through a Top-L2 + L2-L3
  microvia stack in the pad.
- **Cost:** 4 new vias (none through) against 6 removed, so the board has 2 fewer vias in total. The laser count goes
  down by 3 and the buried count up by 1.
- **USB pair:** its geometry is untouched, nothing new sits on L2 near it, and the LED pads are 0.150 from D+. That is
  the same distance D- is from D+.

Physical reasoning: the pair separates U2 (south) from the new site (north), so Top cannot carry the signal. L3 at the
source is fenced by CHAN19 and VCC1V8, and L3 at the target is fenced by N$BTN / CHAN22 / CHAN11 / MH1. Those two L3
regions only meet through L4. A region graph gives the minimum (below), and the board's own A* router confirms it.

## Placement (measured, place_ld6.py)

| part | origin | rot | layer | pads |
|---|---|---|---|---|
| LD6 | (27.8750, 20.5250) | 0 (K east) | TOP | K FT-RXTX-LED (28.6751, 20.5250) 0.90x0.90; A NetLD6_A (27.0749, 20.5250) 0.90x0.90 |
| R136 | (27.3000, 21.4200) | 0 | TOP | 1 VCC3V3 (27.0000, 21.4200) 0.30x0.30; 2 NetLD6_A (27.6000, 21.4200) 0.30x0.30 |

The previous placement was LD6 (35.50, 19.97) rot 180 and R136 (35.60, 19.10) rot 0.

Silk (spots.json):

- **"LD6" label:** (24.07, 20.92), rot 0, h 0.80, stroke 0.15. Ink box (23.995, 20.845)-(26.278, 21.795).
- **Cathode dot:** explicit override at (28.675, 21.475), north of LD6-K. The riding dot would land at (29.65, 20.55),
  next to the X1-MH1 opening.

## Candidates explored (numeric, before routing)

1. **LD6 rot 180 (K west), riding dot.** 44 of 1258 grid positions pass copper, body and dot (scan_ld6.py). However,
   scan_label.py found **0** legal "LD6" label anchors at (27.6, 21.1), (27.85, 21.0) and (27.3, 21.15): the dot and the
   label compete for the only free side. R136 also has no VCC3V3 source without a 4-stack near the pair. Rejected.
2. **LD6 rot 0, riding dot.** 63 positions pass copper and body, but the riding dot fails in all of them: X1-MH1 becomes
   nearest for x >= 27.55, and the lead is < 0.05 for x <= 27.5. A dot override is needed. With the override, 88 label
   anchors pass, 52 of them with LD6 as the nearest part.
3. **P1 variants: LD6 rot 0 low, R136 above, west label** (cand.py):

   | LD6 | R136 | min copper | CC slack | X1-body / K-pad slack | mask web | label nearest |
   |---|---|---|---|---|---|---|
   | (27.90, 20.50) | (27.10, 21.40) | 0.125 | 0.096 | 0.0565 | 0.15 | LD6 0.3496 vs R136 0.3497, a tie: rejected |
   | (27.95, 20.50) | (27.15, 21.40) | 0.125 | 0.096 | 0.0323 | 0.20 | tie: rejected |
   | (27.875, 20.50) | (27.10, 21.42) | 0.125 | 0.116 | 0.0728 | 0.125 | LD6 0.3466 vs R136 0.3717 |

4. **LD6 y trade (x 27.875):**

   | LD6 y | pads to USB_D_P | X1 body to K pad | dot at y 21.45 |
   |---|---|---|---|
   | 20.500 | 0.125 | 0.1728 | ok |
   | 20.525 | 0.150 | 0.1557 | ok |
   | 20.550 | 0.175 | 0.1411 | fails (slack -0.004) |

   y 20.525 was chosen.
5. **R136 x (y 21.42):** the R136 label distance is 0.4217 at x 27.15, 0.5217 at 27.25, 0.5717 at 27.3 and 0.6217 at
   27.35. CC slack is 0.091 throughout. x 27.3 was chosen; LD6 is then clearly the label's nearest part.

### Routing exploration (FT-RXTX-LED)

- **Region graph at the chosen site:** with a through via allowed, the minimum is 3 via objects (buried, buried,
  through). Without through vias it is **4 via objects** (buried L3->L4 at the CHAN19 north side, buried L4->L3 inside
  the CHAN11 cup, and a Top-L2 + L2-L3 stack).
- **Router at (28.0, 20.6):**
  - default costs: 8 vias, 11.31 mm;
  - via cost x8 with through vias allowed: still 8 vias;
  - stack_top + buried only: 8 vias, about 12 mm;
  - window margin 11, via cost x8: **4 vias, 18.253 mm**.
- That 4-via path was re-drawn by hand with 45-degree geometry. The two buried vias moved to (32.45, 21.35) and
  (31.9, 21.9), which keeps the plan-view hole gap to the GND Top-L2 at (31.72, 21.55) at 0.2436 or more (it was 0.1915
  in gate run C1).

### Gate iterations (all PASS)

| run | change | min new-copper gap | notes |
|---|---|---|---|
| C1 | LD6 y 20.50, R136 (27.15, 21.42), dot (28.675, 21.45) | 0.125 | 1 disjoint-span hole pair 0.1915 listed |
| C2 | LD6 y 20.525, buried pair moved, dot y 21.475 | 0.1269 | 0 disjoint pairs |
| C3 | R136 VCC3V3 track 0.20 -> 0.10 | 0.1269 | equal 0201 thermal entry on both pads |
| **C4** | R136 x 27.30, NetLD6_A jog | **0.1269** | final |

## Plan (twin, final_plan format, moves [])

**Removed** (exact board objects):

- FT-RXTX-LED L3 w0.0762 (34.15, 19.4)-(34.45, 19.7);
- NetLD6_A Top w0.1 (35.9, 19.1)-(35.9, 19.45) and w0.0762 (35.9, 19.45)-(35.9, 20.05);
- VCC3V3 Top w0.1 (35.3, 19.1)-(35.575, 19.175) and w0.0762 (35.575, 19.175)-(35.575, 19.6);
- vias: FT-RXTX-LED (34.45, 19.7) Top-L2 + L2-L3; VCC3V3 (35.575, 19.6) Top-L2, L2-L3, L3-L4 (0.27), L4-L5.

**Kept:**

- the U2-54 source stack at (31.75, 19.1);
- the FT L3 tracks (31.75, 19.1)-(32.05, 19.8)-(32.4, 19.8)-(33.6, 19.4)-(34.15, 19.4);
- the VCC3V3 4-stack at (34.0, 19.7).

**Added:**

- **FT-RXTX-LED L3 w0.0762:** (34.15, 19.4) - (35.9, 19.4) - (36.1, 19.6) - (36.9, 19.6) - (37.05, 19.45) -
  (37.65, 19.45) - (37.9, 19.7) - (37.9, 20.0) - (37.45, 20.45) - (36.45, 20.45) - (36.36, 20.36) - (34.79, 20.36) -
  (34.05, 21.1) - (32.7, 21.1) - (32.45, 21.35);
- **buried L3-L4 0.27/0.15 at (32.45, 21.35);**
- **L4 w0.0762:** (32.45, 21.35) - (31.9, 21.9);
- **buried L3-L4 0.27/0.15 at (31.9, 21.9);**
- **L3 w0.0762:** (31.9, 21.9) - (31.38, 22.42) - (29.1, 22.42) - (29.0, 22.32) - (29.0, 20.85) - (28.6751, 20.525);
- **Top-L2 + L2-L3 0.30/0.15 at (28.6751, 20.525)**, inside LD6-K;
- **NetLD6_A Top w0.10:** (27.6, 21.42) - (27.6, 21.075) - (27.4, 20.875), ending inside LD6-A;
- **VCC3V3 Top w0.10:** (25.7, 20.575) [existing VCC3V3 stack] - (26.545, 21.42) - (27.0, 21.42).

## Counts (measured)

- **Tracks:** 5 removed (FT 1 / NetLD6_A 2 / VCC3V3 2), 24 added (FT 20 = 19 L3 + 1 L4, NetLD6_A 2, VCC3V3 2).
- **Vias removed (6):**
  - FT-RXTX-LED: Top-L2 and L2-L3 at (34.45, 19.7);
  - VCC3V3 at (35.575, 19.6): Top-L2, L2-L3, buried L3-L4 and L4-L5.
- **Vias added (4):** 2 buried L3-L4, and 1 Top-L2 + 1 L2-L3 (stacked in the pad). **Through vias added: 0.**
- **By type, before -> after:**
  - lasers 1337 -> 1334 (delta -3): Top-L2 363 -> 362, L2-L3 317 -> 316, L4-L5 320 -> 319, L5-Bot 337 -> 337;
  - buried 415 -> 416;
  - through 324 -> 324;
  - all vias 2076 -> 2074.
- **Net lengths:**
  - FT-RXTX-LED 3.651 -> 19.473 mm (Top 0.300, L3 18.395, L4 0.778);
  - NetLD6_A 0.950 -> 0.628 mm;
  - VCC3V3 hook-up: 0.710 removed, 1.650 added.
- **Microvia-in-SMD pairs:** 151 -> 151 (the old in-pad via at the old LD6-K is gone, the new one is fully inside the
  new LD6-K).

## Gates (gate_ld6.py C4, all PASS)

| check | measured result |
|---|---|
| inputs | current 4fbc32e5, pcb 5482fda2, base_moved f86cc90e, twin 39a5951b |
| placement | placement.json agrees |
| base_moved | only LD6-A/K and R136-1/2 differ |
| route_check (official, edge 0.30) | 0 violations, 0 open |
| widthcheck | 0 violations of 24 tracks |
| judge | DRC 31 -> 31, new 0, emit problems 0, open 0, through-in-SMD 0 |
| prune_stubs | 0 dead tracks, 0 dead vias; open 0; result == judge |
| route_conn | 0 open |
| route_check_0.40 (SDRAM-D rules) | 0 violations |
| drc_sdram | current 31, result 31, new 0 |
| ownership | 5+6 removed, 24+4 added on FT-RXTX-LED / NetLD6_A / VCC3V3 only, 3 clusters, 0 problems |
| via_types | buried L3-L4 2, laser Top-L2 1, laser L2-L3 1 |
| edge_new | min 2.9419 (rule 0.40) |
| copper_margin | min 0.1269 (rule 0.09, aim 0.10), 0 below aim |
| hole_hole | min 0.372 on a shared layer (rule 0.24); 0 disjoint-span pairs < 0.24 |
| through_over_smd | 0 (tangent 10 = current) |
| via_in_smd_new | 1 new, fully inside |
| usb | hash 5d6a7101e77d43830ff03f6fe53fffd4, P = N = 14.7263, min gap 0.150; new L2 voids within 0.10: 0; new Top copper within 0.20: 0 |
| lasers | 1337 -> 1334 (`mark_microvias --expect 1334`) |
| planeweb | L2 main 1442.31 -> 1442.49 mm2; L5 1415.58 -> 1415.58 mm2; off-main objects not increased |
| body_check | 15 -> 15, new 0 |
| comp_clearance | LD6 / R136 0.345 (rule 0.254) |
| sliver | webs < 0.10: 0; new or changed < 0.11: 0 |
| silk | copper 0 -> 0, opening 15 -> 15 findings; dot K nearest, lead 0.425; label worst 0.319 |

## Margins (measured)

- **Tightest new copper:**
  - 0.1269: buried via (31.9, 21.9) to CHAN9 L4;
  - 0.1338: L3 to LED2 L3;
  - 0.1354: L3 (y 20.36) to the X1-MH2 land;
  - 0.1369: L3 to the UART_FT_RTS# via (36.65, 19.275);
  - 0.1469: L3 to the CHAN11 via (29.35, 22.1);
  - 0.1473: L3 to the VCC3V3 via (34.0, 19.7);
  - 0.150: LD6-K and LD6-A to USB_D_P;
  - new Top tracks >= 0.2786 (VCC3V3 to USB5V0);
  - R136-1 to USB5V0 0.2403; R136-2 to USB5V0 0.3557.
- **K stack land** to USB pair copper in plan view: 0.450.
- **Mask webs:**
  - LD6-A / C155-1 0.1251 (LD6 1:1, `SolderMaskExpansion_LD6` = 0 kept);
  - R136-1 / R136-2 0.200;
  - R136 / LD6-A 0.245;
  - LD6-K / R136-2 0.4907; LD6-K / X1-MH1 0.6483.
- **Silk:**
  - dot to LD6-K copper and opening 0.300 (rule 0.254); LD6-K is nearest with a 0.425 lead (R136-2 0.725, X1-MH1 0.9326);
    the dot does not overlap the LED's own body: 0.35 from its edge;
  - label worst 0.319 to the C8 text (rule 0.254), 0.7967 from the LD6 body (limit 1.00);
  - label nearest parts: LD6 0.3466, C155 0.445, R136 0.5717.
- **Bodies:**
  - Component Clearance: LD6-R136 0.345, LD6-X1 0.5892, LD6-C155 0.7751, R136-C155 1.1167 (rule 0.254);
  - X1 body to LD6-K pad 0.1557 (min 0.10, cand.py with the gate's body_check model);
  - R136 body to LD6-A pad 0.295.

## Risks

- **FT-RXTX-LED net 3.65 -> 19.47 mm, 16 mm of it on L3.** This is the price of 4 vias with no through via. The net is a
  slow, static-most-of-the-time LED drive, so it is not an SI concern. It does now run 0.134 to 0.16 from LED2, CHAN19
  and the UART_FT_RTS# via over a few mm. Crosstalk is expected to be negligible (guess, not simulated).
- **The cathode dot is an explicit override** at (28.675, 21.475), not the riding position. The apply stage must move the
  dot primitive there.
- **The "LD6" label** must be placed as the free text at (24.07, 20.92) rot 0. It sits upper-left of the LED, the only
  legal side. LD6 is the nearest part, 0.098 ahead of C155.
- **LD6 pads sit 0.150 from USB_D_P** (edge to edge, equal to the pair gap) over about 0.9 mm. There is no L2 void change.
  The impedance or mode-conversion effect is judged negligible at FS/HS edge rates (guess).
- **X1 body to LD6-K pad is 0.1557**, which depends on the X1 3D body box being true to the shell (guess).
- **2 more buried L3-L4 vias.** The type already exists (415 -> 416); this is not a new drill class.
- **One more microvia-in-pad (filled)**, in LD6-K. The board already has 151.
