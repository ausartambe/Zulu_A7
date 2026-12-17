# Plan B: Molex 503398-1892 at XF 0.80, YC 11.60

Verdict: the socket fits without moving a part, and the supplies under it end up shorter than on the base. Full harness run: exit 0,
30 PASS, 0 WARN, 0 FAIL. The plan is against model_base.json (board 5884f3b7); nothing was applied in Altium.

## Why YC 11.60
The window is 11.558 to 11.65, set by copper that can then stay where it is:

| Copper that stays | Limit on YC |
|---|---|
| USB5V0 0.20 mm on Top, y 19.10, between G2 / G4 and the JP3 / JP4 lands | upper |
| TCK laser and Top track at (14.40, 18.725), north of G4 | <= 11.655 |
| VU laser of C160 at (9.20, 5.75), beside no-copper area 6 | <= about 11.65 |
| TDI 0.076 mm on Top, y 4.60, south of G3 | >= 11.558 |

South side: G1 and G3 end at y 4.77, the X2 lands at y 2.03, so 2.74 mm pad to pad. The nearest foreign via to G1 is 2.6 mm (VBATT),
to G3 0.75 mm (VU), to B 1.5 mm (CHAN28). Silk gate: no new ink near copper or openings.

## Supplies
- VU: the Top tracks under the housing are replaced by one 1.10 mm trunk on L3 from the output of U8 (stacks at (5.325, 9.425) and
  (5.60, 9.10)) to U8-11 in the east, U8-5 / C167 in the north and C160 in the south. Six L3-to-Bottom stacks, always in groups of
  three within 2 mm. The southern arm gives U8-18 its own capacitor C160 (22.5 to 7.9 mOhm); on the base that path was 11.6 mm long.
- USB5V0: the northern 0.20 mm track stays. From (4.50, 19.10) it goes 0.40 mm wide round the west end of G2, down the mouth side at
  x 0.97, between contact 1 and G1 to C150, then 1.10 mm on L3 to U8-25.
- U8-27 (SEQ) and U8-10 (DVCC) are strapped to the exposed pad on Bottom. Their stacks stood in the VU lane on L3 and now sit in the
  pad, so the pad has three ground stacks instead of one.
- X3: G1 to G4 two lasers each to L2, contact 6 and B one each, contact 4 one stack to L5, all in the pads.
- Seven GND through vias under contacts or housing become L2-to-Bottom stacks, because the Top land is not allowed there.

## Signals
Every contact drops to L3 inside its own pad; no SD track is left on Top. DAT2, DAT3, CMD and LD4_A run north-east side by side on L3
(0.207 mm or more between any two SD / LD4_A tracks there, 0.071 mm above their plane reference), CLK and DAT0 dive to L4 once to pass below them. PWR_CHRG runs on L4 and makes one
short hop on Bottom below DAT2 / DAT3: four via steps on a status line, which save six on the two data lines.
TDI runs at x 0.55, outside USB5V0.
One dead end of SD-DAT0 that the base carries (2.4 mm on Bottom and a laser at (23.85, 18.40)) is removed too. It is outside the window of
the job; to keep it, drop the `stub` lines in nets.py (then gate "dead" warns about it).

## Weak points
- U8-24 to L8-2 is 2.5 % up (1.199 to 1.229 mOhm), the only VU path that got worse by more than 1.1 %.
- USB5V0 is still 98 mOhm from X1 to U8-25. The net keeps 28.7 mm of 0.20 mm Top track (base 41.4) that this plan does not touch.
- USB5V0 and TDI run on Top under the card mouth, under solder mask only. Keep them free of scratches in assembly and do not open the
  mask there. TDI is 0.512 mm from the outline: depanel by routing, not by V-score along the west edge.
- SD-DAT2 is the line that grew most (+7.1 mm to 53.0 mm); SD-CMD is the longest (68.1 mm, limit 72). Spread 17.8 mm.
- SD-DAT2 buried via (16.70, 16.35) is 0.2405 wall to wall from an FPGA-TCK laser, limit 0.24.
- The DAT2 laser in R34-3 at (13.50, 18.625) reaches 0.065 mm over the pad edge; it needs the same filled and capped lasers as the
  other vias in pads.
- VU L3 lies over PWR_FB3 / PWR_FB2 on L4 for 0.66 mm, across the 1.065 mm core.

## Not checked
Nothing was run in Altium (no DRC, no repour), no field solver, no 3D model of the socket, no fab answer on the Molex land pattern.
The resistances come from the harness model of tracks and vias, not from a measurement. The YC limits are geometry, not a sweep of
routed plans.

## Files
signals.py writes signals.json, build.py writes design.json and plan.json (with power.py and nets.py). route.py and clean.py made the
proposals that signals.py was drawn from. Order: signals.py, build.py, then harness.py B and render.py B one folder up.
The base holds five of the removed tracks more than once: Kill.Count must count objects, not lines.
