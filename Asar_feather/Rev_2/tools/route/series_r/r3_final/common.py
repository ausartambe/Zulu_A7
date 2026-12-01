"""r3_north_C shared helpers (approach C: global negotiated re-route of the U1-U3 north corridor)."""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SR = os.path.normpath(os.path.join(HERE, '..'))
TOOLS = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, TOOLS)
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
T, L3, L4, BOT = 'Top Layer', 'L3-SIG', 'L4-SIG', 'Bottom Layer'
W = 0.0762
WI = 0.10
START = os.path.join(SR, 'r2_merged', 'model_placed.json')
S1FIX = os.path.join(SR, 'r2_review', 'fix_cclk_dead_stack.json')
BALL = {0: 'A8', 1: 'B9', 2: 'B8', 3: 'C9', 4: 'C8', 5: 'D9', 6: 'D8', 7: 'E9'}
BALLXY = {0: (31.8, 13.83), 1: (32.6, 14.63), 2: (32.6, 13.83), 3: (33.4, 14.63), 4: (33.4, 13.83), 5: (34.2, 14.63),
          6: (34.2, 13.83), 7: (35.0, 14.63)}
U1BALL = {0: 'V2', 1: 'U1', 2: 'U4', 3: 'W2', 4: 'U5', 5: 'W3', 6: 'V3', 7: 'U7'}
OFF = {0: ((-0.3, 0), (0.3, 0)), 90: ((0, -0.3), (0, 0.3)), 180: ((0.3, 0), (-0.3, 0)), 270: ((0, 0.3), (0, -0.3))}
RIPNETS = ['D%d' % i for i in range(8)] + ['A2', 'A3', 'BS1', 'LDQM', 'RAS#', 'WE#', 'A0', 'A1']
PARTIAL = ['SD-CMD', 'CHAN20', 'FLASH-D01']
SDRAM = set(['D%d' % i for i in range(16)] + ['SDRAM-D%d' % i for i in range(16)] + ['A%d' % i for i in range(13)] +
            ['BS0', 'BS1', 'CAS#', 'RAS#', 'WE#', 'CKE', 'LDQM', 'UDQM', 'SDRAM-CS#', 'SDRAM-CLK'])


def r4(v):
    return round(v, 4)


def tk(t):
    return (t['net'], t['layer'], frozenset([(round(t['x1'], 3), round(t['y1'], 3)), (round(t['x2'], 3), round(t['y2'], 3))]))


def vspan(v):
    return v.get('span') or STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]


def vk(v):
    sp = vspan(v)
    return (v['net'], round(v['x'], 3), round(v['y'], 3), sp[0], sp[-1])


def apply(M, plan):
    rm = {tk(t) for t in plan.get('remove', [])}
    M['tracks'] = [t for t in M['tracks'] if tk(t) not in rm]
    rv = {vk(v) for v in plan.get('remove_vias', [])}
    M['vias'] = [v for v in M['vias'] if vk(v) not in rv]
    M['tracks'] = M['tracks'] + [dict(t) for t in plan.get('tracks', [])]
    M['vias'] = M['vias'] + [dict(v, span=vspan(v)) for v in plan.get('vias', [])]
    return M


def wid(net, layer):
    return WI if (net in SDRAM and layer != T) else W


def trk(net, a, b, layer=T, w=None):
    return dict(net=net, layer=layer, w=wid(net, layer) if w is None else w, x1=r4(a[0]), y1=r4(a[1]), x2=r4(b[0]), y2=r4(b[1]))


def path(net, pts, layer=T, w=None):
    return [trk(net, pts[i], pts[i + 1], layer, w) for i in range(len(pts) - 1) if
            (abs(pts[i][0] - pts[i + 1][0]) > 1e-9 or abs(pts[i][1] - pts[i + 1][1]) > 1e-9)]


def via(net, x, y, fr, to):
    size = 0.27 if (fr, to) == (L3, L4) else 0.30
    return {'net': net, 'x': r4(x), 'y': r4(y), 'size': size, 'hole': 0.15, 'from': fr, 'to': to}


def stack(net, x, y, fr, to):
    """single-level via objects from layer fr down to layer to"""
    i, j = STACK.index(fr), STACK.index(to)
    if i > j:
        i, j = j, i
    return [via(net, x, y, STACK[k], STACK[k + 1]) for k in range(i, j)]


def load(p):
    return json.load(open(p))


def save(o, p, indent=None):
    json.dump(o, open(p, 'w'), indent=indent)


def plen(pts):
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))
