# Rev 1 copy of the round-1 verifier script (holeB/verify/v1_apply.py), paths re-pointed to the Rev 1 board / model
# and to holeB/rev1/; logic unchanged. Generated 2026-12-02.
"""Verifier step 1 (independent): every remove exists exactly once in the base model, parts 'from' match the base,
the part transforms are rigid (no mirror), and model_placed == base + parts + plan (rebuilt here from scratch)."""
# 2026-12-02 privacy fix (public repository): the local absolute paths are computed at run time, not written.
import os as _os
_ASAR = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', '..', '..', '..')).replace(chr(92), '/') + '/'   # Asar_feather/
import json, math, collections, hashlib
H = _ASAR + 'Rev_2/tools/route/mount_fix/'
print('md5 model_base', hashlib.md5(open(_ASAR + 'Rev_1/tools/route/mount_fix/model_base.json', 'rb').read()).hexdigest())
B = json.load(open(_ASAR + 'Rev_1/tools/route/mount_fix/model_base.json'))
plan = json.load(open(_ASAR + 'Rev_2/tools/route/mount_fix/holeB/rev1/plan.json'))
parts = json.load(open(_ASAR + 'Rev_2/tools/route/mount_fix/holeB/rev1/parts.json'))
DP = json.load(open(_ASAR + 'Rev_2/tools/route/mount_fix/holeB/rev1/model_parts.json'))
DPL = json.load(open(_ASAR + 'Rev_2/tools/route/mount_fix/holeB/rev1/model_placed.json'))
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
bad = []
# 1. removes exist exactly once (exact dict equality)
for t in plan['remove']:
    n = sum(1 for u in B['tracks'] if u == t)
    if n != 1: bad.append(('remove track count %d' % n, t))
for v in plan['remove_vias']:
    n = sum(1 for u in B['vias'] if u == v)
    if n != 1: bad.append(('remove via count %d' % n, v))
# duplicates within the plan
for k in ('remove', 'remove_vias'):
    c = collections.Counter(json.dumps(x, sort_keys=True) for x in plan[k])
    for s, n in c.items():
        if n > 1: bad.append(('duplicate in plan ' + k, s))
print('removes: %d tracks, %d vias checked' % (len(plan['remove']), len(plan['remove_vias'])))
# 2. parts from == base; rigid transform
pads = collections.defaultdict(dict)
for p in B['pads']:
    pads[p['ref']][p['pad']] = p
for P in parts:
    ref = P['ref']; base = pads[ref]
    assert set(P['from']['pads']) == set(base) == set(P['to']['pads']), (ref, set(base))
    for k, (x, y) in P['from']['pads'].items():
        if abs(base[k]['x'] - x) > 1e-6 or abs(base[k]['y'] - y) > 1e-6:
            bad.append(('from mismatch', ref, k, (x, y), (base[k]['x'], base[k]['y'])))
        if base[k]['layers'] != [P['from']['layer'] + ' Layer']:
            bad.append(('layer mismatch', ref, k))
    # fit rotation: angle from pad pairs, check same angle for all and no reflection
    ks = sorted(P['from']['pads'])
    a0 = None; errs = []
    for i in range(len(ks)):
        for j in range(i + 1, len(ks)):
            f1, f2 = P['from']['pads'][ks[i]], P['from']['pads'][ks[j]]
            t1, t2 = P['to']['pads'][ks[i]], P['to']['pads'][ks[j]]
            fa = math.atan2(f2[1] - f1[1], f2[0] - f1[0]); ta = math.atan2(t2[1] - t1[1], t2[0] - t1[0])
            df = math.hypot(f2[0] - f1[0], f2[1] - f1[1]); dt = math.hypot(t2[0] - t1[0], t2[1] - t1[1])
            errs.append(abs(df - dt))
            a = math.degrees(ta - fa) % 360
            if a0 is None: a0 = a
            errs.append(min(abs(a - a0), 360 - abs(a - a0)) / 100.0)
    # chirality: signed area of three pads
    import itertools
    def area(p, tri):
        a, b, c = [p[k] for k in tri]
        return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])
    tris = list(itertools.combinations(ks, 3))
    ch = 0.0
    if tris:
        tri = max(tris, key=lambda t: abs(area(P['from']['pads'], t)))
        ch = area(P['from']['pads'], tri) * area(P['to']['pads'], tri)
    print('%s: rotation %.3f deg (parts.json says %s -> %s), max rigid err %.6f, chirality %s' % (
        ref, a0, P['from']['rot'], P['to']['rot'], max(errs), 'kept' if ch > 0 else ('n/a' if ch == 0 else 'MIRRORED')))
    if max(errs) > 1e-3 or ch < 0 or abs(((P['to']['rot'] - P['from']['rot']) - a0 + 180) % 360 - 180) > 1e-3:
        bad.append(('transform', ref, a0, max(errs), ch))
# 3. rebuild
M = json.loads(json.dumps(B))
mv = {P['ref']: P for P in parts}
for p in M['pads']:
    if p['ref'] in mv:
        P = mv[p['ref']]
        x, y = P['to']['pads'][p['pad']]
        p['x'], p['y'] = x, y
        if (P['to']['rot'] - P['from']['rot']) % 180 == 90:
            p['w'], p['h'] = p['h'], p['w']
def canon(m):
    return (sorted(json.dumps(p, sort_keys=True) for p in m['pads']),
            sorted(json.dumps(t, sort_keys=True) for t in m['tracks']),
            sorted(json.dumps(v, sort_keys=True) for v in m['vias']), m['planes'], m['board'])
print('model_parts.json equals my base+parts:', canon(M) == canon(DP))
if canon(M) != canon(DP):
    a, b = canon(M), canon(DP)
    for i, nm in enumerate(('pads', 'tracks', 'vias')):
        print(nm, 'only mine', set(a[i]) - set(b[i]), 'only theirs', set(b[i]) - set(a[i]))
rm = [json.dumps(t, sort_keys=True) for t in plan['remove']]
M['tracks'] = [t for t in M['tracks'] if json.dumps(t, sort_keys=True) not in rm]
rv = [json.dumps(v, sort_keys=True) for v in plan['remove_vias']]
M['vias'] = [v for v in M['vias'] if json.dumps(v, sort_keys=True) not in rv]
for t in plan['tracks']:
    M['tracks'].append({'net': t['net'], 'layer': t['layer'], 'w': t['w'], 'x1': t['x1'], 'y1': t['y1'], 'x2': t['x2'], 'y2': t['y2']})
for v in plan['vias']:
    a, z = sorted((STACK.index(v['from']), STACK.index(v['to'])))
    M['vias'].append({'net': v['net'], 'x': v['x'], 'y': v['y'], 'size': v['size'], 'hole': v['hole'], 'span': STACK[a:z + 1]})
print('counts base', len(B['tracks']), len(B['vias']), '-> mine', len(M['tracks']), len(M['vias']), 'designer', len(DPL['tracks']), len(DPL['vias']))
eq = canon(M) == canon(DPL)
print('model_placed.json equals my base+parts+plan:', eq)
if not eq:
    a, b = canon(M), canon(DPL)
    for i, nm in enumerate(('pads', 'tracks', 'vias')):
        print(nm, 'only mine', list(set(a[i]) - set(b[i]))[:10], 'only theirs', list(set(b[i]) - set(a[i]))[:10])
json.dump(M, open('my_placed.json', 'w'))
# plan bookkeeping: via kinds
def kind(span):
    if span[0] == 'Top Layer' and span[-1] == 'Bottom Layer': return 'through'
    if len(span) == 2: return 'laser'
    return 'buried'
ck = collections.Counter(); ca = collections.Counter()
for v in plan['remove_vias']: ck[kind(v['span'])] += 1
for v in plan['vias']:
    a, z = sorted((STACK.index(v['from']), STACK.index(v['to']))); ca[kind(STACK[a:z + 1])] += 1
print('vias removed', dict(ck), 'added', dict(ca))
print('tracks removed %d added %d' % (len(plan['remove']), len(plan['tracks'])))
print('PROBLEMS:', bad if bad else 'none')
