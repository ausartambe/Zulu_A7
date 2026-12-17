# final2: the plan applied to Rev 6 on 2026-12-16

`build.py` writes `design.json` and `plan.json`; `gates.txt` is the harness on the plan, `gates_saved.txt` on the board Altium saved.
It replaces `../final`, whose notes describe other copper.

Changes against `../final` (the judge's plan, design B with parts of A and C):

- USB5V0 no longer runs on the Top through the open card mouth: lasers at (1.35 / 1.95 / 2.55, 19.40), then L3, 1.10 mm wide. TDI
  goes to L4 there.
- Second via stacks at U8-11 (11.45, 9.30) and U8-25 (6.50, 8.86); the VU band on L3 ends at (8.46, 11.66).
- After the last review the three USB5V0 lasers were spread from 0.50 to 0.60 mm, which leaves 0.12 mm ground webs on L2 instead of
  0.02 mm.

Numbers: 166 tracks and 86 vias out, 97 tracks and 130 vias in, 13 nets, 9 keep-out fills replaced by 9; 5523 tracks, 2051 vias,
1334 lasers.

Accepted: three L5 webs of 0.045 mm or less near C167 (between antipads of one net); lasers partly under pads (all are filled and
capped); two dead vias from earlier revisions, the SD-DAT0 laser at (19.45, 16.10) and the USB5V0 via at (25.875, 21.725).
