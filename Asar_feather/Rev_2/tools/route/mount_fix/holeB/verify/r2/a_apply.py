"""Check 1 (apply): removals exist exactly once; parts 'from' pads match the base; rigid, chirality-keeping moves;
my own base+parts and base+parts+plan equal the designer's model_parts.json / model_placed.json. Writes
placed_rev<N>.json / parts_rev<N>.json (my own builds) for the other checks."""
# 2026-12-02 privacy fix (public repository): the local absolute paths are computed at run time, not written.
import os as _os
_ASAR = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', '..', '..', '..')).replace(chr(92), '/') + '/'   # Asar_feather/
import collections
import copy
import hashlib
import json
import math
import sys

from g import REV, STACK, jl, key_t, key_v, vtype

HERE = _ASAR + 'Rev_2/tools/route/mount_fix/holeB/verify/r2'
probs = []


def P(*a):
    print(*a)


def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()


def norm_model(M):
    return (sorted(json.dumps(p, sort_keys=True) for p in M['pads']),
            sorted(json.dumps(t, sort_keys=True) for t in M['tracks']),
            sorted(json.dumps(v, sort_keys=True) for v in M['vias']), M['planes'], M['board'])


for rev in (2, 1):
    R = REV[rev]
    P('=' * 30, 'Rev', rev)
    P('md5 board', md5(R['pcb'])[:8], 'base', md5(R['base'])[:8])
    B = jl(R['base'])
    plan = jl(R['d'] + '/plan.json')
    parts = jl(R['d'] + '/parts.json')
    P('plan/parts/silk md5', md5(R['d'] + '/plan.json')[:8], md5(R['d'] + '/parts.json')[:8], md5(R['d'] + '/silk.json')[:8])
    # removals exist exactly once (exact dict equality)
    for t in plan['remove']:
        n = sum(1 for x in B['tracks'] if x == t)
        if n != 1:
            probs.append('rev%d remove track found %d times: %s' % (rev, n, t))
    for v in plan['remove_vias']:
        n = sum(1 for x in B['vias'] if x == v)
        if n != 1:
            probs.append('rev%d remove via found %d times: %s' % (rev, n, v))
    dup = [k for k, c in collections.Counter(json.dumps(t, sort_keys=True) for t in plan['remove']).items() if c > 1]
    dupv = [k for k, c in collections.Counter(json.dumps(t, sort_keys=True) for t in plan['remove_vias']).items() if c > 1]
    if dup or dupv:
        probs.append('rev%d duplicate removals %s %s' % (rev, dup, dupv))
    P('removals: %d tracks, %d vias checked' % (len(plan['remove']), len(plan['remove_vias'])))
    # parts
    M = copy.deepcopy(B)
    for pt in parts:
        ref = pt['ref']
        mine = {p['pad']: p for p in M['pads'] if p['ref'] == ref}
        fr, to = pt['from']['pads'], pt['to']['pads']
        if set(mine) != set(fr) or set(fr) != set(to):
            probs.append('%s pad sets differ base %s from %s to %s' % (ref, sorted(mine), sorted(fr), sorted(to)))
            continue
        for k, p in mine.items():
            if abs(p['x'] - fr[k][0]) > 1e-4 or abs(p['y'] - fr[k][1]) > 1e-4:
                probs.append('rev%d %s-%s from %s != base (%s,%s)' % (rev, ref, k, fr[k], p['x'], p['y']))
            if p['layers'] != [pt['from']['layer'] + ' Layer']:
                probs.append('%s-%s layer %s vs %s' % (ref, k, p['layers'], pt['from']['layer']))
        # rigid transform fit: rotation from pad pairs
        ks = sorted(fr)
        a0 = math.atan2(fr[ks[-1]][1] - fr[ks[0]][1], fr[ks[-1]][0] - fr[ks[0]][0])
        a1 = math.atan2(to[ks[-1]][1] - to[ks[0]][1], to[ks[-1]][0] - to[ks[0]][0])
        ang = (math.degrees(a1 - a0)) % 360
        c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        cfx = sum(fr[k][0] for k in ks) / len(ks); cfy = sum(fr[k][1] for k in ks) / len(ks)
        ctx = sum(to[k][0] for k in ks) / len(ks); cty = sum(to[k][1] for k in ks) / len(ks)
        err = 0
        for k in ks:
            dx, dy = fr[k][0] - cfx, fr[k][1] - cfy
            ex, ey = ctx + dx * c - dy * s, cty + dx * s + dy * c
            err = max(err, math.hypot(ex - to[k][0], ey - to[k][1]))
        want = (pt['to']['rot'] - pt['from']['rot']) % 360
        P('%-5s rot fit %.3f deg (parts.json %s -> %s, delta %s), rigid err %.6f, side %s -> %s' % (
            ref, ang, pt['from']['rot'], pt['to']['rot'], want, err, pt['from']['layer'], pt['to']['layer']))
        if err > 2e-3 or abs(((ang - want + 180) % 360) - 180) > 0.01 or pt['from']['layer'] != pt['to']['layer']:
            probs.append('%s transform mismatch' % ref)
        for k, p in mine.items():
            p['x'], p['y'] = to[k][0], to[k][1]
            if round(want) % 180 == 90:
                p['w'], p['h'] = p['h'], p['w']
    Dp = jl(R['d'] + '/model_parts.json')
    eq_parts = norm_model(M) == norm_model(Dp)
    P('model_parts.json == base + parts (mine):', eq_parts)
    if not eq_parts:
        probs.append('rev%d model_parts differs' % rev)
    # copper
    PL = copy.deepcopy(M)
    rk = collections.Counter(json.dumps(t, sort_keys=True) for t in plan['remove'])
    keep = []
    for t in PL['tracks']:
        k = json.dumps(t, sort_keys=True)
        if rk[k] > 0:
            rk[k] -= 1
        else:
            keep.append(t)
    PL['tracks'] = keep
    rv = collections.Counter(json.dumps(t, sort_keys=True) for t in plan['remove_vias'])
    keepv = []
    for v in PL['vias']:
        k = json.dumps(v, sort_keys=True)
        if rv[k] > 0:
            rv[k] -= 1
        else:
            keepv.append(v)
    PL['vias'] = keepv
    for t in plan['tracks']:
        assert set(t) == {'net', 'layer', 'w', 'x1', 'y1', 'x2', 'y2'}, t
        PL['tracks'].append(dict(t))
    for v in plan['vias']:
        i0, i1 = STACK.index(v['from']), STACK.index(v['to'])
        if i0 >= i1:
            probs.append('via from/to order %s' % v)
        PL['vias'].append({'net': v['net'], 'x': v['x'], 'y': v['y'], 'size': v['size'], 'hole': v['hole'], 'span': STACK[i0:i1 + 1]})
    Dpl = jl(R['d'] + '/model_placed.json')
    eq = norm_model(PL) == norm_model(Dpl)
    P('model_placed.json == base + parts + plan (mine):', eq)
    if not eq:
        probs.append('rev%d model_placed differs' % rev)
    # duplicates / zero-length
    bt = collections.Counter(key_t(t) for t in PL['tracks'])
    d1 = [k for k, c in bt.items() if c > 1]
    bv = collections.Counter(key_v(v) for v in PL['vias'])
    d2 = [k for k, c in bv.items() if c > 1]
    zl = [t for t in plan['tracks'] if abs(t['x1'] - t['x2']) + abs(t['y1'] - t['y2']) < 1e-9]
    P('duplicate tracks after:', len(d1), 'duplicate vias after:', len(d2), 'zero-length new:', len(zl))
    if zl or [k for k in d1 if any(key_t(t) == k for t in plan['tracks'])] or [k for k in d2 if any(key_v(dict(v, span=STACK[STACK.index(v['from']):STACK.index(v['to']) + 1])) == k for v in plan['vias'])]:
        probs.append('rev%d new duplicate / zero-length copper' % rev)
    # via kind counts
    def kind(v):
        if v['span'][0] == 'Top Layer' and v['span'][-1] == 'Bottom Layer':
            return 'through'
        if len(v['span']) == 2:
            return 'laser'
        return 'buried'
    rem = collections.Counter(kind(v) for v in plan['remove_vias'])
    add = collections.Counter(kind({'span': STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]}) for v in plan['vias'])
    P('vias removed', dict(rem), 'added', dict(add), '; tracks removed', len(plan['remove']), 'added', len(plan['tracks']))
    P('counts base pads %d tracks %d vias %d -> placed tracks %d vias %d' % (len(B['pads']), len(B['tracks']), len(B['vias']), len(PL['tracks']), len(PL['vias'])))
    json.dump(PL, open('%s/placed_rev%d.json' % (HERE, rev), 'w'))
    json.dump(M, open('%s/parts_rev%d.json' % (HERE, rev), 'w'))

# rev1 vs rev2 edit files identical
for f in ('plan.json', 'parts.json', 'silk.json'):
    a = open(REV[2]['d'] + '/' + f, 'rb').read(); b = open(REV[1]['d'] + '/' + f, 'rb').read()
    P('%s rev1 == rev2 bytes: %s' % (f, a == b))
P('PROBLEMS:', probs or 'none')
