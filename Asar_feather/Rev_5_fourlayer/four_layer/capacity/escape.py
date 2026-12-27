"""Asar Rev 5 four-layer study: can U1 (XC7A35T CPG236, 0.5 mm pitch) escape on the layers each stack offers?

    python -B escape.py               -> escape.json, printed table

A max-flow per layer on the ball lattice (no router). Nodes: every ball site (vacant = passable, land = blocked unless it
is a source on this layer), every interstitial point (diagonal passage between four sites) and, where two adjacent sites
both carry a land, a gap node for a track squeezed between them. Capacities from geometry, track 0.0762 mm:
  vacant site  floor((1.0 - d - c) / (w + c))  (the 0.5 mm row channel between land rows)          c = 0.09: 3
  interstitial floor((0.7071 - d - c) / (w + c))  (between two diagonal lands)                         c = 0.09: 2
  gap          floor((0.5 - d - c) / (w + c))     (between two adjacent lands, d = 0.25/0.27)         c = 0.09: 0, 3 mil: 1
Sources: the balls assigned to the layer (1 unit each) plus the core power feeds, gathered in the empty moat (rings 4-6),
which is optimistic: it assumes the core power balls reach the moat and merge for free. Sinks: every node outside the
ball field. Bottom parts under U1 (13 capacitors, Rev 4 positions) block every node within w/2 + c of their pads.
Calibration: the same model on Rev 4's own via lands and escape layers (Top / L3 / L4) must escape every ball.
"""
import json
import math
import os
from collections import Counter, defaultdict

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import maximum_flow

HERE = os.path.dirname(os.path.abspath(__file__))
FL = os.path.dirname(HERE)
M = json.load(open(os.path.join(FL, 'rev4_model.json')))
P = 0.5
N = 19
WD = 0.0762
INF = 10 ** 6

U1 = [p for p in M['pads'] if p['ref'] == 'U1']
X0, Y0 = min(p['x'] for p in U1), min(p['y'] for p in U1)
BALL = {(round((p['x'] - X0) / P), round((p['y'] - Y0) / P)): p for p in U1}


def ring(i, j):
    return min(i, j, N - 1 - i, N - 1 - j) + 1


def cls(net):
    if net == 'GND':
        return 'G'
    if net in ('VCC3V3', 'VCC1V0', 'VCC1V8', 'VCCADC'):
        return net
    if not net or net.startswith('NetU1') or net.startswith('unconnected'):
        return '.'
    return 'S'


CAPS = [p for p in M['pads'] if p['layers'] == ['Bottom Layer'] and X0 - 0.3 < p['x'] < X0 + 9.3 and Y0 - 0.3 < p['y'] < Y0 + 9.3]


def xy(gi, gj):
    return X0 + gi * P, Y0 + gj * P


def blocked_by_caps(gi, gj, clr):
    x, y = xy(gi, gj)
    for p in CAPS:
        dx = max(abs(x - p['x']) - p['w'] / 2, 0)
        dy = max(abs(y - p['y']) - p['h'] / 2, 0)
        if math.hypot(dx, dy) < WD / 2 + clr:
            return True
    return False


def n_tracks(g, clr):
    return max(0, int(math.floor((g - clr) / (WD + clr) + 1e-9)))


def escape(lands, sources, clr, caps=False, moat_feed=0, d_default=0.25):
    """lands: {(i,j): land diameter}; sources: {(i,j): demand}; returns (flow, demand, failed source sites)"""
    idx = {}

    def nid(key):
        if key not in idx:
            idx[key] = len(idx)
        return idx[key]

    rows, cols, caps_ = [], [], []

    def edge(a, b, c):
        rows.append(a)
        cols.append(b)
        caps_.append(int(c))

    S, T = nid('S'), nid('T')
    inside = lambda gi, gj: 0 <= gi <= N - 1 and 0 <= gj <= N - 1        # noqa: E731
    sites = [(i, j) for i in range(-1, N + 1) for j in range(-1, N + 1)]
    inters = [(i + 0.5, j + 0.5) for i in range(-1, N) for j in range(-1, N)]
    kind = {}
    for s in sites:
        if s in sources:
            kind[s] = 'src'
        elif s in lands:
            kind[s] = 'land'
        elif caps and blocked_by_caps(s[0], s[1], clr):
            kind[s] = 'land'
        else:
            kind[s] = 'free'
    for q in inters:
        kind[q] = 'land' if caps and blocked_by_caps(q[0], q[1], clr) else 'inter'
    pos_cap = n_tracks(1.0 - d_default, clr)
    int_cap = n_tracks(0.7071 - d_default, clr)

    def node_in(k):
        return nid(('in',) + tuple(k))

    def node_out(k):
        return nid(('out',) + tuple(k))

    for k, t in kind.items():
        if t == 'free':
            edge(node_in(k), node_out(k), INF if not inside(*k) else pos_cap)
            if not inside(*k):
                edge(node_out(k), T, INF)
        elif t == 'inter':
            out_ = not (0 <= k[0] <= N - 1 and 0 <= k[1] <= N - 1)
            edge(node_in(k), node_out(k), INF if out_ else int_cap)
            if out_:
                edge(node_out(k), T, INF)
        elif t == 'src':
            edge(S, node_in(k), sources[k])
            edge(node_in(k), node_out(k), sources[k])

    def passable(k):
        return kind.get(k) in ('free', 'inter')

    def link(a, b):
        """a -> b and b -> a where allowed (a source only sends)"""
        ta, tb = kind.get(a), kind.get(b)
        if ta is None or tb is None:
            return
        if passable(a) and passable(b):
            edge(node_out(a), node_in(b), INF)
            edge(node_out(b), node_in(a), INF)
        elif ta == 'src' and passable(b):
            edge(node_out(a), node_in(b), INF)
        elif tb == 'src' and passable(a):
            edge(node_out(b), node_in(a), INF)

    for (i, j) in sites:
        for di, dj in ((1, 0), (0, 1)):
            link((i, j), (i + di, j + dj))
        for di, dj in ((0.5, 0.5), (0.5, -0.5), (-0.5, 0.5), (-0.5, -0.5)):
            link((i, j), (i + di, j + dj))
    # gap nodes between two adjacent land sites (sources count as lands for others)
    for (i, j) in sites:
        for di, dj in ((1, 0), (0, 1)):
            a, b = (i, j), (i + di, j + dj)
            if kind.get(a) in ('land', 'src') and kind.get(b) in ('land', 'src'):
                da = lands.get(a, d_default)
                db = lands.get(b, d_default)
                g = n_tracks(P - da / 2 - db / 2, clr)
                if g <= 0:
                    continue
                gk = ('gap', a, b)
                edge(nid(('in', gk)), nid(('out', gk)), g)
                if di:          # horizontal pair: flanking interstitials above and below
                    f1, f2 = (i + 0.5, j - 0.5), (i + 0.5, j + 0.5)
                else:
                    f1, f2 = (i - 0.5, j + 0.5), (i + 0.5, j + 0.5)
                for f in (f1, f2):
                    if kind.get(f) == 'inter':
                        edge(node_out(f), nid(('in', gk)), INF)
                        edge(nid(('out', gk)), node_in(f), INF)
    if moat_feed:
        mf = nid('MOAT')
        edge(S, mf, moat_feed)
        for k, t in kind.items():
            if t == 'free' and inside(*k) and 4 <= ring(int(k[0]), int(k[1])) <= 6:
                edge(mf, node_in(k), INF)
    n = len(idx)
    A = csr_matrix((np.array(caps_, dtype=np.int32), (np.array(rows), np.array(cols))), shape=(n, n))
    A.sum_duplicates()
    res = maximum_flow(A, S, T, method='dinic')
    F = res.flow.tocsr()
    failed = []
    for k, d in sources.items():
        f = F[S, node_in(k)]
        if f < d:
            failed.append([k, int(d - f)])
    mfail = 0
    if moat_feed:
        mfail = moat_feed - int(F[S, idx['MOAT']])
    demand = sum(sources.values()) + moat_feed
    return int(res.flow_value), demand, failed, mfail


def site_sets():
    by = defaultdict(list)
    for (i, j), p in BALL.items():
        by[(ring(i, j), cls(p['net']))].append((i, j))
    return by


BY = site_sets()


def sites_where(rings, classes):
    return [s for (r, c), ss in BY.items() if r in rings and c in classes for s in ss]


SIG = ('S',)
CORE = (7, 8, 9)
results = {}


def run(name, layer, lands, sources, moat_feed, caps):
    for clr in (0.09, 0.0762):
        f, d, failed, mfail = escape(lands, sources, clr, caps=caps, moat_feed=moat_feed)
        results['%s | %s | clr %.4f%s' % (name, layer, clr, ' | caps' if caps else '')] = {
            'escaped': f, 'demand': d, 'short': d - f, 'balls_failed': len(failed), 'moat_feed_short': mfail,
            'failed_sites_ring': dict(Counter(ring(*k) for k, _ in failed))}


# ---------------- A4: Top + Bottom; GND ties Top>L2, VCC3V3 ties Top>L2>L3 (no Bottom land)
r1 = sites_where((1,), SIG)
r23 = sites_where((2, 3), SIG) + sites_where((2, 3), ('VCC1V8', 'VCCADC'))
core_pwr = sites_where(CORE, ('VCC1V0', 'VCC1V8', 'VCCADC'))
landsA = {s: 0.25 for s in r23 + core_pwr}
srcA = {s: 1 for s in r23}
FEED_A = 3 + 1                     # VCC1V0 (3 lanes ~ a 0.5 mm feed) + core VCC1V8 (1); VCCADC is in ring 3
run('A4', 'Bottom (rings 2+3 + core power)', landsA, srcA, FEED_A, caps=True)
run('A4', 'Bottom (rings 2+3 + core power)', landsA, srcA, FEED_A, caps=False)
# A4 with 3-mil necks on Top: ring 2 leaves on Top between ring-1 pads, rings 3 + power on Bottom
landsTop = {s: 0.25 for s in BALL}
srcTop = {s: 1 for s in r1 + sites_where((2,), SIG + ('VCC1V8', 'VCCADC'))}
run('A4-neck', 'Top (rings 1+2)', landsTop, srcTop, 0, caps=False)
r3 = sites_where((3,), SIG + ('VCC1V8', 'VCCADC'))
landsA2 = {s: 0.25 for s in r3 + core_pwr}
run('A4-neck', 'Bottom (ring 3 + core power)', landsA2, {s: 1 for s in r3}, FEED_A, caps=True)
run('A4-neck', 'Bottom (ring 3 + core power)', landsA2, {s: 1 for s in r3}, FEED_A, caps=False)

# ---------------- C4: Top / L3 / Bottom; VCC3V3 is a routed net
r2c = sites_where((2,), SIG + ('VCC3V3', 'VCC1V8', 'VCCADC'))
r3c = sites_where((3,), SIG + ('VCC3V3', 'VCC1V8', 'VCCADC'))
core_c = sites_where(CORE, ('VCC1V0', 'VCC1V8', 'VCCADC', 'VCC3V3'))
landsL3 = {s: 0.27 for s in r2c + r3c + core_c}        # buried L2>L3 lands of every via that passes L3
run('C4', 'L3 (ring 2)', landsL3, {s: 1 for s in r2c}, 0, caps=False)
landsB = {s: 0.25 for s in r3c + core_c}
FEED_C = 3 + 1 + 3                 # VCC1V0, core VCC1V8, core VCC3V3 (14 balls)
run('C4', 'Bottom (ring 3 + core power)', landsB, {s: 1 for s in r3c}, FEED_C, caps=True)
run('C4', 'Bottom (ring 3 + core power)', landsB, {s: 1 for s in r3c}, FEED_C, caps=False)
r1c = sites_where((1,), SIG + ('VCC3V3',))
run('C4', 'Top (ring 1)', landsTop, {s: 1 for s in r1c}, 0, caps=False)


# ---------------- N4: conventional 4L (Top / GND / VCC3V3 / Bottom), through vias only. The smallest through via of the
# board (0.20 / 0.35, filled and capped via-in-pad) sits in every netted ball that needs a layer change: GND and VCC3V3
# balls (to reach the planes) and every ring-2/3 signal and power ball; ring-1 signals stay on Top. A through via is a
# land on Bottom too, so the GND/VCC3V3 ties fence the Bottom escape. (An interstitial through via cannot be used: its
# land may be at most 2 * (0.3536 - 0.125 - 0.0762) = 0.305 mm, smaller than 0.35.)
netted = [s for (r, c), ss in BY.items() if c != '.' for s in ss]
landsN = {s: 0.35 for s in netted if s not in r1}
srcN = {s: 1 for s in r23}
for clr in (0.09, 0.0762):
    f, d, failed, mfail = escape(landsN, srcN, clr, caps=True, moat_feed=FEED_A, d_default=0.35)
    results['N4 (non-HDI, through VIP 0.20/0.35) | Bottom (rings 2+3 + core power) | clr %.4f | caps' % clr] = {
        'escaped': f, 'demand': d, 'short': d - f, 'balls_failed': len(failed), 'moat_feed_short': mfail,
        'failed_sites_ring': dict(Counter(ring(*k) for k, _ in failed))}

# N4 with 3-mil Top necks taking ring 2 (as Rev 4 does): only ring 3 + core power need through vias besides the ties
landsN2 = {s: 0.35 for s in netted if s not in r1 and s not in sites_where((2,), SIG)}
srcN2 = {s: 1 for s in r3}
f, d, failed, mfail = escape(landsN2, srcN2, 0.0762, caps=True, moat_feed=FEED_A, d_default=0.35)
results['N4-neck (ring 2 on Top at 3 mil) | Bottom (ring 3 + core power) | clr 0.0762 | caps'] = {
    'escaped': f, 'demand': d, 'short': d - f, 'balls_failed': len(failed), 'moat_feed_short': mfail,
    'failed_sites_ring': dict(Counter(ring(*k) for k, _ in failed))}


# ---------------- calibration on Rev 4: real via lands per layer, escape layer per ball from its via column
def rev4_calibration():
    col = defaultdict(set)
    size = defaultdict(dict)
    for v in M['vias']:
        gi, gj = (v['x'] - X0) / P, (v['y'] - Y0) / P
        k = (round(gi), round(gj))
        if abs(gi - k[0]) < 0.1 and abs(gj - k[1]) < 0.1 and k in BALL:
            col[k] |= set(v['span'])
            for l in v['span']:
                size[k][l] = max(size[k].get(l, 0), v['size'])
    out = {}
    order = ['Top Layer', 'L3-SIG', 'L4-SIG', 'Bottom Layer']
    esc = {}
    for k, p in BALL.items():
        c = cls(p['net'])
        if c in ('G', '.') or p['net'] == 'VCC3V3':
            continue
        span = col.get(k, set())
        deepest = 'Top Layer'
        for l in order:
            if l in span:
                deepest = l
        esc[k] = deepest
    for l in order[1:]:
        lands = {k: s[l] for k, s in size.items() if l in s}
        src = {k: 1 for k, e in esc.items() if e == l and cls(BALL[k]['net']) == 'S'}
        pw = sum(1 for k, e in esc.items() if e == l and cls(BALL[k]['net']) != 'S')
        f, d, failed, _ = escape(lands, src, 0.09, caps=(l == 'Bottom Layer'))
        out[l] = {'signal balls escaping here': len(src), 'power balls with a via here': pw, 'lands': len(lands),
                  'escaped': f, 'demand': d, 'failed': len(failed)}
    out['escape layer count'] = dict(Counter(esc.values()))
    return out


results['Rev 4 calibration (clr 0.09)'] = rev4_calibration()
json.dump(results, open(os.path.join(HERE, 'escape.json'), 'w'), indent=1)
for k, v in results.items():
    print(k, v)
print('ring/class counts:', {('%d' % r, c): len(s) for (r, c), s in sorted(BY.items()) if r <= 3 or c != 'G'})
