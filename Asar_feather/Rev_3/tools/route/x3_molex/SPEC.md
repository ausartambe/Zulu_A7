# Asar Feather Rev 3: X3 = Molex 503398-1892 (shared brief, 2026-12-16)

Rev 3 is a copy of Rev 2 (board MD5 9f45232b) in which the microSD socket X3 changes from the Hirose DM3D-SF (push-pull)
to the Molex 503398-1892 push-push socket (second source GCT MEM2080-00-128-00-A, same pads). The owner chose this part
knowing it is wider (13.1 mm) and ends up 2.06-2.10 mm from the centres of mounting holes C and D.

Board 50.80 x 22.86 mm, 6 layers (Top, L2-GND, L3-SIG, L4-SIG, L5-VCC3V3, Bottom), origin lower left, y up, mm.
Vias: through 0.35/0.20; laser Top-L2, L2-L3, L4-L5, L5-Bottom 0.30/0.15 (0.25/0.10 only where 0.30 does not fit);
buried L3-L4 0.27/0.15 as in model_base.json. Min track and gap 0.0762. VCC3V3 and GND reach their planes through
L5-Bottom lasers (VCC3V3) and through vias or laser stacks (GND). Through vias are NEVER in or near SMD pads.

## Files (this folder)
pattern.py      land pattern, body, no-copper areas, board map (read it first)
conflicts.py    python -B conflicts.py [XF] [YC]: every part, via and track in the socket's way
model_base.json the base board (pads, tracks, vias, planes); comps_base.json sides/rotations
harness.py      python -B harness.py PLANDIR: applies design.json + plan.json and runs every gate (docstring = format)
gates_mx.py     the job's own gates (docstring = list)
../x3_rot/      the previous X3 job (Hirose turned round): route_x3.py uses tools/router.py as a library, finish_x3.py
                prunes and removes stubs. Reuse both by COPYING into your own folder and adapting.

## Placement facts (xf = front line, yc = centre)
Bottom side, mouth east, origin (xf-7.025, yc), rotation 270 (the new footprint keeps the Hirose frame: mouth -Y,
pin 1 at +X). Default xf 51.00 (front 0.20 past the board edge; front pads exactly 0.30 inside it), yc 11.43.
At the default only these must move: C3 (under the socket and on pad A), C12 (pad B), C146 (pad G4), R80 (0.08 mm body
gap, needs >= 0.10: at least 0.02-0.10 mm south; its in-pad VCC3V3 laser goes with it). C98 and C142 stay at xf 51.00
(0.20 mm from the body); at xf 50.80 they would also have to move, and C142 is boxed in by RAS# at (33.5, 13.6).
Vias to clear: GND (40.075,5.3) (41.575,16.725) (48.275,6.55) (48.275,14.125) (50.175,18.05) were the Hirose's ties
(rip; some may be reused if they pass); GND (36.7,5.325) belongs to C106-2, (36.49,11.385)/(37.295,11.385)/(37.2,10.98)
to C3/C4 pin 1 (C4-1 must keep a good GND path), GNDADC (38.175,18.3), N$LD0B (40.075,4.55), FLASH-D02 (40.335,14.331),
A10 (38.075,15.425), SD-CMD (37.645,12.62) with its R35 branch, SD-DAT1 (37.775,6.625), CHAN-CLK (36.95,8.25).
SD fan-in: old in-pad stacks at x 48.80 must move into the new pads (x 49.05-50.15; a 0.30 land fits for x 49.20-49.75 with via lands >= 0.40 from the edge).
A no-copper area applies to the BOTTOM layer only; inner layers may cross it freely.

## Engineering priorities, in order
1. Every harness gate PASS, no waiver.
2. Do not disturb SDRAM nets more than needed (A10 has one through via in a no-copper area: re-join it on the inner
   layers with a buried via/lasers close to where it was). No changes to USB, XADC, or the DQ/DQM/CLK nets.
3. C3 is one of U3's seven VCC3V3 decoupling caps (C3-C9 under the FBGA): keep it as close to U3's VDD/VDDQ balls as the
   space allows, with an in-pad VCC3V3 laser and a short GND via. C146 and C12 are bulk/bypass: keep them on the same
   rails, near where they are. C4-1 must not lose its ground via without a replacement as good.
4. Short, 45-degree routing; few new vias; every X3 ground pad with its own via; no new Bottom copper under the socket
   body where an inner layer can carry it (the housing sits directly on the board, standoff 0).
5. Keep new copper away from holes C and D (r 2.50) and from the 0.40/0.30 edge bands.

## Rules for every worker
* Write only where your task says. Never touch Asar_feather.PrjPcb, Rev_2, Rev_1, Zulu_A7_Fab_B or the shared files above.
* No Altium, no GUI, no git commands that change anything, no downloads, no external requests with project details.
* At most 2 python processes at a time (python -B); stop any process you started. No absolute user paths in files.
* Plain LF text files. Numbers you report must come from a run you made.
