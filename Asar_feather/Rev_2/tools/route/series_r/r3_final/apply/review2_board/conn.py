"""Geometric connectivity of every net touched by the change (same-layer copper overlap, vias/Multi pads join
layers; L2/L5 pours join their net's vias). Each net's pads must form one island."""
import collections
import json
import pickle

import clearance as C

S, B = pickle.load(open('boards.pkl', 'rb'))
P = json.load(open('../../plan.json'))
nets = {t['net'] for t in P['tracks']} | {v['net'] for v in P['vias']} | {t['net'] for t in P['remove']} | \
       {v['net'] for v in P['remove_vias']}
nets |= {p['net'] for p in S['pads'] if p['ref'] in ('U3', 'R83') or (p['ref'] or '').startswith('R1') and p['ref'] in
         {'R%d' % n for n in range(119, 135)}}
nets.discard(None)
nets -= {'GND', 'VCC3V3'}   # pour nets: joined through the plane, judged by Connections6 / DRC
print('nets checked: %d' % len(nets))
objs = [o for o in C.all_objs(S) if o.net in nets]
by = collections.defaultdict(list)
for i, o in enumerate(objs):
    by[o.net].append(i)
par = list(range(len(objs)))


def f(i):
    while par[i] != i:
        par[i] = par[par[i]]
        i = par[i]
    return i


def u(a, b):
    a, b = f(a), f(b)
    if a != b:
        par[a] = b


bad = 0
for net, idx in sorted(by.items()):
    # same object across layers (via / Multi pad): same desc
    first = {}
    for i in idx:
        if objs[i].desc in first:
            u(i, first[objs[i].desc])
        else:
            first[objs[i].desc] = i
    for a in range(len(idx)):
        for b in range(a + 1, len(idx)):
            oa, ob = objs[idx[a]], objs[idx[b]]
            if oa.layer != ob.layer:
                continue
            if oa.bb[0] > ob.bb[2] or ob.bb[0] > oa.bb[2] or oa.bb[1] > ob.bb[3] or ob.bb[1] > oa.bb[3]:
                continue
            if C.gap(oa, ob) <= 1e-6:
                u(idx[a], idx[b])
    pads = [i for i in idx if objs[i].kind == 'pad']
    roots = {f(i) for i in pads}
    allroots = {f(i) for i in idx}
    if len(roots) > 1 or len(allroots) > 1:
        bad += 1
        print('  %s: pad islands %d, copper islands %d' % (net, len(roots), len(allroots)))
print('nets with more than one island: %d' % bad)
