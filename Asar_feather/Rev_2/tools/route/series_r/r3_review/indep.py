"""r3_review: independent checks of r3_final (own geometry, no r3_final helper code).
    python indep.py > indep.txt
"""
import json, math, os, sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
SR = os.path.normpath(os.path.join(HERE, '..'))
F = os.path.join(SR, 'r3_final')
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
PLANE = {'L2-GND': 'GND', 'L5-VCC3V3': 'VCC3V3'}
SDRAM = set(['D%d' % i for i in range(16)] + ['SDRAM-D%d' % i for i in range(16)] + ['A%d' % i for i in range(13)] +
            ['BS0', 'BS1', 'CAS#', 'RAS#', 'WE#', 'CKE', 'LDQM', 'UDQM', 'SDRAM-CS#', 'SDRAM-CLK'])
INNER = ('L3-SIG', 'L4-SIG')
BALL = {0: 'A8', 1: 'B9', 2: 'B8', 3: 'C9', 4: 'C8', 5: 'D9', 6: 'D8', 7: 'E9',
        8: 'E1', 9: 'D2', 10: 'D1', 11: 'C2', 12: 'C1', 13: 'B2', 14: 'B1', 15: 'A2'}


def L(p):
    return json.load(open(p))


base = L(os.path.join(SR, 'model_base.json'))
MP = L(os.path.join(F, 'model_parts.json'))
PL = L(os.path.join(F, 'plan.json'))
FIN = L(os.path.join(F, 'model_placed.json'))
parts = L(os.path.join(F, 'parts.json'))
moves = L(os.path.join(F, 'moves.json'))


def span(v):
    if 'span' in v:
        return list(v['span'])
    i, j = STACK.index(v['from']), STACK.index(v['to'])
    return STACK[min(i, j):max(i, j) + 1]


def out(*a):
    print(*a, flush=True)


# ------------------------------------------------------------------ 1. provenance, exact
out('=== 1. provenance (exact, tolerance 1e-9) ===')
out('model_parts tracks == base:', MP['tracks'] == base['tracks'], '| vias == base:', MP['vias'] == base['vias'])
pk = lambda p: (p['ref'], p['pad'])
bp = {pk(p): p for p in base['pads']}
mpp = {pk(p): p for p in MP['pads']}
out('pad count base %d parts %d, unique keys %d/%d' % (len(base['pads']), len(MP['pads']), len(bp), len(mpp)))
diffs = []
for k, p in bp.items():
    q = mpp.get(k)
    if q is None:
        diffs.append(('gone', k)); continue
    d = {f: (p[f], q[f]) for f in p if p[f] != q.get(f)}
    if d:
        diffs.append((k, d))
newk = [k for k in mpp if k not in bp]
renet_ok = all(((k[0] == 'U3' and set(d) == {'net'} and d['net'][1] == 'SDRAM-' + d['net'][0] and
                 BALL[int(d['net'][0][1:])] == k[1]) or (k[0] == 'R83' and set(d) <= {'x', 'y'}))
               for k, d in diffs if k != 'gone')
out('changed base pads: %d (U3 renet %d, R83 %d), gone %d, all changes legal: %s' % (
    len(diffs), sum(1 for k, d in diffs if k[0] == 'U3'), sum(1 for k, d in diffs if k[0] == 'R83'),
    sum(1 for d in diffs if d[0] == 'gone'), renet_ok))
for k, d in diffs:
    if k[0] == 'R83':
        out('   R83', k[1], d)
out('new pads: %d -> %s' % (len(newk), sorted({k[0] for k in newk})))
for q in parts:
    n = q['bit']
    a, b = mpp[(q['ref'], '1')], mpp[(q['ref'], '2')]
    rot = q['rot']
    o = {0: (-0.3, 0), 90: (0, -0.3), 180: (0.3, 0), 270: (0, 0.3)}[rot]
    ok = (a['net'] == 'SDRAM-D%d' % n and b['net'] == 'D%d' % n and abs(a['x'] - q['cx'] - o[0]) < 1e-9 and
          abs(a['y'] - q['cy'] - o[1]) < 1e-9 and abs(b['x'] - q['cx'] + o[0]) < 1e-9 and abs(b['y'] - q['cy'] + o[1]) < 1e-9
          and a['w'] == b['w'] == 0.3 and a['h'] == b['h'] == 0.3 and a['layers'] == ['Top Layer'] == b['layers'])
    ub = mpp[('U3', BALL[n])]
    if not ok or ub['net'] != 'SDRAM-D%d' % n:
        out('  PART PROBLEM', q['ref'], a, b, ub)
out('R pads: pad1 SDRAM-Dn / pad2 Dn / geometry / U3 ball SDRAM-Dn: checked for all 16')


def tmatch(t, s, tol):
    if t['net'] != s['net'] or t['layer'] != s['layer'] or abs(t['w'] - s['w']) > tol:
        return False
    a = abs(t['x1'] - s['x1']) <= tol and abs(t['y1'] - s['y1']) <= tol and abs(t['x2'] - s['x2']) <= tol and abs(t['y2'] - s['y2']) <= tol
    b = abs(t['x1'] - s['x2']) <= tol and abs(t['y1'] - s['y2']) <= tol and abs(t['x2'] - s['x1']) <= tol and abs(t['y2'] - s['y1']) <= tol
    return a or b


def vmatch_alt(r, v, tol):     # emit_copper rule: net, hole, centre, LowLayer/HighLayer
    sr, sv = span(r), span(v)
    return (r['net'] == v['net'] and abs(r['hole'] - v['hole']) < tol and abs(r['x'] - v['x']) < tol and
            abs(r['y'] - v['y']) < tol and sr[0] == sv[0] and sr[-1] == sv[-1])


# grid index of model tracks for matching
def tgrid(tracks):
    g = defaultdict(list)
    for i, t in enumerate(tracks):
        g[(round(t['x1'], 1), round(t['y1'], 1))].append(i)
        g[(round(t['x2'], 1), round(t['y2'], 1))].append(i)
    return g


def candidates(g, t):
    s = set()
    for x, y in ((t['x1'], t['y1']), (t['x2'], t['y2'])):
        for dx in (-0.1, 0, 0.1):
            for dy in (-0.1, 0, 0.1):
                s |= set(g.get((round(x + dx, 1), round(y + dy, 1)), []))
    return s


g = tgrid(MP['tracks'])
for tol, label in ((1e-9, 'exact'), (0.002, 'emit_copper 0.002')):
    hits = Counter(); bad = []
    for r in PL['remove']:
        c = [i for i in candidates(g, r) if tmatch(MP['tracks'][i], r, tol)]
        if len(c) != 1:
            bad.append((len(c), r))
        for i in c:
            hits[i] += 1
    multi = sum(1 for i, n in hits.items() if n > 1)
    out('remove tracks (%s): entries %d, not exactly one match %d, board tracks hit by >1 entry %d, total Kill.Add %d' % (
        label, len(PL['remove']), len(bad), multi, sum(hits.values())))
    for b in bad[:5]:
        out('   ', b)
    vh = Counter(); vb = []
    for r in PL['remove_vias']:
        c = [i for i, v in enumerate(MP['vias']) if vmatch_alt(r, v, max(tol, 1e-9))]
        if len(c) != 1:
            vb.append((len(c), r))
        for i in c:
            vh[i] += 1
    out('remove vias (%s): entries %d, not exactly one %d, board vias hit by >1 entry %d' % (
        label, len(PL['remove_vias']), len(vb), sum(1 for n in vh.values() if n > 1)))
    for b in vb[:5]:
        out('   ', b)

# guard via (emit_copper: first plan via not within 0.02 of a removed via; refuse if any board via within 300 units)
free = [v for v in PL['vias'] if not any(abs(v['x'] - r['x']) < 0.02 and abs(v['y'] - r['y']) < 0.02 for r in PL['remove_vias'])]
v0 = free[0]
near = [v for v in MP['vias'] if abs(v['x'] - v0['x']) < 0.000762 and abs(v['y'] - v0['y']) < 0.000762]
out('guard via', v0['net'], v0['x'], v0['y'], '; board vias at it now:', len(near))

# own apply
rmset = []
keep = list(MP['tracks'])
used = set()
for r in PL['remove']:
    c = [i for i in candidates(g, r) if tmatch(MP['tracks'][i], r, 1e-9) and i not in used]
    used.add(c[0])
T2 = [t for i, t in enumerate(MP['tracks']) if i not in used] + [dict(t) for t in PL['tracks']]
vused = set()
for r in PL['remove_vias']:
    c = [i for i, v in enumerate(MP['vias']) if vmatch_alt(r, v, 1e-9) and i not in vused and
         abs(v['size'] - r['size']) < 1e-9 and span(v) == span(r)]
    vused.add(c[0])
V2 = [v for i, v in enumerate(MP['vias']) if i not in vused] + [dict(net=v['net'], x=v['x'], y=v['y'], size=v['size'], hole=v['hole'], span=span(v)) for v in PL['vias']]
tkey = lambda t: (t['net'], t['layer'], t['w'], tuple(sorted([(t['x1'], t['y1']), (t['x2'], t['y2'])])))
vkey = lambda v: (v['net'], v['x'], v['y'], v['size'], v['hole'], tuple(span(v)))
pkey = lambda p: tuple(sorted((k, json.dumps(v)) for k, v in p.items()))
d_t = Counter(map(tkey, T2)) - Counter(map(tkey, FIN['tracks'])), Counter(map(tkey, FIN['tracks'])) - Counter(map(tkey, T2))
d_v = Counter(map(vkey, V2)) - Counter(map(vkey, FIN['vias'])), Counter(map(vkey, FIN['vias'])) - Counter(map(vkey, V2))
d_p = Counter(map(pkey, MP['pads'])) - Counter(map(pkey, FIN['pads'])), Counter(map(pkey, FIN['pads'])) - Counter(map(pkey, MP['pads']))
out('own apply vs model_placed (exact): tracks +%d -%d, vias +%d -%d, pads +%d -%d; board keys %s' % (
    sum(d_t[0].values()), sum(d_t[1].values()), sum(d_v[0].values()), sum(d_v[1].values()), sum(d_p[0].values()),
    sum(d_p[1].values()), FIN['board'] == MP['board'] and FIN['planes'] == MP['planes']))
# removed vias: type stats; plan vias duplicates of remaining vias
rem_keys = Counter((tuple(span(MP['vias'][i])), MP['vias'][i]['size'], MP['vias'][i]['hole']) for i in vused)
out('removed via types:', dict(rem_keys))
dupv = []
for v in PL['vias']:
    for w in MP['vias']:
        if MP['vias'].index(w) in vused:
            continue
    # cheap: same net, same xy within 0.001, overlapping span
fv = defaultdict(list)
for v in FIN['vias']:
    fv[(v['net'], round(v['x'], 3), round(v['y'], 3))].append(v)
for k, vs in fv.items():
    seen = Counter()
    for v in vs:
        sp = span(v)
        for a, b in zip(sp, sp[1:]):
            seen[(a, b)] += 1
    if any(n > 1 for n in seen.values()):
        dupv.append((k, [tuple(span(v)) for v in vs]))
out('via sites with overlapping spans (same net, same xy) on final board:', len(dupv), dupv[:5])

# ------------------------------------------------------------------ geometry
def seg_pt(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    L2 = dx * dx + dy * dy
    if L2 < 1e-18:
        return math.hypot(px - x1, py - y1)
    t = max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / L2))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


def seg_seg(a, b):
    x1, y1, x2, y2 = a; x3, y3, x4, y4 = b
    def ccw(ax, ay, bx, by, cx, cy):
        return (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
    d1 = ccw(x3, y3, x4, y4, x1, y1); d2 = ccw(x3, y3, x4, y4, x2, y2)
    d3 = ccw(x1, y1, x2, y2, x3, y3); d4 = ccw(x1, y1, x2, y2, x4, y4)
    if ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0)) and d1 * d2 < 0 and d3 * d4 < 0:
        return 0.0
    return min(seg_pt(x1, y1, *b), seg_pt(x2, y2, *b), seg_pt(x3, y3, *a), seg_pt(x4, y4, *a))


def pt_rect(px, py, r):
    dx = max(r[0] - px, 0, px - r[2]); dy = max(r[1] - py, 0, py - r[3])
    return math.hypot(dx, dy)


def seg_rect(s, r):
    x1, y1, x2, y2 = s
    if pt_rect(x1, y1, r) == 0 or pt_rect(x2, y2, r) == 0:
        return 0.0
    edges = [(r[0], r[1], r[2], r[1]), (r[2], r[1], r[2], r[3]), (r[2], r[3], r[0], r[3]), (r[0], r[3], r[0], r[1])]
    return min(seg_seg(s, e) for e in edges)


def rect_rect(a, b):
    dx = max(a[0] - b[2], 0, b[0] - a[2]); dy = max(a[1] - b[3], 0, b[1] - a[3])
    return math.hypot(dx, dy)


# shapes: ('s', seg, r) capsule / ('c', (x, y), r) / ('r', rect, 0) / ('o', (x,y), r) circle pad
def gap(A, B):
    ka, ga, ra = A; kb, gb, rb = B
    if ka == 's' and kb == 's':
        d = seg_seg(ga, gb)
    elif ka == 's' and kb == 'c':
        d = seg_pt(gb[0], gb[1], *ga)
    elif ka == 'c' and kb == 's':
        d = seg_pt(ga[0], ga[1], *gb)
    elif ka == 'c' and kb == 'c':
        d = math.hypot(ga[0] - gb[0], ga[1] - gb[1])
    elif ka == 'r' and kb == 'r':
        d = rect_rect(ga, gb)
    elif ka == 'r' and kb == 's':
        d = seg_rect(gb, ga)
    elif ka == 's' and kb == 'r':
        d = seg_rect(ga, gb)
    elif ka == 'r' and kb == 'c':
        d = pt_rect(gb[0], gb[1], ga)
    elif ka == 'c' and kb == 'r':
        d = pt_rect(ga[0], ga[1], gb)
    return d - ra - rb


def objects(M):
    """list of (id, kind, net, layer, shape, bbox)"""
    O = []
    for i, p in enumerate(M['pads']):
        for l in p['layers']:
            if p['shape'] == 'circle' or p['ref'] in ('U1', 'U3'):   # BGA lands are round (base DRC 0 proves it: u1shape.py)
                sh = ('c', (p['x'], p['y']), min(p['w'], p['h']) / 2)
            else:
                sh = ('r', (p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2), 0.0)
            O.append((('p', i), p['net'], l, sh))
    for i, t in enumerate(M['tracks']):
        O.append((('t', i), t['net'], t['layer'], ('s', (t['x1'], t['y1'], t['x2'], t['y2']), t['w'] / 2)))
    for i, v in enumerate(M['vias']):
        for l in span(v):
            O.append((('v', i), v['net'], l, ('c', (v['x'], v['y']), v['size'] / 2)))
    return O


def bbox(sh):
    k, g_, r = sh
    if k == 's':
        return (min(g_[0], g_[2]) - r, min(g_[1], g_[3]) - r, max(g_[0], g_[2]) + r, max(g_[1], g_[3]) + r)
    if k == 'c':
        return (g_[0] - r, g_[1] - r, g_[0] + r, g_[1] + r)
    return g_


CELL = 0.5


def index(O):
    G = defaultdict(list)
    for n, o in enumerate(O):
        b = bbox(o[3])
        for cx in range(int(math.floor(b[0] / CELL)), int(math.floor(b[2] / CELL)) + 1):
            for cy in range(int(math.floor(b[1] / CELL)), int(math.floor(b[3] / CELL)) + 1):
                G[(o[2], cx, cy)].append(n)
    return G


def near(O, G, n, pad=0.3):
    o = O[n]; b = bbox(o[3]); s = set()
    for cx in range(int(math.floor((b[0] - pad) / CELL)), int(math.floor((b[2] + pad) / CELL)) + 1):
        for cy in range(int(math.floor((b[1] - pad) / CELL)), int(math.floor((b[3] + pad) / CELL)) + 1):
            s.update(G.get((o[2], cx, cy), ()))
    s.discard(n)
    return s


class UF:
    def __init__(s):
        s.p = {}
    def f(s, a):
        s.p.setdefault(a, a)
        while s.p[a] != a:
            s.p[a] = s.p[s.p[a]]; a = s.p[a]
        return a
    def u(s, a, b):
        s.p[s.f(a)] = s.f(b)


def analyse(M, eps=0.0):
    """per net: islands (pads per island), adjacency for leaf pruning"""
    O = objects(M); G = index(O)
    uf = UF(); adj = defaultdict(set)
    for n, o in enumerate(O):
        uf.f(o[0])
        if o[2] in PLANE and PLANE[o[2]] == o[1]:
            uf.u(o[0], ('plane', o[2])); adj[o[0]].add(('plane', o[2])); adj[('plane', o[2])].add(o[0])
        for m in near(O, G, n, 0.05):
            q = O[m]
            if q[1] != o[1] or q[0] == o[0] or m < n:
                continue
            if gap(o[3], q[3]) <= eps:
                uf.u(o[0], q[0]); adj[o[0]].add(q[0]); adj[q[0]].add(o[0])
    # islands per net
    isl = defaultdict(lambda: defaultdict(set))
    netof = {}
    for o in O:
        netof[o[0]] = o[1]
    for oid, net in netof.items():
        r = uf.f(oid)
        isl[net][r].add(oid)
    return O, G, isl, adj, netof


def padname(M, oid):
    p = M['pads'][oid[1]]
    return '%s-%s' % (p['ref'], p['pad'])


def islands_report(M, isl):
    res = {}
    for net, groups in isl.items():
        pg = []; floating = 0
        for r, objs in groups.items():
            pads = sorted({padname(M, o) for o in objs if o[0] == 'p'})
            plane = any(isinstance(o, tuple) and o[0] == 'plane' for o in objs) or (r[0] == 'plane' if isinstance(r, tuple) else False)
            if pads or plane:
                pg.append((pads, plane))
            else:
                floating += 1
        res[net] = (pg, floating)
    return res


def prune(M, adj, netof):
    """leaf pruning: tracks/vias with <= 1 neighbour (pads and planes are terminals) are removed repeatedly"""
    deg = {k: len(v) for k, v in adj.items()}
    nodes = {o for o in netof if o[0] in ('t', 'v')}
    for o in nodes:
        deg.setdefault(o, 0)
    dead = set()
    stack = [o for o in nodes if deg[o] <= 1]
    while stack:
        o = stack.pop()
        if o in dead:
            continue
        dead.add(o)
        for q in adj.get(o, ()):
            if q in dead:
                continue
            deg[q] -= 1
            if q in nodes and deg[q] <= 1:
                stack.append(q)
    return dead


def okey(M, oid):
    if oid[0] == 't':
        t = M['tracks'][oid[1]]
        return ('t',) + tkey(t)
    v = M['vias'][oid[1]]
    return ('v',) + vkey(v)


out('\n=== 2. connectivity (own union-find, exact geometry, rect pads axis-aligned) ===')
R = {}
for name, M in (('base', base), ('final', FIN)):
    for eps in (0.0, -0.02):
        O, G, isl, adj, netof = analyse(M, eps)
        rep = islands_report(M, isl)
        opens = {n: len(pg) - 1 for n, (pg, fl) in rep.items() if len(pg) > 1}
        floats = {n: fl for n, (pg, fl) in rep.items() if fl}
        out('%-5s EPS %+.2f: nets %d, opens %d %s, floating copper islands %d' % (name, eps, len(rep), sum(opens.values()), opens, sum(floats.values())))
        if eps == 0.0:
            R[name] = (O, G, isl, adj, netof, rep, floats)
# floating islands detail (new ones)
fb, ff = R['base'][6], R['final'][6]
out('floating islands per net, final vs base (only nets that differ):', {n: (fb.get(n, 0), ff.get(n, 0)) for n in set(fb) | set(ff) if fb.get(n, 0) != ff.get(n, 0)})

# pad sets per net: base mapped through renet + new R pads
ren = {('U3', BALL[n]): 'SDRAM-D%d' % n for n in range(16)}
bpads = defaultdict(set)
for p in base['pads']:
    net = ren.get((p['ref'], p['pad']), p['net'])
    if net:
        bpads[net].add('%s-%s' % (p['ref'], p['pad']))
for q in parts:
    bpads[q['net1']].add(q['ref'] + '-1'); bpads[q['net2']].add(q['ref'] + '-2')
fpads = defaultdict(set)
for p in FIN['pads']:
    if p['net']:
        fpads[p['net']].add('%s-%s' % (p['ref'], p['pad']))
out('pad sets per net identical to base (+renet +R pads):', bpads == fpads)
rep = R['final'][5]
bad = []
for net, (pg, fl) in rep.items():
    if not net:
        continue
    allp = set(x for pads, pl in pg for x in pads)
    if len(fpads.get(net, ())) > 1 and (len(pg) != 1 or allp != fpads[net]):
        bad.append((net, pg))
out('nets whose copper does not join all their pads in ONE island:', len(bad), bad[:6])
for n in range(16):
    for net in ('D%d' % n, 'SDRAM-D%d' % n):
        pg = rep[net][0]
        out('  %-10s island pads %s floating %d' % (net, [p for p, pl in pg], rep[net][1])) if n in (0, 1, 2, 4, 6, 8) else None

# leaf pruning
db = prune(base, R['base'][3], R['base'][4]); dfin = prune(FIN, R['final'][3], R['final'][4])
kb = Counter(okey(base, o) for o in db); kf = Counter(okey(FIN, o) for o in dfin)
new_dead = kf - kb
out('leaf-pruned (dead) copper objects: base %d, final %d, NEW in final %d' % (len(db), len(dfin), sum(new_dead.values())))
for k in list(new_dead)[:30]:
    out('   NEW DEAD', k)
gone_dead = kb - kf
out('dead objects of base that are gone in final: %d' % sum(gone_dead.values()))

# ------------------------------------------------------------------ 3. free track ends of plan tracks
out('\n=== 3. plan track end points: centre inside another same-net object on the layer ===')
O, G, isl, adj, netof, rep, fl = R['final']
plan_tk = Counter(map(tkey, PL['tracks']))
tid = {}
for n, o in enumerate(O):
    if o[0][0] == 't':
        t = FIN['tracks'][o[0][1]]
        if plan_tk[tkey(t)]:
            tid[n] = t
free = []
for n, t in tid.items():
    for (x, y) in ((t['x1'], t['y1']), (t['x2'], t['y2'])):
        ok = False
        pt = ('c', (x, y), 0.0)
        for m in near(O, G, n, 0.05):
            q = O[m]
            if q[1] != t['net'] or q[0] == O[n][0]:
                continue
            if gap(pt, q[3]) <= 1e-6:
                ok = True; break
        if not ok:
            free.append((t['net'], t['layer'], x, y))
out('plan track ends whose centre is not inside other same-net copper: %d' % len(free), free[:20])

# ------------------------------------------------------------------ 4. clearance of changed copper
out('\n=== 4. clearance: changed copper vs all other-net copper (0.0762; 0.10 SDRAM on L3/L4; 0.20 SDRAM-CLK there) ===')


def rule(n1, n2, layer):
    def c(n):
        if layer in INNER and n == 'SDRAM-CLK':
            return 0.20
        if layer in INNER and n in SDRAM:
            return 0.10
        return 0.0762
    return max(c(n1), c(n2))


plan_vk = Counter(vkey(dict(v, span=span(v))) for v in PL['vias'])
chpad = set()
for i, p in enumerate(FIN['pads']):
    b0 = bp.get(pk(p))
    if b0 is None or b0['net'] != p['net'] or b0['x'] != p['x'] or b0['y'] != p['y']:
        chpad.add(i)
changed = []
for n, o in enumerate(O):
    k, i = o[0]
    if k == 't' and plan_tk[tkey(FIN['tracks'][i])]:
        changed.append(n)
    elif k == 'v' and plan_vk[vkey(FIN['vias'][i])]:
        changed.append(n)
    elif k == 'p' and i in chpad:
        changed.append(n)
viol = []; allg = []
seen = set()
for n in changed:
    o = O[n]
    if o[2] in PLANE:      # via lands on plane layers: antipads, not copper clearance
        continue
    for m in near(O, G, n, 0.25):
        q = O[m]
        if q[1] == o[1] or (min(n, m), max(n, m)) in seen:
            continue
        seen.add((min(n, m), max(n, m)))
        gp = gap(o[3], q[3]); r_ = rule(o[1], q[1], o[2])
        allg.append((round(gp, 4), r_, o[2], o[1], o[0], q[1], q[0]))
        if gp < r_ - 1e-6:
            viol.append(allg[-1])
allg.sort()
out('pairs checked %d, violations %d' % (len(allg), len(viol)))
for v in viol[:20]:
    out('   VIOL', v)
out('closest 12 (gap, rule, layer, net, obj, net, obj):')
for a in allg[:12]:
    out('  ', a)
marg = sorted((a[0] - a[1], a) for a in allg)[:12]
out('smallest margin over rule:')
for m_, a in marg:
    out('   margin %.4f' % m_, a)
# board edge
W_, H_ = FIN['board']['w'], FIN['board']['h']
edge = []
for n in changed:
    b = bbox(O[n][3])
    e = min(b[0], b[1], W_ - b[2], H_ - b[3])
    if e < 0.30:
        edge.append((round(e, 3), O[n][1], O[n][0]))
out('changed copper within 0.30 of the board edge:', edge[:5])

# ------------------------------------------------------------------ 5. holes
out('\n=== 5. holes: different-site via pairs sharing a dielectric (edge-to-edge >= 0.24), offset same-net stacks ===')
diel = lambda sp: {(sp[k], sp[k + 1]) for k in range(len(sp) - 1)}
pv = [i for i, v in enumerate(FIN['vias']) if plan_vk[vkey(v)]]
holes = [(v['x'], v['y'], v['hole'], diel(span(v)), v['net'], i) for i, v in enumerate(FIN['vias'])]
for i, p in enumerate(FIN['pads']):
    if p['drill'] > 0:
        holes.append((p['x'], p['y'], p['drill'], diel(STACK), p['net'], 'pad%d' % i))
hg = defaultdict(list)
for h in holes:
    hg[(int(h[0] // 1), int(h[1] // 1))].append(h)
bad_h = []; offs = []; minh = (9, None)
for i in pv:
    v = FIN['vias'][i]; a = (v['x'], v['y'], v['hole'], diel(span(v)), v['net'], i)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for b in hg.get((int(a[0] // 1) + dx, int(a[1] // 1) + dy), ()):
                if b[5] == i:
                    continue
                d = math.hypot(a[0] - b[0], a[1] - b[1])
                if d < 1e-3:
                    continue
                e = d - a[2] / 2 - b[2] / 2
                if a[3] & b[3]:
                    if e < minh[0]:
                        minh = (e, (a[4], a[0], a[1], b[4], b[0], b[1]))
                    if e < 0.24:
                        bad_h.append((round(e, 4), a[4], a[0], a[1], b[4], b[0], b[1]))
                if a[4] == b[4] and d < 0.30 and not (a[3] & b[3]):
                    offs.append((round(d, 3), a[4], a[0], a[1], b[0], b[1]))
out('min edge gap new via to any hole sharing a dielectric: %.4f %s; under 0.24: %d %s' % (minh[0], minh[1], len(bad_h), bad_h[:5]))
out('same-net vias on adjacent spans, offset < 0.30 (partially overlapping lands = non-coaxial stack):', len(offs), offs[:8])

# ------------------------------------------------------------------ 6. via-in-pad, widths, angles
out('\n=== 6. via-in-pad (lasers in SMD pads), widths, angles ===')


def vip_list(M, only=None):
    res = []
    for i, v in enumerate(M['vias']):
        if only is not None and not only(v):
            continue
        sp = span(v)
        for p in M['pads']:
            if p['drill'] > 0:
                continue
            outer = [l for l in p['layers'] if l in (sp[0], sp[-1]) and l in ('Top Layer', 'Bottom Layer')]
            if not outer:
                continue
            if p['shape'] == 'circle':
                d = math.hypot(v['x'] - p['x'], v['y'] - p['y']); land = d - v['size'] / 2 - p['w'] / 2
                hole_in = d + v['hole'] / 2 <= p['w'] / 2 + 1e-6
                hole_out = d - v['hole'] / 2 >= p['w'] / 2 - 1e-6
                mask_out = d - v['hole'] / 2 >= p['w'] / 2 + 0.05 - 1e-6
            else:
                r = (p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2)
                d = pt_rect(v['x'], v['y'], r); land = d - v['size'] / 2
                hr = v['hole'] / 2
                hole_in = (r[0] <= v['x'] - hr and v['x'] + hr <= r[2] and r[1] <= v['y'] - hr and v['y'] + hr <= r[3])
                hole_out = d >= hr
                mask_out = d >= hr + 0.05
            if land < 0:
                res.append(('%s-%s' % (p['ref'], p['pad']), p['net'], v['net'], outer[0], v['x'], v['y'], v['size'], v['hole'],
                            'hole fully in pad' if hole_in else ('hole outside pad copper' + (' and mask' if mask_out else ', INSIDE mask opening') if hole_out else 'hole CROSSES pad edge')))
    return res


nv = vip_list(FIN, lambda v: plan_vk[vkey(v)] > 0)
for r in nv:
    out('  NEW', r)
bv = vip_list(base)
out('base board: lasers/vias touching SMD pads %d; by class %s' % (len(bv), Counter(r[-1] for r in bv)))
out('   base examples of partial overlaps:', [r for r in bv if 'CROSSES' in r[-1] or 'INSIDE' in r[-1]][:6])
out('   base 0201 pads with via in pad:', sorted({r[0] for r in bv if r[0].startswith('R') or r[0].startswith('C')})[:40])
wbad = [t for t in PL['tracks'] if t['w'] < 0.0762 - 1e-9 or (t['net'] in SDRAM and t['layer'] in ('L3-SIG', 'L4-SIG', 'Bottom Layer') and t['w'] < 0.1 - 1e-9)]
out('plan tracks under width rule (0.0762; SDRAM 0.10 on L3/L4/Bottom):', len(wbad), wbad[:5])
out('plan 0.0762 tracks on L3/L4/Bottom by net:', Counter(t['net'] for t in PL['tracks'] if t['layer'] != 'Top Layer' and t['w'] < 0.1))
offang = []; zero = []
for t in PL['tracks']:
    dx, dy = t['x2'] - t['x1'], t['y2'] - t['y1']
    Ln = math.hypot(dx, dy)
    if Ln < 1e-6:
        zero.append(t); continue
    a = math.degrees(math.atan2(dy, dx)) % 45
    if min(a, 45 - a) > 0.01:
        offang.append(t)
short = sorted((math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']), t['net'], t['layer']) for t in PL['tracks'])[:6]
out('plan tracks off 0/45/90: %d, zero length: %d; shortest %s' % (len(offang), len(zero), [(round(a, 4), b, c) for a, b, c in short]))

# ------------------------------------------------------------------ 7. lengths (net copper) of SDRAM-Dn
out('\n=== 7. SDRAM-Dn net copper (upper bound of ball->pad1 path) and layers ===')
for n in range(16):
    net = 'SDRAM-D%d' % n
    ts = [t for t in FIN['tracks'] if t['net'] == net]
    vs = [v for v in FIN['vias'] if v['net'] == net]
    out('  %-10s copper %.3f mm, layers %s, vias %d' % (net, sum(math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) for t in ts),
                                                     sorted({t['layer'] for t in ts}), len(vs)))
