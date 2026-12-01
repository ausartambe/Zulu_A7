"""assemble: model_parts - rip + hand + routed (+ hand fixes) -> plan.json (diff), model_placed.json (exact)
   python build.py routed1.json[,routed2.json] [--fix fix.json]"""
import argparse
from common import *
import prep, rip2

ap = argparse.ArgumentParser(); ap.add_argument('routed', nargs='?', default='')
ap.add_argument('--fix', default='', help='json {remove:[tracks], remove_vias:[vias], tracks:[], vias:[]} applied last')
ap.add_argument('--out', default='')
a = ap.parse_args()
M = load('model_parts.json')
rt, rv = rip2.rip(M)
ht, hv = prep.hand()
ids = {id(t) for t in rt} | {id(v) for v in rv}
F = dict(M)
F['tracks'] = [t for t in M['tracks'] if id(t) not in ids] + ht
F['vias'] = [v for v in M['vias'] if id(v) not in ids] + hv
for f in [x for x in a.routed.split(',') if x]:
    Rr = load(f)
    F['tracks'] += [dict(t) for t in Rr['tracks']]
    F['vias'] += [dict(v, span=vspan(v)) for v in Rr['vias']]
if a.fix:
    X = load(a.fix)
    rmk = {tk(t) for t in X.get('remove', [])}
    F['tracks'] = [t for t in F['tracks'] if tk(t) not in rmk] + X.get('tracks', [])
    rvk = {vk(v) for v in X.get('remove_vias', [])}
    F['vias'] = [v for v in F['vias'] if vk(v) not in rvk] + [dict(v, span=vspan(v)) for v in X.get('vias', [])]
for t in F['tracks']:
    for k in ('x1', 'y1', 'x2', 'y2'):
        t[k] = round(t[k], 4)
for v in F['vias']:
    v['x'], v['y'] = round(v['x'], 4), round(v['y'], 4)
P = diff_plan(M, F)
out = a.out or '.'
save(P, os.path.join(out, 'plan.json'), 1)
Pl = apply(M, P)
save(Pl, os.path.join(out, 'model_placed.json'))
# exactness: model_placed == F as multisets of keys
from collections import Counter
ct = Counter(tk(t) for t in Pl['tracks']) == Counter(tk(t) for t in F['tracks'])
cv = Counter(vk(v) for v in Pl['vias']) == Counter(vk(v) for v in F['vias'])
print('plan: remove %d, remove_vias %d, tracks %d, vias %d; model_placed == target: tracks %s vias %s' % (
    len(P['remove']), len(P['remove_vias']), len(P['tracks']), len(P['vias']), ct, cv))
