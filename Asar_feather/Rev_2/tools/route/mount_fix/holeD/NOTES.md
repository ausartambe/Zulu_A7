# Hole D (48.26, 20.32) -- Level 1 fastener keepout, Asar Feather Rev 2 (board 9909beed)

Written as a read-only design: nothing in Altium, no PcbDoc/SchDoc/PcbLib/PrjPcb touched. Coordinates are
board-relative mm, y up (the router model frame of `../model_base.json`). **Status: APPLIED to Rev 2 on
2026-12-02** through the merged four-hole delta in `../` (board 9909beed -> d341acbe, saved 14:59:41; U4 moved
0.55 mm west and C11 to (48.60, 17.00), see `../README.md` and `docs/mounting_holes.md`). The hardware rule in
`docs/mounting_holes.md` (round hardware only, no hex of any material: a hex corner bears on U4) supersedes the
fastener advice below.

## Verdict

Level 1 is met on both sides. Nothing lies inside r 2.50 of the hole centre on Top or Bottom: no copper, masked or
bare, and no body at nominal or maximum tolerance. Everything new on Top is at 2.60 or more. The U4 corner is 2.685
nominal and 2.615 at the maximum body, so a 5.0 mm head still clears it after the worst-case screw play (~0.06 mm)
and hole-position error (0.05-0.075 mm). Netlist unchanged, laser and through-via counts unchanged, route_check
0 violations / 0 opens, every gate PASS (`gates.txt`).

| Side | Before: nearest copper / body nominal / body max | After |
|---|---|---|
| Top | 2.1825 (C11 GND dog-bone track) / 2.4187 (U4) / 2.3531 (U4); 7 objects inside 2.50 | 2.8151 (U4-8, opening 2.749) / 2.6849 (U4) / 2.6154 (U4); 0 inside |
| Bottom | 2.6202 (X3-G3 GND, opening 2.571) / 2.5400 (X2 housing) / 2.5400 | unchanged |

Full r 2.9 listing: `keepout.txt`.

## What moved

| Ref | From (x, y, rot, side) | To | Why |
|---|---|---|---|
| U4 W25Q128JVPIQ WSON-8 6x5 | (44.30, 15.60, 0, Top) | (43.75, 15.60, 0, Top), 0.55 W | its NE body corner sat at 2.42 (2.35 at max tolerance) |
| C11 100 nF 0402, U4 VCC bypass | (48.95, 17.505, 180, Top) | (48.60, 17.00, 180, Top), 0.35 W 0.505 S | C11-2 (VCC3V3) bare at 2.365, its GND dog-bone at 2.18 |

- No rotation and no flip, so `comps.json` is unchanged and there is no `comps_after.json`.
- C11 stays TANGENTIAL: its long axis is along x, and C11 sits 6 deg off due south of the hole. The radial sites
  (48.00 / 48.40, 16.30, 90) were not used.
- U4's pin-1 dot and outline are component-owned. They move with U4: dot (40.975, 18.275) -> (40.425, 18.275), same
  offset to pad 1. See `silk.json`.
- U4 and C11 designators are hidden (NAMEON/COMMENTON FALSE), so no text moves.

## Copper delta (`plan.json`, emit_copper format; every removal matches exactly one model_base object at 0.002)

Removed: 16 tracks, 5 vias. Added: 11 tracks, 5 vias. Lasers 3 out / 3 in; through vias 2 out / 2 in.

| Net | Change | Reason |
|---|---|---|
| VCC3V3 | U4-8 -> C11-2 0.40 Top track re-laid, 1.150 -> 1.441 mm | follows both pads |
| GND | C11-1 dog-bone 0.40 + Top-L2 laser (49.60, 18.35) -> 0.75 mm south to (49.25, 16.25) | the old dog-bone pointed at the hole (2.18 / 2.23) |
| GND | X3-G3 feed: through via (46.275, 16.75) -> (45.75, 16.72); Bottom 0.20 stub re-laid at 45 deg | left in place it would sit 0.09 from the moved U4-7 (FLASH-D03) copper and 0.04 from its mask opening. An unplugged through via that close to a data pad can wick solder. New site: 0.175 to the EP, 0.247 to U4-7 |
| FLASH-D02 | through via (40.695, 14.75) -> (40.335, 14.331), on the old L4 line (the L4 track becomes its own sub-segment); 45 deg Top stub into U4-3 | the old via would be inside the moved U4-3, a through via in a pad |
| FPGA-CCLK west | Top-L2 + L2-L3 laser pair (42.15, 13.325) -> (41.85, 13.225); Top approach straightened | the old land would be 0.025 from the moved EP. The old jog ran 0.082 from U4-4 (GND); now 0.182 |
| FPGA-CCLK east | run under the EP drops from y 13.375 to 13.25 (EP gap 0.087 -> 0.212); climb to U4-6 moves from x 46.075 to 45.75 (EP/U4-5 channel centre: 0.31 copper, 0.26 to the openings, each side) | the moved U4-5 would cover x 46.075 |

The 4 laser vias already inside U4 pads stay where they are: FLASH-D01 (41.025, 16.05), FLASH-D03 (46.725, 16.05),
GND (41.05, 13.50) and VCC3V3 (46.75, 17.325). The pads are 1.0 mm long, so after the 0.55 mm move each land is still
fully inside its pad along x. Each keeps its fab_facts class (`on_pad_edge`, y-edge, same hole margin; gate section 10).
No new via-in-pad, and no through via touches a pad.

Touched region (copper ends, via centres, old and new pad and body extents): **x 38.675..49.950, y 12.400..18.350**.
The hole C fix's box is [37.3, 2.8, 50.0, 6.15], 6.25 mm away. Holes A and B sit at x 2.54, more than 30 mm away.

## Electrical reasoning

- **C11 bypass loop.** The VCC run grows 0.29 mm and the GND dog-bone shrinks 0.10 mm. Both are 0.40 mm wide over the
  L2 GND plane at about 0.14 nH/mm, so the net change is about +0.03 nH. The 0402 and its vias mount at roughly
  0.7-1 nH, so this is immaterial for a SPI flash bypass. U4-8 keeps its own in-pad VCC3V3 laser to the plane.
- **Why C11 is not closer.** C11 at (48.30-48.35, 17.0) would give a 1.17 mm run, equal to today's. That was gated
  too, and passes. But C11-2 would then sit 0.26 mm from the U4-7 (FLASH-D03) toe. That is a paste-bridge and AOI
  risk between VCC3V3 and a data pin, which is worth more than 0.04 nH. At (48.60, 17.00) there is 0.50 mm of bare
  laminate to the U4-7 and U4-8 toes. Copper gap 0.50, mask web 0.40.
- **FPGA-CCLK** (~66 MHz configuration clock): 31.863 -> 31.671 mm. Same 8 vias, same layers (Top, L3 between the
  GND planes), no new stubs. It now keeps 0.21-0.31 mm of copper gap to the floating EP instead of 0.087, which means less
  coupling to the EP.
- **FLASH-D02** (IO2/WP#): 32.186 -> 32.048 mm, same 14 vias and layers. Skew to D00/D01/D03 changes by 0.14 mm,
  about 1 ps.
- **GND to X3-G3** (microSD shell ground): the through via moves 0.53 mm and the Bottom stub grows 0.53 mm (0.20 wide).
  That is a DC/ESD return, so the change is irrelevant electrically.
- **Pours.** The new GND vias connect to L2 inside the pour, with no existing void. Through-via antipads on L5 (and
  FLASH-D02's on L2) leave necks of 0.755 mm or more. Section 7 of the own checks has the detail.

## Why 0.55 mm and not the study's 0.40 mm

The study's 0.40 W variant was built and gated to the same full set: all PASS, Top 0 inside 2.50. But its U4 corner
is 2.604 nominal and only **2.535 at maximum body tolerance**. Add screw play and hole-position error, and a 5.0 mm
head can then touch the package corner. That corner is the failure mode the study named: corner chipped, no boot
from flash. The extra 0.15 mm costs only a 5-segment CCLK re-lay in U4's own east channel. That re-lay also cures two
pre-existing tight spots: CCLK at 0.087 from the EP and 0.082 from U4-4.

## Gates (full output in `gates.txt`; rerun with `sh gates.sh`)

| Gate | Result |
|---|---|
| route_check --clear 0.0762, plan on model_parts | 0 violations, 0 opens, PASS (control on base also 0/0) |
| npth_gate base / placed | PASS / PASS |
| hole_gate 0.24, base / placed | PASS / PASS. The plan-on-model_parts run reports 3 FAIL pairs. Each pairs a REMOVED via with its own replacement, because hole_gate ignores `remove_vias`. Not a board state |
| vip_check / vip_tight (NO-PLUG) | 0 violating through vias, PASS |
| pad_gate U4 C11 (Rules6 expansions, sliver 0.10) | PASS. Minimum web 0.157 (U4-1/U4-2 vs R14-2, pre-existing geometry) |
| newpad_gate U4 C11 | base min 0.0819 -> placed min 0.1000, PASS |
| float_gate | 0 floating groups, PASS |
| body_check --refs U4,C11 base / placed | 0 findings |
| body_check whole board placed | 5 findings, identical to base (U7/L3, X2/C101/C102/C139), not in the touched area |
| release_body_gate checks base / placed | 0 fail, the same 5 warns |
| dot_check (U4 pin-1 dot) | base PASS, moved dot PASS |
| measure.py checks (own) | copper, NPTH, edge, hole-hole, mask, VIP, pours, bodies, VIP class, silk: 0 failures |

## Applying it (merge notes)

1. Move U4 by (-0.55, 0) and C11 to (48.60, 17.00) r180 (board-relative; add the board origin in Altium). Do not
   rotate or flip either part. U4's dot and outline travel with it.
2. Apply `plan.json` with emit_copper, using its Rev_2 guard and the board md5 9909beed. Removals are exact-unique at
   0.002 (`build.py` asserts this).
3. Repour L2-GND and L5-VCC3V3. Then run DRC with Component Clearance on; expect 0.
4. `mark_microvias`: the laser count is unchanged (3 removed, 3 added). Regenerate fab_facts / VIA_IN_PAD.csv: the
   4 U4 VIPs keep `on_pad_edge`.
5. CPL changes for U4 and C11 only. BOM and netlist unchanged. Rebuild the release with the body gate.

## Residual risks

- Bottom: the X2 header housing (Feather format, headers ship loose) is at 2.54 nominal, about 2.39 at the drawing
  length tolerance if fitted housing-down. That cannot be fixed on this board. Fit the headers housing-up at D, or
  keep the head at 5.0 mm or less.
- Bottom: X3-G3 GND copper is at 2.62, its opening at 2.57, inside the 2.60 preference. It is GND, so contact is
  benign. X3 was not moved.
- Metal hex standoffs or nuts (corner r 2.89) would still reach the U4-8 VCC3V3 opening (2.75) and the C11-2 opening
  (2.82). Keep the assembly rule: round spacers of 5.0 mm OD or less, nylon preferred.
- Silk: U4's south outline is now 0.295 from the R85-2 exposed copper (0.245 from its opening; base 0.508). It meets
  the board's exposed-copper rule, and the fab clips silk at openings.
- Pre-existing and unchanged: the CCLK laser at (43.15, 13.25) is 0.10 copper and 0.05 to the mask opening from U4's
  floating EP.
- The proof is on the router model (pads as boxes). The final word is Altium DRC, the body gate and the release
  rebuild after applying. Rev 1 needs the same change, but its laser count differs.
