"""Placement variants for R119-R126 and their hand-drawn SDRAM-Dn stubs (U3 ball -> pad 1, Top, 0/45/90).

Strip (all variants): rot 90 (pad 1 south), centre y 16.03, x 31.52 + 0.62 k (k = 0..5) -- the six sites north of U3
between U3's west silk edge (pad >= 0.26 from its cap) and NODE_P0's Top track at x 34.90; pad 1 at y 15.73.
Stub order on Top follows the source x order (B9, channel x 33.0, C9, channel 33.8, D9, E9) so no two stubs cross.
Gap column (rot 180, pad 1 east) at x 30.03 (legal rot-0/180 band x 30.00-30.05, y >= 13.80 from the r2 site screen).
  P1  : gap D0 y 14.68, D2 y 15.32 (round-2 north_B choice)
  P6  : gap D0 y 14.06, D2 y 14.68
  P6b : gap D0 y 13.83 (stub is one straight run along y 13.83), D2 y 14.45
  P9  : gap parts rot 90 (pad 1 south) at x 30.30 (legal rot-90 band x 30.10-30.35): D0 centre y 13.90, D2 14.82
        (pitch 1.12: 0.92 body pitch would leave 0.02 between D0 pad 2 and D2 pad 1, under the 0.10 mask web) -- leaves x 29.03-29.92 free for the vias of U1's east-column Top exits   <- chosen (compare.py)
D2 leaves B8 on the y 14.18 lane between A8 (top 14.03) and A9's VCC3V3 dog-bone via (31.775, 14.475; bottom 14.325).
"""
S0, PITCH, ROWY = 31.52, 0.62, 16.03
GX = 30.03
STRIP = {'R120': 1, 'R123': 4, 'R122': 3, 'R125': 6, 'R124': 5, 'R126': 7}   # ref: bit, west -> east = site k
STRIP_ORDER = ['R120', 'R123', 'R122', 'R125', 'R124', 'R126']
VARIANTS = {'P1': {'R119': 14.68, 'R121': 15.32}, 'P6': {'R119': 14.06, 'R121': 14.68},
            'P6b': {'R119': 13.83, 'R121': 14.45},
            'P9': {'R119': 13.90, 'R121': 15.02}}          # rot 90 (pad 1 south) at x 30.30; pitch 1.10 (pad gap 0.20 = 0.10 mask web)
GAPROT = {'P1': (180, GX), 'P6': (180, GX), 'P6b': (180, GX), 'P9': (90, 30.30)}
CHOSEN = 'P9'
OFF = {0: ((-0.3, 0), (0.3, 0)), 90: ((0, -0.3), (0, 0.3)), 180: ((0.3, 0), (-0.3, 0)), 270: ((0, 0.3), (0, -0.3))}


def parts(var=CHOSEN):
    """{ref: (bit, rot, cx, cy)}"""
    P = {}
    for k, ref in enumerate(STRIP_ORDER):
        P[ref] = (STRIP[ref], 90, round(S0 + k * PITCH, 3), ROWY)
    rot, gx = GAPROT[var]
    P['R119'] = (0, rot, gx, VARIANTS[var]['R119'])
    P['R121'] = (2, rot, gx, VARIANTS[var]['R121'])
    return P


def pad_xy(P, ref, n):
    bit, rot, x, y = P[ref]
    (a, b), (c, d) = OFF[rot]
    return (round(x + a, 4), round(y + b, 4)) if n == 1 else (round(x + c, 4), round(y + d, 4))


def stubs(var=CHOSEN):
    """{bit: [points]} U3 ball centre -> pad 1 centre (or a point inside pad 1), all on Top"""
    P = parts(var)
    p1 = {P[r][0]: pad_xy(P, r, 1) for r in P}
    y1 = p1[1][1]                          # strip pad-1 y (15.73)
    S = {
        1: [(32.60, 14.63), (32.60, round(y1 - (32.60 - p1[1][0]), 4)), p1[1]],
        4: [(33.40, 13.83), (33.00, 14.23), (33.00, round(y1 - (33.00 - p1[4][0]), 4)), p1[4]],
        3: [(33.40, 14.63), (33.40, round(y1 - (33.40 - p1[3][0]), 4)), p1[3]],
        6: [(34.20, 13.83), (33.80, 14.23), (33.80, round(y1 - (33.80 - p1[6][0]), 4)), p1[6]],
        5: [(34.20, 14.63), (34.20, round(y1 - (34.20 - p1[5][0]), 4)), p1[5]],
        7: [(35.00, 14.63), (p1[7][0], round(14.63 + 35.00 - p1[7][0], 4)), p1[7]],
    }
    gy0, gy2 = p1[0][1], p1[2][1]
    if P['R119'][1] == 90:                 # P9: west along y 13.83, 45 deg down into pad 1 (30.30, 13.60)
        S[0] = [(31.80, 13.83), (round(p1[0][0] + (13.83 - gy0), 4), 13.83), p1[0]]
    elif abs(gy0 - 13.83) < 1e-9:
        S[0] = [(31.80, 13.83), p1[0]]
    else:                                  # west along y 13.83, then 45 deg up into pad 1
        S[0] = [(31.80, 13.83), (round(p1[0][0] + (gy0 - 13.83), 4), 13.83), p1[0]]
    # D2: B8 -> (32.25, 14.18) -> west on the y 14.18 lane to x 31.65 -> 45 deg up to the site row -> west to pad 1
    xd = round(31.65 - (gy2 - 14.18), 4)
    S[2] = [(32.60, 13.83), (32.25, 14.18), (31.65, 14.18), (xd, gy2), p1[2]]
    return S


if __name__ == '__main__':
    import math
    for v in VARIANTS:
        S = stubs(v)
        L = {b: sum(math.hypot(q[0] - p[0], q[1] - p[1]) for p, q in zip(pts, pts[1:])) for b, pts in S.items()}
        print(v, ' '.join('D%d %.3f' % (b, L[b]) for b in sorted(L)), 'worst %.3f' % max(L.values()))
