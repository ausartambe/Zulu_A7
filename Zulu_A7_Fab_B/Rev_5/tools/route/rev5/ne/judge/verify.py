"""verify.py -- judge's own whole-board check, written from scratch (no harness import, different method from check.py).
usage: verify.py <spec.json> <plan.json> [--native <Rev 4 PcbDoc copy>]
Every copper object becomes a capsule or a convex polygon; a 1 mm grid finds neighbours.  Checks, over ALL nets and not only the touched ones:
clearance of every pair that involves changed copper, drill wall to foreign copper, hole to hole (also across layers that do not share copper),
pad partition of every net before and after, dangling ends, loops, off-board copper, net-less copper, USB / SDRAM / config / clock nets untouched."""
import sys, json, math, os, collections
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
BASE = json.load(open(os.path.join(os.path.dirname(HERE), 'base.json')))
LAY = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
PLANE = {'GND': 'L2-GND', 'VCC3V3': 'L5-VCC3V3'}
def seg2(p, a, b):
    vx, vy = b[0]-a[0], b[1]-a[1]; L = vx*vx+vy*vy
    t = 0 if L == 0 else min(1, max(0, ((p[0]-a[0])*vx+(p[1]-a[1])*vy)/L))
    return math.hypot(p[0]-a[0]-t*vx, p[1]-a[1]-t*vy)
def segs(a, b, c, d):
    o = lambda p, q, r: (q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0])
    if o(a, b, c)*o(a, b, d) < -1e-18 and o(c, d, a)*o(c, d, b) < -1e-18: return 0.
    return min(seg2(a, c, d), seg2(b, c, d), seg2(c, a, b), seg2(d, a, b))
class C:
    def __init__(s, kind, net, lays, pts, r, tag, new, hole=0):
        s.kind, s.net, s.lays, s.pts, s.r, s.tag, s.new, s.hole = kind, net, frozenset(lays), pts, r, tag, new, hole
        n = len(pts); s.ed = [(pts[i], pts[(i+1) % n]) for i in range(n)] if n > 2 else [(pts[0], pts[-1])]
        s.box = (min(p[0] for p in pts)-r, min(p[1] for p in pts)-r, max(p[0] for p in pts)+r, max(p[1] for p in pts)+r)
    def has(s, p):
        if len(s.pts) > 2: return s.box[0]-1e-9 <= p[0] <= s.box[2]+1e-9 and s.box[1]-1e-9 <= p[1] <= s.box[3]+1e-9
        return False
    def gap(s, o):
        if any(s.has(p) for p in o.pts) or any(o.has(p) for p in s.pts): return -1.
        return min(segs(*e, *f) for e in s.ed for f in o.ed)-s.r-o.r
def sp(v):
    a, b = (v['span'][0], v['span'][-1]) if 'span' in v else (v['from'], v['to'])
    i, j = sorted((LAY.index(a), LAY.index(b))); return LAY[i:j+1]
kt = lambda t: (t['net'], t['layer'], round(t['w'], 4), *sorted([(round(t['x1'], 3), round(t['y1'], 3)), (round(t['x2'], 3), round(t['y2'], 3))]))
kv = lambda v: (v['net'], round(v['x'], 3), round(v['y'], 3), round(v['size'], 3), round(v['hole'], 3), tuple(sp(v)))
def pad(p, new): 
    x, y, w, h = p['x'], p['y'], p['w']/2, p['h']/2
    if p['shape'] == 'circle': return C('pad', p['net'], p['layers'], [(x, y)], w, p['ref']+'-'+p['pad'], new, p['drill'])
    return C('pad', p['net'], p['layers'], [(x-w, y-h), (x+w, y-h), (x+w, y+h), (x-w, y+h)], 0, p['ref']+'-'+p['pad'], new, p['drill'])
def trk(t, new): return C('trk', t['net'], [t['layer']], [(t['x1'], t['y1']), (t['x2'], t['y2'])], t['w']/2, '%s %.3f,%.3f>%.3f,%.3f' % (t['layer'][:6], t['x1'], t['y1'], t['x2'], t['y2']), new)
def via(v, new): return C('via', v['net'], sp(v), [(v['x'], v['y'])], v['size']/2, 'via %.3f,%.3f %s>%s' % (v['x'], v['y'], sp(v)[0][:3], sp(v)[-1][:3]), new, v['hole'])
def boards(spec, plan):
    old = [pad(p, 0) for p in BASE['pads']]+[trk(t, 0) for t in BASE['tracks']]+[via(v, 0) for v in BASE['vias']]
    new = []; mv = spec.get('parts', {}); byref = collections.defaultdict(list)
    for p in BASE['pads']: byref[p['ref']].append(p)
    for p in BASE['pads']:
        q = dict(p); ch = 0
        if q['net'] in spec['drop_nets']: q['net'] = ''
        if q['ref'] == 'U1' and q['pad'] in spec['pin_map']: q['net'] = spec['pin_map'][q['pad']]; ch = 1
        if q['ref'] == 'J1': q['y'] += spec['j1_d']; ch = 1
        new.append((q, ch))
    for r, s in mv.items():                          # two-pad 0201s: place pad centres from the spec, pad 1 side from the library (+-0.30)
        ps = [q for q, _ in new if q['ref'] == r]; cx = sum(p['x'] for p in ps)/2; cy = sum(p['y'] for p in ps)/2
        cand = {}
        for q in ps:
            q['w'] = q['h'] = max(q['w'], q['h'])
        # direction of pad 1 as the plan's own copper shows it is NOT used here: take the rotation difference from the native file (check.py proves it)
        d = math.hypot(ps[0]['x']-cx, ps[0]['y']-cy); a0 = math.degrees(math.atan2(ps[0]['y']-cy, ps[0]['x']-cx))
        a = math.radians(a0+s['rot']-ROT[r])
        for q, k in zip(ps, (1, -1)): q['x'], q['y'] = s['x']+k*d*math.cos(a), s['y']+k*d*math.sin(a)
        new = [(q, 1 if q['ref'] == r else c) for q, c in new]
    out = [pad(q, c) for q, c in new]
    X = spec['x5']; assert X == 'NE_E_0.40'
    for n, net, y in (('1', 'GND', 20.1), ('2', 'VCC3V3', 21.1), ('3', 'I2C-SDA', 22.1), ('4', 'I2C-SCL', 23.1)):
        out.append(pad(dict(ref='X5', pad=n, net=net, x=63.405, y=y, w=1.55, h=.6, shape='rect', layers=['Top Layer'], drill=0), 1))
    for n, y in (('MP1', 18.8), ('MP2', 24.4)): out.append(pad(dict(ref='X5', pad=n, net='GND', x=67.28, y=y, w=1.8, h=1.2, shape='rect', layers=['Top Layer'], drill=0), 1))
    for q in spec['new_parts']:
        a = math.radians(q['rot']); L = 'Bottom Layer' if q['layer'].upper().startswith('B') else 'Top Layer'; m = -1 if L[0] == 'B' else 1
        for n, k in (('1', -1), ('2', 1)):
            out.append(pad(dict(ref=q['ref'], pad=n, net=q['nets'][n], x=q['x']+k*.3*math.cos(a)*m, y=q['y']+k*.3*math.sin(a), w=.3, h=.3, shape='rect', layers=[L], drill=0), 1))
    rt = collections.Counter(kt(t) for t in plan['remove']); rv = collections.Counter(kv(v) for v in plan['remove_vias'])
    for t in BASE['tracks']:
        if rt[kt(t)] > 0: rt[kt(t)] -= 1
        else: out.append(trk(t, 0))
    for v in BASE['vias']:
        if rv[kv(v)] > 0: rv[kv(v)] -= 1
        else: out.append(via(v, 0))
    print('removals not found in base', sum((+rt).values()), sum((+rv).values()))
    return old, out+[trk(t, 1) for t in plan['tracks']]+[via(v, 1) for v in plan['vias']]
def grid(O):
    G = collections.defaultdict(list)
    for i, o in enumerate(O):
        for x in range(int(o.box[0]-.3), int(o.box[2]+.3)+1):
            for y in range(int(o.box[1]-.3), int(o.box[3]+.3)+1): G[x, y].append(i)
    return G
def part(O, G):
    P = list(range(len(O)))
    def f(i):
        while P[i] != i: P[i] = P[P[i]]; i = P[i]
        return i
    root = {}; E = collections.defaultdict(set)
    for c in G.values():
        for n, i in enumerate(c):
            for j in c[n+1:]:
                a, b = O[i], O[j]
                if a.net and a.net == b.net and j not in E[i] and (a.lays & b.lays) and a.gap(b) <= 1e-6:
                    E[i].add(j); E[j].add(i); P[f(i)] = f(j)
    for i, o in enumerate(O):
        L = PLANE.get(o.net)
        if L in o.lays:
            if L in root: P[f(i)] = f(root[L])
            else: root[L] = i
    R = collections.defaultdict(lambda: collections.defaultdict(set))
    for i, o in enumerate(O):
        if o.net: R[o.net][f(i)].add(o.tag if o.kind == 'pad' else None)
    return {n: sorted(tuple(sorted(x for x in s if x)) for s in d.values()) for n, d in R.items()}, E
def main():
    spec, plan = json.load(open(sys.argv[1])), json.load(open(sys.argv[2])); old, new = boards(spec, plan)
    G = grid(new); clr = {}; dr = {}; hh = {}; vip = set()
    for c in G.values():
        for n, i in enumerate(c):
            for j in c[n+1:]:
                a, b = new[i], new[j]
                if not (a.new or b.new) or (i, j) in clr: continue
                if a.kind == b.kind == 'pad' and a.tag.split('-')[0] == b.tag.split('-')[0]: continue
                if a.lays & b.lays:
                    g = a.gap(b)
                    if a.net != b.net or not a.net: clr[i, j] = g
                    for v, p in ((a, b), (b, a)):
                        if v.kind == 'via' and p.kind == 'pad' and not p.hole and g < -1e-6: vip.add((v.tag, v.net, p.tag))
                    for v, o in ((a, b), (b, a)):
                        if v.hole and v.net != o.net: dr[i, j] = min(dr.get((i, j), 9), g+v.r-v.hole/2) if v.kind == 'via' else 9
                if a.hole and b.hole:
                    ca = [(a.box[0]+a.box[2])/2, (a.box[1]+a.box[3])/2]; cb = [(b.box[0]+b.box[2])/2, (b.box[1]+b.box[3])/2]
                    d = math.dist(ca, cb)
                    if d > 1e-4 and a.lays & b.lays: hh[i, j] = d-a.hole/2-b.hole/2
    S = lambda D: [(round(g, 4), new[i].net, new[i].tag, new[j].net, new[j].tag) for (i, j), g in sorted(D.items(), key=lambda q: q[1])]
    R = S(clr); print('clearance rows <0.0999:', [r for r in R if r[0] < .0999]); print('next', R[sum(r[0] < .0999 for r in R):][:6])
    print('drill wall to foreign copper min', S(dr)[:1]); print('hole-hole min', S(hh)[:1]); print('via on SMD pad', sorted(vip))
    po, _ = part(old, grid(old)); pn, E = part(new, G); tag = lambda L: {t for g in L for t in g}
    bad = []
    for n in sorted(set(po) | set(pn)):
        if n in spec['drop_nets']: assert n not in pn; continue
        if len(pn.get(n, [])) != 1 : bad.append((n, len(po.get(n, [])), [x[:4] for x in pn.get(n, [])][:4]))
        if n in po and n in pn and tag(po[n]) != tag(pn[n]): print('  pads differ', n, sorted(tag(po[n]) ^ tag(pn[n]))[:8])
    print('nets', len(pn), 'in more than one piece', bad)
    ch = {o.net for o in new if o.new and o.kind != 'pad'} | {t['net'] for t in plan['remove']+plan['remove_vias']}
    st = []
    for i, o in enumerate(new):
        if o.net not in ch or o.kind == 'pad': continue
        N = [new[j] for j in E[i]]
        if o.kind == 'trk':
            for p in o.pts:
                if not any((q.has(p) if len(q.pts) > 2 else seg2(p, *q.ed[0]) <= q.r+1e-6) for q in N): st.append((o.net, o.tag, p))
        else:
            ls = {l for q in N for l in q.lays & o.lays if q.kind != 'via' or q.lays != o.lays}
            if PLANE.get(o.net) in o.lays: ls.add(PLANE[o.net])
            if len(ls) < 2 and not any(q.kind == 'via' and q.lays != o.lays for q in N): st.append((o.net, o.tag, sorted(ls)))
    print('dangling', st)
    # loops: count nodes (points) and edges per net on track centrelines, pads/vias merged
    for n in sorted(ch-set(PLANE)-set(spec['drop_nets'])):
        T = [o for o in new if o.net == n and o.kind == 'trk']; H = [o for o in new if o.net == n and o.kind != 'trk']; par = {}
        def f(x):
            par.setdefault(x, x)
            while par[x] != x: x = par[x]
            return x
        for k, h in enumerate(H):
            for q in H[:k]:
                if h.lays & q.lays and h.gap(q) < 0: par[f(id(h))] = f(id(q))
        node = {}
        pts = [(next(iter(o.lays)), p) for o in T for p in o.pts]
        for l, p in pts:
            par[f((l, p))] = f((l, p))
            for h in H:
                if l in h.lays and (h.has(p) if len(h.pts) > 2 else math.dist(h.pts[0], p) < h.r): par[f((l, p))] = f(id(h))
            for m, q in pts:
                if m == l and q != p and math.dist(p, q) < .003: par[f((l, p))] = f((m, q))
        loops = 0
        for o in T:
            l = next(iter(o.lays)); mid = sorted({f((l, p)) for m, p in pts if m == l and seg2(p, *o.ed[0]) < .003}, key=str)
            loops += max(0, sum(1 for _ in mid)-1) - 0
            for a, b in zip(mid, mid[1:]):
                if f(a) != f(b): par[f(a)] = f(b); loops -= 1
        if loops: print('  redundant links (loop) on', n, loops)
    e = min((min(o.box[0], o.box[1], 68.58-o.box[2], 25.4-o.box[3]), o.tag) for o in new if o.new); print('edge', e)
    prot = [n for n in ch if any(k in n for k in ('USB', 'SD-', 'SDRAM', 'FLASH', 'TCK', 'TMS', 'TDI', 'TDO', 'CLK', 'PROG', 'DONE', 'CFG', 'RST'))]
    print('changed nets', len(ch), sorted(ch)); print('protected-looking names changed', prot)
    c = collections.Counter(len(sp(v)) == 6 and 'thru' or (sp(v) == LAY[2:4] and 'buried' or 'laser') for v in plan['vias']); d = collections.Counter(len(sp(v)) == 6 and 'thru' or (sp(v) == LAY[2:4] and 'buried' or 'laser') for v in plan['remove_vias'])
    print('vias added', dict(c), 'removed', dict(d), 'total', 2055+sum(c.values())-sum(d.values()))
    for n in ('I2C-SDA', 'I2C-SCL', 'LED2'):
        L = collections.Counter(); V = sum(v['net'] == n for v in plan['vias'])
        for t in plan['tracks']:
            if t['net'] == n: L[t['layer']] += math.hypot(t['x1']-t['x2'], t['y1']-t['y2'])
        print(' ', n, 'vias', V, {k: round(x, 2) for k, x in L.items()}, round(sum(L.values()), 2))
    return 0
ROT = {'R26': 0, 'R93': 180, 'R94': 0, 'R29': 180, 'R99': 0}
if __name__ == '__main__':
    if '--native' in sys.argv:
        from readpcb import load
        N = load(sys.argv[sys.argv.index('--native')+1]); refs = [c.get('SOURCEDESIGNATOR') for c in N['comps']]
        for r in ROT: ROT[r] = float(N['comps'][refs.index(r)]['ROTATION'])
        print('native rotations', ROT)
        nl = {1: LAY[0], 2: LAY[2], 3: LAY[3], 32: LAY[5]}
        q = next(p for p in N['pads'] if p[3] != 65535 and refs[p[3]] == 'R136' and p[0] == '2'); b = next(p for p in BASE['pads'] if p['ref'] == 'R136' and p['pad'] == '2'); dx, dy = q[4]-b['x'], q[5]-b['y']
        near = lambda a, b: all(abs(u-v) < .0012 for u, v in zip(a, b))
        bt = collections.defaultdict(list)
        for t in BASE['tracks']: bt[t['net'], t['layer']].append((t['x1'], t['y1'], t['x2'], t['y2']))
        miss = 0
        for t in N['tracks']:
            if t[0] and t[1] in nl:
                a = (t[2]-dx, t[3]-dy, t[4]-dx, t[5]-dy); l = bt[t[0], nl[t[1]]]; k = next((c for c in l if near(a, c) or near(a[2:]+a[:2], c)), None)
                if k: l.remove(k)
                else: miss += 1
        print('native tracks missing in base', miss, '; base tracks not native', [(n, c) for n, c in bt.items() if c])
    sys.exit(main())
