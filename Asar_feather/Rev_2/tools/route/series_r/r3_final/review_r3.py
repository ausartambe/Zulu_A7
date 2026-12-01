"""Independent completeness review of r2_merged (reads only; prints findings).
    python review.py"""
import copy, json, math, os, sys
from collections import Counter, defaultdict
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'r2_review')
SR = os.path.normpath(os.path.join(HERE, '..'))
TOOLS = os.path.normpath(os.path.join(SR, '..', '..'))
sys.path.insert(0, TOOLS)
import route_conn as C
G = os.path.join(SR, 'r3_final')
ld = lambda p: json.load(open(p))
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
BALL = {0: 'A8', 1: 'B9', 2: 'B8', 3: 'C9', 4: 'C8', 5: 'D9', 6: 'D8', 7: 'E9',
        8: 'E1', 9: 'D2', 10: 'D1', 11: 'C2', 12: 'C1', 13: 'B2', 14: 'B1', 15: 'A2'}
base = ld(os.path.join(SR, 'model_base.json'))
MP = ld(os.path.join(G, 'model_parts.json'))
PL = ld(os.path.join(G, 'model_placed.json'))
plan = ld(os.path.join(G, 'plan.json'))
parts = ld(os.path.join(G, 'parts.json'))
moves = ld(os.path.join(G, 'moves.json'))


def span(v):
    return v.get('span') or STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]


def tkey(t, nd=6):
    a = (round(t['x1'], nd), round(t['y1'], nd)); b = (round(t['x2'], nd), round(t['y2'], nd))
    return (t['net'], t['layer'], round(t['w'], nd)) + tuple(sorted([a, b]))


def vkey(v, nd=6):
    s = span(v)
    return (v['net'], round(v['x'], nd), round(v['y'], nd), s[0], s[-1], round(v['size'], nd), round(v['hole'], nd))


def pkey(p, nd=6):
    return (p['ref'], p['pad'], p['net'], round(p['x'], nd), round(p['y'], nd), round(p['w'], nd), round(p['h'], nd),
            tuple(p['layers']), p['shape'])


print('=== A. provenance ===')
dp = Counter(map(pkey, MP['pads'])); db = Counter(map(pkey, base['pads']))
add = dp - db; rem = db - dp
print('model_parts vs base: pads +%d -%d; tracks identical %s; vias identical %s' % (
    sum(add.values()), sum(rem.values()), Counter(map(tkey, MP['tracks'])) == Counter(map(tkey, base['tracks'])),
    Counter(map(vkey, MP['vias'])) == Counter(map(vkey, base['vias']))))
for k in sorted(rem): print('   was', k)
for k in sorted(add): print('   now', k)
# remove matching: exact (1e-6) and count of matches
bt = Counter(tkey(t) for t in MP['tracks'])
bt3 = Counter(tkey(t, 3) for t in MP['tracks'])
um = [t for t in plan['remove'] if bt[tkey(t)] == 0]
multi = [t for t in plan['remove'] if bt3[tkey(t, 3)] > 1]
print('plan removes: %d, not matching exactly (1e-6 incl width): %d, matching >1 model track at 1e-3: %d' % (
    len(plan['remove']), len(um), len(multi)))
for t in um[:10]: print('   inexact remove', t)
bv = Counter(vkey(v) for v in MP['vias'])
umv = [v for v in plan['remove_vias'] if bv[vkey(v)] != 1]
print('plan via removes: %d, not matching exactly one: %d' % (len(plan['remove_vias']), len(umv)))
for v in umv: print('   ', v, bv[vkey(v)])
# own apply
A = copy.deepcopy(MP)
rk = Counter(tkey(t) for t in plan['remove'])
keep = []
for t in A['tracks']:
    k = tkey(t)
    if rk[k] > 0: rk[k] -= 1; continue
    keep.append(t)
A['tracks'] = keep + [dict(t) for t in plan['tracks']]
rvk = Counter(vkey(v) for v in plan['remove_vias'])
kv = []
for v in A['vias']:
    k = vkey(v)
    if rvk[k] > 0: rvk[k] -= 1; continue
    kv.append(v)
A['vias'] = kv + [dict(v, span=span(v)) for v in plan['vias']]
ct = Counter(map(tkey, A['tracks'])); cp = Counter(map(tkey, PL['tracks']))
cv = Counter(map(vkey, A['vias'])); cpv = Counter(map(vkey, PL['vias']))
print('own apply vs model_placed (1e-6, multiset): tracks +%d -%d, vias +%d -%d, pads equal %s' % (
    sum((cp - ct).values()), sum((ct - cp).values()), sum((cpv - cv).values()), sum((cv - cpv).values()),
    Counter(map(pkey, A['pads'])) == Counter(map(pkey, PL['pads']))))
dupt = [k for k, n in cp.items() if n > 1]; dupv = [k for k, n in cpv.items() if n > 1]
print('duplicate tracks in model_placed: %d (base %d); duplicate vias: %d (base %d)' % (
    len(dupt), sum(1 for n in Counter(map(tkey, base['tracks'])).values() if n > 1), len(dupv),
    sum(1 for n in Counter(map(vkey, base['vias'])).values() if n > 1)))
print('plan tracks widths', Counter((t['layer'], t['w']) for t in plan['tracks']))
print('plan vias', Counter((v['from'], v['to'], v['size'], v['hole']) for v in plan['vias']))
# precision of plan coordinates (Altium stores 1e-4 mil = 2.54e-6 mm; check plan coords are on a sane grid)
offgrid = [t for t in plan['tracks'] if any(abs(c * 1000 - round(c * 1000)) > 1e-6 for c in (t['x1'], t['y1'], t['x2'], t['y2']))]
print('plan track coordinates not on a 0.001 mm grid: %d' % len(offgrid))
for t in offgrid[:6]: print('   ', t)

print('\n=== B. nets of pads ===')
pads = {(p['ref'], p['pad']): p for p in PL['pads']}
bad = 0
for n in range(16):
    u3 = pads[('U3', BALL[n])]; r = 'R%d' % (119 + n)
    exp = 'SDRAM-D%d' % n if (r, '1') in pads else 'D%d' % n
    ok = u3['net'] == exp
    if (r, '1') in pads:
        ok &= pads[(r, '1')]['net'] == 'SDRAM-D%d' % n and pads[(r, '2')]['net'] == 'D%d' % n
    print('  D%-2d U3-%s %-11s %s %s' % (n, BALL[n], u3['net'], r if (r, '1') in pads else '(no R)', 'ok' if ok else 'BAD'))
    bad += not ok
for net in ['SDRAM-D%d' % n for n in range(16)] + ['D%d' % n for n in range(16)] + ['LED1', 'N$LD1A', 'LED2', 'N$LD2A']:
    print('  %-11s pads: %s' % (net, sorted('%s-%s' % (p['ref'], p['pad']) for p in PL['pads'] if p['net'] == net)))

print('\n=== C. topology (route_conn islands at EPS 0 and -0.02) ===')
for eps in (0.0, -0.02):
    C.EPS = eps
    I = C.islands(PL)
    for net in sorted(n for n in I if n.startswith(('SDRAM-D', 'D')) and n[len('SDRAM-D' if n.startswith('SDRAM') else 'D'):].isdigit()
                      or n in ('LED1', 'N$LD1A', 'LED2', 'N$LD2A', 'BTN', 'FPGA-CCLK', 'A4', 'LED0_B')):
        isl = I[net]
        desc = ['%s' % sorted('%s-%s' % (PL['pads'][i]['ref'], PL['pads'][i]['pad']) for i in x['pads']) +
                ('' if x['pads'] else ' (NO PAD: %d tr %d via)' % (len(x['tracks']), len(x['vias']))) for x in isl]
        if eps == 0.0 or len(isl) > 1:
            print('  EPS %+.2f %-11s %d island(s): %s' % (eps, net, len(isl), ' | '.join(desc)))
C.EPS = 1e-4

print('\n=== D. stubs (copper that leads to no pad: leaf-pruned graph) ===')


def graph(M, net):
    idx = [('p', i) for i, p in enumerate(M['pads']) if p['net'] == net] + \
          [('t', i) for i, t in enumerate(M['tracks']) if t['net'] == net] + \
          [('v', i) for i, v in enumerate(M['vias']) if v['net'] == net]
    def lay(n):
        k, i = n
        return set(M['pads'][i]['layers']) if k == 'p' else {M['tracks'][i]['layer']} if k == 't' else set(span(M['vias'][i]))
    def touch(a, b):
        if not lay(a) & lay(b): return False
        (ka, ia), (kb, ib) = sorted([a, b])
        P, T, V = M['pads'], M['tracks'], M['vias']
        if ka == 'p' and kb == 'p':
            return abs(P[ia]['x'] - P[ib]['x']) < (P[ia]['w'] + P[ib]['w']) / 2 and abs(P[ia]['y'] - P[ib]['y']) < (P[ia]['h'] + P[ib]['h']) / 2
        if ka == 'p' and kb == 't':
            t = T[ib]; return C.pad_seg(P[ia], (t['x1'], t['y1'], t['x2'], t['y2'])) <= t['w'] / 2 + 1e-4
        if ka == 'p' and kb == 'v':
            return C.pad_point(P[ia], V[ib]['x'], V[ib]['y']) <= V[ib]['size'] / 2 + 1e-4
        if ka == 't' and kb == 't':
            a_, b_ = T[ia], T[ib]
            return C.seg_seg((a_['x1'], a_['y1'], a_['x2'], a_['y2']), (b_['x1'], b_['y1'], b_['x2'], b_['y2'])) <= (a_['w'] + b_['w']) / 2 + 1e-4
        if ka == 't' and kb == 'v':
            t, v = T[ia], V[ib]; return C.seg_dist(t['x1'], t['y1'], t['x2'], t['y2'], v['x'], v['y']) <= (t['w'] + v['size']) / 2 + 1e-4
        v1, v2 = V[ia], V[ib]; return math.hypot(v1['x'] - v2['x'], v1['y'] - v2['y']) <= (v1['size'] + v2['size']) / 2 + 1e-4
    adj = defaultdict(set)
    for i in range(len(idx)):
        for j in range(i + 1, len(idx)):
            if touch(idx[i], idx[j]): adj[idx[i]].add(idx[j]); adj[idx[j]].add(idx[i])
    return idx, adj


def stubs(M, net):
    idx, adj = graph(M, net)
    alive = set(idx); ch = True
    while ch:
        ch = False
        for n in list(alive):
            if n[0] == 'p': continue
            if len(adj[n] & alive) <= 1:
                alive.discard(n); ch = True
    dead = [n for n in idx if n not in alive]
    L = sum(math.hypot(M['tracks'][i]['x2'] - M['tracks'][i]['x1'], M['tracks'][i]['y2'] - M['tracks'][i]['y1']) for k, i in dead if k == 't')
    return dead, L


nets = ['D%d' % n for n in range(8, 16)] + ['SDRAM-D%d' % n for n in range(8, 16)] + ['LED1', 'N$LD1A', 'BTN', 'FPGA-CCLK', 'A4', 'LED0_B']
for net in nets:
    db_, Lb = stubs(base, net) if any(t['net'] == net for t in base['tracks']) else ([], 0)
    dn, Ln = stubs(PL, net)
    if db_ or dn:
        print('  %-11s base stub objs %d (%.3f mm)  placed %d (%.3f mm)' % (net, len(db_), Lb, len(dn), Ln))
        for k, i in dn:
            o = PL['tracks'][i] if k == 't' else PL['vias'][i]
            print('       ', k, {kk: (round(vv, 3) if isinstance(vv, float) else vv) for kk, vv in o.items()})

print('\n=== E. per-pad copper attachments of R pads (tombstoning symmetry) ===')
idxc = {}
for q in parts + [dict(ref=m['ref']) for m in moves]:
    for pn in ('1', '2'):
        p = pads[(q['ref'], pn)]
        att = []
        for t in PL['tracks']:
            if t['net'] == p['net'] and t['layer'] in p['layers'] and C.pad_seg(p, (t['x1'], t['y1'], t['x2'], t['y2'])) <= t['w'] / 2 + 1e-4:
                inside = [C.pad_point(p, x, y) == 0 for x, y in ((t['x1'], t['y1']), (t['x2'], t['y2']))]
                att.append('w%.4f%s' % (t['w'], '' if any(inside) else '(passes)'))
        vv = ['via %s-%s' % (span(v)[0][:3], span(v)[-1][:3]) for v in PL['vias'] if v['net'] == p['net'] and C.pad_point(p, v['x'], v['y']) <= v['size'] / 2]
        idxc[(q['ref'], pn)] = (att, vv)
    a1, v1 = idxc[(q['ref'], '1')]; a2, v2 = idxc[(q['ref'], '2')]
    print('  %-5s pad1 %s %s | pad2 %s %s' % (q['ref'], a1, v1, a2, v2))

print('\n=== F. SDRAM-Dn and Dn path lengths along copper (Dijkstra on track graph) ===')


def path_len(M, net, a, b):
    """shortest copper path between two pad centres; nodes = track endpoints, pad centres, via centres"""
    pts = []
    def nid(x, y, lay):
        for i, (px, py, pl) in enumerate(pts):
            if abs(px - x) < 2e-3 and abs(py - y) < 2e-3 and pl == lay: return i
        pts.append((x, y, lay)); return len(pts) - 1
    E = defaultdict(list)
    T = [t for t in M['tracks'] if t['net'] == net]
    V = [v for v in M['vias'] if v['net'] == net]
    for t in T:
        i, j = nid(t['x1'], t['y1'], t['layer']), nid(t['x2'], t['y2'], t['layer'])
        d = math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']); E[i].append((j, d)); E[j].append((i, d))
    # T-junctions: endpoint lying on another track's interior
    for t in T:
        for x, y in ((t['x1'], t['y1']), (t['x2'], t['y2'])):
            for u in T:
                if u is t or u['layer'] != t['layer']: continue
                if C.seg_dist(u['x1'], u['y1'], u['x2'], u['y2'], x, y) < 2e-3:
                    k = nid(x, y, t['layer'])
                    for ex, ey in ((u['x1'], u['y1']), (u['x2'], u['y2'])):
                        j = nid(ex, ey, u['layer']); d = math.hypot(ex - x, ey - y); E[k].append((j, d)); E[j].append((k, d))
    for v in V:
        sp = span(v); ids = [nid(v['x'], v['y'], l) for l in sp]
        for i in ids:
            for j in ids:
                if i != j: E[i].append((j, 0.0))
        # track ends inside the land join at the via centre
        for k, (x, y, l) in enumerate(list(pts)):
            if l in sp and math.hypot(x - v['x'], y - v['y']) <= v['size'] / 2 + 1e-4:
                j = nid(v['x'], v['y'], l); d = math.hypot(x - v['x'], y - v['y']); E[k].append((j, d)); E[j].append((k, d))
    def pad_nodes(p):
        out = []
        for k, (x, y, l) in enumerate(list(pts)):
            if l in p['layers'] and C.pad_point(p, x, y) <= 1e-4:
                out.append((k, math.hypot(x - p['x'], y - p['y'])))
        return out
    import heapq
    src = pad_nodes(a); dst = {k: d for k, d in pad_nodes(b)}
    dist = {}; h = [(d, k) for k, d in src]; heapq.heapify(h); best = None
    while h:
        d, k = heapq.heappop(h)
        if k in dist: continue
        dist[k] = d
        if k in dst:
            c = d + dst[k]; best = c if best is None else min(best, c)
        for j, w in E[k]:
            if j not in dist: heapq.heappush(h, (d + w, j))
    tot = sum(math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) for t in T)
    return best, tot, len(V)


u1 = {p['net']: p for p in PL['pads'] if p['ref'] == 'U1'}
u1b = {p['net']: p for p in base['pads'] if p['ref'] == 'U1'}
for n in range(16):
    r = 'R%d' % (119 + n)
    if (r, '1') in pads:
        s, st, sv = path_len(PL, 'SDRAM-D%d' % n, pads[('U3', BALL[n])], pads[(r, '1')])
        d, dt, dv = path_len(PL, 'D%d' % n, pads[(r, '2')], u1['D%d' % n])
    else:
        s = st = sv = None
        d, dt, dv = path_len(PL, 'D%d' % n, pads[('U3', BALL[n])], u1['D%d' % n])
    b3 = [p for p in base['pads'] if p['ref'] == 'U3' and p['pad'] == BALL[n]][0]
    bd, bdt, bdv = path_len(base, 'D%d' % n, b3, u1b['D%d' % n])
    f = lambda x: 'NONE' if x is None else '%.3f' % x
    print('  D%-2d SDRAM-Dn path %s (%s vias) | Dn path %s (total %.3f, %d vias) | base U3->U1 path %s (total %.3f, %d vias)' % (
        n, f(s), sv, f(d), dt, dv, f(bd), bdt, bdv))
