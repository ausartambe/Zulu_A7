# Fab B Rev 6: X3 = Molex 503398-1892 (shared brief, 2026-12-16)

Rev 6 is a copy of Rev 5 (board md5 5884f3b7) with one change: the microSD socket X3 goes from the 3M 2908-05WB-MG to the
Molex 503398-1892, the push-push socket already used on Asar Feather Rev 3 (`Asar_feather/Rev_3/docs/x3_molex.md`, tools in
`Asar_feather/Rev_3/tools/route/x3_molex/`). Both stay on the Top side with the card mouth WEST.

Board 68.58 x 25.40 mm, origin lower left, y up, mm. 6 layers: Top, L2-GND (plane), L3-SIG, L4-SIG, L5-VCC3V3 (plane), Bottom.
Vias: through 0.35/0.20; lasers Top-L2, L2-L3, L4-L5, L5-Bottom 0.30/0.15; buried L3-L4 0.27/0.15. Nothing else. Min track
0.0762, clearance 0.09, hole to hole 0.24, new copper >= 0.40 from the edge. Through vias NEVER overlap an SMD pad of any net;
lasers in pads are fine (filled and capped). There is no copper pour on Top, L3, L4 or Bottom.

## Files in this folder
pattern.py       land pattern, housing, no-copper areas, board map (read first)
model_base.json  the base board (914 pads, 5592 tracks, 2007 vias), from Rev 6's PcbDoc by tools/route_model.py
comps_base.json  sides, rotations, footprints
harness.py       applies a design + plan and runs every gate; its docstring is the format
gates_mx.py      the job's own gates

## Placement window
* XF (housing front, inside the west edge) 0.50 .. 0.80. The west edge is a V-scored edge of the PCBWay panel, so nothing may
  reach over it (the Asar's 0.20 overhang is NOT possible here). 0.80 is the 3M's released position and is preferred: an
  ejected card then ends 5.40, a locked one 2.00 and a fully pushed one 1.10 mm past the edge, so the finger never meets the
  board. Smaller XF only if it buys something real.
* YC 11.10 .. 12.93 (measured). North limit: the release's mating gate, the reversed-card strip against pad JP4-3 (12.938);
  12.95 also keeps a 2.54 mm strip on JP3 / JP4 clear of the largest housing. South limit: pin-1 silk dot against the text AI1.
* JP3, JP4, X2, BTN, LEDs, C158 and every other Top part stay where they are. Bottom parts stay too, unless a move is clearly
  worth it (the only candidates are C148, C167, R34, R35); say why.

## The job
Molex forbids copper in its pattern-prohibition areas (pattern.KO) on the socket's own side: no Top track, no Top via land, no
other pad. The housing sits flat on the board and sprung terminals run above these areas. Inner layers and Bottom may cross
freely. On the base board Top copper of VU, USB5V0, SD-*, LD4_A, TDI, TCK and GND vias crosses the area and must go.
The contacts of the Molex sit at the card mouth (pads x about 1.65-2.75), about 3 mm further west than the 3M's.

## What the power nets do (U8 = LTC3556 on the Bottom under X3, docs/ltc3556.md)
* VU = VOUT of the PowerPath: feeds VIN1 (U8-5, C149), VIN2 (U8-18, C160), VIN3 (U8-11, C148), U8-1, U8-28, U8-24 + L8-2 + C147 +
  C78, C167, U7-1 / -3, R108 and X2-22. Up to about 1 A. The base carries it on Top 0.40 mm under the socket.
* USB5V0 = VBUS from X1-1 to U8-25 / C150: up to 0.5 A. One working path: the 0.20 mm Top track round X3's north side (107 mOhm).
  The wide 0.40 mm copper south of X3 is a dead loop ending at (16.9, 7.8) without a pad: delete it, do not re-route it.
* Board width rule (Width_PWR_U8, Altium DRC): VU, USB5V0, VBATT on L3 / L4 must be 1.10 .. 1.50 mm wide, VCC3V3 there >= 1.05;
  0.20 / 0.40 mm only on Top and Bottom.
* The VIN1 capacitor of U8-5 is C167 (C149 belongs to U7).
* VBATT is mostly on the Bottom and L-shaped round U8-23 / C151.
* The switch nodes, FB1-FB3, VC3 and their parts are on Bottom / L4: do not touch them and do not run VU or USB5V0 broadside
  next to FB / VC3 / PROG / CLPROG copper on L3 over L4 for more than about 1 mm where a better lane exists.

## Engineering priorities, in order
1. Every harness gate PASS, no waiver.
2. Power: no supply path worse than the base by more than 20 % in resistance (VU from U8-24 to each VIN pin and to X2-22;
   USB5V0 from X1-1 to U8-25; the harness prints it). >= 0.40 mm for VU (>= 0.30 where a short neck cannot be avoided), >= 0.20 mm
   for USB5V0, at least two vias (or stacks) in parallel per VU layer change. Input capacitors keep their short loops.
3. SD lines: short, over the L2 ground plane (L3 preferred for long runs); no stubs; SD-CLK <= 55 mm, the others <= 72 mm
   (SD-CMD 66.7 and SD-DAT0 61.4 mm are the base; +3 mm is 20 ps, harmless; shorter is welcome but do not re-route far away).
   Every X3 ground pad has its own path to L2 (in-pad lasers on G1-G4, 6 and B; two on each shell pad). X3-4 has an in-pad
   stack to L5.
4. Touch nothing else: no SDRAM, USB D+/D-, XADC, I2C, DONE, LED colour nets beyond LD4_A.
5. The base holds 23 extra copies of duplicate tracks (mostly VU, USB5V0): a plan removes every copy of what it removes.
6. Few new vias, 45-degree geometry, no dead copper left behind.

## Rules for every worker
* Write only where your task says. Never touch `Imported zulu_a7.PrjPcb`, other revisions, other boards or files another worker owns.
* No Altium, no GUI, no git commands that change anything, no downloads, no web requests with project details.
* At most 3 python processes at a time (python -B, PYTHONDONTWRITEBYTECODE=1); stop every process you started. KiCad's python is
  "C:/Program Files/KiCad/10.0/bin/python.exe". No absolute user paths inside files; plain LF text.
* In the Bash tool doubled backslashes collapse: use forward slashes and write scripts with the Write tool.
* Numbers you report must come from a run you made. Say plainly what you did not check.
