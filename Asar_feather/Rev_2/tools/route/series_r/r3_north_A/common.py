"""r3_north_A shared helpers: start model, parts, plan diff."""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SR = os.path.normpath(os.path.join(HERE, '..'))
TOOLS = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, TOOLS)
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
T, L3, L4, B = 'Top Layer', 'L3-SIG', 'L4-SIG', 'Bottom Layer'
W = 0.0762
WI = 0.10
NORTH_BALLS = {'A8': 0, 'B9': 1, 'B8': 2, 'C9': 3, 'C8': 4, 'D9': 5, 'D8': 6, 'E9': 7}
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
OFF = {0: ((-0.3, 0), (0.3, 0)), 90: ((0, -0.3), (0, 0.3)), 180: ((0.3, 0), (-0.3, 0)), 270: ((0, 0.3), (0, -0.3))}


def pad_xy(ref, n):
    bit, rot, x, y = PARTS[ref]
    (a, b), (c, d) = OFF[rot]
    return (round(x + a, 4), round(y + b, 4)) if n == 1 else (round(x + c, 4), round(y + d, 4))


def ref_of_bit(b):
    return [r for r, v in PARTS.items() if v[0] == b][0]


def r4(v):
    return round(v, 4)


def tk(t):
    return (t['net'], t['layer'], frozenset([(round(t['x1'], 3), round(t['y1'], 3)), (round(t['x2'], 3), round(t['y2'], 3))]))


def vspan(v):
    return v.get('span') or STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]


def vk(v):
    sp = vspan(v)
    return (v['net'], round(v['x'], 3), round(v['y'], 3), sp[0], sp[-1])


def load(p):
    return json.load(open(p))


def save(o, p, indent=None):
    json.dump(o, open(p, 'w'), indent=indent)


def apply(M, plan):
    M = dict(M)
    rm = {tk(t) for t in plan.get('remove', [])}
    M['tracks'] = [t for t in M['tracks'] if tk(t) not in rm] + [dict(t) for t in plan.get('tracks', [])]
    rv = {vk(v) for v in plan.get('remove_vias', [])}
    M['vias'] = [v for v in M['vias'] if vk(v) not in rv] + [dict(v, span=vspan(v)) for v in plan.get('vias', [])]
    return M


def diff_plan(M, F):
    mk = {}
    for t in M['tracks']:
        mk.setdefault(tk(t), t)
    fk = {}
    for t in F['tracks']:
        fk.setdefault(tk(t), t)
    mv = {vk(v): v for v in M['vias']}
    fv = {vk(v): v for v in F['vias']}
    def pv(v):
        sp = vspan(v)
        o = {k: v[k] for k in ('net', 'x', 'y', 'size', 'hole')}
        o['from'], o['to'] = sp[0], sp[-1]
        return o
    return {'remove': [mk[k] for k in mk if k not in fk],
            'remove_vias': [pv(mv[k]) for k in mv if k not in fv],
            'tracks': [fk[k] for k in fk if k not in mk],
            'vias': [pv(fv[k]) for k in fv if k not in mv]}


def start_model():
    M = load(os.path.join(SR, 'r2_merged', 'model_placed.json'))
    fix = load(os.path.join(SR, 'r2_review', 'fix_cclk_dead_stack.json'))['remove_vias_add']
    rv = {vk(v) for v in fix}
    n0 = len(M['vias'])
    M['vias'] = [v for v in M['vias'] if vk(v) not in rv]
    assert n0 - len(M['vias']) == 2
    nb = 0
    for p in M['pads']:
        if p['ref'] == 'U3' and p['pad'] in NORTH_BALLS:
            assert p['net'] == 'D%d' % NORTH_BALLS[p['pad']], p
            p['net'] = 'SDRAM-D%d' % NORTH_BALLS[p['pad']]
            nb += 1
    assert nb == 8
    for ref, (bit, rot, x, y) in PARTS.items():
        for n, net in ((1, 'SDRAM-D%d' % bit), (2, 'D%d' % bit)):
            px, py = pad_xy(ref, n)
            M['pads'].append(dict(ref=ref, pad=str(n), net=net, x=px, y=py, shape='rect', w=0.3, h=0.3,
                                  layers=['Top Layer'], drill=0.0, plated=False))
    return M


def trk(net, a, b, layer=T, w=None):
    if w is None:
        w = W if layer == T else WI
    return dict(net=net, layer=layer, w=w, x1=r4(a[0]), y1=r4(a[1]), x2=r4(b[0]), y2=r4(b[1]))


def path(net, pts, layer=T, w=None):
    return [trk(net, pts[i], pts[i + 1], layer, w) for i in range(len(pts) - 1)
            if abs(pts[i][0] - pts[i + 1][0]) > 1e-9 or abs(pts[i][1] - pts[i + 1][1]) > 1e-9]


LASER, BURIED = (0.30, 0.15), (0.27, 0.15)


def stack(net, x, y, a, b):
    """via objects from layer a down to layer b (Top..Bottom), lasers on single steps, buried L3-L4"""
    i, j = STACK.index(a), STACK.index(b)
    out = []
    for k in range(i, j):
        f, t = STACK[k], STACK[k + 1]
        s, h = BURIED if (f, t) == (L3, L4) else LASER
        out.append(dict(net=net, x=r4(x), y=r4(y), size=s, hole=h, span=[f, t]))
    return out
