"""Check 1 (apply): plan removes exist exactly once in the base model (and in my own KiCad dump); parts.json 'from'
pads match the base; model_parts / model_placed == base + parts + plan, rebuilt here with my own code."""
import collections
import copy
import json
import math

D = '..'
B = json.load(open(D + '/../model_base.json'))
K = json.load(open('kc_base.json'))
PLAN = json.load(open(D + '/plan.json'))
PARTS = json.load(open(D + '/parts.json'))
MP = json.load(open(D + '/model_parts.json'))
MPL = json.load(open(D + '/model_placed.json'))
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
bad = []


def T(t):
    return (t['net'], t['layer'], round(t['w'], 4), tuple(sorted([(round(t['x1'], 4), round(t['y1'], 4)),
                                                                 (round(t['x2'], 4), round(t['y2'], 4))])))


def V(v):
    sp = v['span'] if 'span' in v else STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]
    return (v['net'], round(v['x'], 4), round(v['y'], 4), round(v['size'], 4), round(v['hole'], 4), tuple(sp))


def P(p):
    return (p['ref'], p['pad'], p['net'], round(p['x'], 4), round(p['y'], 4), round(p['w'], 4), round(p['h'], 4),
            tuple(p['layers']), p['drill'], p['plated'], p['shape'])


# 1a removes: exact dict match, exactly once
for t in PLAN['remove']:
    n_exact = sum(1 for u in B['tracks'] if u == t)
    n_key = sum(1 for u in B['tracks'] if T(u) == T(t))
    n_kc = sum(1 for u in K['tracks'] if (u['net'], u['layer'], round(u['w'], 4), tuple(sorted([
        (round(u['a'][0], 4), round(u['a'][1], 4)), (round(u['b'][0], 4), round(u['b'][1], 4))]))) == T(t))
    print('remove track %-14s %-12s w%.4f (%.4f,%.4f)-(%.4f,%.4f): exact %d key %d kc %d' % (
        t['net'], t['layer'], t['w'], t['x1'], t['y1'], t['x2'], t['y2'], n_exact, n_key, n_kc))
    if n_exact != 1 or n_key != 1 or n_kc != 1:
        bad.append(('remove track count', t))
for v in PLAN['remove_vias']:
    n_exact = sum(1 for u in B['vias'] if u == v)
    n_key = sum(1 for u in B['vias'] if V(u) == V(v))
    print('remove via %-14s (%.4f,%.4f) %.2f/%.2f %s-%s: exact %d key %d' % (
        v['net'], v['x'], v['y'], v['size'], v['hole'], v['span'][0], v['span'][-1], n_exact, n_key))
    if n_exact != 1 or n_key != 1:
        bad.append(('remove via count', v))
# any OTHER via record at the removed sites (a stack partly left behind)?
for v in PLAN['remove_vias']:
    rest = [u for u in B['vias'] if math.hypot(u['x'] - v['x'], u['y'] - v['y']) < 0.01 and u not in PLAN['remove_vias']]
    if rest:
        bad.append(('via left at a removed site', v, rest))
        print('  !! via left at removed site', rest)
# tracks that ended at a removed via or a moved pad and are NOT removed: do they still land on something?
print()
print('tracks (not removed) touching a removed via position or a moved pad centre in the base:')
moved_refs = {p['ref'] for p in PARTS}
mpads = [p for p in B['pads'] if p['ref'] in moved_refs]
for t in B['tracks']:
    if t in PLAN['remove']:
        continue
    for e in ((t['x1'], t['y1']), (t['x2'], t['y2'])):
        for v in PLAN['remove_vias']:
            if math.hypot(e[0] - v['x'], e[1] - v['y']) < v['size'] / 2 + t['w'] / 2 and t['layer'] in v['span']:
                print('  track', T(t), 'end', e, 'touches removed via', V(v))
        for p in mpads:
            if t['layer'] in p['layers'] and abs(e[0] - p['x']) <= p['w'] / 2 + t['w'] / 2 and abs(e[1] - p['y']) <= p['h'] / 2 + t['w'] / 2:
                print('  track', T(t), 'end', e, 'touches moved pad', p['ref'], p['pad'], p['net'])

# 1b parts 'from' == base pads, also my KiCad dump
print()
kp = collections.defaultdict(list)
for p in K['pads']:
    kp[(p['ref'], p['pad'])].append(p)
for mv in PARTS:
    base = {p['pad']: p for p in B['pads'] if p['ref'] == mv['ref']}
    if set(base) != set(mv['from']['pads']):
        bad.append(('pad set', mv['ref']))
    for k, (x, y) in mv['from']['pads'].items():
        p = base[k]
        q = kp[(mv['ref'], k)][0]
        ok = abs(p['x'] - x) < 1e-4 and abs(p['y'] - y) < 1e-4 and abs(q['pos'][0] - x) < 2e-4 and abs(q['pos'][1] - y) < 2e-4
        print('%s-%s from (%.4f,%.4f) base (%.4f,%.4f) kc (%.5f,%.5f) rot kc %.0f %s' % (
            mv['ref'], k, x, y, p['x'], p['y'], q['pos'][0], q['pos'][1], q['rot'], 'OK' if ok else 'MISMATCH'))
        if not ok:
            bad.append(('from pad', mv['ref'], k))
    fp = [f for f in K['fps'] if f['ref'] == mv['ref']][0]
    print('   kc footprint %s pos (%.5f,%.5f) rot %.1f side %s; parts.json from rot %s layer %s' % (
        mv['ref'], fp['pos'][0], fp['pos'][1], fp['rot'], fp['side'], mv['from']['rot'], mv['from']['layer']))
    if round(fp['rot']) % 360 != mv['from']['rot'] % 360 or fp['side'] != mv['from']['layer']:
        bad.append(('from rot/side', mv['ref']))
    # rigid-body check of the 'to' pads: same pad-to-pad vectors, rotated by (to.rot - from.rot)
    dr = mv['to']['rot'] - mv['from']['rot']
    ks = sorted(mv['from']['pads'])
    c, s = math.cos(math.radians(dr)), math.sin(math.radians(dr))
    a0, a1 = mv['from']['pads'][ks[0]], mv['to']['pads'][ks[0]]
    for k in ks[1:]:
        f0, t0 = mv['from']['pads'][k], mv['to']['pads'][k]
        vx, vy = f0[0] - a0[0], f0[1] - a0[1]
        ex = (a1[0] + vx * c - vy * s, a1[1] + vx * s + vy * c)
        err = math.hypot(ex[0] - t0[0], ex[1] - t0[1])
        print('   rigid check %s-%s: expected (%.4f,%.4f) to (%.4f,%.4f) err %.5f' % (mv['ref'], k, ex[0], ex[1], t0[0], t0[1], err))
        if err > 2e-4:
            bad.append(('to not rigid', mv['ref'], k, err))
    if 'origin' in mv:
        o0, o1 = mv['origin']['from'], mv['origin']['to']
        print('   origin from (%.4f,%.4f) kc (%.5f,%.5f); to (%.4f,%.4f)' % (o0[0], o0[1], fp['pos'][0], fp['pos'][1], o1[0], o1[1]))
        for k in ks:
            f0, t0 = mv['from']['pads'][k], mv['to']['pads'][k]
            vx, vy = f0[0] - o0[0], f0[1] - o0[1]
            ex = (o1[0] + vx * c - vy * s, o1[1] + vx * s + vy * c)
            err = math.hypot(ex[0] - t0[0], ex[1] - t0[1])
            print('   about-origin check %s-%s err %.5f' % (mv['ref'], k, err))
            if err > 2e-4:
                bad.append(('origin rotation inconsistent', mv['ref'], k, err))

# 1c rebuild model_parts / model_placed
moves = {m['ref']: m for m in PARTS}
M = copy.deepcopy(B)
for p in M['pads']:
    m = moves.get(p['ref'])
    if m:
        p['x'], p['y'] = m['to']['pads'][p['pad']]
        if (m['to']['rot'] - m['from']['rot']) % 180 == 90:
            p['w'], p['h'] = p['h'], p['w']
c1 = collections.Counter(P(p) for p in M['pads'])
c2 = collections.Counter(P(p) for p in MP['pads'])
print()
print('model_parts pads: mine vs designer: only mine %d, only designer %d' % (sum((c1 - c2).values()), sum((c2 - c1).values())))
print('model_parts tracks/vias identical to base:', MP['tracks'] == B['tracks'], MP['vias'] == B['vias'], MP['planes'] == B['planes'])
if c1 != c2:
    bad.append('model_parts pads differ')
rmT = collections.Counter(T(t) for t in PLAN['remove'])
tr = collections.Counter(T(t) for t in B['tracks']) - rmT + collections.Counter(T(t) for t in PLAN['tracks'])
rmV = collections.Counter(V(v) for v in PLAN['remove_vias'])
vi = collections.Counter(V(v) for v in B['vias']) - rmV + collections.Counter(V(v) for v in PLAN['vias'])
tr2 = collections.Counter(T(t) for t in MPL['tracks'])
vi2 = collections.Counter(V(v) for v in MPL['vias'])
c3 = collections.Counter(P(p) for p in MPL['pads'])
print('model_placed: tracks only mine %d only designer %d; vias only mine %d only designer %d; pads diff %d/%d; planes same %s' % (
    sum((tr - tr2).values()), sum((tr2 - tr).values()), sum((vi - vi2).values()), sum((vi2 - vi).values()),
    sum((c1 - c3).values()), sum((c3 - c1).values()), MPL['planes'] == B['planes']))
if tr != tr2 or vi != vi2 or c1 != c3:
    bad.append('model_placed differs')
print('counts: base tracks %d vias %d -> placed tracks %d vias %d' % (len(B['tracks']), len(B['vias']), len(MPL['tracks']), len(MPL['vias'])))
# plan-internal duplicates / zero-length
for t in PLAN['tracks']:
    if (t['x1'], t['y1']) == (t['x2'], t['y2']):
        bad.append(('zero-length track', t))
dupT = [k for k, n in collections.Counter(T(t) for t in PLAN['tracks']).items() if n > 1]
dupV = [k for k, n in collections.Counter(V(v) for v in PLAN['vias']).items() if n > 1]
print('plan duplicate tracks', dupT, 'duplicate vias', dupV)
# via 'from'/'to' order sanity (from above to)
for v in PLAN['vias']:
    if STACK.index(v['from']) >= STACK.index(v['to']):
        bad.append(('via from/to order', v))
print()
print('CHECK1', 'PASS' if not bad else 'FAIL', bad)
json.dump({'pads': M['pads'], 'tracks': None}, open('mine_parts_pads.json', 'w'))
