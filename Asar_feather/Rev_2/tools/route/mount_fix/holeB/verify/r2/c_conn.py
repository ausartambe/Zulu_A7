"""Check 2b (connectivity), own code: every net one island (pads), floating copper, dangling track ends, vias that
connect to one thing only; base vs after (my placed model). Pours: every plane-net object on L2 (GND) / L5 (VCC3V3)
whose copper lies inside the pour outline (board pulled back 0.25) joins the pour node."""
# 2026-12-02 privacy fix (public repository): the local absolute paths are computed at run time, not written.
import os as _os
_ASAR = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', '..', '..', '..')).replace(chr(92), '/') + '/'   # Asar_feather/
import collections
import sys

from g import REV, SH, STACK, Grid, S, dist, jl, pt_dist, shapes

HERE = _ASAR + 'Rev_2/tools/route/mount_fix/holeB/verify/r2'
rev = int(sys.argv[1]) if len(sys.argv) > 1 else 2
R = REV[rev]


class UF:
    def __init__(s):
        s.p = {}

    def f(s, a):
        s.p.setdefault(a, a)
        while s.p[a] != a:
            s.p[a] = s.p[s.p[a]]
            a = s.p[a]
        return a

    def u(s, a, b):
        s.p[s.f(a)] = s.f(b)


def analyse(M, tag):
    SS = [s for s in shapes(M) if s.net]
    planes = M['planes']
    G = Grid(SS, 0.5)
    uf = UF()
    for s in SS:
        uf.f(id(s))
    # one object across layers
    byo = collections.defaultdict(list)
    for s in SS:
        byo[id(s.o)].append(s)
    for lst in byo.values():
        for s in lst[1:]:
            uf.u(id(s), id(lst[0]))
    # same net, same layer, touching
    shorts = []
    for a in SS:
        for b in G.near(a, 0.01):
            if id(b) <= id(a) or a.layer != b.layer:
                continue
            d = dist(a, b)
            if d <= 1e-6:
                if a.net == b.net:
                    uf.u(id(a), id(b))
                elif not (a.kind == 'pad' and b.kind == 'pad' and a.ref == b.ref):
                    shorts.append((round(d, 4), SH[a.layer], a.desc, b.desc))
    # pours
    for L, net in planes.items():
        node = 'PLANE ' + L
        uf.f(node)
        for s in SS:
            if s.layer == L and s.net == net:
                uf.u(id(s), node)
    # islands per net
    comp = collections.defaultdict(lambda: collections.defaultdict(list))
    for s in SS:
        comp[s.net][uf.f(id(s))].append(s)
    split, floating = {}, []
    for net, cs in comp.items():
        withpad = [c for c in cs.values() if any(s.kind == 'pad' for s in c)]
        if len(withpad) > 1:
            split[net] = [sorted({'%s-%s' % (s.ref, s.pad) for s in c if s.kind == 'pad'})[:6] for c in withpad]
        for c in cs.values():
            if not any(s.kind == 'pad' for s in c) and not (net in planes.values() and any(uf.f(id(s)) == uf.f('PLANE ' + L) for s in c for L in planes if planes[L] == net)):
                floating.append(sorted({s.desc for s in c})[:4])
    # dangling ends: a track end that lies in no other same-net copper on its layer (pours count on their layer)
    dang = []
    for s in SS:
        if s.kind != 'track':
            continue
        if s.layer in planes and planes[s.layer] == s.net:
            continue
        for (x, y) in s.pts:
            P = S([(x, y)], 0.0)
            ok = False
            for o in G.near(P, 0.01):
                if o is s or o.layer != s.layer or o.net != s.net:
                    continue
                if pt_dist(x, y, o) <= 1e-6:
                    ok = True
                    break
            if not ok:
                dang.append((s.desc, (round(x, 4), round(y, 4))))
    # vias: how many distinct same-net things does a via stack (same x,y,net) touch
    stacks = collections.defaultdict(list)
    for s in SS:
        if s.kind == 'via':
            stacks[(s.net, round(s.o['x'], 4), round(s.o['y'], 4))].append(s)
    lonely = []
    for k, vs in stacks.items():
        vids = {id(v.o) for v in vs}
        touch = set()
        for v in vs:
            if v.layer in planes and planes[v.layer] == v.net:
                touch.add('PLANE ' + v.layer)
                continue
            for o in G.near(v, 0.01):
                if o.layer != v.layer or o.net != v.net or id(o.o) in vids:
                    continue
                if dist(v, o) <= 1e-6:
                    touch.add(id(o.o))
        if len(touch) < 2:
            lonely.append((k, len(touch), sorted({SH[v.layer] for v in vs})))
    print('[%s] nets %d | split nets %d | floating groups %d | shorts %d | dangling track ends %d | vias touching < 2 things %d' % (
        tag, len(comp), len(split), len(floating), len(shorts), len(dang), len(lonely)))
    return dict(split=split, floating=floating, shorts=shorts, dang=dang, lonely=lonely, comp=comp, uf=uf)


B = jl(R['base'])
A = jl('%s/placed_rev%d.json' % (HERE, rev))
print('=' * 20, 'Rev', rev)
rb = analyse(B, 'base ')
ra = analyse(A, 'after')
for k in ('split', 'floating', 'shorts', 'dang', 'lonely'):
    vb, va = rb[k], ra[k]
    if isinstance(vb, dict):
        print(' %s: base %s | after %s' % (k, vb, va))
    else:
        new = [x for x in va if x not in vb]
        gone = [x for x in vb if x not in va]
        print(' %s: base %d after %d | NEW: %s | gone: %s' % (k, len(vb), len(va), new, gone))
# pad -> net map unchanged
pb = {(p['ref'], p['pad']): p['net'] for p in B['pads']}
pa = {(p['ref'], p['pad']): p['net'] for p in A['pads']}
print(' pad->net map identical:', pb == pa, len(pb))
# nets touched by the plan: pad list per island after
plan = jl(R['d'] + '/plan.json')
nets = sorted({t['net'] for t in plan['tracks'] + plan['remove']} | {v['net'] for v in plan['vias'] + plan['remove_vias']})
for n in nets:
    cs = ra['comp'][n]
    print('  net %-12s islands %d, pads per island %s' % (n, len(cs), [len([s for s in c if s.kind == 'pad']) for c in cs.values()][:8]))
