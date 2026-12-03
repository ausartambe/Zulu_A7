"""Verifier step 1: does the delta apply, and do the designer's model files equal base + parts + plan?
Writes my_parts.json / my_placed.json (independent rebuild) next to this script.
"""
import collections
import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.dirname(HERE)
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
base = json.load(open(os.path.join(D, '..', 'model_base.json')))
plan = json.load(open(os.path.join(D, 'plan.json')))
parts = json.load(open(os.path.join(D, 'parts.json')))
dparts = json.load(open(os.path.join(D, 'model_parts.json')))
dplaced = json.load(open(os.path.join(D, 'model_placed.json')))
fails = []


def say(*a):
    print(*a)


def tmatch(t, r, tol):
    if t['net'] != r['net'] or t['layer'] != r['layer'] or abs(t['w'] - r['w']) > tol:
        return False
    f = all(abs(t[k] - r[k]) <= tol for k in ('x1', 'y1', 'x2', 'y2'))
    b = abs(t['x1'] - r['x2']) <= tol and abs(t['y1'] - r['y2']) <= tol and abs(t['x2'] - r['x1']) <= tol and abs(t['y2'] - r['y1']) <= tol
    return f or b


say('== 1a removals vs model_base.json')
for r in plan['remove']:
    ex = sum(1 for t in base['tracks'] if t == r)
    n2 = sum(1 for t in base['tracks'] if tmatch(t, r, 0.002))
    n10 = sum(1 for t in base['tracks'] if tmatch(t, r, 0.010))
    ok = ex == 1 and n2 == 1 and n10 == 1
    say('  %s exact %d  @0.002 %d  @0.010 %d  %s %s (%.4f,%.4f)-(%.4f,%.4f)' % (
        'OK ' if ok else 'BAD', ex, n2, n10, r['net'], r['layer'], r['x1'], r['y1'], r['x2'], r['y2']))
    if not ok:
        fails.append(('remove', r))
for r in plan['remove_vias']:
    ex = sum(1 for v in base['vias'] if v == r)
    n2 = sum(1 for v in base['vias'] if v['net'] == r['net'] and abs(v['x'] - r['x']) <= 0.002 and abs(v['y'] - r['y']) <= 0.002
             and abs(v['hole'] - r['hole']) <= 0.002 and v['span'][0] == r['span'][0] and v['span'][-1] == r['span'][-1])
    # emit_copper matches on net, hole, centre, first/last layer: a second via at the same spot with the same net and
    # hole but another span must not be confused -- list everything at that spot
    spot = [v for v in base['vias'] if abs(v['x'] - r['x']) <= 0.002 and abs(v['y'] - r['y']) <= 0.002]
    ok = ex == 1 and n2 == 1
    say('  %s exact %d  @0.002 %d  via %s (%.4f,%.4f) %s..%s  [%d vias at this spot: %s]' % (
        'OK ' if ok else 'BAD', ex, n2, r['net'], r['x'], r['y'], r['span'][0], r['span'][-1], len(spot),
        '; '.join('%s %s..%s' % (v['net'], v['span'][0], v['span'][-1]) for v in spot)))
    if not ok:
        fails.append(('remove_via', r))

say('== 1b parts.json "from" pads vs model_base.json, "to" = from + rigid move')
for P in parts:
    ref = P['ref']
    bp = {p['pad'] or 'EP': p for p in base['pads'] if p['ref'] == ref}
    if set(bp) != set(P['from']['pads']) or set(bp) != set(P['to']['pads']):
        fails.append(('pad set', ref)); say('  BAD pad set', ref, sorted(bp), sorted(P['from']['pads']))
    if P['from']['layer'] != P['to']['layer'] or P['from']['rot'] != P['to']['rot']:
        say('  NOTE', ref, 'rotates/flips', P['from']['layer'], P['from']['rot'], '->', P['to']['layer'], P['to']['rot'])
    dxs = set()
    for k, p in bp.items():
        fx, fy = P['from']['pads'][k]
        tx, ty = P['to']['pads'][k]
        if abs(fx - p['x']) > 1e-4 or abs(fy - p['y']) > 1e-4:
            fails.append(('from pad', ref, k)); say('  BAD from', ref, k, (fx, fy), (p['x'], p['y']))
        dxs.add((round(tx - fx, 4), round(ty - fy, 4)))
    say('  %s %s pads=%d  translations %s  (declared dx %.3f dy %.3f)' % (
        'OK ' if len(dxs) == 1 else 'BAD', ref, len(bp), sorted(dxs), P['dx'], P['dy']))
    if len(dxs) != 1 or list(dxs)[0] != (round(P['dx'], 4), round(P['dy'], 4)):
        fails.append(('rigid', ref))

say('== 1c independent rebuild of model_parts / model_placed')
mv = {}
for P in parts:
    for k, (x, y) in P['to']['pads'].items():
        mv[(P['ref'], k)] = (x, y)
M = copy.deepcopy(base)
for p in M['pads']:
    key = (p['ref'], p['pad'] or 'EP')
    if key in mv:
        p['x'], p['y'] = mv[key]
json.dump(M, open(os.path.join(HERE, 'my_parts.json'), 'w'))
R = copy.deepcopy(M)
rm = list(plan['remove'])
keep = []
for t in R['tracks']:
    hit = [i for i, r in enumerate(rm) if r == t]
    if hit:
        rm.pop(hit[0])
    else:
        keep.append(t)
assert not rm
R['tracks'] = keep + [dict(net=t['net'], layer=t['layer'], w=t['w'], x1=t['x1'], y1=t['y1'], x2=t['x2'], y2=t['y2']) for t in plan['tracks']]
rmv = list(plan['remove_vias'])
keepv = []
for v in R['vias']:
    hit = [i for i, r in enumerate(rmv) if r == v]
    if hit:
        rmv.pop(hit[0])
    else:
        keepv.append(v)
assert not rmv
R['vias'] = keepv + [dict(net=v['net'], x=v['x'], y=v['y'], size=v['size'], hole=v['hole'],
                          span=STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]) for v in plan['vias']]
json.dump(R, open(os.path.join(HERE, 'my_placed.json'), 'w'))


def canon(M):
    pads = collections.Counter(json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in sorted(p.items())}) for p in M['pads'])
    tr = collections.Counter()
    for t in M['tracks']:
        a = (round(t['x1'], 4), round(t['y1'], 4)); b = (round(t['x2'], 4), round(t['y2'], 4))
        tr[(t['net'], t['layer'], round(t['w'], 4)) + tuple(sorted([a, b]))] += 1
    vi = collections.Counter((v['net'], round(v['x'], 4), round(v['y'], 4), round(v['size'], 4), round(v['hole'], 4), tuple(v['span'])) for v in M['vias'])
    return pads, tr, vi


for name, mine, theirs in (('model_parts', M, dparts), ('model_placed', R, dplaced)):
    a, b = canon(mine), canon(theirs)
    diffs = [sum((x - y).values()) + sum((y - x).values()) for x, y in zip(a, b)]
    same = diffs == [0, 0, 0] and mine['planes'] == theirs['planes'] and mine['board'] == theirs['board']
    say('  %s %s: pad/track/via multiset differences %s' % ('OK ' if same else 'BAD', name, diffs))
    if not same:
        fails.append(('rebuild', name, diffs))

say('== 1d counts')
def vclass(v):
    return (v['size'], v['hole'], v['span'][0], v['span'][-1])
cb = collections.Counter(vclass(v) for v in base['vias'])
cp = collections.Counter(vclass(v) for v in R['vias'])
for k in sorted(set(cb) | set(cp)):
    if cb[k] != cp[k]:
        say('  via class %s: %d -> %d' % (k, cb[k], cp[k]))
lasers_b = sum(n for k, n in cb.items() if k[1] <= 0.15 and STACK.index(k[3]) - STACK.index(k[2]) == 1)
lasers_p = sum(n for k, n in cp.items() if k[1] <= 0.15 and STACK.index(k[3]) - STACK.index(k[2]) == 1)
thru_b = cb[(0.35, 0.2, 'Top Layer', 'Bottom Layer')]; thru_p = cp[(0.35, 0.2, 'Top Layer', 'Bottom Layer')]
say('  one-dielectric 0.15 vias (lasers + one-layer buried) %d -> %d; through %d -> %d; tracks %d -> %d; vias %d -> %d' % (
    lasers_b, lasers_p, thru_b, thru_p, len(base['tracks']), len(R['tracks']), len(base['vias']), len(R['vias'])))
say('== new vias: type exists on the board for this net?')
for v in plan['vias']:
    span = STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]
    same_net = sum(1 for w in base['vias'] if w['net'] == v['net'] and w['size'] == v['size'] and w['hole'] == v['hole'] and w['span'] == span)
    anyn = sum(1 for w in base['vias'] if w['size'] == v['size'] and w['hole'] == v['hole'] and w['span'] == span)
    say('  %s via %s %.2f/%.2f %s..%s: %d on the board for this net, %d any net' % (
        'OK ' if same_net else 'BAD', v['net'], v['size'], v['hole'], v['from'], v['to'], same_net, anyn))
    if not same_net:
        fails.append(('via type', v))
say('== new tracks: width already used by the net on that layer?')
for t in plan['tracks']:
    n = sum(1 for u in base['tracks'] if u['net'] == t['net'] and u['layer'] == t['layer'] and abs(u['w'] - t['w']) < 1e-6)
    say('  %s %s %s w%.4f: %d existing' % ('OK ' if n else 'NOTE', t['net'], t['layer'], t['w'], n))
say('STEP 1 %s %s' % ('PASS' if not fails else 'FAIL', fails))
