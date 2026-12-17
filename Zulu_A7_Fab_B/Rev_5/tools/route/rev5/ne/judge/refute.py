"""refute.py -- independent refuter of ne/final (no harness import).  Works on the NATIVE records of a board copy.
usage: refute.py live <copy of the live PcbDoc> <delta_vs_live.json>      (native live board - remove + add, parts turned and shifted)
       refute.py rev4 <copy of the Rev 4 PcbDoc> <plan.json> <spec.json>  (native Rev 4 + two TCK tracks, plan applied)
Prints every check; --dump <file> pickles the resulting copper so that the two routes can be compared."""
import sys, json, math, collections, pickle, struct, os
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import readpcb as P
import numpy as np
from scipy import ndimage
W, H = 68.58, 25.4
TOP, L2, L3, L4, L5, BOT = range(6)
NAT = {1: TOP, 4: L2, 2: L3, 3: L4, 5: L5, 32: BOT}
NAME = {'Top Layer': 0, 'L2-GND': 1, 'L3-SIG': 2, 'L4-SIG': 3, 'L5-VCC3V3': 4, 'Bottom Layer': 5}
PL = {'GND': L2, 'VCC3V3': L5}
q = lambda v: round(v * 1000) / 1000
class O:
    """capsule (one or two points) or convex polygon; per layer geometry identical"""
    __slots__ = ('k', 'net', 'lay', 'pts', 'r', 'tag', 'new', 'hole', 'c', 'ref', 'key')
    def __init__(s, k, net, lay, pts, r, tag, new=False, hole=0., c=None, ref=None, key=None):
        s.k, s.net, s.lay, s.pts, s.r, s.tag, s.new, s.hole, s.c, s.ref, s.key = k, net, lay, pts, r, tag, new, hole, c, ref, key
    def box(s, m=0.):
        x = [p[0] for p in s.pts]; y = [p[1] for p in s.pts]; return min(x)-s.r-m, min(y)-s.r-m, max(x)+s.r+m, max(y)+s.r+m
    def edges(s):
        n = len(s.pts); return [(s.pts[0], s.pts[-1])] if n < 3 else [(s.pts[i], s.pts[(i+1) % n]) for i in range(n)]
def pd(p, a, b):
    vx, vy = b[0]-a[0], b[1]-a[1]; l = vx*vx+vy*vy; t = 0 if l < 1e-18 else max(0, min(1, ((p[0]-a[0])*vx+(p[1]-a[1])*vy)/l))
    return math.hypot(p[0]-a[0]-t*vx, p[1]-a[1]-t*vy)
def ss(a, b, c, d):
    o = lambda p, u, v: (u[0]-p[0])*(v[1]-p[1])-(u[1]-p[1])*(v[0]-p[0])
    if o(a, b, c)*o(a, b, d) < 0 and o(c, d, a)*o(c, d, b) < 0: return 0.
    return min(pd(a, c, d), pd(b, c, d), pd(c, a, b), pd(d, a, b))
def inside(p, poly):
    s = 0
    for i in range(len(poly)):
        a, b = poly[i], poly[(i+1) % len(poly)]; z = (b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])
        if abs(z) < 1e-12: continue
        if s and (z > 0) != (s > 0): return False
        s = z
    return True
def gap(a, b):
    if len(a.pts) > 2 and any(inside(p, a.pts) for p in b.pts): return -9.
    if len(b.pts) > 2 and any(inside(p, b.pts) for p in a.pts): return -9.
    return min(ss(*e, *f) for e in a.edges() for f in b.edges())-a.r-b.r
def shape(x, y, w, h, sh, rot):
    if sh == 1:
        if abs(w-h) < 1e-6: return [(x, y)], w/2
        d = abs(w-h)/2; r = min(w, h)/2; L = [(-d, 0), (d, 0)] if w > h else [(0, -d), (0, d)]
    elif sh == 3:
        a, b = w/2, h/2; c = min(w, h)/4; r = 0.; L = [(-a+c, -b), (a-c, -b), (a, -b+c), (a, b-c), (a-c, b), (-a+c, b), (-a, b-c), (-a, -b+c)]
    else: a, b = w/2, h/2; r = 0.; L = [(-a, -b), (a, -b), (a, b), (-a, b)]
    t = math.radians(rot); c, s = math.cos(t), math.sin(t)
    return [(x+c*u-s*v, y+s*u+c*v) for u, v in L], r
def load(path):
    R = P.load(path); refs = [c.get('SOURCEDESIGNATOR') for c in R['comps']]
    cp = {c['SOURCEDESIGNATOR']: (float(c['X'][:-3])*.0254, float(c['Y'][:-3])*.0254, float(c['ROTATION']), c['LAYER'], c.get('PATTERN')) for c in R['comps'] if 'SOURCEDESIGNATOR' in c}
    pads = []
    for t, s in P.recs(R['ole'].openstream('Pads6/Data').read(), 6):
        b = s[4]; I = lambda o: P.I(b, o); ci = P.H(b, 7); ni = P.H(b, 3); lay = b[0]; mode = b[62]
        g = {}
        sz = {TOP: (I(21), I(25), b[49]), BOT: (I(37), I(41), b[51])}
        for n, l in ((4, L2), (2, L3), (3, L4), (5, L5)):
            if mode == 2 and len(s[5]) > 300:
                f = s[5]; k = n-2; sz[l] = (P.I(f, 4*k), P.I(f, 116+4*k), f[232+k])
            else: sz[l] = (I(29), I(33), b[50])
            if sz[l][0] <= 0: sz[l] = (I(29), I(33), b[50])     # the poured L5 of the live file shows a normal land there
        ls = [0] if lay == 1 else [5] if lay == 32 else list(range(6))
        pads.append(dict(ref=refs[ci] if ci != 65535 else '', pad=s[0][1:].decode('latin1'), net=R['nets'][ni] if ni != 65535 else '', x=I(13), y=I(17),
                         rot=struct.unpack('<d', b[52:60])[0], sz={l: sz[l] for l in ls}, hole=I(45), plated=b[60], mexp=I(90), mmode=b[102]))
    tr = [(t[0], NAT[t[1]], t[2], t[3], t[4], t[5], t[6]) for t in R['tracks'] if t[1] in NAT]
    vi = [(v[0], v[1], v[2], v[3], v[4], min(NAT[v[5]], NAT[v[6]]), max(NAT[v[5]], NAT[v[6]])) for v in R['vias']]
    return R, cp, pads, tr, vi
tk = lambda n, l, x1, y1, x2, y2, w: (n, l, round(w*1e4), *sorted([(round(x1*1e3), round(y1*1e3)), (round(x2*1e3), round(y2*1e3))]))
def close(a, b): return a[:3] == b[:3] and all(abs(u-v) <= 1 for p, r in zip(a[3:], b[3:]) for u, v in zip(p, r))
def take(pool, idx, k, w):
    """pop the record that equals k within 1 um on every coordinate"""
    for d1 in range(-1, 2):
        for d2 in range(-1, 2):
            for e in ((k[3], k[4]), (k[4], k[3])) if w == 't' else (None,):
                b = (k[0], k[1], e[0][0]+d1, e[0][1]+d2) if w == 't' else (k[0], k[1], k[2]+d1, k[3]+d2)
                for i in idx.get(b, ()):
                    if i in pool:
                        c = pool[i]
                        if w == 't':
                            o = c[3:] if (c[3][0], c[3][1]) == b[2:] else (c[4], c[3])
                            if c[2] == k[2] and abs(o[1][0]-e[1][0]) <= 1 and abs(o[1][1]-e[1][1]) <= 1: return i
                        elif c[1] == k[1] and c[4:] == k[4:]: return i
    return None
def apply(tr, vi, rt, rv, at, av):
    T = {i: tk(*t[:6], t[6]) for i, t in enumerate(tr)}; V = {}
    for i, v in enumerate(vi): V[i] = (v[0], (v[5], v[6]), round(v[1]*1e3), round(v[2]*1e3), round(v[3]*1e3), round(v[4]*1e3))
    it = collections.defaultdict(list); iv = collections.defaultdict(list)
    for i, k in T.items():
        for e in k[3:]: it[k[0], k[1], e[0], e[1]].append(i)
    for i, k in V.items(): iv[k[0], k[1], k[2], k[3]].append(i)
    sp = lambda v: tuple(sorted((NAME[v['span'][0]], NAME[v['span'][-1]]) if 'span' in v else (NAME[v['from']], NAME[v['to']])))
    miss = []
    for t in rt:
        i = take(T, it, tk(t['net'], NAME[t['layer']], t['x1'], t['y1'], t['x2'], t['y2'], t['w']), 't')
        if i is None: miss.append(t)
        else: del T[i]
    for v in rv:
        i = take(V, iv, (v['net'], sp(v), round(v['x']*1e3), round(v['y']*1e3), round(v['size']*1e3), round(v['hole']*1e3)), 'v')
        if i is None: miss.append(v)
        else: del V[i]
    print('removals without a native record:', len(miss), miss[:3])
    tr = [(*tr[i], False) for i in T]+[(t['net'], NAME[t['layer']], t['x1'], t['y1'], t['x2'], t['y2'], t['w'], True) for t in at]
    vi = [(*vi[i], False) for i in V]+[(v['net'], v['x'], v['y'], v['size'], v['hole'], *sp(v), True) for v in av]
    return tr, vi
def move(pads, cp, ref, to):
    x0, y0, r0 = cp[ref][:3]; x1, y1, r1 = to; t = math.radians(r1-r0); c, s = round(math.cos(t), 12), round(math.sin(t), 12); n = 0
    for p in pads:
        if p['ref'] == ref: u, v = p['x']-x0, p['y']-y0; p['x'], p['y'], p['rot'], p['new'] = x1+c*u-s*v, y1+s*u+c*v, p['rot']+r1-r0, True; n += 1
    cp[ref] = (x1, y1, r1, *cp[ref][3:]); return n
def objs(pads, tr, vi):
    out = []
    for p in pads:
        by = collections.defaultdict(list)
        for l, z in p['sz'].items():
            if z[0] > 0: by[tuple(round(a, 4) for a in z)].append(l)
        for z, ls in by.items():
            pt, r = shape(p['x'], p['y'], z[0], z[1], z[2], p['rot'])
            out.append(O('p', p['net'], frozenset(ls), pt, r, p['ref']+'-'+p['pad'], p.get('new', False), p['hole'], (p['x'], p['y']), p['ref'], id(p)))
    for t in tr: out.append(O('t', t[0], frozenset([t[1]]), [(t[2], t[3]), (t[4], t[5])], t[6]/2, 'L%d (%.3f,%.3f)-(%.3f,%.3f)' % (t[1]+1, *t[2:6]), t[7]))
    for v in vi: out.append(O('v', v[0], frozenset(range(v[5], v[6]+1)), [(v[1], v[2])], v[3]/2, 'via%d-%d (%.3f,%.3f)' % (v[5]+1, v[6]+1, v[1], v[2]), v[7], v[4], (v[1], v[2])))
    return out
def pairs(S, m):
    G = collections.defaultdict(list); seen = set()
    for i, o in enumerate(S):
        b = o.box(m)
        for x in range(math.floor(b[0]), math.floor(b[2])+1):
            for y in range(math.floor(b[1]), math.floor(b[3])+1): G[x, y].append(i)
    B = [o.box() for o in S]
    for c in G.values():
        for n, i in enumerate(c):
            for j in c[n+1:]:
                if (i, j) in seen: continue
                a, b = B[i], B[j]
                if a[0]-m > b[2] or b[0]-m > a[2] or a[1]-m > b[3] or b[1]-m > a[3]: continue
                seen.add((i, j)); yield i, j
class UF(dict):
    def f(s, a):
        s.setdefault(a, a)
        while s[a] != a: s[a] = s[s[a]]; a = s[a]
        return a
    def u(s, a, b): s[s.f(a)] = s.f(b)
def pour(S, layer, net, res=0.02):
    """raster model of one plane: clearance 0.175 to through vias, 0.09 to everything else (0.1 X1), thermal relief 0.2 / four 0.15 spokes on TH pads"""
    nx, ny = round(W/res), round(H/res); M = np.zeros((ny, nx), bool); e = .25; a = round(e/res); M[a:ny-a, a:nx-a] = True
    def cut(o, c, val=False):
        b = o.box(c); x0, x1 = max(0, int(b[0]/res)-1), min(nx, int(b[2]/res)+2); y0, y1 = max(0, int(b[1]/res)-1), min(ny, int(b[3]/res)+2)
        X, Y = np.meshgrid((np.arange(x0, x1)+.5)*res, (np.arange(y0, y1)+.5)*res); D = np.full(X.shape, 9.); In = np.full(X.shape, len(o.pts) > 2)
        for u, v in o.edges():
            vx, vy = v[0]-u[0], v[1]-u[1]; l = vx*vx+vy*vy; t = np.clip(((X-u[0])*vx+(Y-u[1])*vy)/l, 0, 1) if l > 1e-18 else 0
            D = np.minimum(D, np.hypot(X-u[0]-t*vx, Y-u[1]-t*vy))
            if len(o.pts) > 2: In &= (vx*(Y-u[1])-vy*(X-u[0])) >= 0
        M[y0:y1, x0:x1][(D <= o.r+c) | In] = val
    own = []
    for o in S:
        if layer not in o.lay: continue
        if o.net == net and net:
            if o.k == 'p' and o.hole: cut(o, .2); own.append(o)
            continue
        cut(o, .175 if o.k == 'v' and len(o.lay) == 6 else (.1 if o.ref == 'X1' else .09))
    sp = {}
    for o in own:
        # spokes first drawn, then judged: a spoke counts when its outer end lies on poured copper
        n = 0; x, y = o.c; b = o.box(); hw = (b[2]-b[0])/2; hh = (b[3]-b[1])/2
        for dx, dy, r in ((1, 0, hw), (-1, 0, hw), (0, 1, hh), (0, -1, hh)):
            X = int((x+dx*(r+.2+.06))/res); Y = int((y+dy*(r+.2+.06))/res); k = 3
            ok = 0 <= X < nx and 0 <= Y < ny and (M[Y, X-k:X+k+1].all() if dy else M[Y-k:Y+k+1, X].all())
            path = all(all(not (f.net != net and layer in f.lay and gap(O('t', net, o.lay, [(x+dx*r, y+dy*r), (x+dx*(r+.22), y+dy*(r+.22))], .075, ''), f) < .0895) for f in S if f.net != net and layer in f.lay and abs(f.c[0]-x if f.c else f.pts[0][0]-x) < 3 and abs(f.c[1]-y if f.c else f.pts[0][1]-y) < 3) for _ in (0,))
            if ok and path: n += 1; o2 = O('t', net, o.lay, [(x, y), (x+dx*(r+.25), y+dy*(r+.25))], .075, ''); sp.setdefault(o.tag, []).append(('E' if dx > 0 else 'W' if dx else 'N' if dy > 0 else 'S')); cut(o2, 0, True)
        sp.setdefault(o.tag, [])
    for o in S:
        if o.net == net and layer in o.lay: cut(o, 0, True)
    lab, n = ndimage.label(M); size = np.bincount(lab.ravel()); size[0] = 0
    return M, lab, size*res*res, sp
def connectivity(S):
    """union-find on real geometry + plane pour labels; returns pieces per net, neighbours"""
    uf = UF(); nb = collections.defaultdict(list)
    for i, j in pairs(S, 0.):
        a, b = S[i], S[j]
        if a.net and a.net == b.net and a.lay & b.lay and gap(a, b) <= 1e-6: uf.u(i, j); nb[i].append(j); nb[j].append(i)
    for i, o in enumerate(S):
        uf.f(i)
        if o.k == 'p': uf.u(i, ('pad', o.key))
    pl = {}
    for net, l in PL.items():
        M, lab, size, sp = pour(S, l, net); pl[net] = (M, lab, size, sp)
        for i, o in enumerate(S):
            if o.net == net and l in o.lay and o.k != 't':
                v = lab[int(o.c[1]/.02), int(o.c[0]/.02)]
                if v: uf.u(i, ('plane', net, int(v)))
    R = collections.defaultdict(lambda: collections.defaultdict(list))
    for i, o in enumerate(S):
        if o.net: R[o.net][uf.f(i)].append(i)
    return R, nb, pl
def main():
    mode, path = sys.argv[1:3]; R, cp, pads, tr, vi = load(path); N0 = objs([dict(p) for p in pads], [(*t, False) for t in tr], [(*v, False) for v in vi])
    print('native: pads %d tracks %d vias %d' % (len(pads), len(tr), len(vi)))
    if mode == 'live':
        D = json.load(open(sys.argv[3]))
        for r, m in D['part_moves'].items():
            assert all(abs(a-b) < 2e-3 for a, b in zip(cp[r][:3], m['from'])), (r, cp[r], m)
            print('move', r, move(pads, cp, r, m['to']), 'pads', cp[r][3], m['layer'])
        tr, vi = apply(tr, vi, D['remove'], D['remove_vias'], D['tracks'], D['vias'])
    else:
        Q, Z = json.load(open(sys.argv[3])), json.load(open(sys.argv[4])); tr += [('TCK', L3, 9.6, 20.875, 9.005, 20.875, .0762), ('TCK', L3, 9.005, 20.875, 8.88, 21., .0762)]
        for p in pads:
            if p['net'] in Z['drop_nets']: p['net'] = ''
            if p['ref'] == 'U1' and p['pad'] in Z['pin_map']: p['net'] = Z['pin_map'][p['pad']]
        x, y, r = cp['J1'][:3]; move(pads, cp, 'J1', (x, y+Z['j1_d'], r))
        for r, m in Z['parts'].items(): move(pads, cp, r, (m['x'], m['y'], m['rot']))
        tr, vi = apply(tr, vi, Q['remove'], Q['remove_vias'], Q['tracks'], Q['vias'])
    S = objs(pads, tr, vi); print('result: pads %d tracks %d vias %d' % (len(pads), len(tr), len(vi)))
    if '--dump' in sys.argv:
        pickle.dump(dict(pads=pads, tr=tr, vi=vi, cp=cp, R={k: v for k, v in R.items() if k != 'ole'}), open(sys.argv[sys.argv.index('--dump')+1], 'wb'))
    if '--nocheck' in sys.argv: return
    # ---- clearance, all pairs and all six layers
    def clr(S, lim, only=None):
        o = []
        for i, j in pairs(S, lim):
            a, b = S[i], S[j]
            if only and not (a.new or b.new): continue
            if a.net == b.net and a.net or not a.lay & b.lay or (a.k == b.k == 'p' and a.ref == b.ref): continue
            g = gap(a, b)
            if g < lim: o.append((round(g, 4), a.net, a.tag, b.net, b.tag))
        return sorted(o)
    C = clr(S, .105, 1); print('clearance rows < 0.105 with new / moved copper:', len(C))
    for r in C: print('   ', r)
    key = lambda r: tuple(sorted([(r[1], r[2]), (r[3], r[4])]))
    old = {key(r) for r in clr(N0, .0895)}; nw = [r for r in clr(S, .0895) if key(r) not in old]; print('whole board: rows < 0.0895 before %d, new %s' % (len(old), nw))
    # ---- holes
    Hs = [o for o in S if o.hole]; u = {}
    for o in Hs: u.setdefault((round(o.c[0], 4), round(o.c[1], 4), o.hole, o.k, tuple(sorted(o.lay)) if o.k == 'v' else 0, o.key), o)
    Hs = list(u.values()); hh = []; pr = []
    for n, a in enumerate(Hs):
        for b in Hs[n+1:]:
            if not (a.new or b.new) or abs(a.c[0]-b.c[0]) > 3 or abs(a.c[1]-b.c[1]) > 3: continue
            d = math.dist(a.c, b.c); la = a.lay if a.k == 'v' else set(range(6)); lb = b.lay if b.k == 'v' else set(range(6))
            if d < 1e-4 and not a.k == b.k == 'v': print('coincident', a.tag, b.tag)
            if d > 1e-4:
                g = d-a.hole/2-b.hole/2
                (hh if la & lb else pr).append((round(g, 4), a.net, a.tag, b.net, b.tag))
    print('hole to hole, shared layer, smallest', sorted(hh)[:6]); print('hole to hole, no shared layer, smallest', sorted(pr)[:5])
    # drill wall to foreign copper
    dw = []
    for i, j in pairs(S, .3):
        for a, b in ((S[i], S[j]), (S[j], S[i])):
            if (a.new or b.new) and a.hole and a.net != b.net and (a.lay if a.k == 'v' else set(range(6))) & b.lay and a.key != b.key or (a.new or b.new) and a.k == 'v' and a.net != b.net and a.lay & b.lay:
                dw.append((round(gap(O('v', '', a.lay, [a.c], a.hole/2, ''), b), 4), a.tag, b.tag))
    print('drill wall to foreign copper, smallest', sorted(dw)[:4])
    # via on SMD pads
    vip = []
    for i, j in pairs(S, 0.):
        for a, b in ((S[i], S[j]), (S[j], S[i])):
            if a.k == 'v' and b.k == 'p' and not b.hole and a.lay & b.lay and gap(a, b) < -1e-6 and (a.new or b.new or len(a.lay) == 6): vip.append((a.tag, a.net, b.tag, b.net))
    print('via land over SMD pad (new or through)', vip)
    print('copper to the outline, new:', sorted((round(min(b[0], b[1], W-b[2], H-b[3]), 4), o.net, o.tag) for o in S if o.new for b in [o.box()])[:6])
    # ---- connectivity
    R1, nb, pl = connectivity(S); bad = []
    for n, g in R1.items():
        pc = [x for x in g.values()]; 
        if len(pc) > 1: bad.append((n, [([S[i].tag for i in x][:4], len(x)) for x in sorted(pc, key=len)[:4]]))
    print('nets', len(R1), 'nets in more than one piece:', bad)
    for net in PL:
        M, lab, size, sp = pl[net]; v = sorted((float(round(a, 2)) for a in size if a > 0), reverse=True); print('plane', net, 'pieces', len(v), v[:8], 'spokes', {k: ''.join(a) for k, a in sp.items() if k.startswith('J1') or len(a) < 4})
    R0, _, pl0 = connectivity(N0)
    for net in PL:
        M, lab, size, sp = pl0[net]; v = sorted((float(round(a, 2)) for a in size if a > 0), reverse=True); print('  before', net, len(v), v[:8], {k: ''.join(a) for k, a in sp.items() if k.startswith('J1') or len(a) < 4})
    print('  nets in pieces before', [n for n, g in R0.items() if len(g) > 1])
    # pad sets
    ps = lambda p: collections.Counter((x['ref'], x['pad'], x['net']) for x in p)
    # ---- dead copper
    dead = []
    for i, o in enumerate(S):
        if not o.net or o.k == 'p': continue
        ns = [S[j] for j in nb[i]]
        if o.k == 't':
            for e in o.pts:
                if not any(gap(O('v', '', o.lay, [e], 0, ''), m) <= 1e-6 for m in ns): dead.append((o.net, o.tag, e, o.new))
        else:
            ls = set()
            for m in ns:
                if m.k == 'v' and m.lay != o.lay: ls |= m.lay & o.lay
                elif m.k != 'v': ls |= m.lay & o.lay
            if o.net in PL and PL[o.net] in o.lay: ls.add(PL[o.net])
            if len(ls) < 2: dead.append((o.net, o.tag, sorted(ls), o.new))
    print('dead ends / one-layer vias', dead)
    # octilinear
    print('new tracks off 45', [(t[0], t[2:6]) for t in tr if t[7] and min(abs(t[2]-t[4]), abs(t[3]-t[5]), abs(abs(t[2]-t[4])-abs(t[3]-t[5]))) > 2e-4])
    print('loops (graph cycles) per touched net:', loops(S, nb, {o.net for o in S if o.new}-set(PL)))
    c = collections.Counter('thru' if v[6]-v[5] == 5 else 'buried' if (v[5], v[6]) == (2, 3) else 'laser' for v in vi); print('vias', dict(c))
    for n in ('I2C-SDA', 'I2C-SCL'): print(n, 'length', round(sum(math.hypot(t[2]-t[4], t[3]-t[5]) for t in tr if t[0] == n), 3), 'layers', {t[1]+1 for t in tr if t[0] == n}, 'vias', sum(v[0] == n for v in vi), 'pads', [p['ref']+'-'+p['pad'] for p in pads if p['net'] == n])
def loops(S, nb, nets):
    r = {}
    for n in nets:
        ids = [i for i, o in enumerate(S) if o.net == n]; uf = UF(); node = lambda i, e: (i, e)
        T = [i for i in ids if S[i].k == 't']; X = [i for i in ids if S[i].k != 't']
        for i in X:
            uf.f(i)
            for j in nb[i]:
                if S[j].k != 't': uf.u(i, j)
            if S[i].k == 'p': uf.u(i, ('p', S[i].key))
        ends = {}
        for i in T:
            for e in (0, 1):
                k = (i, e); uf.f(k); p = O('v', '', S[i].lay, [S[i].pts[e]], 0, ''); hit = None
                for j in nb[i]:
                    if S[j].k != 't' and gap(p, S[j]) <= 1e-6: uf.u(k, j)
                    if S[j].k == 't':
                        for f in (0, 1):
                            if math.dist(S[i].pts[e], S[j].pts[f]) < .003: uf.u(k, (j, f))
        cyc = []; g = UF()
        for i in T:
            a, b = uf.f((i, 0)), uf.f((i, 1))
            if g.f(a) == g.f(b): cyc.append(S[i].tag)
            else: g.u(a, b)
        if cyc: r[n] = cyc
    return r
if __name__ == '__main__': main()
