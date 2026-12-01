"""Round 2, north half (bits 0-7), r2_north_A: placement, hand SDRAM-Dn stubs, pad-2 via stacks and hand Dn pieces.
Imported by prep.py, gates.py and the checks.

Placement (U3's north silk segment cut to a 0.30 mm NW corner tick; body rule 0.26 to U3's body top y 15.43 and to
the R6-R14 row bodies at y 16.72 fixes the row centre at y 16.03; the west silk edge box (x <= 30.925, y <= 15.655)
fixes the first pad at x >= 31.335; NODE_P0's Top track at x 34.90 (XADC, not touched) fixes the last pad at
x <= 34.636).  0.62 mm body pitch (0.36 + 0.26) leaves room for SIX rot-90 parts in the strip, not eight:
  row, rot 90 (pad 1 south, y 15.73), centres y 16.03, x 31.52 + 0.62 k:
      R120 D1 | R123 D4 | R122 D3 | R125 D6 | R124 D5 | R126 D7
      (the order of their stub sources: B9, channel x 33.0, C9, channel x 33.8, D9, E9)
  D0 and D2 cannot reach the row (D2 would have to pass under R120's pad, D0 would cross D2), so they take the two
  sites at the north end of the U1-U3 gap, west of the silk edge, rot 180 (pad 1 east):
      R121 D2 at (30.06, 15.32)    R119 D0 at (30.06, 14.68)
  R119-2 sits on the y 14.68 lane between U1's T and U rows: D0 runs on Top along it, up the x 28.65 channel between
  U1's columns 1 and 2 and into V2 (no via); D1 leaves U1-U1 north-east to a Top-L3 stack at (29.38, 15.20) (L3
  there clears A2's L3 run by 0.10); D2 runs from R121-2 into its kept V/W-lane escape at (29.025, 15.675).
"""

S0, PITCH, ROWY = 31.52, 0.62, 16.03
PARTS = {          # ref: (bit, rot, centre x, centre y)
    'R120': (1, 90, round(S0 + 0 * PITCH, 3), ROWY),
    'R123': (4, 90, round(S0 + 1 * PITCH, 3), ROWY),
    'R122': (3, 90, round(S0 + 2 * PITCH, 3), ROWY),
    'R125': (6, 90, round(S0 + 3 * PITCH, 3), ROWY),
    'R124': (5, 90, round(S0 + 4 * PITCH, 3), ROWY),
    'R126': (7, 90, round(S0 + 5 * PITCH, 3), ROWY),
    'R121': (2, 180, 30.06, 15.32),
    'R119': (0, 180, 30.06, 14.68),
}
PARTS = {k: v for k, v in PARTS.items() if k in ('R119', 'R121')}     # r3g: gap parts only
OFF = {0: ((-0.3, 0), (0.3, 0)), 90: ((0, -0.3), (0, 0.3)), 180: ((0.3, 0), (-0.3, 0)), 270: ((0, 0.3), (0, -0.3))}
LASER, BURIED = (0.30, 0.15), (0.27, 0.15)
W = 0.0762
WI = 0.10     # SDRAM nets on L3/L4/Bottom


def pad_xy(ref, n):
    bit, rot, x, y = PARTS[ref]
    (a, b), (c, d) = OFF[rot]
    return (round(x + a, 4), round(y + b, 4)) if n == 1 else (round(x + c, 4), round(y + d, 4))


def _p1(ref):
    return pad_xy(ref, 1)


# SDRAM-Dn stubs, U3 ball centre -> pad 1 centre, every segment at 0/45/90 degrees
_y1 = round(ROWY - 0.3, 4)
STUBS_ALL = {
    1: [('Top Layer', [(32.60, 14.63), (32.60, round(_y1 - (32.60 - _p1('R120')[0]), 4)), _p1('R120')])],
    4: [('Top Layer', [(33.40, 13.83), (33.00, 14.23), (33.00, round(_y1 - (33.00 - _p1('R123')[0]), 4)), _p1('R123')])],
    3: [('Top Layer', [(33.40, 14.63), (33.40, round(_y1 - (33.40 - _p1('R122')[0]), 4)), _p1('R122')])],
    6: [('Top Layer', [(34.20, 13.83), (33.80, 14.23), (33.80, round(_y1 - (33.80 - _p1('R125')[0]), 4)), _p1('R125')])],
    5: [('Top Layer', [(34.20, 14.63), (34.20, round(_y1 - (34.20 - _p1('R124')[0]), 4)), _p1('R124')])],
    7: [('Top Layer', [(35.00, 14.63), (_p1('R126')[0], round(14.63 + 35.00 - _p1('R126')[0], 4)), _p1('R126')])],
    0: [('Top Layer', [(31.80, 13.83), (round(_p1('R119')[0] + (_p1('R119')[1] - 13.83), 4), 13.83), _p1('R119')])],
    # D2 runs west at y 14.18 between A8 (top 14.03) and A9's VCC3V3 dog-bone via (31.775, 14.475; bottom 14.325)
    2: [('Top Layer', [(32.60, 13.83), (32.25, 14.18), (round(_p1('R121')[0] + (_p1('R121')[1] - 14.18), 4), 14.18),
                       _p1('R121')])],
}

STUBS = {b: STUBS_ALL[b] for b in (0, 2)}

# collateral drawn by hand: FLASH-D01's Top V detour (peak at (30.77, 14.27)) sits across D0's stub; it is replaced by
# a straight run at y 13.60 into its via at (31.575, 13.45) (same ends, 0.62 mm shorter)
COLLATERAL_REMOVE = [
    dict(net='FLASH-D01', layer='Top Layer', w=0.0762, x1=30.175, y1=13.675, x2=30.772, y2=14.272),
    dict(net='FLASH-D01', layer='Top Layer', w=0.0762, x1=30.75, y1=14.25, x2=31.575, y2=13.45),
]
COLLATERAL_RUNS_PRED = {'FLASH-D01': [('Top Layer', [(30.175, 13.675), (30.25, 13.60), (31.425, 13.60), (31.575, 13.45)])],
    # WE# (U1-V5 -> U3-F9): its Top weave through U3's balls is gone (the stubs fill those channels), so it leaves U1
    # on the R/T lane as before, crosses the gap on Top at y 14.025, drops to L4 at (30.35, 14.275), runs under U3 at
    # y 14.15 (between A1 at 13.875 and A2 / VCC3V3 at 14.55 / 14.475) and comes up between D8/E8/D9/E9 at
    # (34.60, 14.23) into F9 along the row 8/9 lane
    'WE#': [('Top Layer', [(28.50, 13.675), (28.65, 13.825), (28.65, 14.05), (28.775, 14.175), (29.15, 14.175),
                           (29.30, 14.025), (30.10, 14.025), (30.35, 14.275)]),
            ('L4-SIG', [(30.35, 14.275), (30.475, 14.15), (34.52, 14.15), (34.60, 14.23)]),
            ('Top Layer', [(34.60, 14.23), (35.40, 14.23), (35.80, 14.63)])],
    # A3 (U1-T1 -> U3-J7): T1 is boxed in by WE# (south) and D0 (north); it drops to L3 at (29.40, 14.40), the router
    # takes it from there
    'A3': [('Top Layer', [(28.90, 14.43), (28.93, 14.40), (29.40, 14.40)])],
}
COLLATERAL_RUNS = {'FLASH-D01': COLLATERAL_RUNS_PRED['FLASH-D01']}
COLLATERAL_VIAS_PRED = [('WE#', 30.35, 14.275, 'Top Layer', 'L2-GND', 0.30, 0.15), ('WE#', 30.35, 14.275, 'L2-GND', 'L3-SIG', 0.30, 0.15),
                   ('WE#', 30.35, 14.275, 'L3-SIG', 'L4-SIG', 0.27, 0.15),
                   ('WE#', 34.60, 14.23, 'Top Layer', 'L2-GND', 0.30, 0.15), ('WE#', 34.60, 14.23, 'L2-GND', 'L3-SIG', 0.30, 0.15),
                   ('WE#', 34.60, 14.23, 'L3-SIG', 'L4-SIG', 0.27, 0.15),
                   ('A3', 29.40, 14.40, 'Top Layer', 'L2-GND', 0.30, 0.15), ('A3', 29.40, 14.40, 'L2-GND', 'L3-SIG', 0.30, 0.15)]

# Dn pieces drawn by hand (pad 2 -> U1 side) and the pad-2 via stacks (Top-L2-L3 lasers in the pad) that hand the
# row bits to the router on L3
DN_HAND_PRED = {
    0: [('Top Layer', [pad_xy('R119', 2), (28.65, 14.68), (28.65, 15.18), (28.40, 15.43)])],
    1: [('Top Layer', [(28.90, 14.93), (29.17, 15.20), (29.38, 15.20)]),
        # L4 bus, top lane: up the 45 degree line from the U1-side stack, east at y 16.10 under R120
        ('L4-SIG', [(29.38, 15.20), (30.28, 16.10), (31.52, 16.10), (31.52, 16.33)])],
    # L4 bus, middle lane (y 15.90): from D4's kept U1 fan-out end (29.0, 15.125), under D1's stack, up to R123
    4: [('L4-SIG', [(29.00, 15.125), (29.24, 14.885), (29.475, 14.885), (30.49, 15.90), (32.14, 15.90), (32.14, 16.33)])],
    # L4 bus, bottom lane (y 15.70): from D7's kept U1 fan-out end (29.125, 14.625) to R126
    7: [('L4-SIG', [(29.125, 14.625), (29.505, 14.625), (30.58, 15.70), (34.62, 15.70), (34.62, 16.33)])],
    # R121-2 -> D2's kept Top end at (29.025, 15.675) (U1-U4 escape)
    2: [('Top Layer', [pad_xy('R121', 2), (round(pad_xy('R121', 2)[0] - (15.675 - pad_xy('R121', 2)[1]), 4), 15.675),
                       (29.025, 15.675)])],
}
DN_HAND = {2: DN_HAND_PRED[2]}
PAD2_STACK_ROW = ['R120', 'R123', 'R122', 'R125', 'R124', 'R126']
DN_HAND_VIAS_PRED = [(1, 29.38, 15.20, 'Top Layer', 'L2-GND', 0.30, 0.15), (1, 29.38, 15.20, 'L2-GND', 'L3-SIG', 0.30, 0.15),
                (1, 29.38, 15.20, 'L3-SIG', 'L4-SIG', 0.27, 0.15)] + [
                (b, x, 16.33, 'L3-SIG', 'L4-SIG', 0.27, 0.15) for b, x in ((1, 31.52), (4, 32.14), (7, 34.62))]  # (bit, x, y, from, to, size, hole); the pad-2 stacks are added by dn_hand_vias()


DN_HAND_VIAS = []
PAD2_STACK = []
GND_STACK = (32.45, 16.62)


COLLATERAL_VIAS = []


def pads():
    out = []
    for ref, (bit, rot, x, y) in PARTS.items():
        for n, net in ((1, 'SDRAM-D%d' % bit), (2, 'D%d' % bit)):
            px, py = pad_xy(ref, n)
            out.append(dict(ref=ref, pad=str(n), net=net, x=px, y=py, shape='rect', w=0.3, h=0.3,
                            layers=['Top Layer'], drill=0.0, plated=False))
    return out


def parts_json():
    out = []
    for ref, (bit, rot, x, y) in sorted(PARTS.items()):
        out.append(dict(ref=ref, bit=bit, net1='SDRAM-D%d' % bit, net2='D%d' % bit, rot=rot, centre=[x, y],
                        pad1=list(pad_xy(ref, 1)), pad2=list(pad_xy(ref, 2)),
                        pattern='R0201', layer='Top', value='22', mpn='RC0201FR-0722RL'))
    return out


def _tracks(runs, net):
    out = []
    for layer, pts in runs:
        w = W if layer == 'Top Layer' else WI
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            if abs(x1 - x2) < 1e-9 and abs(y1 - y2) < 1e-9:
                continue
            out.append(dict(net=net, layer=layer, w=w, x1=x1, y1=y1, x2=x2, y2=y2))
    return out


def stub_tracks():
    return [t for bit, runs in STUBS.items() for t in _tracks(runs, 'SDRAM-D%d' % bit)]


def dn_hand_tracks():
    return [t for bit, runs in DN_HAND.items() for t in _tracks(runs, 'D%d' % bit)]


def collateral_tracks():
    out = []
    for net, runs in COLLATERAL_RUNS.items():
        for layer, pts in runs:
            w = 0.1 if layer != 'Top Layer' and net in ('WE#', 'A3') else W
            out += [dict(t, w=w) for t in _tracks([(layer, pts)], net)]
    return out


def collateral_vias():
    return [dict(net=n, x=x, y=y, size=s, hole=h, **{'from': f}, to=t) for n, x, y, f, t, s, h in COLLATERAL_VIAS]


def dn_hand_vias():
    out = []
    for ref in PAD2_STACK:
        bit = PARTS[ref][0]
        x, y = pad_xy(ref, 2)
        for f, t in (('Top Layer', 'L2-GND'), ('L2-GND', 'L3-SIG')):
            out.append(dict(net='D%d' % bit, x=x, y=y, size=LASER[0], hole=LASER[1], **{'from': f}, to=t))
    for b, x, y, f, t, s, h in DN_HAND_VIAS:
        out.append(dict(net='D%d' % b, x=x, y=y, size=s, hole=h, **{'from': f}, to=t))
    return out


if __name__ == '__main__':
    import math
    for bit, runs in sorted(STUBS.items()):
        for layer, pts in runs:
            L = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))
            print('SDRAM-D%d %.3f mm' % (bit, L), pts)
    for t in dn_hand_tracks():
        print(t)
