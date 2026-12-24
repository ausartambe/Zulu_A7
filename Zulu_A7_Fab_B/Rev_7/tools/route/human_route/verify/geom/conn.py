"""(1) connectivity with a real neck of copper, (5) dead copper, (6) object hygiene.   python -B conn.py MODEL [--saved]"""
import sys, math, collections, json
from gl import *

def neck(a, b):
    """width of the copper bridge between two touching objects, lower bound from the disc pair at the closest skeleton points;
    pads with straight sides use how deep the track centre line gets into the copper"""
    s = skel(a, b); ra, rb = a.r, b.r
    if a.n <= 2 and b.n <= 2 and ra > 0 and rb > 0:
        w = 2 * min(ra, rb)
        if s <= abs(ra - rb): return w
        if s >= ra + rb: return 0.0
        q, g = min(ra, rb), max(ra, rb)
        h = max(0.0, (s * s + q * q - g * g) / (2 * s))        # radical line past the centre of the smaller disc: full width
        return 2 * math.sqrt(max(0.0, q * q - h * h))
    # polygon pad against track / via / pad
    p, t = (a, b) if a.n > 2 else (b, a)
    if t.n > 2:                       # pad on pad
        dx = min(a.bb[2], b.bb[2]) - max(a.bb[0], b.bb[0]); dy = min(a.bb[3], b.bb[3]) - max(a.bb[1], b.bb[1]); return max(0.0, min(dx, dy)) if s == 0 else 0.0
    N = 60 if t.n == 2 else 1
    best = max(depth((t.pts[0][0] + (t.pts[-1][0] - t.pts[0][0]) * i / N, t.pts[0][1] + (t.pts[-1][1] - t.pts[0][1]) * i / N), p) for i in range(N + 1))
    # exact ends are included (i = 0, N).  centre at depth d: the cap reaches d + r into the pad
    if best >= t.r: return 2 * t.r
    if best >= 0: return 2 * t.r * (0.5 + 0.5 * best / t.r) if t.r else 0
    return max(0.0, 2 * math.sqrt(max(0.0, t.r ** 2 - best ** 2))) * (0.7 if best > -t.r else 0)

class DSU:
    def __init__(s, n): s.p = list(range(n))
    def f(s, a):
        while s.p[a] != a: s.p[a] = s.p[s.p[a]]; a = s.p[a]
        return a
    def u(s, a, b): s.p[s.f(a)] = s.f(b)

PLANE = {'L2-GND': 'GND', 'L5-VCC3V3': 'VCC3V3'}
def graph(M, clear=False, unit=False):
    obs, n = build(M, clear, unit); E = []; info = {}
    for L in STACK:
        o = obs[L]
        for i in o:
            info.setdefault(i.uid, i)
        for i, j in pairs(o, m=0.0005):
            a, b = o[i], o[j]
            if a.uid == b.uid or a.net != b.net or not a.net: continue
            if gap(a, b) <= 1e-9: E.append((neck(a, b), a.uid, b.uid, L, a, b))
    pl = {'GND': n, 'VCC3V3': n + 1}
    for L, net in PLANE.items():
        for a in obs[L]:
            if a.net == net: E.append((9.0, a.uid, pl[net], L, a, None))
    return obs, n + 2, E, info

def partition(n, E, info, minneck=0.0, frac=0.0):
    d = DSU(n)
    for w, a, b, L, A, B in E:
        if B is not None and frac and w < frac * 2 * min(x.r for x in (A, B) if x.k != 'p' or x.r > 0 or True) and w < 0.0762 * frac: continue
        if w > minneck: d.u(a, b)
    return d

def pins(d, info):
    by = collections.defaultdict(lambda: collections.defaultdict(set))
    for u, o in info.items():
        if o.k == 'p' and o.net: by[o.net][d.f(u)].add((o.lab, round(o.src['x'], 3), round(o.src['y'], 3)))
    return {n: frozenset(frozenset(g) for g in v.values()) for n, v in by.items()}

if __name__ == '__main__':
    P = {}
    for f in ['../../model_base.json'] + [a for a in sys.argv[1:] if a[0] != '-']:
        M = json.load(open(f))
        if '--saved' in sys.argv: M, _ = as_saved(M)
        obs, n, E, info = graph(M, False, '--saved' in sys.argv)
        for mn in (0.0, 0.03, 0.05, 0.07):
            d = partition(n, E, info, mn); p = pins(d, info); P[(f, mn)] = p
            op = {k: [sorted(x[0] for x in g) for g in v] for k, v in p.items() if len(v) > 1}
            print('%s neck > %.2f: %d nets with pads, open: %d %s' % (f.split('/')[-1], mn, len(p), len(op), {k: [g[:3] for g in v] for k, v in list(op.items())[:12]}))
        print('   same partition as base at contact level:', P[(f, 0.0)] == P[('../../model_base.json', 0.0)])
        # islands without a pad
        d = partition(n, E, info); g = collections.defaultdict(list)
        for u in info: g[d.f(u)].append(info[u])
        loose = [v for v in g.values() if not any(o.k == 'p' for o in v)]
        print('   islands without any pad:', len(loose)); [print('      ', v[0].net, len(v), v[0].lab) for v in loose[:20]]
        # thin contacts among tracks / vias, and whether they matter
        w = [(e[0], 2 * min(x.r for x in (e[4], e[5]) if x.r > 0), e) for e in E if e[5] is not None and any(x.r > 0 for x in (e[4], e[5]))]
        thin = [x for x in w if x[0] < 0.9 * x[1]]
        print('   contacts', len(E), 'thin (neck < 90 %% of the narrower object): %d' % len(thin))
