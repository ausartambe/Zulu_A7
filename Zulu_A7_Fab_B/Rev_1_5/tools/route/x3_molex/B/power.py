"""Hand-laid part of plan B (supplies, ground, TDI) and the list of base copper that leaves.  Used by build.py.

YC 11.60 keeps four pieces of the base where they are: the 0.20 mm USB5V0 track north of the socket (y 19.10), the TCK laser and track
at (14.40, 18.725) (needs YC <= 11.655), the TDI track at y 4.60 south of pad G3 (needs YC >= 11.558) and the VU laser of C160 at
(9.20, 5.75) beside prohibition area 6 (needs YC <= 11.65).
"""
import math

T, L2, L3, L4, L5, B = 'Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer'
STACK = [T, L2, L3, L4, L5, B]
XF, YC = 0.80, 11.60
KO_MARGIN = 0.09


def line(net, layer, w, *pts):
    return [{'net': net, 'layer': layer, 'w': w, 'x1': a[0], 'y1': a[1], 'x2': b[0], 'y2': b[1]} for a, b in zip(pts, pts[1:])]


def through(net, x, y):
    return [{'net': net, 'x': x, 'y': y, 'size': 0.35, 'hole': 0.20, 'from': T, 'to': B}]


def stack(net, x, y, a, b):
    out = []
    for i in range(STACK.index(a), STACK.index(b)):
        core = STACK[i] == L3
        out.append({'net': net, 'x': x, 'y': y, 'size': 0.27 if core else 0.30, 'hole': 0.15, 'from': STACK[i], 'to': STACK[i + 1]})
    return out


def near(x, y, *pts):
    return any(math.hypot(x - a, y - b) < 0.004 for a, b in pts)


# ------------------------------------------------------------------------------------------------ what leaves (beyond conflicts.py)
def extra_removals(M, idle):
    rt, rv = [], []
    for t in M['tracks']:
        n, l = t['net'], t['layer']
        e = ((t['x1'], t['y1']), (t['x2'], t['y2']))
        if any(t is o for o in idle):
            rt.append(t)
        elif n == 'VU' and l == T and max(t['x1'], t['x2']) < 12.9 and min(t['y1'], t['y2']) > 7.4:
            rt.append(t)
        elif n == 'VU' and l == B and any(near(*p, (7.025, 11.175), (8.475, 11.675), (12.875, 9.05), (13.425, 8.5)) for p in e):
            rt.append(t)
        elif n == 'GND' and l == B and any(near(*p, (2.725, 11.725), (2.725, 11.975)) for p in e):
            rt.append(t)
        elif n == 'USB5V0' and l == T and max(t['x1'], t['x2']) < 8.2 and t['y1'] < 19.05:
            rt.append(t)
        elif n == 'TDI' and l == T and max(t['x1'], t['x2']) < 8.6:
            rt.append(t)
        elif n == 'USB5V0' and l == B and any(near(*p, (16.375, 7.275)) for p in e):
            rt.append(t)                                                            # end of the dead loop
        elif n == 'GND' and l == B and any(near(*p, (6.4, 9.775), (11.2, 9.775)) for p in e):
            rt.append(t)
    gone = [('GND', 15.6, 18.1), ('GND', 15.6, 17.2), ('GND', 15.6, 12.4), ('GND', 15.6, 11.5), ('GND', 2.9, 19.25), ('GND', 2.0, 19.25),
            ('GND', 1.9, 6.1), ('GND', 1.0, 6.1), ('GND', 5.1, 16.26), ('GND', 6.4, 9.775), ('GND', 11.2, 9.775), ('GND', 12.05, 8.5),
            ('VCC3V3', 5.1, 14.06), ('GND', 7.3, 4.675), ('USB5V0', 16.375, 7.275), ('VU', 5.325, 9.425), ('VU', 5.85, 8.85),
            ('VU', 7.025, 11.175), ('VU', 8.475, 11.675), ('VU', 12.875, 9.05)]
    for v in M['vias']:
        if any(v['net'] == n and near(v['x'], v['y'], (x, y)) for n, x, y in gone):
            rv.append(v)
        elif v['span'][0] in (T, L2) and v['span'][-1] in (L2, L3) and ((v['net'] == 'USB5V0' and near(v['x'], v['y'], (6.95, 8.8))) or (
                v['net'] == 'VU' and near(v['x'], v['y'], (11.925, 9.3)))):
            rv.append(v)                                                            # only the two upper lasers of these stacks go
    return rt, rv


# stacks whose upper steps alone leave: net, x, y, first layers of the steps that go
KEEP_LOWER = [('USB5V0', 6.95, 8.8, (T, L2)), ('VU', 11.925, 9.3, (T, L2)), ('GND', 8.275, 8.275, (T,))]


def copper():
    t, v = [], []
    # ---- X3 ground and 3V3 pads
    for x, y in ((1.65, 5.35), (2.60, 5.35), (1.90, 18.00), (3.40, 18.00), (12.50, 5.12), (14.40, 5.12), (12.50, 18.08), (14.40, 18.08),
                 (2.20, 14.72), (14.665, 7.43)):
        v += stack('GND', x, y, T, L2)
    v += stack('VCC3V3', 2.20, 12.52, T, L5)
    # ---- ground of Bottom parts whose through vias stood under the contacts or the housing: same place, without the Top land
    for x, y in ((2.325, 9.825), (3.10, 12.20), (4.275, 16.85), (6.275, 16.775), (8.575, 18.65), (7.30, 4.675),
                 (12.05, 8.50)):
        v += stack('GND', x, y, L2, B)
    # ---- U8-27 (SEQ) and U8-10 (DVCC) strapped to the exposed pad; their two stacks move into the pad, off the VU lane on L3
    t += line('GND', B, 0.2, (6.70, 9.85), (7.60, 9.85))
    t += line('GND', B, 0.2, (11.50, 9.85), (10.60, 9.85))
    v += stack('GND', 7.70, 8.20, L2, B)
    v += stack('GND', 10.50, 8.20, L2, B)
    # ---- VU trunk on L3
    for x, y in ((5.325, 9.425), (5.60, 9.10), (6.85, 10.40), (8.55, 11.61), (8.55, 12.10), (9.00, 11.83)):
        v += stack('VU', x, y, L3, B)
    t += line('VU', L3, 1.1, (5.325, 9.425), (5.785, 9.885), (9.40, 9.885))
    t += line('VU', L3, 1.1, (9.40, 9.35), (12.00, 9.35))
    t += line('VU', L3, 1.1, (9.12, 9.885), (9.12, 11.00), (8.56, 11.56))
    t += line('VU', L3, 1.1, (9.40, 9.885), (9.40, 7.45))
    t += line('VU', B, 0.4, (9.10, 11.83), (8.55, 11.83), (8.55, 12.10))
    t += line('VU', T, 0.4, (9.40, 7.45), (9.40, 5.75))
    # ---- USB5V0: round the west end of G2, down the mouth side, under contact 1 to C150 and on L3 to U8-25
    t += line('USB5V0', T, 0.4, (4.50, 19.10), (1.35, 19.10), (0.97, 18.72), (0.97, 8.93), (1.77, 8.13), (5.02, 8.13), (5.90, 7.25))
    t += line('USB5V0', L3, 1.1, (5.90, 7.25), (5.90, 7.65), (6.93, 8.68))
    # ---- TDI outside it
    t += line('TDI', T, 0.0762, (0.55, 20.40), (0.55, 6.95), (1.25, 6.25), (6.00, 6.25), (6.40, 5.85), (6.40, 4.85), (6.65, 4.60),
              (8.575, 4.60))
    return t, v
