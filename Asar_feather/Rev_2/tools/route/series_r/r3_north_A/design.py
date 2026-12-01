"""r3_north_A hand copper (approach A). Imported by prep.py / build.py.
All new track segments are 0/45/90. Coordinates board mm, y up."""
from common import *

# ---------------- SDRAM-Dn stubs, U3 ball -> R pad 1 (Top, 3 mil) ----------------
STUBS = {
    1: [(32.60, 14.63), (31.52, 15.71), (31.52, 15.73)],
    4: [(33.40, 13.83), (33.00, 14.23), (33.00, 14.87), (32.14, 15.73)],
    3: [(33.40, 14.63), (33.40, 15.09), (32.76, 15.73)],
    6: [(34.20, 13.83), (33.80, 14.23), (33.80, 15.31), (33.38, 15.73)],
    5: [(34.20, 14.63), (34.20, 15.53), (34.00, 15.73)],
    7: [(35.00, 14.63), (34.62, 15.01), (34.62, 15.73)],
    0: [(31.80, 13.83), (31.21, 13.83), (30.36, 14.68)],
    2: [(32.60, 13.83), (32.25, 14.18), (31.50, 14.18), (30.36, 15.32)],
}
PAD2_STACK = {1: L4, 4: L4, 3: L4, 6: L4, 5: L4, 7: L4}     # bit -> deepest layer of the pad-2 via stack

# ---------------- collateral ----------------
FLASH_D01_REMOVE = [((30.175, 13.675), (30.772, 14.272)), ((30.75, 14.25), (31.575, 13.45))]
FLASH_D01_NEW = [(30.175, 13.675), (30.25, 13.60), (31.425, 13.60), (31.575, 13.45)]

# CHAN20 (XADC): its L3 diagonal (33.05,15.75)->(34.60,17.30) on x - y = 17.3 crosses under the pad-2 stacks; the
# jog keeps the horizontal to x 33.69, rises between the D6 and D5 stacks, runs x - y = 17.09 and steps back east
CHAN20_OLD = ((33.05, 15.75), (38.325, 21.025))
CHAN20_NEW = [(33.05, 15.75), (33.69, 15.75), (33.69, 16.60), (34.39, 17.30), (34.60, 17.30), (38.325, 21.025)]

# C143-2 GND hop: L2 -> Bottom stack at the north edge of the C143-2 pad
GND_OLD_VIAS = [(31.7, 15.2), (32.0999, 15.2)]
GND_OLD_TRACK = ((31.7, 15.2), (32.1, 15.2))
GND_NEW = (32.45, 16.62)

# SD-CMD: R35-1 drops through the R123/R122 pad-2 gap onto the strip centre lane (y 16.03, between the pad rows),
# runs east under the bodies, steps past NODE_P0 and drops to L3 at (34.95,15.125) on its kept L3 diagonal to X3-3
SDCMD_TOP = [(32.45, 16.85), (32.45, 16.03), (34.85, 16.03), (34.95, 15.93), (34.95, 15.125)]
SDCMD_VIA = (34.95, 15.125)
SDCMD_L3_OLD = ((34.7701, 15.3049), (36.05, 14.025))
SDCMD_L3_NEW = [(34.95, 15.125), (36.05, 14.025)]

# ---------------- U1-side escape pieces (hand: the router's raster cannot use U1's 0.5 mm lanes) ----------------
U1_HAND = {
    'D2': [(T, [(27.775, 15.175), (29.25, 15.175)])],                     # lane U/V (was lane V/W)
    'D6': [(T, [(27.90, 15.43), (28.145, 15.675), (29.25, 15.675)])],     # V3 out along lane V/W
    'D3': [(T, [(28.40, 15.93), (28.67, 16.20), (29.25, 16.20)])],        # W2 north-east
    'D5': [(T, [(27.90, 15.93), (28.15, 16.18), (28.35, 16.38), (29.25, 16.38)])],
    'WE#': [(T, [(28.775, 14.175), (29.25, 14.175)])],
    'A2': [(L3, [(28.45, 14.875), (29.20, 14.875)])],
    'LDQM': [(L4, [(27.4905, 15.825), (29.20, 15.825)])],
}
