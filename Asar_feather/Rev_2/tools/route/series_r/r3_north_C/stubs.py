"""Leaf-pruning stub check (copper of a net that leads to no pad: repeatedly drop non-pad objects with <= 1
same-net neighbour), copied from r2_review/review.py section D; whole board, start model vs model_placed.
    python stubs.py <start_model> <placed_model>"""
import json, math, sys
from collections import defaultdict
from common import *
import route_conn as C
span = vspan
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



A = load(sys.argv[1]); B = load(sys.argv[2])
nets = sorted({t['net'] for t in B['tracks']} | {v['net'] for v in B['vias']})
new = 0
for net in nets:
    if net in ('GND', 'VCC3V3'):
        continue
    da, La = stubs(A, net) if any(t['net'] == net for t in A['tracks']) or any(v['net'] == net for v in A['vias']) else ([], 0)
    db, Lb = stubs(B, net)
    def key(M, n):
        k, i = n
        o = M['tracks'][i] if k == 't' else M['vias'][i]
        return (k,) + tuple(round(o[c], 3) for c in (('x1', 'y1', 'x2', 'y2') if k == 't' else ('x', 'y')))
    ka = {key(A, n) for n in da}
    extra = [n for n in db if key(B, n) not in ka]
    if da or db:
        print('  %-12s start stub objs %d (%.3f mm)  placed %d (%.3f mm)  new %d' % (net, len(da), La, len(db), Lb, len(extra)))
        for n in extra:
            k, i = n
            o = B['tracks'][i] if k == 't' else B['vias'][i]
            print('       NEW', k, {kk: (round(vv, 3) if isinstance(vv, float) else vv) for kk, vv in o.items()})
    new += len(extra)
print('stubs: %d new dead objects (dead via stacks / tracks leading to no pad) -> %s' % (new, 'PASS' if not new else 'FAIL'))
