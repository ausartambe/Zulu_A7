"""Hand geometry of plan C: supplies, ground ties, TDI and TCK.  Imported by make_plan.py; coordinates in board mm."""
TOP, L2, L3, L4, L5, BOT = 'Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer'
XF, YC = 0.80, 12.90
STEP = {(TOP, L2): (0.30, 0.15), (L2, L3): (0.30, 0.15), (L3, L4): (0.27, 0.15), (L4, L5): (0.30, 0.15), (L5, BOT): (0.30, 0.15)}
ORDER = [TOP, L2, L3, L4, L5, BOT]


def T(net, layer, w, *xy):
    return [dict(net=net, layer=layer, w=w, x1=a, y1=b, x2=c, y2=d) for (a, b), (c, d) in zip(xy, xy[1:])]


def stack(net, x, y, a, b):
    """one object per step from layer a down to layer b"""
    i, j = ORDER.index(a), ORDER.index(b)
    out = []
    for p, q in zip(ORDER[i:j], ORDER[i + 1:j + 1]):
        s, h = STEP[(p, q)]
        out.append({'net': net, 'x': x, 'y': y, 'size': s, 'hole': h, 'from': p, 'to': q})
    return out


def through(net, x, y):
    return [{'net': net, 'x': x, 'y': y, 'size': 0.35, 'hole': 0.20, 'from': TOP, 'to': BOT}]


tracks, vias = [], []
# ---------------------------------------------------------------- VU, Top: from the two through vias beside U8-24 east under the socket
tracks += T('VU', TOP, 0.40, (5.325, 9.425), (5.405, 9.345))
tracks += T('VU', TOP, 0.40, (5.85, 8.85), (5.85, 9.345))
tracks += T('VU', TOP, 0.55, (5.405, 9.345), (7.725, 9.345), (7.87, 9.20))                   # 0.55 is what fits between U8-25's stack and area 0
tracks += T('VU', TOP, 0.80, (7.87, 9.20), (8.27, 9.20), (9.20, 8.27))
tracks += T('VU', TOP, 1.30, (9.20, 8.27), (11.55, 8.27))
tracks += T('VU', TOP, 0.80, (11.55, 8.27), (11.72, 8.27), (12.45, 9.00), (12.45, 10.15))  # between areas 2 and 7 into the free window
tracks += T('VU', TOP, 0.40, (12.45, 9.05), (12.875, 9.05))                                # centred joint to the through via to the Bottom (L1, X2-22)
tracks += T('VU', TOP, 0.90, (9.65, 8.00), (9.65, 5.93))                                  # U8-18's stack to C160's
# Top to L3: the east pair feeds the wide L3 piece to U8-11 and C148, the west pair the new L3 band to U8-5 / C167 and U8-1 / -28
for x, y in ((12.15, 9.75), (12.45, 10.15), (9.30, 8.50), (9.80, 8.50)):
    vias += stack('VU', x, y, TOP, L3)
tracks += T('VU', L3, 1.50, (9.30, 8.50), (9.30, 9.90))
tracks += T('VU', L3, 1.10, (9.30, 9.90), (9.08, 10.12), (9.08, 11.07), (8.475, 11.675))
vias += stack('VU', 8.475, 11.675, L3, BOT) + stack('VU', 9.30, 11.50, L3, BOT)
tracks += T('VU', L3, 1.10, (9.30, 9.20), (8.50, 9.20), (7.10, 10.60))
vias += stack('VU', 7.00, 10.50, L3, BOT)
# ---------------------------------------------------------------- USB5V0, Top: east and south of the socket
tracks += T('USB5V0', TOP, 0.40, (21.225, 19.10), (15.85, 19.10), (15.50, 18.75), (15.50, 5.75), (14.90, 5.15), (6.85, 5.15))
tracks += T('USB5V0', TOP, 0.30, (6.85, 5.15), (6.40, 5.60), (6.40, 7.25))
tracks += T('USB5V0', TOP, 0.40, (5.90, 7.25), (6.40, 7.25), (6.95, 7.80), (6.95, 8.75))
# ---------------------------------------------------------------- TDI along the west edge
tracks += T('TDI', TOP, 0.0762, (1.05, 20.30), (1.05, 5.70), (2.70, 4.05), (8.025, 4.05), (8.575, 4.60))
# ---------------------------------------------------------------- ground and 3.3 V ties
for x, y in ((1.65, 6.65), (2.60, 6.65), (12.50, 6.42), (14.40, 6.42), (12.50, 19.38), (14.40, 19.38), (2.20, 16.02), (14.66, 8.73)):
    vias += stack('GND', x, y, TOP, L2)
vias += stack('VCC3V3', 2.20, 13.82, TOP, L5)
vias += through('GND', 3.62, 12.35)                                                        # R103-2
tracks += T('GND', BOT, 0.30, (3.20, 12.35), (3.62, 12.35))
vias += stack('GND', 6.45, 17.60, L2, BOT)                                                 # C168-1, with C161-1 tied to it
tracks += T('GND', BOT, 0.30, (5.40, 17.275), (6.15, 17.275))
vias += stack('GND', 6.775, 5.95, L2, BOT)                                                 # R114-2, the old place without a Top land
vias += stack('GND', 8.90, 19.40, L2, BOT)                                                 # U7-2
tracks += T('GND', BOT, 0.20, (12.35, 8.55), (12.20, 8.40), (11.60, 8.40))              # R116-2 to the tie of U8-13

# base copper that goes besides what conflicts.py lists: everything of (net, layer or None) wholly inside the box
DROP = [('USB5V0', None, 5.5, 5.4, 17.3, 9.1), ('GND', None, 15.4, 11.3, 15.8, 18.3), ('GND', TOP, 0.84, 5.9, 2.06, 6.26),
        ('GND', None, 11.85, 8.3, 12.46, 8.7),
        # PWR_CHRG: the Top hop under the new VU copper and the L3 run over the new VU band
        ('PWR_CHRG', TOP, 7.8, 7.4, 8.8, 8.9), ('PWR_CHRG', L3, 8.4, 8.4, 13.95, 14.9)]
# via steps that stay although their box is dropped: (net, x, y, from, to)
KEEP = [('USB5V0', 5.9, 7.25), ('USB5V0', 6.95, 8.80)]
