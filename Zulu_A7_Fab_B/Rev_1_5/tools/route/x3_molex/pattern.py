"""Molex 503398-1892 microSD push-push socket: land pattern, body and no-copper areas, and the map onto the Fab B board.

The tables are those of Asar_feather/Rev_3/tools/route/x3_molex/pattern.py (checked there against Molex SD-503398-003,
drawing_check.md); only the board map differs.  Pattern frame (mm): px across, 0 = the outer edge of the left shell pads
(cam side) seen on the component side with the card mouth up; py = distance back from the front edge of the front shell pads.

Pads 1-8 contacts; G1-G4 shell; A = detect switch (no net); B = detect lever (GND, Molex note 7).
Board map for X3 on the TOP with the mouth WEST (the mouth-up view turned 90 degrees counter-clockwise, no mirror):
x = XF + 0.5 + py, y = YC + (px - 6.83).  XF = x of the housing front (> 0 = inside the board edge x = 0), YC = centre line
of the pads.  Contact 1 (SD-DAT2) is the southern one, contact 8 (SD-DAT1) the northern one, as on the 3M 2908 of Rev 5.
Altium: component origin (XF + 7.025, YC), Top, rotation 270 for the Asar footprint MOLEX-503398-1892 (its frame: mouth -Y,
pin 1 at +X; local x = 6.83 - px, y = py - 6.525).
"""
PITCH = 1.10
PADS = {}                                            # name: (px0, py0, px1, py1)
for _k in range(1, 9):
    _c = 4.45 + PITCH * (_k - 1)
    PADS[str(_k)] = (round(_c - 0.35, 4), 0.35, round(_c + 0.35, 4), 1.45)
PADS['G1'] = (0.00, 0.00, 1.14, 1.83)                # front left shell
PADS['G2'] = (12.80, 0.00, 13.66, 2.80)              # front right shell
PADS['G3'] = (0.00, 10.50, 0.70, 13.83)              # rear left shell
PADS['G4'] = (12.96, 10.50, 13.66, 13.83)            # rear right shell
PADS['A'] = (6.40, 13.05, 7.45, 13.83)               # detect switch
PADS['B'] = (2.21, 12.90, 3.11, 13.83)               # detect lever
NETS = {'1': 'SD-DAT2', '2': 'SD-DAT3', '3': 'SD-CMD', '4': 'VCC3V3', '5': 'SD-CLK', '6': 'GND', '7': 'SD-DAT0',
        '8': 'SD-DAT1', 'G1': 'GND', 'G2': 'GND', 'G3': 'GND', 'G4': 'GND', 'A': '', 'B': 'GND'}
KO = [(3.66, 2.80, 12.80, 7.80), (12.80, 2.80, 13.66, 10.50), (3.01, 7.80, 12.96, 10.50), (7.40, 10.40, 12.96, 11.65),
      (5.10, 11.65, 12.96, 13.05), (5.10, 13.05, 6.40, 13.83), (0.00, 5.40, 0.70, 7.80), (1.595, 11.10, 2.145, 13.25),
      (3.61, 12.90, 4.16, 13.45)]                    # pattern prohibition areas (hatched)
BODY = (0.28, -0.50, 13.38, 13.55)                   # nominal 13.10 x 14.05; width +0.4/-0.2, depth +-0.3
BODY_MAX = (0.08, -0.65, 13.58, 13.70)               # tolerance shared equally between the two ends
NOTE9 = (13.38, 3.35, 13.88, 5.95)                   # Molex note 9: no parts here, a reversed card pokes out of the shell
BODY_WORST = (-0.12, -0.80, 13.78, 13.85)            # every tolerance on one side at a time (the drawing gives no split)
CARD_CX = 13.38 - 5.72                               # card centre line
HEIGHT, HEIGHT_MAX = 1.28, 1.40
EJECT = 6.20                                         # card end past the housing front, ejected; 2.80 locked, 1.90 pushed



def tf(b, xf, yc):
    """pattern box -> board box (x0, y0, x1, y1), Top, mouth west"""
    return tuple(round(v, 4) for v in (xf + 0.5 + b[1], yc + b[0] - 6.83, xf + 0.5 + b[3], yc + b[2] - 6.83))


def board(xf, yc):
    return {'pads': {k: tf(b, xf, yc) for k, b in PADS.items()}, 'ko': [tf(b, xf, yc) for b in KO],
            'body': tf(BODY, xf, yc), 'body_max': tf(BODY_MAX, xf, yc), 'note9': tf(NOTE9, xf, yc),
            'body_worst': tf(BODY_WORST, xf, yc)}
