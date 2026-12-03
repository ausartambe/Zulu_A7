# Rev 1 copy of the round-1 verifier script (holeB/verify/v3_conn.py), paths re-pointed to the Rev 1 board / model
# and to holeB/rev1/; logic unchanged. Generated 2026-12-02.
"""Verifier step 2b: connectivity (every net one island, no floating copper, no new antennae), base vs after.
Pours: an object connects to its own-net pour where it touches the poured copper as saved; a new via that lands in
an old antipad (a hole left by a removed object) is reported so the repour can be judged by hand."""
from vlib import *
import collections, sys

def analyse(b, tag):
    objs = [o for o in b['objs']]
    bynet = collections.defaultdict(list)
    for o in objs:
        bynet[o.net].append(o)
    # node ids: vias share id across layers, pads across layers
    key = {}
    nodes = []
    def nid(o):
        if o.kind == 'via':
            k = ('via', round(o.a[0], 4), round(o.a[1], 4), o.span, o.net)
        elif o.kind == 'pad':
            k = ('pad', o.ref, o.pad)
        else:
            k = ('obj', id(o))
        if k not in key:
            key[k] = len(nodes); nodes.append(k)
        return key[k]
    res = {}
    antenna = []
    for net, os_ in bynet.items():
        if net in ('', '-'):
            continue
        ids = [nid(o) for o in os_]
        parent = {i: i for i in ids}
        def f(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]; i = parent[i]
            return i
        def u(i, j):
            a, c = f(i), f(j)
            if a != c: parent[a] = c
        bylayer = collections.defaultdict(list)
        for o, i in zip(os_, ids):
            bylayer[o.layer].append((o, i))
        for L, lst in bylayer.items():
            pours = [(o, i) for o, i in lst if o.kind == 'pour']
            rest = [(o, i) for o, i in lst if o.kind != 'pour']
            # grid
            g = collections.defaultdict(list)
            for k, (o, i) in enumerate(rest):
                for gx in range(int(math.floor(o.bb[0])), int(math.floor(o.bb[2])) + 1):
                    for gy in range(int(math.floor(o.bb[1])), int(math.floor(o.bb[3])) + 1):
                        g[(gx, gy)].append(k)
            for k, (o, i) in enumerate(rest):
                cand = set()
                for gx in range(int(math.floor(o.bb[0])), int(math.floor(o.bb[2])) + 1):
                    for gy in range(int(math.floor(o.bb[1])), int(math.floor(o.bb[3])) + 1):
                        cand.update(g[(gx, gy)])
                for k2 in cand:
                    if k2 <= k: continue
                    o2, i2 = rest[k2]
                    if f(i) == f(i2): continue
                    if o2.bb[0] > o.bb[2] or o2.bb[2] < o.bb[0] or o2.bb[1] > o.bb[3] or o2.bb[3] < o.bb[1]: continue
                    if dist(o, o2, R=0.5) <= 1e-5:
                        u(i, i2)
                for p, pi in pours:
                    if o.kind in ('via', 'pad') or o.layer in (4, 5):
                        if f(i) == f(pi): continue
                        if dist(o, p, R=0.5) <= 1e-5:
                            u(i, pi)
            # antennae: track endpoints touching nothing else of the net on this layer
            for k, (o, i) in enumerate(rest):
                if o.kind != 'track': continue
                for end in (o.a, o.b):
                    P0 = Cap(end[0], end[1], end[0], end[1], 0)
                    ok = False
                    cand = g[(int(math.floor(end[0])), int(math.floor(end[1])))]
                    for k2 in cand:
                        if k2 == k: continue
                        o2 = rest[k2][0]
                        if dist(P0, o2, R=0.5) <= 1e-5:
                            ok = True; break
                    if not ok:
                        for p, pi in pours:
                            if dist(P0, p, R=0.5) <= 1e-5:
                                ok = True; break
                    if not ok:
                        antenna.append((net, L, round(end[0], 4), round(end[1], 4), o.desc))
        comps = collections.defaultdict(list)
        for o, i in zip(os_, ids):
            comps[f(i)].append(o)
        with_pad = [c for c in comps.values() if any(o.kind == 'pad' for o in c)]
        without = [c for c in comps.values() if not any(o.kind == 'pad' for o in c)]
        res[net] = (len(with_pad), [sorted(set(o.desc for o in c))[:4] for c in without],
                    [sorted(set('%s-%s' % (o.ref, o.pad) for o in c if o.kind == 'pad'))[:6] for c in with_pad])
    return res, antenna

b0 = load_after(False)
b1 = load_after(True)
r0, a0 = analyse(b0, 'base')
r1, a1 = analyse(b1, 'after')
print('nets', len(r0), len(r1))
for net in sorted(set(r0) | set(r1)):
    x0, x1 = r0.get(net), r1.get(net)
    if x0 is None or x1 is None or x0[0] != x1[0] or len(x0[1]) != len(x1[1]):
        print('CHANGE', net, 'base islands-with-pads %s floating %s -> after %s floating %s' % (
            x0[0] if x0 else None, len(x0[1]) if x0 else None, x1[0] if x1 else None, len(x1[1]) if x1 else None))
        if x1 and x1[0] > 1: print('    after islands:', x1[2])
        if x1: print('    after floating:', x1[1][:6])
multi = [n for n, x in r1.items() if x[0] > 1]
print('nets with >1 pad island after:', multi)
for n in multi:
    print('   ', n, r1[n][2], 'base', r0[n][0])
fl = [(n, x[1]) for n, x in r1.items() if x[1]]
print('nets with floating copper after:', [(n, len(f)) for n, f in fl])
s0 = set(a0); s1 = set(a1)
print('antenna endpoints base %d after %d' % (len(s0), len(s1)))
for a in sorted(s1 - s0): print('  NEW antenna', a)
for a in sorted(s0 - s1): print('  removed antenna', a)
