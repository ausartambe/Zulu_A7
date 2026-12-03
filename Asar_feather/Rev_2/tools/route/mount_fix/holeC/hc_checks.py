"""Independent checks of the hole C plan (my own geometry, no project gate code). Read-only except stdout.

    python -B hc_checks.py            (in this folder, after build.py)

 1  every removed track / via exists exactly once in ../model_base.json (and is gone from model_placed.json)
 2  exact copper clearance of every NEW or MOVED object (added tracks/vias, moved pads) against all copper of other
    nets on every shared layer (pads incl. PTH rings, tracks, via lands), no pre-filter; rule 0.0762 (Clearance)
 3  NPTH: every copper object on every layer (pads included) >= 0.25 from each NPTH wall (Clearance_NPTH_Track)
 4  hole to hole for the new vias (0.24, AnyNet, sharing a dielectric; PTH/NPTH drills full span)
 5  NO-PLUG: new through vias vs every SMD pad (any net, both sides): land gap >= 0.0762, hole edge to the mask
    opening (pad grown by its Rules6 expansion, sharp rectangle) >= 0.10, land not in another net's opening
 6  mask web of the moved pads to every other pad on their side (sharp-rectangle growth, same net included,
    merged same-net openings exempt), rule MinimumSolderMaskSliver 0.10
 7  board edge: new/moved copper >= 0.30 from the outline (0.3 inset; corner arcs r 2.54 about the holes)
 8  via inventory: lasers / buried / through before and after (mark_microvias --expect)
 9  LED net lengths before / after (centreline, pad centre to pad centre)
"""
import json
import math
import sys
from collections import Counter

sys.dont_write_bytecode = True
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
S = json.load(open('../model_base.json'))
M = json.load(open('model_parts.json'))
P = json.load(open('model_placed.json'))
plan = json.load(open('plan.json'))
parts = json.load(open('parts.json'))
MOVED = {p['ref'] for p in parts}
HOLES = [(p['x'], p['y'], p['drill'] / 2) for p in S['pads'] if p['drill'] > 0 and not p['plated']]
EXP = {'X3': 0.04, 'U2': 0.035, 'U1': 0.0, 'C3': 0.02, 'R130': 0.035, 'R133': 0.035}   # Rules6 (pad_gate prints them)
fails = []


def ps(px, py, x1, y1, x2, y2):
    vx, vy = x2 - x1, y2 - y1
    L = vx * vx + vy * vy
    t = 0 if L == 0 else max(0, min(1, ((px - x1) * vx + (py - y1) * vy) / L))
    return math.hypot(px - x1 - t * vx, py - y1 - t * vy)


def ccw(a, b, c):
    return (c[1] - a[1]) * (b[0] - a[0]) - (b[1] - a[1]) * (c[0] - a[0])


def ss(a, b):
    A, B, C, D = (a[0], a[1]), (a[2], a[3]), (b[0], b[1]), (b[2], b[3])
    if ccw(A, C, D) * ccw(B, C, D) < 0 and ccw(A, B, C) * ccw(A, B, D) < 0:
        return 0.0
    return min(ps(*A, *b), ps(*B, *b), ps(*C, *a), ps(*D, *a))


def rect(p, g=0.0):
    return (p['x'] - p['w'] / 2 - g, p['y'] - p['h'] / 2 - g, p['x'] + p['w'] / 2 + g, p['y'] + p['h'] / 2 + g)


def rp(r, x, y):
    return math.hypot(max(r[0] - x, 0, x - r[2]), max(r[1] - y, 0, y - r[3]))


def rseg(r, s):
    if r[0] <= s[0] <= r[2] and r[1] <= s[1] <= r[3]:
        return 0.0
    E = [(r[0], r[1], r[2], r[1]), (r[2], r[1], r[2], r[3]), (r[2], r[3], r[0], r[3]), (r[0], r[3], r[0], r[1])]
    return min(ss(e, s) for e in E)


def rr(a, b):
    return math.hypot(max(a[0] - b[2], b[0] - a[2], 0), max(a[1] - b[3], b[1] - a[3], 0))


def shape(kind, o):
    if kind == 'pad':
        return ('c', (o['x'], o['y'], min(o['w'], o['h']) / 2)) if o['shape'] == 'circle' else ('r', rect(o))
    if kind == 'trk':
        return ('s', ((o['x1'], o['y1'], o['x2'], o['y2']), o['w'] / 2))
    return ('c', (o['x'], o['y'], o['size'] / 2))


def gap(A, B):
    ka, a = A
    kb, b = B
    if ka == 'c' and kb == 'c':
        return math.hypot(a[0] - b[0], a[1] - b[1]) - a[2] - b[2]
    if ka == 'r' and kb == 'r':
        return rr(a, b) if rr(a, b) > 0 else -1.0
    if ka == 's' and kb == 's':
        return ss(a[0], b[0]) - a[1] - b[1]
    if ka == 'c' and kb == 'r':
        return rp(b, a[0], a[1]) - a[2]
    if ka == 'c' and kb == 's':
        return ps(a[0], a[1], *b[0]) - a[2] - b[1]
    if ka == 's' and kb == 'r':
        return rseg(b, a[0]) - a[1]
    return gap(B, A)


def layers_of(kind, o):
    if kind == 'pad':
        return o['layers'] or (STACK if o['drill'] > 0 else [])
    if kind == 'trk':
        return [o['layer']]
    return o['span']


def objs(Mo):
    out = []
    for p in Mo['pads']:
        if p['drill'] > 0 and not p['plated']:
            continue
        out.append(('pad', p))
    out += [('trk', t) for t in Mo['tracks']] + [('via', v) for v in Mo['vias']]
    return out


def lab(k, o):
    if k == 'pad':
        return 'pad %s-%s %s' % (o['ref'], o['pad'], o['net'] or '(no net)')
    if k == 'trk':
        return 'track %s %s (%.3f,%.3f)-(%.3f,%.3f)' % (o['net'], o['layer'][:6], o['x1'], o['y1'], o['x2'], o['y2'])
    return 'via %s (%.3f,%.3f) %.2f/%.2f %s' % (o['net'], o['x'], o['y'], o['size'], o['hole'], '>'.join(s[:3] for s in o['span']))


# ------------------------------------------------------------------ 1 removals
print('== 1 removals exist exactly once in model_base and are gone from model_placed')
for t in plan['remove']:
    n0 = sum(1 for u in S['tracks'] if u == t)
    n1 = sum(1 for u in P['tracks'] if u == t)
    if n0 != 1 or n1 != 0:
        fails.append('remove track %s: %d in base, %d in placed' % (lab('trk', t), n0, n1))
for v in plan['remove_vias']:
    n0 = sum(1 for u in S['vias'] if u == v)
    n1 = sum(1 for u in P['vias'] if u == v)
    if n0 != 1 or n1 != 0:
        fails.append('remove via %s: %d in base, %d in placed' % (lab('via', v), n0, n1))
print('   %d tracks, %d vias checked' % (len(plan['remove']), len(plan['remove_vias'])))

# ------------------------------------------------------------------ 2 clearance of new / moved copper
print('== 2 clearance of new and moved copper to other-net copper (exact, all objects, rule 0.0762)')
newt = [json.dumps(t, sort_keys=True) for t in plan['tracks']]
newv = [(v['net'], v['x'], v['y']) for v in plan['vias']]
O = objs(P)
NEW = [(k, o) for k, o in O if (k == 'pad' and o['ref'] in MOVED) or
       (k == 'trk' and json.dumps(o, sort_keys=True) in newt) or (k == 'via' and (o['net'], o['x'], o['y']) in newv)]
rows = []
for k, o in NEW:
    L = set(layers_of(k, o))
    best = {}
    for k2, o2 in O:
        if o2 is o or (o2['net'] and o2['net'] == o['net']):
            continue
        sh = set(layers_of(k2, o2)) & L
        if not sh:
            continue
        g = gap(shape(k, o), shape(k2, o2))
        for l in sh:
            if l not in best or g < best[l][0]:
                best[l] = (g, lab(k2, o2))
    for l in STACK:
        if l in best:
            g, w = best[l]
            rows.append((g, lab(k, o), l, w))
            if g < 0.0762 - 1e-4:
                fails.append('clearance %.4f %s on %s vs %s' % (g, lab(k, o), l, w))
for g, a, l, w in sorted(rows):
    print('   %.4f  %-58s %-12s %s' % (g, a, l, w))

# ------------------------------------------------------------------ 3 NPTH (all copper, all layers, pads included)
print('== 3 NPTH wall clearance, whole placed board, every layer (rule 0.25)')
worst = []
for hx, hy, hr in HOLES:
    for k, o in O:
        g = gap(shape(k, o), ('c', (hx, hy, hr)))
        worst.append((g, '(%.2f,%.2f)' % (hx, hy), lab(k, o)))
worst.sort()
for w in worst[:5]:
    print('   %.4f  hole %s  %s' % w)
bad = [w for w in worst if w[0] < 0.25 - 1e-4]
fails += ['npth %.4f %s %s' % w for w in bad]
print('   hole C only, nearest 5:')
for w in [w for w in worst if w[1] == '(48.26,2.54)'][:5]:
    print('   %.4f  hole %s  %s' % w)

# ------------------------------------------------------------------ 4 hole to hole
print('== 4 hole to hole for the new vias (0.24 edge to edge, sharing a dielectric)')
for v in plan['vias']:
    i0, i1 = STACK.index(v['from']), STACK.index(v['to'])
    diel = set(range(i0, i1))                      # dielectric k lies between layer k and k+1
    best = (9, '')
    for w in P['vias']:
        if (w['x'], w['y'], w['net']) == (v['x'], v['y'], v['net']) and STACK.index(w['span'][0]) == i0:
            continue
        j0, j1 = STACK.index(w['span'][0]), STACK.index(w['span'][-1])
        if not diel & set(range(j0, j1)):
            continue
        d = math.hypot(w['x'] - v['x'], w['y'] - v['y'])
        if d < 1e-6:
            continue
        g = d - w['hole'] / 2 - v['hole'] / 2
        if g < best[0]:
            best = (g, lab('via', w))
    for p in P['pads']:
        if p['drill'] > 0:
            g = math.hypot(p['x'] - v['x'], p['y'] - v['y']) - p['drill'] / 2 - v['hole'] / 2
            if g < best[0]:
                best = (g, 'drill %s-%s' % (p['ref'], p['pad']))
    print('   %.4f  %-50s nearest %s' % (best[0], lab('via', dict(v, span=[v['from'], v['to']])), best[1]))
    if best[0] < 0.24 - 1e-4:
        fails.append('hole-hole %.4f %s' % (best[0], v))

# ------------------------------------------------------------------ 5 NO-PLUG through vias
print('== 5 NO-PLUG: new through vias vs every SMD pad (land gap >= 0.0762, hole to opening >= 0.10)')
for v in plan['vias']:
    if not (v['from'] == 'Top Layer' and v['to'] == 'Bottom Layer'):
        continue
    best_l, best_h = (9, ''), (9, '')
    for p in P['pads']:
        if p['drill'] > 0 or len(p['layers']) != 1:
            continue
        e = EXP.get(p['ref'], 0.05)
        if p['shape'] == 'circle':
            dcu = math.hypot(p['x'] - v['x'], p['y'] - v['y']) - p['w'] / 2
            dmk = dcu - e
        else:
            dcu = rp(rect(p), v['x'], v['y'])
            dmk = rp(rect(p, e), v['x'], v['y'])
        lg, hg = dcu - v['size'] / 2, dmk - v['hole'] / 2
        if lg < best_l[0]:
            best_l = (lg, '%s-%s %s' % (p['ref'], p['pad'], p['layers'][0][:3]))
        if hg < best_h[0]:
            best_h = (hg, '%s-%s %s' % (p['ref'], p['pad'], p['layers'][0][:3]))
        if p['net'] != v['net'] and dmk < v['size'] / 2:
            fails.append('via land in other-net opening %s %s-%s' % (v, p['ref'], p['pad']))
    print('   %s (%.3f,%.3f): land gap %.4f (%s), hole to opening %.4f (%s)' % (v['net'], v['x'], v['y'],
                                                                             best_l[0], best_l[1], best_h[0], best_h[1]))
    if best_l[0] < 0.0762 - 1e-4 or best_h[0] < 0.10 - 1e-4:
        fails.append('no-plug %s' % v)

# ------------------------------------------------------------------ 6 mask web of moved pads
print('== 6 mask web of the moved pads (sharp-rect openings, any net, rule 0.10)')
for p in [q for q in P['pads'] if q['ref'] in MOVED]:
    side = p['layers'][0]
    e1 = EXP.get(p['ref'], 0.05)
    best = (9, '')
    for q in P['pads']:
        if q is p or not ((side in q['layers']) or (q['drill'] > 0 and q['plated'])):
            continue
        if q['drill'] > 0 and not q['plated']:
            continue
        e2 = EXP.get(q['ref'], 0.05)
        a, b = rect(p), rect(q)
        gx, gy = max(a[0] - b[2], b[0] - a[2]), max(a[1] - b[3], b[1] - a[3])
        if q['shape'] == 'circle':
            web = rp(a, q['x'], q['y']) - q['w'] / 2 - e1 - e2
        elif gx > 0 and gy > 0:
            web = math.hypot(max(gx - e1 - e2, 0), max(gy - e1 - e2, 0))
        else:
            web = max(gx, gy) - e1 - e2
        if web < best[0]:
            best = (web, '%s-%s %s' % (q['ref'], q['pad'], q['net']))
    print('   %s-%s %-7s %s: web %.4f to %s' % (p['ref'], p['pad'], p['net'], side[:3], best[0], best[1]))
    if best[0] < 0.10 - 1e-4:
        fails.append('mask web %s-%s %.4f %s' % (p['ref'], p['pad'], best[0], best[1]))

# ------------------------------------------------------------------ 7 edge
print('== 7 board edge (0.30)')
Wb, Hb = S['board']['w'], S['board']['h']


def dedge(x, y):
    d = min(x, y, Wb - x, Hb - y)
    for hx, hy in ((2.54, 2.54), (2.54, 20.32), (48.26, 2.54), (48.26, 20.32)):
        if (x < 2.54 or x > Wb - 2.54) and (y < 2.54 or y > Hb - 2.54) and abs(x - hx) <= 2.54 and abs(y - hy) <= 2.54:
            d = min(d, 2.54 - math.hypot(x - hx, y - hy))
    return d


emin = (9, '')
for k, o in NEW:
    sh = shape(k, o)
    if sh[0] == 'r':
        pts = [(sh[1][0], sh[1][1], 0), (sh[1][2], sh[1][3], 0), (sh[1][0], sh[1][3], 0), (sh[1][2], sh[1][1], 0)]
    elif sh[0] == 'c':
        pts = [(sh[1][0], sh[1][1], sh[1][2])]
    else:
        (x1, y1, x2, y2), r = sh[1]
        pts = [(x1, y1, r), (x2, y2, r)]
    for x, y, r in pts:
        d = dedge(x, y) - r
        if d < emin[0]:
            emin = (d, lab(k, o))
print('   min %.4f (%s)' % emin)
if emin[0] < 0.30:
    fails.append('edge %.4f %s' % emin)

# ------------------------------------------------------------------ 8 via inventory
print('== 8 via inventory')


def inv(Mo):
    c = Counter()
    for v in Mo['vias']:
        s = v['span']
        if len(s) == 6:
            c['through'] += 1
        elif s == ['L3-SIG', 'L4-SIG']:
            c['buried L3-L4'] += 1
        elif len(s) == 2:
            c['laser'] += 1
        else:
            c['other'] += 1
    return c


a, b = inv(S), inv(P)
for k in sorted(set(a) | set(b)):
    print('   %-13s %5d -> %5d (%+d)' % (k, a[k], b[k], b[k] - a[k]))
print('   mark_microvias --expect %d (Rev 2)' % b['laser'])

# ------------------------------------------------------------------ 9 LED net lengths
print('== 9 LED anode net copper (sum of track lengths, all layers; vias counted)')
for net in ('N$LD0G', 'N$LD0B', 'N$LD0R', 'VCC3V3@R80/R82 stacks'):
    if '@' in net:
        continue
    for name, Mo in (('before', S), ('after', P)):
        L = sum(math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) for t in Mo['tracks'] if t['net'] == net)
        nv = sum(1 for v in Mo['vias'] if v['net'] == net)
        lays = sorted({t['layer'] for t in Mo['tracks'] if t['net'] == net})
        print('   %-7s %-6s %6.2f mm of track, %d via records, layers %s' % (net, name, L, nv, ', '.join(lays)))

# ------------------------------------------------------------------ 10 netlist identity and connectivity
print('== 10 pads keep their nets; touched nets are one island each (own union-find; planes join vias reaching them)')
key = lambda p: (p['ref'], p['pad'], p['net'])
if sorted(map(key, S['pads'])) != sorted(map(key, P['pads'])):
    fails.append('pad/net multiset changed')
print('   pad (ref, pad, net) multiset identical: %s (%d pads)' % (sorted(map(key, S['pads'])) == sorted(map(key, P['pads'])), len(P['pads'])))
PLANES = S['planes']


def islands(Mo, net):
    items = []
    for p in Mo['pads']:
        if p['net'] == net:
            items.append((set(layers_of('pad', p)), shape('pad', p), '%s-%s' % (p['ref'], p['pad'])))
    for t in Mo['tracks']:
        if t['net'] == net:
            items.append(({t['layer']}, shape('trk', t), None))
    for v in Mo['vias']:
        if v['net'] == net:
            items.append((set(v['span']), shape('via', v), None))
    for L, n in PLANES.items():
        if n == net:
            items.append(({L}, None, 'PLANE ' + L))
    par = list(range(len(items)))

    def f(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            li, lj = items[i][0], items[j][0]
            sh = li & lj
            if not sh:
                continue
            if items[i][1] is None or items[j][1] is None:      # plane: any via/pad object on that layer joins it
                o = items[j] if items[i][1] is None else items[i]
                if o[1][0] == 'c' and o[2] is None:          # vias only (pads on planes do not exist here)
                    par[f(i)] = f(j)
                continue
            if gap(items[i][1], items[j][1]) <= 1e-6:
                par[f(i)] = f(j)
    g = {}
    for i, it in enumerate(items):
        g.setdefault(f(i), []).append(it[2])
    return [sorted(x for x in v if x) for v in g.values()]


for net in ('N$LD0G', 'N$LD0B', 'N$LD0R'):
    for name, Mo in (('before', S), ('after', P)):
        isl = islands(Mo, net)
        print('   %-7s %-6s %d island(s): %s' % (net, name, len(isl), isl))
        if name == 'after' and (len(isl) != 1 or any(not x for x in isl)):
            fails.append('net %s islands %s' % (net, isl))
# VCC3V3: the moved pads reach the L5 plane through their in-pad laser
for p in [q for q in P['pads'] if q['ref'] in MOVED and q['net'] == 'VCC3V3']:
    v = [w for w in P['vias'] if w['net'] == 'VCC3V3' and p['layers'][0] in w['span'] and gap(shape('via', w), shape('pad', p)) < 0]
    ok = any('L5-VCC3V3' in w['span'] for w in v)
    print('   %s-%s VCC3V3 tie to the L5 pour: %s (%s)' % (p['ref'], p['pad'], ok, ', '.join(lab('via', w) for w in v)))
    if not ok:
        fails.append('no plane tie %s-%s' % (p['ref'], p['pad']))

# ------------------------------------------------------------------ 11 bodies of the moved parts (body_check model)
print('== 11 moved-part bodies vs every body and pad on their side (nominal and maximum; X2 = header housing)')
import os
sys.path.insert(0, os.path.abspath('../../..'))
import body_check as BC  # noqa: E402
parts_b = BC.build(P, json.load(open('comps_after.json')))
for ref in sorted(MOVED):
    side = [s for s in parts_b if ref in parts_b[s]][0]
    me = parts_b[side][ref]
    best = []
    for r2, o in parts_b[side].items():
        if r2.split('[')[0] == ref:
            continue
        for x, xt in zip(me['body'], me['bodyt']):
            for y, yt in zip(o['body'], o['bodyt'] or o['body']):
                best.append((BC.gap(x, y), BC.gap(xt, yt), 'its body to body %s' % r2))
            for pb, p in o['pads']:
                best.append((BC.gap(x, pb), BC.gap(xt, pb), 'its body to pad %s-%s' % (r2, p['pad'])))
        for pb, p in me['pads']:
            for y, yt in zip(o['body'], o['bodyt'] or o['body']):
                best.append((BC.gap(y, pb), BC.gap(yt, pb), 'body %s to its pad %s-%s' % (r2, ref, p['pad'])))
    best.sort()
    for g, gt, w in best[:4]:
        print('   %s (%s): %.3f nominal / %.3f maximum -- %s' % (ref, side, g, gt, w))
    if best and (best[0][0] < 0.10 or min(b[1] for b in best) < 0):
        fails.append('body %s %s' % (ref, best[0]))

print()
print('HC_CHECKS: %d failure(s)' % len(fails))
for f in fails:
    print('   FAIL', f)
print('PASS' if not fails else 'FAIL')
sys.exit(1 if fails else 0)
