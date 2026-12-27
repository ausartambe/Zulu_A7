"""Part 5: own U1 escape max-flow on a HALF-PITCH lattice (independent of capacity/escape.py).
Nodes every 0.25 mm: ball sites, edge-mids (between two orthogonal sites), interstitials. Node capacity from geometry:
  edge-mid, two lands: floor((0.5 - dA/2 - dB/2 - c)/(w + c));  one land: 1 if 0.375 - d/2 >= w + c else 0;  none: 1
  interstitial: per diagonal with two lands floor((0.7071 - dA/2 - dB/2 - c)/(w + c)), min of the two, max 2
  vacant site 1; land site: blocked unless it is a source (supply 1). 8-neighbour moves. Sink 0.75 mm beyond the
  outer balls. Bottom caps block lattice points within c + w/2 of a pad; a source land within c of a cap pad is a
  collision (no Bottom land possible there)."""
import json, os, math, sys, collections
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import maximum_flow
HERE = os.path.dirname(os.path.abspath(__file__))
M = json.load(open(os.path.join(HERE, '..', '..', 'rev4_model.json')))
WD = 0.0762; N = 19; P = 0.5
U1 = [p for p in M['pads'] if p['ref'] == 'U1']
X0, Y0 = min(p['x'] for p in U1), min(p['y'] for p in U1)
BALL = {(round((p['x'] - X0) / P), round((p['y'] - Y0) / P)): p for p in U1}
ring = lambda i, j: min(i, j, N - 1 - i, N - 1 - j) + 1
def cls(n):
    if n == 'GND': return 'G'
    if n == 'VCC3V3': return 'P33'
    if n in ('VCC1V0', 'VCC1V8', 'VCCADC'): return n
    return '.' if not n else 'S'
CAPS = [p for p in M['pads'] if p['layers'] == ['Bottom Layer'] and X0 - 1.5 < p['x'] < X0 + 10.5 and Y0 - 1.5 < p['y'] < Y0 + 10.5]
def d_rect(x, y, p):
    return math.hypot(max(abs(x - p['x']) - p['w'] / 2, 0), max(abs(y - p['y']) - p['h'] / 2, 0))
def cap_block_pt(u, v, clr):
    x, y = X0 + u * P, Y0 + v * P
    return any(d_rect(x, y, p) < WD / 2 + clr - 1e-9 for p in CAPS)
def cap_collide_land(i, j, d, clr):
    x, y = X0 + i * P, Y0 + j * P
    return [p['ref'] for p in CAPS if d_rect(x, y, p) < d / 2 + clr - 1e-9]
def ntr(g, clr):
    return max(0, int(math.floor((g - clr) / (WD + clr) + 1e-9)))

def escape(lands, sources, clr, caps=True, sink_off=1.5, moat_feed=0):
    """lands {(i,j): diameter} on this layer; sources subset of lands keys. Returns (escaped, failed list, collided list)"""
    collided = []
    if caps:
        for s in list(sources):
            c = cap_collide_land(s[0], s[1], lands[s], clr)
            if c: collided.append((s, c))
        sources = [s for s in sources if s not in dict(collided)]
    lo, hi = -2 * (sink_off + 0.5), 2 * (N - 1 + sink_off + 0.5)
    lo, hi = int(math.floor(lo)), int(math.ceil(hi))
    pts = [(a, b) for a in range(lo, hi + 1) for b in range(lo, hi + 1)]
    idx = {}
    def nid(k):
        if k not in idx: idx[k] = len(idx)
        return idx[k]
    S, T = nid('S'), nid('T')
    R, Cc, V = [], [], []
    def edge(a, b, c):
        R.append(a); Cc.append(b); V.append(int(c))
    land = lambda i, j: lands.get((i, j))
    def ncap(a, b):
        u, v = a / 2, b / 2
        out = min(u, v, N - 1 - u, N - 1 - v)
        if out <= -sink_off: return 'sink'
        if caps and cap_block_pt(u, v, clr): return 0
        ia, ib = a % 2 == 0, b % 2 == 0
        if ia and ib:
            if land(a // 2, b // 2) is not None: return 'land'
            return 1
        if ia != ib:                                   # edge-mid
            if ia: A, B = (a // 2, (b - 1) // 2), (a // 2, (b + 1) // 2)
            else: A, B = ((a - 1) // 2, b // 2), ((a + 1) // 2, b // 2)
            dA, dB = land(*A), land(*B)
            if dA is not None and dB is not None: return ntr(0.5 - dA / 2 - dB / 2, clr)
            d = dA if dA is not None else dB
            if d is not None: return 1 if 0.375 - d / 2 >= WD + clr - 1e-9 else 0
            return 1
        i0, j0 = (a - 1) // 2, (b - 1) // 2          # interstitial
        best = 2
        for (p1, p2) in (((i0, j0), (i0 + 1, j0 + 1)), ((i0 + 1, j0), (i0, j0 + 1))):
            d1, d2 = land(*p1), land(*p2)
            if d1 is not None and d2 is not None: best = min(best, ntr(0.7071 - d1 / 2 - d2 / 2, clr))
        return best
    kinds = {k: ncap(*k) for k in pts}
    srcset = set((2 * i, 2 * j) for i, j in sources)
    for k, c in kinds.items():
        if c == 'sink':
            edge(nid(('i', k)), nid(('o', k)), 10 ** 6); edge(nid(('o', k)), T, 10 ** 6)
        elif c == 'land':
            if k in srcset:
                edge(S, nid(('i', k)), 1); edge(nid(('i', k)), nid(('o', k)), 1)
        elif c > 0:
            edge(nid(('i', k)), nid(('o', k)), c)
    passable = lambda k: kinds.get(k) not in (None, 'land', 0)
    for (a, b), c in kinds.items():
        if not (passable((a, b)) or (a, b) in srcset): continue
        for da in (-1, 0, 1):
            for db in (-1, 0, 1):
                if da == db == 0: continue
                q = (a + da, b + db)
                if passable(q):
                    edge(nid(('o', (a, b))), nid(('i', q)), 10 ** 6)
    if moat_feed:
        mf = nid('MF'); edge(S, mf, moat_feed)
        for (a, b), c in kinds.items():
            if passable((a, b)) and a % 2 == 0 and b % 2 == 0 and 4 <= ring(a // 2, b // 2) <= 6:
                edge(mf, nid(('i', (a, b))), 10 ** 6)
    n = len(idx)
    A = csr_matrix((np.array(V, dtype=np.int32), (np.array(R), np.array(Cc))), shape=(n, n)); A.sum_duplicates()
    res = maximum_flow(A, S, T, method='dinic')
    F = res.flow.tocsr()
    failed = [s for s in sources if F[S, nid(('i', (2 * s[0], 2 * s[1])))] < 1]
    mfs = (moat_feed - int(F[S, idx['MF']])) if moat_feed else 0
    return len(sources) - len(failed), failed, collided, mfs

def sites(rings, classes):
    return sorted(k for k, p in BALL.items() if ring(*k) in rings and cls(p['net']) in classes)

if __name__ == '__main__':
    r1 = sites((1,), ('S',))
    r23 = sites((2, 3), ('S', 'VCC1V8', 'VCCADC'))
    core_pwr = sites((7, 8, 9), ('VCC1V0', 'VCC1V8', 'VCCADC'))
    print('ring-2/3 sources (S + VCC1V8 + VCCADC):', len(r23), ' core VCC1V0/1V8 balls:', len(core_pwr))
    out = {}
    def show(tag, r):
        e, f, col, mfs = r
        print('  %-62s escaped %2d / %2d sources; failed %2d; cap-collided lands %d %s; moat-feed short %d' % (
            tag, e, e + len(f), len(f), len(col), sorted(set(c for _, cs in col for c in cs)), mfs))
        out[tag] = {'escaped': e, 'failed': [BALL[s]['net'] for s in f], 'collided': [(BALL[s]['net'], c) for s, c in col]}
    # ---- A4 Bottom only, all ring-2/3 to Bottom (0.25 laser lands), core power lands
    landsA = {s: 0.25 for s in r23 + core_pwr}
    for clr in (0.09, 0.0762):
        for caps in (True, False):
            show('A4 all-r23 Bottom clr %.4f caps %s' % (clr, caps), escape(landsA, r23, clr, caps=caps))
        show('A4 all-r23 Bottom clr %.4f caps True + moat feed 4' % clr, escape(landsA, r23, clr, caps=True, moat_feed=4))
    # ---- A4 at 3 mil: Top first (all balls are Top lands), rest to Bottom
    landsT = {s: 0.25 for s in BALL}
    for clr in (0.0762, 0.09):
        e, f, col, _ = escape(landsT, r1 + r23, clr, caps=False)
        fr1 = [s for s in f if s in r1]
        onTop = [s for s in r23 if s not in f]
        rest = [s for s in r23 if s in f]
        print('  A4 Top clr %.4f: escaped %d of %d (ring-1 failed %d); ring-2/3 on Top %d, to Bottom %d' % (
            clr, e, len(r1 + r23), len(fr1), len(onTop), len(rest)))
        landsB = {s: 0.25 for s in rest + core_pwr}
        show('A4 Bottom after Top, clr %.4f caps True' % clr, escape(landsB, rest, clr, caps=True))
    # ---- non-HDI: through via-in-pad 0.35 on every netted ball except ring-1 signals (capacity's N4 case)
    netted = [k for k, p in BALL.items() if cls(p['net']) != '.']
    landsN = {s: 0.35 for s in netted if s not in r1}
    for clr in (0.09, 0.0762):
        show('N4 VIP 0.35 all r23 Bottom clr %.4f caps' % clr, escape(landsN, r23, clr, caps=True))
        show('N4 VIP 0.35 all r23 Bottom clr %.4f no caps' % clr, escape(landsN, r23, clr, caps=False))
    # ---- non-HDI, ring 2 on Top necks (3 mil), ring 3 VIP 0.35 to Bottom; ring-2 signal positions have no via
    r2s = sites((2,), ('S', 'VCC1V8', 'VCCADC')); r3s = sites((3,), ('S', 'VCC1V8', 'VCCADC'))
    landsN2 = {s: 0.35 for s in netted if s not in r1 and s not in r2s}
    show('N4-neck ring3 VIP Bottom clr 0.0762 caps', escape(landsN2, r3s, 0.0762, caps=True))
    show('N4-neck ring3 VIP Bottom clr 0.0762 no caps', escape(landsN2, r3s, 0.0762, caps=False))
    # Top for N4-neck: ring-1 signals + ring-2 signals; Top lands 0.25 except through-via balls 0.35 (VIP land on Top too)
    landsNT = {s: (0.35 if s in landsN2 else 0.25) for s in BALL}
    e, f, col, _ = escape(landsNT, r1 + r2s, 0.0762, caps=False)
    print('  N4-neck Top (ring-1 + ring-2 signals; VIP balls 0.35 on Top) clr 0.0762: escaped %d of %d, failed %d (ring-2 %d)' % (
        e, len(r1 + r2s), len(f), sum(1 for s in f if s in r2s)))
    # same, ring-1 GND/PWR not VIP (Top stub to an outside via): their Top land stays 0.25
    landsNT2 = {s: (0.35 if (s in landsN2 and ring(*s) >= 2) else 0.25) for s in BALL}
    e, f, col, _ = escape(landsNT2, r1 + r2s, 0.0762, caps=False)
    print('  N4-neck Top, ring-1 GND/PWR without VIP, clr 0.0762: escaped %d of %d, failed %d (ring-2 %d)' % (
        e, len(r1 + r2s), len(f), sum(1 for s in f if s in r2s)))
    json.dump(out, open(os.path.join(HERE, 'g5_escape.json'), 'w'), indent=1)
