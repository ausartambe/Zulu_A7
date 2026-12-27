# Asar Rev 4 on four layers: BGA and fine-pitch escape (2026-12-25)

Board: Rev 4 as released (router model `../rev4_model.json`, board md5 4a2e0821). Read-only; nothing under Rev_4 changed.
Every number below comes from a script in this folder (named in brackets) or from a cited source. Assumptions are listed
separately at the end.

## Verdict

| Stack | Is escape a blocker? | Physical reason |
|---|---|---|
| **C4** (Top / L2 GND / L3 SIG / Bottom, 1+2+1) | **No.** | Each ring leaves on its own layer, as on Rev 4. Ring 1 goes out on Top. Ring 2 takes a laser + buried via in the pad to L3. Ring 3 takes a full stack in the pad to Bottom. Every ball then leaves straight out along its own column, and no other layer has copper in that column, so the escape needs no 3 mil gap. 67 of the 71 ring-2/3 signals escape this way at 0.09 or at 3 mil. Two 0201 caps (C110, C108) block the other 4; those 4 can take Top channels at 3 mil instead. |
| **A4** (Top / L2 GND / L3 VCC3V3 / Bottom, 1+2+1) | **Not at 3 mil, which is Rev 4's real rule. A hard blocker at 0.09.** | With only Top and Bottom, ring 2 and ring 3 must share the Top gaps between ring-1 lands and the Bottom gaps between ring-2 lands. One 0.0762 track between two 0.25 lands at 0.5 mm has **0.0869 mm** of clearance: open at 3 mil, closed at 0.09. At 0.09, **33 of 71** inner-ring signals have no way out. At 3 mil all 71 escape: 46 through Top gaps and 25 by full stack to Bottom, with the caps where they are. The north edge is full, though: 12 ring-1 tracks plus 10 gap tracks fill the 22 lanes through the part row 0.94 mm north of U1. |
| **Non-HDI 4L** (through vias only) | **In practice, yes.** | Geometrically it can be done, because the CPG236's empty moat (rings 4-6) is dog-bone space. Ring 1 goes out on Top. Ring 2 squeezes through the Top gaps at 3 mil. Ring 3 dog-bones 0.5 mm inward to a 0.20/0.35 through via in the moat (0.200 mm land-to-ball). But it needs all of these at once: 3/3 mil at U1, which is not PCBWay standard; 0.20/0.35 through vias with a 0.075 ring, against PCBWay's published standard ring of 0.15; aspect ratio 8:1 at 1.6 mm; and 41 of the 48 ring-4 sites filled. That last point merges the plane antipads into a slot round the core on both planes. Plated-over through vias in the ball pads do not help: their land (0.30 or more) is bigger than the ball pad, closes the Top gaps and fences all four layers. |

Escape is not what decides A4 or C4; global routing on two or three layers does. Escape does decide non-HDI.

## A harness issue the main thread should fix first (measured)

Rev 4's board clearance is **3 mil**, not 0.09. The evidence:
- `Rev_4/docs/drc_rev4.drc` line 18 reads `Clearance Constraint (Gap=0.076mm) (All),(All)`.
- `Rev_4/docs/routing.md` lines 838-842 record the 3/3 mil decision of 2026-11-04.
- The released copper uses it: **163 track-to-land pairs at 0.082-0.088 mm** between U1 lands, 75 track pieces on 25 nets `[u1_map.py]`.

`Rev_4/tools/router.py` defaults to `CLEAR = 0.09`, and the three running jobs (`run4l.py CTRL6 / A4 / C4 --checkpoint ...`) pass no `--clear`.

At 0.09 every Top gap between U1 lands is closed. That costs CTRL6 and C4 little, because both escape straight along their columns, but it costs A4 33 trapped signals by geometry alone. **The A4 run is therefore biased low.** Re-run A4, and ideally all three, with `--clear 0.077`; Rev 4 itself was routed at 0.077 and judged at 0.0762.

## Geometry (exact, U1 lands 0.25 mm round, pitch 0.5 mm) `[escape_plan.py §1, §2]`

**Gap between two lands.** Clearance for one 0.0762 track (two tracks never fit: they need 0.381 at 3 mil against a 0.25 gap):

| Land | 3 mil (0.0762) | 3.5 mil (PCBWay advanced, BGA area only) | 0.09 (router default) | 4 mil (PCBWay standard) |
|---|---|---|---|---|
| 0.25 (Rev 4) | open (0.0869) | closed | closed | closed |
| 0.26 (UG1099 recommends) | open (0.0819) | closed | closed | closed |
| 0.24 | open (0.0919) | open | open | closed |

**Via sites.** Copper clearance from the via land to the nearest ball land:

| Via land / hole | Moat grid site (0.5 from ring 3) | Between 4 balls (0.354) | Can a 3 mil track pass between two adjacent moat vias? |
|---|---|---|---|
| 0.25 / 0.10 laser | 0.250 | 0.104 | yes (0.0869) |
| 0.27 / 0.15 buried | 0.240 | 0.094 | yes, with 0.0007 mm to spare (0.0769): not usable |
| 0.30 / 0.15 (PCBWay min. mechanical) | 0.225 | 0.079 (3 mil only) | no |
| 0.35 / 0.20 through | 0.200 | **0.054: does not fit** | no |
| 0.50 / 0.20 (PCBWay standard 6 mil ring) | 0.125 | does not fit | no; two adjacent sites touch (gap 0.000) |

**Plane web.** Web between two 0.35 through-via antipads at 0.5 mm: -0.002 mm at 0.0762 plane clearance, -0.200 mm at Rev 4's 0.175 through-via plane rule. A row of moat vias therefore opens one merged slot. On the diagonal (0.707 mm) the web is 0.157 mm at 0.10 clearance.

**Aspect ratio.** 0.20 mm hole at 1.6 mm is 8:1, PCBWay's normal limit; 0.15 at 1.6 mm is 10.7:1 ("medium" 8-10, refused above 12; PCBWay capabilities page).

## Rev 4 today (reference) `[u1_map.py]`

U1 has 238 balls on a 19 x 19 grid. Rings 1-3 carry 34 / 36 / 33 signals, rings 4-6 are empty, and rings 7-9 are a core of **46** supply balls: 22 GND, 14 VCC3V3, 8 VCC1V0, 2 VCC1V8. The "40" in the brief is the total of supply balls on all rings (VCC3V3 28 + VCC1V0 8 + VCC1V8 3 + VCCADC 1).

Layer on which each U1 signal's copper leaves the field (half a pitch outside the outer balls):

| Ring | Via in the pad | Top | L3 | L4 | Bottom |
|---|---|---|---|---|---|
| 1 (34) | 1 | 22 | 2 | 7 | 3 |
| 2 (36) | 17 (Top>L2>L3 lasers) | 9 (3 mil gaps) | 14 (+1 also on Bottom) | 7 | 5 |
| 3 (33) | 26 (19 to L4 by buried, 7 to L3) | 3 | 10 | 17 | 3 |

- **58 of 103** U1 signals leave the field on L3/L4. A four-layer board has to put them somewhere else.
- GND balls (46) each have a Top>L2 laser. VCC3V3 balls have full columns to L5. VCC1V0 uses stacks to L3/L4, plus 3 balls joined on Top.
- Vias inside the field: 553 in total, 317 of them at ball centres. By span: Top>L2 179, L2>L3 117, L3>L4 buried 100, L4>L5 82, L5>Bottom 60, through 15 (14 in the moat, so 0.20/0.35 moat sites are already proven on this board).

## U1 ring by ring

Signals per side (rings 1/2/3) `[escape_plan.py §2]`: N 12/12/11, S 5/5/8, W 9/9/7, E 8/10/9. Ring 3 includes the VCCADC and VCC1V8 balls, which are routed.

| | A4 (two signal layers) | C4 (three signal layers) | Non-HDI |
|---|---|---|---|
| Ring 1 signals (34) | Top, own column | Top, own column | Top, own column |
| Ring 1 GND/PWR | laser in the pad to L2 / laser + buried to L3 | laser to L2; VCC3V3 routed on Top | Top stub outward to a via outside U1 |
| Ring 2 signals (36) | Top gap at 3 mil (at 3 mil all 36 fit: N 12/12, S 5/5, W 9/9, E 10/10); or full stack to Bottom, leaving under ring 1 | laser + buried to L3, own column under ring 1 (no L3 copper there): **36/36 at any clearance** | Top gap at 3 mil only. Per side, ring-2 signals plus the 7 GND/PWR balls with no same-net neighbour use N 16/18, S 6/18, W 10/18, E 11/18 gaps. At 3.5 mil or more, 0 |
| Ring 3 signals (35) | the Top gaps left over, or a full stack to Bottom between ring-2 Bottom lands (3 mil) | full stack to Bottom, own column (ring 2 has no Bottom land): **31/35 at 0.09 and at 3 mil**; 4 blocked by C110 / C108 | dog-bone into a ring-4 moat site (0.20/0.35, 0.200 to the ball), then Bottom or L3 outward. 41 signal + PWR balls fit 41 of the 48 sites; 8 of 35 Bottom exits are blocked by caps |
| Result | **0.09: 38/71 escape. 3 mil: 71/71** (46 Top gaps + 25 Bottom) `[a4_band.py]` | **67/71 with no 3 mil; 71/71 with 4 Top gaps or 2 caps moved** | **71/71 only at 3 mil, with 8 caps moved** |

- **Why ring 3 cannot use L3 on C4.** Two ring-2 buried lands (0.27) leave 0.23 mm, which gives a 3 mil track 0.0769 mm of clearance. Only the 8 ring-3 signals whose ring-2 neighbour is GND or unused could go straight out on L3.
- **The C4 crosstalk point.** 20 of the 28 ring-3 Bottom escapes run directly under a ring-2 L3 escape in the same column, 0.071 mm apart with no plane between. Examples: D12 under AIN16_N, CLK-12M-FPGA under UART_FT_RTS#. In 1+2+1, L3's nearest plane is L2 across the core (about 1.0 mm), so L3 has no real reference. Moving the Bottom escapes to the half-columns (free on Bottom in C4) cuts the overlap; it costs nothing at the escape.
- **Unused and GND balls make no extra Top gaps.** Every ball keeps its land, so a ring-1 GND or unused ball is still a land in the way. They matter only below the Top: a ring-3 ball whose ring-2 neighbour is non-signal has a clear column on L3 (C4) or Bottom (A4).

### Core supplies (46 balls) `[escape_plan.py §6]`

The core has 10 same-net groups: GND 13 + 5 + 3 + 1, VCC3V3 7 + 5 + 2, VCC1V0 5 + 3, VCC1V8 2. Every group except the lone GND (8,10) has a ball on ring 7. Three empty sites at the centre, (8..10, 9), take a 0.35 via at 0.200 mm from the balls.

- **A4.** GND uses a laser to L2. VCC3V3 uses laser + buried to L3. VCC1V0 has no plane: it needs full stacks to a Bottom island under the core, where C89-C92 already sit, or a VCC1V0 finger in the L3 VCC3V3 plane. The finger splits the Bottom layer's reference plane.
- **C4.** VCC3V3, VCC1V0 and VCC1V8 share pours on L3 under the moat and core, which carry no signals. They are fed through the ring band where neither the ring-2 nor the ring-3 ball has an L3 land: **S 2.58 mm, E 2.08 mm, W 0.58 mm, N none** `[c4_feed.py]`.
- **Non-HDI.** Ring-7 balls dog-bone into ring-6 sites, and the lone GND goes to a centre site. Plated-over through vias would work in the core, where no gaps are needed, but 0.15 at 1.6 mm is 10.7:1.

### The 13 caps under U1 (all 0201, 0.30 mm lands) `[escape_plan.py §3]`

- **In the ring band.** C107, C109, C110 and C113 (VCC3V3) sit between the ring-1 and ring-2 rows on the north side. C108 and C112 sit over rings 2-3 on the east side.
- **In the moat.** C91 (VCC1V0) on the west, C95 (VCC1V8) at the SW corner. C123, C92 and C96 sit in ring 5 on the south, C89 under the core and C90 at ring 6-7.
- **Effect on A4's Bottom.** If every ring-2/3 signal had to go to Bottom, 11 would collide or be blocked. Nine Bottom lands collide with a cap: SD-CMD, CFG-M0, RST#, BS0, D6, D0, CKE, A12 and A8. Two lanes are blocked: CHAN17 and CHAN21. Giving those 11 the Top gaps first clears all of them with the caps in place `[a4_band.py]`. Moving the 6 band caps into the moat, which is free on A4's Bottom, gives margin.
- **Non-HDI.** 8 must move (the 6 band caps plus C91 and C95), and the moved caps' own through vias need moat or core sites.

### Edge capacity just outside U1 `[band.py]`

- **North.** A row of parts 0.94 mm beyond the outer balls (R6/R7/R20, R10-R17, R120-R126, C36/C37/C38, U4, U10) passes **22 Top lanes**. A4 needs 12 + 10 there, so the row is full.
- **East.** The column R119/R121/R134/R6 passes 46 Top lanes.
- **U1-U3 gap.** The Bottom carries 19 east-west lanes (C8, C9, C13, C141, C143 and others). Rev 4 sends 47 nets across x = 30.3 (Top 11, L3 14, L4 19, Bottom 4) `[cut.py]`. On A4 that is 47 against 65 lanes: tight, but not an escape wall.

## U3, U2, U8 `[parts.py]`

| Part | Facts | A4 (2 signal layers) | C4 (3 signal layers) | Non-HDI |
|---|---|---|---|---|
| **U3** SDRAM, 0.8 mm, 0.40 lands | 9 columns x 6 rows (two groups of 3 rows, 3.2 mm gap between them). 39 signals: 23 go straight to U1, 16 through R119-R134. 7 GND, 7 VCC3V3, 1 NC. Bottom under it: X3 plus caps, 10 east-west lanes. | **All 39 signals escape on Top with no via.** The outer rows go straight out. The middle rows use the 8 gaps (0.10 track at 0.150) plus the 2 row ends. The 8 inner-row signals go into the gap. Supply balls use lasers. Not a blocker. | Same; L3 is spare. | 0.35 through dog-bones fit between 4 balls (0.191 to the land). Not a blocker. |
| **U2** FT2232HQ QFN-64, 0.5 mm | Pins 0.28 x 0.75, gap 0.22 (no track between pins at any rule). EP 4.2 GND. Rev 4: 20 pins bare, 11 GND lasers, 13 stacks. | Pins leave outward on Top; EP takes Top>L2 lasers. Not a blocker. | Same. | Standard QFN escape; vias outside the pins and in the EP. |
| **U8** LTC3556, Bottom, 0.5 mm | Pins 0.25 x 0.7, gap 0.25. EP 2.65 x 3.65 GND. Rev 4: 13 pins leave on Bottom, 9 by L3/L4, 3 Bottom + Top. X4's Top pads 1 and 2 overlap the south 1.3 mm of the EP (y 15.48-16.8). | Pins leave outward on Bottom; EP takes Bottom>L3 + buried to L2. Not a blocker. | Same, but Bottom's neighbour L3 is a signal layer: the hot loop has no adjacent plane. Give it a local GND pour on L3. | Through vias in the EP must avoid X4's pads (SMD, unplugged); in the south 1.3 mm they fit only between the two X4 pads (x 10.3-11.3). |

## Blockers and costs, by stack

- **Non-HDI.** The U1 escape needs 3/3 mil, which is outside PCBWay's standard line (standard 4/4 mil, advanced 3.5 mil BGA-local with 18 um copper). Shrinking the lands to 0.24 would allow 3.5 mil, but that is below UG1099's 0.26 and gives a smaller joint.
  - It needs 0.20/0.35 through vias in 41 of 48 moat sites. That is a 0.075 ring, which PCBWay builds for us (reply of 2026-11-16) but not on its published standard 0.15 ring. With the published ring the land is 0.50, adjacent moat sites cannot both hold a via, and the moat drops to about 24 vias in ring 4.
  - Both planes get a merged antipad slot round the core.
  - 8 caps move.
- **A4.**
  - Needs 3 mil, which Rev 4 already has.
  - The north edge is at 22/22 lanes and the north Top gaps are 17/18 used.
  - VCC1V0, VCC1V8 and VCCADC have no plane.
  - Bottom is the only crossing layer for all 80 Top tracks that leave U1's edges.
- **C4.**
  - VCC3V3 is not a plane: 28 U1 balls, 7 on U3 and the U2 supply pins.
  - L3 is an unreferenced layer next to Bottom.
  - 31-35 full stacks plus 36 laser + buried stacks in the ring band perforate L2: the GND web between 0.27 buried lands is 0.078 mm at 0.0762 plane clearance.
  - The buried 0.15 via needs a core of about 1.0 mm (a board of about 1.2 mm) to stay at or below 8:1; Rev 4's approved point is 1.065 mm at 7.1:1.

## Mitigations (with cost)

1. **Re-run the 4-layer jobs with `--clear 0.077`.** Costs nothing, and removes a bias against A4 only.
2. **A4: route the 11 cap-blocked balls through Top gaps, or move C107/C109/C110/C113/C108/C112 into the moat on Bottom.** Six 0201 moves; decoupling stays under U1.
3. **A4: move the north part row about 1.5 mm north,** or spread it, to open the 0.94 mm band beyond 22 lanes. These are pull-ups and AIN filter parts, with no electrical cost beyond longer stubs; the AIN15 RC filter should stay close.
4. **C4: move C110 and C108,** or give CHAN17, CHAN21, A12 and A8 Top gaps at 3 mil. Put the ring-3 Bottom escapes on half-columns so they are not stacked under the L3 escapes. Feed the core supply pours on L3 through the S and E corridors.
5. **Non-HDI, if it is pursued at all:**
   - Order PCBWay's advanced line at 3/3 mil, with 0.20/0.35 vias accepted as on the HDI order.
   - Keep the board at 1.6 mm or thinner.
   - Stagger the moat vias where planes need webs.
   - Use plated-over vias only in the core.
   - Move 8 caps.

   Expect the escape to consume all of Top round U1 and most of Bottom under it.

## Assumptions (not measured)

- U1 lands are 0.25 mm round. The model says `rect`, but a square model would put 11 Rev 4 track-land pairs at 0.036 mm, impossible on a DRC-clean board.
- Tracks are 0.0762 inside the field. SDRAM nets neck down to 0.0762 there, as on Rev 4; a 0.10 SDRAM track cannot pass between two ring-2 Bottom lands (0.075 clearance).
- A4 and C4 allow a stacked laser + buried + laser in the pad, copper-filled, as `run4l.py` does. In C4 VCC3V3 has no plane.
- The caps' own vias on four layers are in their pads and are not modelled as extra obstacles. Bottom lanes are checked to about 0.9 mm beyond the outer ball row: this is escape, not fan-out.
- Non-HDI uses 0.20/0.35 through vias and the moat site matching from the script. A crossing pair of diagonal dog-bones can always be uncrossed by swapping. Unused balls keep their lands.

## Sources

- AMD UG1099, "Recommended BGA Ball Pad, Via, and Trace Dimensions" (0.5 mm: land 0.26, mask 0.28, via 0.254/0.10, one 3/3 mil route; "It is not practical to route traces in-between vias spaced 0.5 mm apart"; via-in-pad recommended): https://docs.amd.com/r/en-US/ug1099-bga-device-design-rules/Recommended-BGA-Ball-Pad-Via-and-Trace-Dimensions-for-1.0-mm-0.92-mm-0.8-mm-and-0.5-mm-Devices
- PCBWay capabilities (minimum drill 0.15; standard via ring 0.15; aspect ratio normal 8 or less, 8-10 medium, refused above 12; 1.6 mm maximum for a 0.20 hole; 3/3 mil not normal, 3.5/3.5 mil only at BGA pads): https://www.pcbway.com/capabilities.html
- PCBWay's 2026-11-16 reply (minimum mechanical 0.15/0.30, 0.075 ring in practice): `Asar_feather/Rev_1/docs/pcbway_vip_reply_2026-11-16.md`

## Files (all in this folder; run with `python -B`)

| Script | What it does | Output |
|---|---|---|
| `u1_map.py` | Ball map, ring and side, Rev 4 escape per ball, field vias, Rev 4's 3 mil lanes | `u1_balls.json`, `u1_map.txt` |
| `escape_plan.py` | Site arithmetic, Top-gap matching, A4/C4/non-HDI Bottom and moat checks, core groups, caps | `escape_plan.txt` |
| `a4_band.py` | A4 with the north 22-lane budget, caps in place and moved | `a4_band.txt` |
| `escape_table.py` | Per-ball escape on A4, C4 and non-HDI next to Rev 4 | `escape_table.csv`, `escape_table.txt` |
| `band.py`, `cut.py`, `c4_feed.py` | Part-row lanes, demand across the U1-U3 gap, C4 supply corridors | `band.txt`, `cut.txt`, `c4_feed.txt` |
| `parts.py` | U3, U2, U8 | `parts.txt` |
