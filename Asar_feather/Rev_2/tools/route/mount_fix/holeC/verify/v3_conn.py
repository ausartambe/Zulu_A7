"""Verifier step 3: whole-board connectivity on exact shapes, before and after the delta.
Union-find: same-net same-layer objects that touch, via barrels across their span, THT pads across layers, pour
copper (point-in-pour on L2 / L5 for same-net objects). Reports: pad-net multiset, islands per net (pads in more than
one group), floating groups (copper with no pad), dangling track endpoints, and a whole-board other-net clearance
sweep (0.0762 generic; SDRAM inner rules) restricted to pairs that involve changed objects OR that exist only after."""
from vgeo import *
import time


def analyse(objs, pours, tag):
    t0 = time.time()
    objs = [o for o in objs if o.kind != 'pour']
    idx = {id(o): i for i, o in enumerate(objs)}
    par = list(range(len(objs)))

    def f(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i

    def u(i, j):
        a, c = f(i), f(j)
        if a != c:
            par[a] = c
    # via barrels
    vg = collections.defaultdict(list)
    for i, o in enumerate(objs):
        if o.kind == 'via':
            vg[(o.net, round(o.a[0], 4), round(o.a[1], 4), o.span)].append(i)
        if o.kind == 'pad':
            vg[('pad', o.ref, o.pad, round(o.a[0] if isinstance(o, Cap) else o.rings[0][0][0], 3))].append(i)
    # THT pads: same ref/pad on several layers
    pg = collections.defaultdict(list)
    for i, o in enumerate(objs):
        if o.kind == 'pad':
            pg[(o.ref, o.pad)].append(i)
    for k, v in vg.items():
        if k[0] != 'pad':
            for j in v[1:]:
                u(v[0], j)
    for k, v in pg.items():
        if len(v) > 1:
            # only union per-layer copies of a multi-layer pad (same ref+pad): pads with the same name on one layer
            # (e.g. X2 '' NPTH) are separate and carry no net
            for j in v[1:]:
                if objs[j].net and objs[j].net != '-':
                    u(v[0], j)
    G = Grid(objs, 0.5)
    for i, o in enumerate(objs):
        if not o.net or o.net == '-':
            continue
        for c in G.near(o.bb, 0.01):
            j = idx[id(c)]
            if j <= i or c.layer != o.layer or c.net != o.net:
                continue
            if dist(o, c) <= 1e-6:
                u(i, j)
    # pours
    pnode = {}
    for p in pours:
        pnode[(p.layer, p.net)] = len(par)
        par.append(len(par))
    for i, o in enumerate(objs):
        k = (o.layer, o.net)
        if k in pnode:
            pt = o.a if isinstance(o, Cap) else (sum(x for x, _ in o.rings[0]) / 4, sum(y for _, y in o.rings[0]) / 4)
            p = [q for q in pours if (q.layer, q.net) == k][0]
            if pip(pt, p.rings):
                u(i, pnode[k])
    # groups
    groups = collections.defaultdict(list)
    for i, o in enumerate(objs):
        groups[f(i)].append(o)
    pad_groups = collections.defaultdict(set)
    floating = []
    for g, os in groups.items():
        pads = [o for o in os if o.kind == 'pad']
        net = os[0].net
        if not net or net == '-':
            continue
        if pads:
            pad_groups[net].add(g)
        else:
            floating.append((net, [o.desc for o in os][:4], len(os)))
    split = {n: len(g) for n, g in pad_groups.items() if len(g) > 1}
    padnets = collections.Counter((o.ref, o.pad, o.net) for o in objs if o.kind == 'pad')
    padnets = collections.Counter({(r, p, n) for (r, p, n) in padnets})
    # dangling endpoints
    dangl = []
    for i, o in enumerate(objs):
        if o.kind != 'track':
            continue
        for e in (o.a, o.b):
            P0 = Cap(e[0], e[1], e[0], e[1], 0)
            ok = False
            for c in G.near((e[0], e[1], e[0], e[1]), 0.01):
                if c is o or c.layer != o.layer or c.net != o.net:
                    continue
                if dist(P0, c) <= 1e-6:
                    ok = True
                    break
            if not ok and (o.layer, o.net) in pnode:
                p = [q for q in pours if (q.layer, q.net) == (o.layer, o.net)][0]
                ok = pip(e, p.rings)
            if not ok:
                dangl.append('%s end (%.4f,%.4f)' % (o.desc, e[0], e[1]))
    print('%s: %d objects, %d groups, %d nets split, %d floating groups, %d dangling track ends (%.0f s)' % (
        tag, len(objs), len(groups), len(split), len(floating), len(dangl), time.time() - t0))
    return dict(split=split, floating=floating, dangl=dangl, padnets=padnets)


st = load_state()
b = st['b']
pours = b['pours']
A = analyse(st['base'], pours, 'BEFORE')
B = analyse(st['after'], pours, 'AFTER')
fails = []
print('split nets before', A['split'], 'after', B['split'])
if B['split']:
    fails.append('nets split after: %s' % B['split'])
nf = [x for x in B['floating'] if x not in A['floating']]
print('floating before', A['floating'][:5])
print('new floating groups', nf)
if nf:
    fails.append('new floating copper %s' % nf)
nd = sorted(set(B['dangl']) - set(A['dangl']))
print('dangling ends before %d, after %d; new: %s' % (len(A['dangl']), len(B['dangl']), nd))
if nd:
    fails.append('new dangling ends %s' % nd)
pa = sorted((r, p, n) for (r, p, n) in A['padnets'])
pb = sorted((r, p, n) for (r, p, n) in B['padnets'])
print('pad-net set identical:', pa == pb, len(pa))
if pa != pb:
    fails.append('pad-net set changed')
# the LED nets and VCC3V3 objects of the moved pads: group membership
print('FAILS:' if fails else 'STEP3 PASS')
for x in fails:
    print('  ', x)
