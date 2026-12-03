# Rev 1 copy of the round-1 verifier script (holeB/verify/v3b_vias.py), paths re-pointed to the Rev 1 board / model
# and to holeB/rev1/; logic unchanged. Generated 2026-12-02.
"""Verifier step 2d: via stubs. For every via stack (same xy, same net) count the layers on which it meets other
copper of its net (track, pad, plane, a via of another span); a stack meeting copper on fewer than two layers is a
dead via. Base vs after; also the new vias."""
from vlib import *
import collections
def stacks(b):
    objs = [o for o in b['objs']]
    bynet = collections.defaultdict(list)
    for o in objs: bynet[o.net].append(o)
    out = {}
    for net, os_ in bynet.items():
        if net in ('', '-'): continue
        vs = collections.defaultdict(list)
        for o in os_:
            if o.kind == 'via': vs[(round(o.a[0], 4), round(o.a[1], 4))].append(o)
        for xy, lst in vs.items():
            touched = set()
            for v in lst:
                for o in os_:
                    if o.layer != v.layer or o is v: continue
                    if o.kind == 'via' and round(o.a[0], 4) == xy[0] and round(o.a[1], 4) == xy[1]: continue
                    if o.bb[0] > v.bb[2] or o.bb[2] < v.bb[0] or o.bb[1] > v.bb[3] or o.bb[3] < v.bb[1]: continue
                    if dist(v, o, R=0.5) <= 1e-5: touched.add(v.layer)
            out[(net, xy)] = (len(touched), sorted(touched), any(getattr(v, 'new', 0) for v in lst))
    return out
s0 = stacks(load_after(False)); s1 = stacks(load_after(True))
for k, v in sorted(s1.items()):
    if v[0] < 2 and (k not in s0 or s0[k][0] >= 2 or v[2]):
        print('DEAD/STUB via stack after:', k, v, 'base', s0.get(k))
print('stacks <2 layers: base %d after %d' % (sum(1 for v in s0.values() if v[0] < 2), sum(1 for v in s1.values() if v[0] < 2)))
for k, v in sorted(s1.items()):
    if v[2]: print('  new stack', k, 'meets copper on', v[1])
