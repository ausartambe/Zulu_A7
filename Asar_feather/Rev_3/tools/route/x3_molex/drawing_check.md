# X3 Molex 503398-1892: pattern.py against the manufacturer drawings (2026-12-16)

Verdict: PADS, KO, BODY, HEIGHT, EJECT and the board map agree with the drawing. Three things are not in pattern.py:
Molex note 9 (no parts beside the housing), a 0.10 mm strip of the GCT keep-out, and a true worst-case housing.

Sources: M1/M2/M3 = Molex SD-503398-003 rev A3 sheet 1/2/3; PS = Molex PS-503398-002 rev A (sheet); G1/G2/G3 = GCT
MEM2080 drawing rev A sheet 1/2/3; GS = GCT MEM2080 specification rev A1 (page); H9/H11 = Hirose DM3 catalogue page.
Pattern frame in mm, px/py as in pattern.py. Molex land tolerance +-0.05. (n) = reference dimension.

| Dimension | Drawing | pattern.py | Result | Source |
|---|---|---|---|---|
| Overall land width | 13.66 | 13.66 | OK | M2, G2 |
| Contact 1 centre from left edge | 4.45 | 4.45 | OK | M2, G2 |
| Pitch / span 1-8 | 1.1 / 7.7 | 1.10 / 7.70 | OK | M2, G2 |
| Contact pad, set-back from front | 0.7 x 1.1, 0.35 | 0.70 x 1.10, 0.35 | OK | M2, G2 |
| Contact order, mouth up, component side | 1 (DAT2) left, 8 (DAT1) right | 1 at px 4.45, 8 at px 12.15 | OK | M1, G2 |
| G1 front left shell | 1.14 x 1.83 | 1.14 x 1.83 | OK | M2, G2 |
| G2 front right shell | 0.86 x 2.8 | 0.86 x 2.80 | OK | M2, G2 |
| G3, G4 rear shell | 0.7 x 3.33, end 13.83 | 0.70 x 3.33, 10.50..13.83 | OK | M2, G2 |
| B = detect LEVER (Vss, note 7) | centre 2.66, 0.9 x 0.93 | 2.21..3.11, 12.90..13.83, GND | OK | M2, G2 (DSW1) |
| A = detect SWITCH | from 6.4, 1.05 x 0.78 | 6.40..7.45, 13.05..13.83, no net | OK | M2, G2 (DSW2) |
| KO front edge / left edge | py 2.8 / px 3.66 to py 7.8 | (3.66,2.80,12.80,7.80) | OK | M2 |
| KO right edge | to px 13.66, py 2.8..10.5 | (12.80,2.80,13.66,10.50) | OK | M2 |
| KO step 1 | px 3.01, py 7.8..10.4 | (3.01,7.80,12.96,10.40) | OK | M2 |
| KO step 2 | px 7.4, py 10.4..11.65 | (7.40,10.40,12.96,11.65) | OK | M2 |
| KO step 3 | px 5.1, py 11.65..13.05 | (5.10,11.65,12.96,13.05) | OK | M2 |
| KO left of pad A | px 5.1..6.4 to py 13.83 | (5.10,13.05,6.40,13.83) | OK | M2 |
| KO left strip | 0.7 wide, py 5.4..7.8 | (0.00,5.40,0.70,7.80) | OK | M2 |
| KO left of pad B | 0.55 x 2.15, end py 13.25 | (1.595,11.10,2.145,13.25) | OK | M2 |
| KO right of pad B | 0.55 x 0.55, end px 4.16 | (3.61,12.90,4.16,13.45) | OK | M2 |
| Housing left edge / front line | (0.28) inside / (0.5) ahead | 0.28 / -0.50 | OK | M2 |
| Housing width | 13.1 +0.4/-0.2 | 13.10 | OK | M1 |
| Housing depth | 14.05 +-0.3 | 14.05 | OK | M1 |
| Height, standoff | 1.28 +0.12/-0.1, 0 | 1.28, max 1.40 | OK | M1 |
| Card centre from right housing edge | 5.72 +-0.2 | 5.72 (px 7.66) | OK | M1 |
| Card past housing: ejected/locked/pushed | (6.2) / (2.8) / (1.9) | 6.20 / 2.80 / 1.90 | OK | M1, G1 |
| Largest housing | no rule for the split | split equally (px 0.08, py 13.70) | DIFF a | M1 |
| No-parts area, reversed card (note 9) | 0.5 min wide, 3.85..6.45 from front, pin 8 side | absent | DIFF b | M1 |
| GCT keep-out inside the Molex KO | px 3.80..12.80, py 5.05..10.50 | Molex KO stops at 10.40 for px 3.80..7.40 | DIFF c | G2 |
| PCB edge position | not shown, not recommended | XF free (51.00) | no data | M1-M3, PS, G1-G3 |

DIFF a, board at XF 51.00 / YC 11.43 with the parts of plan A: if the whole +0.4 is on the pin 1 side, the housing edge
is y 4.48 and covers R80-2 by 0.17 (BODY_MAX says 0.03 gap). If the whole +0.3 is at the rear, it is x 36.65 and covers
the C98-2 / C142-2 lands by 0.10 (BODY_MAX says 0.05 gap).
DIFF b, board: x 44.55..47.15, y 17.98..18.48, Bottom. No Bottom pad, track or via in it on the base board, no part
there in plan A. It ends 2.15 mm from the centre of hole D, so a screw head over 4.3 mm diameter enters it.
DIFF c, board: x 40.00..40.10, y 8.40..12.00, Bottom. No Bottom copper within 0.05 mm on the base board or in plan A
before routing. The line "smaller no-copper areas" in the pattern.py header is not exact.

Orientation: Molex and GCT show pin 1 on the cam side, left with the mouth up. On the Bottom with the mouth east,
px runs with +y, so contact 1 is at y 9.05 and contact 8 at y 16.75. Hirose page 9 (mouth down, pin 1 right) turns into
the same order; its pad 1 is at y 8.255 and pad 8 at y 15.955 on the present board. Both are top-mount types.

| Process | Molex | GCT | Source |
|---|---|---|---|
| Reflow peak | 250 +5/-10 C | 250 C (figure) | PS 12, GS 4 |
| Time near peak | 20-50 s above 220 C (Japanese text 30-50 s) | 20-40 s above 230 C | PS 12, GS 4 |
| Preheat | 150-190 C, 90 +-30 s | 150-200 C, 90-150 s | PS 12, GS 4 |
| Passes | 2 (test condition) | not stated | PS, GS |
| Stencil | 0.12 mm, 100 % aperture | not stated | PS 18 |
| Washing | not allowed | not stated | PS 15 |
| Iron after the two passes | 350 +-10 C, 3 +-1 s, two touches (part of test 4-3-14) | not stated | PS, item 4-3-14 |
| During reflow | no card inside, slider not locked | not stated | PS, item 2-8 |
| Lead and shell coplanarity | 0.10 mm | not read | M1 note 1 |
| Board warpage across the connector | 0.02 mm or less | not read | PS 14, item 2-2 |
| Pulling a locked card | can damage the mechanism | not read | PS, item 3-11 |
| Card retention force | 0.8 N minimum | not read | PS, item 4-2-4 |
| Lid to the end of a locked card | 0.3 mm or less | not read | PS, item 3-3 |
| MSL | not stated | not stated (vacuum bag, desiccant) | PS, G3 |
| Operating | -25..+85 C | -25..+85 C (GS), -25..+60 C (G1) | PS 2 |
| Mating cycles | 10000 | 5000 | PS, GS 3 |
| Detect switch | open = no card, closed = card | same | M1 note 4, G1 |

The seven rows from "Iron" to "Lid" were added on 2026-12-16 from the review of the saved board, whose reviewers read
the same sheets. The PDF is not in the repository. Its title block gives document PS-503398-002, part 001: the release
texts write PS-503398-002-001, the same document.
