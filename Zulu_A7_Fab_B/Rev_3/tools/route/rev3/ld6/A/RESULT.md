# Planner A: LD6 west of X1 (Fab B Rev 3), U2 kept

Verdict: gate_ld6 **A3 PASS, 24 of 24 checks PASS, 0 WARN, 0 FAIL** (same 24 checks as the harness null run).
Netlist unchanged (route_conn 0 open). The board, PcbDoc and every file outside this folder are untouched.

## Final files (A3)

| file | md5 |
|---|---|
| place3/base_moved.json (place_ld6.py output) | 776be15053855b78b6b1df56957c8df3 |
| twin_A3.json (twin plan, emit format, moves []) | c4e0d025b618f9da2351bb60df3e5e24 |
| spots_A3.json (LD6 label + cathode dot) | 320e8ef7dce0b2a84364e5f99d47f750 |
| spec_A3.json (placement spec) | 71ac22c566adbcbcd390c032f7702208 |
| design_A3.json (input to build_plan.py) | 6c2ee7136d5cb8660dfad0168acfa557 |
| place3/placement.json | 75b36d916bd2679838129f3bfeab6e96 |
| place3/comps_ld6.json | 9b4a44b84b87cf4f83ad69b2c7a01b73 |
| gate_run3/gate.json | b9b543a376c7f5631134b526320921bd |
| gate_run3/gate.txt | a7249e50bad2d41877e5d6350b8622e9 |
| base model: ../../fix2/model_saved_eco.json | 4fbc32e511e9fcb16f60b62488991d9f |

Commands (cwd Rev_3, PYTHONDONTWRITEBYTECODE=1):

    python -B tools/route/rev3/ld6/place_ld6.py tools/route/rev3/ld6/A/spec_A3.json tools/route/rev3/fix2/model_saved_eco.json tools/route/rev3/ld6/A/place3
    python -B tools/route/rev3/ld6/A/build_plan.py design_A3.json twin_A3.json        (cwd A/)
    python -B tools/route/rev3/ld6/gate_ld6.py A3 tools/route/rev3/ld6/A/place3/base_moved.json tools/route/rev3/ld6/A/twin_A3.json tools/route/rev3/ld6/A/gate_run3 --spots tools/route/rev3/ld6/A/spots_A3.json

build_plan.py copies every removal from the current board model exactly (one match each, asserted).
Drafts kept for the record, superseded: A1 (spec_A/twin_A/spots_A, gate_run1: PASS but LD6 pads 0.175 from USB_D_P),
A2 (0.10 north: gate_run2 FAIL body_check, X1 body to LD6-K pad 0.095 < 0.10). A3 = A2 shifted 0.03 west.
work/ holds the scratch plotter and router probes.

## Placement

| part | origin | rot | layer | pads |
|---|---|---|---|---|
| LD6 (LED0603) | (27.8700, 20.6500) | 0 | Top | K FT-RXTX-LED (28.6701, 20.6500), A NetLD6_A (27.0699, 20.6500), 0.90 x 0.90 |
| R136 (R0201) | (27.1200, 21.5000) | 0 | Top | 1 VCC3V3 (26.8200, 21.5000), 2 NetLD6_A (27.4200, 21.5000), 0.30 x 0.30 |

Was: LD6 (35.50, 19.97) rot 180, R136 (35.60, 19.10) rot 0. LD6 body [27.07, 20.25, 28.67, 21.05], R136 body
[26.82, 21.35, 27.42, 21.65]. LD6 sits in the band between the USB pair (south) and the USB5V0 Top slant (north),
west of the X1 body (x >= 29.245) and of MH1.

## Copper (twin_A3.json)

Removed (5 tracks, 6 vias): FT-RXTX-LED L3 (34.15,19.4)-(34.45,19.7) w0.0762; NetLD6_A Top (35.9,19.1)-(35.9,19.45) w0.1
and (35.9,19.45)-(35.9,20.05) w0.0762; VCC3V3 Top (35.3,19.1)-(35.575,19.175) w0.1 and (35.575,19.175)-(35.575,19.6)
w0.0762; vias FT-RXTX-LED (34.45,19.7) Top-L2 + L2-L3 0.30/0.15; VCC3V3 (35.575,19.6) Top-L2, L2-L3 0.30/0.15,
L3-L4 0.27/0.15, L4-L5 0.30/0.15. The other four released FT L3 segments from the kept U2-54 stack (31.75,19.1) to
(34.15,19.4) stay.

Added (20 tracks, 4 vias):
* FT-RXTX-LED L3 w0.0762: (34.15,19.4)-(35.95,19.4)-(36.13,19.58)-(36.9,19.58)-(36.98,19.5)-(37.6,19.5)-(37.85,19.75)-
  (37.85,19.95)-(37.41,20.39)-(34.73,20.39)-(34.2,20.92)-(34.07,21.05)-(32.55,21.05); buried L3-L4 0.27/0.15 at
  (32.55,21.05); L4 (32.55,21.05)-(31.83,21.8); buried L3-L4 0.27/0.15 at (31.83,21.8); L3 (31.83,21.8)-(31.21,22.42)-
  (29.1001,22.42)-(28.6701,21.99)-(28.6701,20.65); stacked microvias Top-L2 + L2-L3 0.30/0.15 in LD6-K at (28.6701,20.65).
* NetLD6_A Top w0.10: (27.42,21.5)-(27.42,20.95) (R136-2 into LD6-A).
* VCC3V3 Top w0.10: (25.7,20.575)-(26.625,21.5)-(26.82,21.5): R136-1 tapped from the existing C155 VCC3V3 via stack
  (Top-L2, L2-L3, L3-L4, L4-L5) at (25.7,20.575); no new VCC3V3 via.

Lengths (measured on gate_run3/result_model.json): FT-RXTX-LED 3.651 -> 19.068 mm (6 -> 22 tracks; added 15.841,
removed 0.424; L3 17.728, L4 1.040, Top 0.300); NetLD6_A 0.950 -> 0.550; VCC3V3 net 121.188 -> 121.981 (added 1.503,
removed 0.710).

Why the long FT detour: L3 is sealed between the U2-54 stack and the band west of X1 (CHAN19, CLK-12M-FT, N$BTN,
CHAN11 and CLK L3 lines; L4 sealed by the SD-DAT lines; Top by the USB pair). Router probes earlier in this stage
(work/probe*.py, measured): default via costs 8 new vias / 11.4 mm (through Bottom); cheaper-length margin-0 variant
8 vias / 9.6 mm; via-cost x20 4 vias / 17.96-18.31 mm. The hand-finished 4-via route was taken (fewest vias, no
Bottom copper, no through via).

## Via counts

| span | removed | added | net |
|---|---|---|---|
| laser Top-L2 | 2 | 1 | -1 |
| laser L2-L3 | 2 | 1 | -1 |
| laser L4-L5 | 1 | 0 | -1 |
| laser L5-Bot | 0 | 0 | 0 |
| buried L3-L4 | 1 | 2 | +1 |
| through | 0 | 0 | 0 |

Lasers 1337 -> 1334 (delta -3; Top-L2 363 -> 362, L2-L3 317 -> 316, L4-L5 320 -> 319, L5-Bot 337), buried 415 -> 416,
through 324 -> 324, total vias 2076 -> 2074.

## Gates (gate_run3/gate.txt)

| check | result |
|---|---|
| inputs | current 4fbc32e5, pcb 5482fda2, base_moved 776be150, twin c4e0d025 (5+6 removed, 20+4 added) |
| placement | LD6 (27.8700,20.6500) r0 TOP, R136 (27.1200,21.5000) r0 TOP; placement.json agrees |
| base_moved | only LD6-A, LD6-K, R136-1, R136-2 differ from CURRENT |
| route_check | official CLI, edge 0.30: 0 violations, 0 open |
| widthcheck | 0 width violations of 20 tracks (PWR_SWITCH 6, PWR_RAILS 10) |
| judge | DRC 31/31/31 (unmoved base, base_moved, result), new 0, fixed 0, emit problems 0, open 0, through-in-SMD 0, dup t/v 23/0 (current 23/0) |
| prune_stubs | 0 dead tracks, 0 dead vias, open 0 |
| route_conn | 0 open on 0 nets |
| route_check_0.40 | edge 0.40 + SDRAM-D rules: 0 violations, 0 open |
| drc_sdram | current 31, result 31, new 0, fixed 0 (no SDRAM net touched) |
| ownership | changes only on FT-RXTX-LED, NetLD6_A, VCC3V3 in 3 clusters, 0 problems |
| via_types | new: buried L3-L4 2, laser Top-L2 1, laser L2-L3 1 |
| edge_new | min 2.9419 mm to board edge (rule 0.40) |
| copper_margin | 28 moved/new items, min 0.1019 (rule 0.09, aim 0.10), 0 below rule, 0 below aim |
| hole_hole | min new hole gap on a shared layer 0.2829 (rule 0.24); 1 disjoint-span pair < 0.24: FT buried (31.83,21.80) L3-L4 vs GND laser (31.72,21.55) Top-L2, 0.1231 (no shared layer) |
| through_over_smd | 0 (current 0); tangent 10 (current 10), new tangent 0 |
| via_in_smd_new | microvia-in-pad pairs 151 -> 151: new FT Top-L2 in LD6-K (fully inside, 0 partial), gone the old FT one at (34.45,19.7) |
| usb | hash 5d6a7101e77d43830ff03f6fe53fffd4, P 14.7263 N 14.7263, min gap 0.1500; L2 voids within 0.10: 2 (current 2), new 0; new Top copper within 0.20: 0 |
| lasers | 1337 -> 1334 (mark_microvias --expect 1334) |
| planeweb | L2 main 1442.31 -> 1442.49 mm2, L5 main 1415.58 -> 1415.58 mm2; off-main objects not increased |
| body_check | findings 15 (current 15): new 0, gone 0 |
| comp_clearance | LD6 nearest R136 0.300, X1 0.5754, C155 0.7701, U2 1.2 (rule 0.254); R136 nearest LD6 0.300, C155 1.083, X1 1.8249 |
| sliver | webs < 0.10: 0 (current 0); < 0.11: 27 (current 27); new or changed < 0.11: 0; no merged openings |
| silk | copper findings 0 -> 0, opening 15 -> 15; dot K-nearest, lead 0.6401, worst 0.2600; label worst 0.2566, 0.7067 from LD6 body |

## Margins (measured)

New copper, tightest five (to other nets):
* 0.1019 FT L3 (37.41,20.39)-(34.73,20.39) to LED2 via (37.20,20.10) L2-L3
* 0.1097 FT L3 (37.60,19.50)-(37.85,19.75) to CHAN19 buried via (37.50,19.80)
* 0.1169 FT L3 (36.13,19.58)-(36.90,19.58) to UART_FT_RTS# via (36.65,19.275) L2-L3
* 0.1239 FT buried via (31.83,21.80) to CHAN11 L3 (31.725,21.275)-(32.425,21.975)
* 0.1269 FT L3 (34.07,21.05)-(32.55,21.05) to LED2 buried via (33.35,20.75)
* moved pads: R136-1 to USB5V0 Top slant 0.1270; LD6-K and LD6-A to USB_D_P 0.2750 (old LD6 position 0.6849 to USB_D_N); R136 pads to USB_D_P 1.4250; LD6-A to C155-1 (GND) 0.2000 copper.
* New vias to the USB pair: K stack (the only new via through L2) 0.8000 from the USB_D_P centreline, land edge 0.5750 from USB copper; buried vias 0.6705 / 1.6589 from the centreline (below L2).

Mask (sliver, 1:1 LD6 rule SolderMaskExpansion_LD6 = 0 kept; R136 0.05): LD6-A to C155-1 web 0.1201; R136-1/R136-2 to
LD6-A 0.2000; R136-1 to R136-2 0.2000; LD6-K to R136-2 0.6326, to X1-MH1 0.6337. No merged openings.

Silk: cathode dot (28.6701, 21.5600) outer radius 0.20, 0.2600 to LD6-K copper and opening (rule 0.254), next pads
R136-2 0.9001 and X1-MH1 0.9492, K-nearest lead 0.6401, own-body gap 0.31, not over any body. Label "LD6" at
(24.155, 20.875) rot 0, h 0.80, stroke 0.15, ink box [24.08, 20.80, 26.3633, 21.75]; worst 0.2566 to LD6-A copper and
opening; nearest parts LD6 0.2566, R136 0.3067, C155 0.40; 0.7067 from LD6 body (limit 1.00); not over any body.

Bodies: X1 body to LD6-K pad 0.125 (body_check --gap 0.60 on the result model); LD6 body to X1 body 0.575; R136 body to
LD6-A pad 0.250; C155 body to LD6-A pad 0.320; LD6 body to R136 body and to R136-2 pad 0.300.

## Risks

* FT-RXTX-LED grows from 3.65 to 19.07 mm and wraps east around CHAN19's buried via before coming back west. For an LED
  sink line this is electrically irrelevant (guess: the trace adds well under 1 ohm and a few pF); it runs as L3
  stripline beside CHAN19 / UART_FT_RTS# / LED2 / CHAN11 at 0.10-0.15 mm for short stretches, so a little UART-rate
  crosstalk into those lines is possible but small (guess, not simulated).
* LD6 pads are now 0.275 from USB_D_P over the LED's 0.9 mm length (was 0.685); a slight local, one-sided impedance
  perturbation of D_P (guess: negligible at 480 Mb/s for 0.9 mm; not simulated). The pair itself is unchanged.
* LD6-K carries a new stacked microvia-in-pad (Top-L2 + L2-L3); the board already has 151 such pairs, so no new fab
  process, but it must be filled and capped like the others.
* X1 body clearance is measured against the footprint's Mechanical outline (LD6-K pad 0.125, LD6 body 0.575); the real
  micro-B shell and its rear tabs are not modelled beyond that (guess).
* The label sits partly over the tented USB5V0 through via (25.875, 21.725) and its Top track; legal (no exposed
  copper) but the last character may print slightly ragged over the via (guess).
* R136-1 draws its few mA through C155's VCC3V3 via stack (shared with the U2 decoupling cap); negligible (guess).
* One disjoint-span hole pair at 0.1231 (FT buried L3-L4 at (31.83,21.80) vs GND laser Top-L2 at (31.72,21.55)); the
  holes share no layer, the gate lists it and passes.
