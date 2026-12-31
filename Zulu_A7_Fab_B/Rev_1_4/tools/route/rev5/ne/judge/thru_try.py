"""thru_try.py -- can one through via (0.35 / 0.20) replace an L4-Bottom laser stack (or L3-L4 + L4-Bottom) of the re-routed Pmod nets?
usage: thru_try.py <pickle from refute.py --dump>    search: site on a 0.025 grid within R of the stack, one-bend 45 degree links on both layers, gaps >= 0.10"""
import sys, pickle, math
sys.dont_write_bytecode = True
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import refute as F
D = pickle.load(open(sys.argv[1], 'rb')); S = F.objs(D['pads'], D['tr'], D['vi']); LIM = .0995; R = 2.0
def near(x, y, r): return [o for o in S if (lambda b: b[0] < x+r and b[2] > x-r and b[1] < y+r and b[3] > y-r)(o.box())]
def links(a, b):
    dx, dy = b[0]-a[0], b[1]-a[1]; m = min(abs(dx), abs(dy)); sx, sy = math.copysign(m, dx), math.copysign(m, dy)
    return [[a, (a[0]+sx, a[1]+sy), b], [a, (b[0]-sx, b[1]-sy), b]]
def ok(net, lay, pts, N):
    for p, q in zip(pts, pts[1:]):
        if math.dist(p, q) < 1e-6: continue
        o = F.O('t', net, frozenset([lay]), [p, q], .0381, '')
        if any(lay in f.lay and f.net != net and F.gap(o, f) < LIM for f in N): return False
    return True
for net, x, y, inner in (('JA4', 51.25, 10.275, 3), ('PMOD-4', 58.65, 10.4, 3), ('JA10', 55.25, 9.8, 3), ('PMOD-10', 56.7, 9.5, 3), ('JA7', 58.025, 11.35, 3), ('JA7', 58.025, 11.35, 2)):
    N = near(x, y, R+1.5); hol = [f for f in N if f.hole]; smd = [f for f in N if f.k == 'p' and not f.hole]
    ends = {l: {p for o in N if o.net == net and l in o.lay and o.k != 'v' for p in (o.pts if o.k == 't' else [o.c])} for l in (inner, 5)}
    sites = good = 0; best = None; n = int(R/.025)
    for i in range(-n, n+1):
        for j in range(-n, n+1):
            p = (x+i*.025, y+j*.025); v = F.O('v', net, frozenset(range(6)), [p], .175, '', False, .2, p)
            if any(f.net != net and math.dist(p, f.c if f.c else f.pts[0]) < 9 and (F.gap(v, f) < LIM) for f in N): continue
            if any(F.gap(v, f) < 1e-6 for f in smd) or any(math.dist(p, f.c)-.1-f.hole/2 < .24 and f.net != net for f in hol): continue
            sites += 1
            a = [l for e in ends[inner] for l in links(p, e) if ok(net, inner, l, N)]
            if not a: continue
            b = [l for e in ends[5] for l in links(p, e) if ok(net, 5, l, N)]
            if b:
                good += 1; c = math.dist(p, (x, y))
                if best is None or c < best[0]: best = (round(c, 3), p, min(a, key=lambda l: math.dist(l[0], l[-1])), min(b, key=lambda l: math.dist(l[0], l[-1])))
    print(net, 'inner L%d' % (inner+1), 'free through sites', sites, 'linked both sides', good, best)
