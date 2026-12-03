# Rev 1 copy of the round-1 verifier script (holeB/verify/v2_geom.py), paths re-pointed to the Rev 1 board / model
# and to holeB/rev1/; logic unchanged. Generated 2026-12-02.
"""Verifier step 2a: keep-out, NPTH, clearance of all changed copper, board edge, via types, via-in-pad."""
# 2026-12-02 privacy fix (public repository): the local absolute paths are computed at run time, not written.
import os as _os
_ASAR = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', '..', '..', '..')).replace(chr(92), '/') + '/'   # Asar_feather/
from vlib import *
import collections
b0 = load_after(False)
b = load_after(True)
LN = {1: 'Top', 4: 'L2', 2: 'L3', 3: 'L4', 5: 'L5', 32: 'Bot'}
objs = b['objs']
H0 = Cap(HOLE_B[0], HOLE_B[1], HOLE_B[0], HOLE_B[1], 0)
print('NPTH holes:', [(round(x, 3), round(y, 3), round(r, 3), ref) for x, y, r, ref in b['holes']])
parts = json.load(open(_ASAR + 'Rev_2/tools/route/mount_fix/holeB/rev1/parts.json'))
for P in parts:
    for q in b['pads']:
        if q['ref'] == P['ref']:
            t = P['to']['pads'][q['pad']]
            if abs(q['x'] - t[0]) > 2e-3 or abs(q['y'] - t[1]) > 2e-3:
                print('PAD TARGET MISMATCH', q['ref'], q['pad'], (q['x'], q['y']), t)
# ---------------------------------------------------------------- 1. keep-out r 2.50, outer layers
print('\n== Keep-out (hole B centre), outer copper within r 3.0 after the change')
for side in (1, 32):
    rows = []
    for o in objs:
        if o.layer != side or o.kind == 'pour':
            continue
        if o.bb[0] > 8 or o.bb[1] < 15:
            continue
        dd = dist(H0, o, R=4.0)
        if dd < 3.0:
            rows.append((round(dd, 4), o.desc))
    rows.sort()
    print(LN[side], 'nearest:')
    for r in rows[:6]:
        print('   ', r)
    bad = [r for r in rows if r[0] < 2.5]
    print('   INSIDE r2.50:', bad if bad else 'none')
print('outer-layer pours:', [p.desc for p in b['pours'] if p.layer in (1, 32)])
print('inner copper nearest hole B (edge from centre):')
rows = []
for o in objs:
    if o.layer in (4, 2, 3, 5) and o.kind != 'pour' and o.bb[0] < 8 and o.bb[3] > 15:
        rows.append((round(dist(H0, o, R=4.0), 4), LN[o.layer], o.desc))
for r in sorted(rows)[:4]:
    print('   ', r)
for p in b['pours']:
    print('   pour', p.desc, round(dist(H0, p, R=4.0), 4))
# ---------------------------------------------------------------- 2. NPTH
print('\n== NPTH clearance (copper edge to hole wall): fails, and changed objects within 1.0')
for hx, hy, hr, ref in b['holes']:
    Hc = Cap(hx, hy, hx, hy, hr)
    worst = []
    for o in objs:
        if o.kind == 'pour':
            dd = dist(Hc, o, R=3.0)
            if dd < 0.40 - 1e-4:
                worst.append((round(dd, 4), 'POUR<0.40', o.desc))
            continue
        if o.bb[0] > hx + 3 or o.bb[2] < hx - 3 or o.bb[1] > hy + 3 or o.bb[3] < hy - 3:
            continue
        dd = dist(Hc, o, R=3.0)
        chg = getattr(o, 'new', 0) or getattr(o, 'moved', 0)
        if dd < 0.25 - 1e-4 or (chg and dd < 1.0):
            worst.append((round(dd, 4), 'FAIL' if dd < 0.25 - 1e-4 else 'ok', o.desc))
    print(' hole %s (%.2f,%.2f) r%.3f:' % (ref, hx, hy, hr), sorted(worst)[:6] if worst else 'clean')
# ---------------------------------------------------------------- 3. clearance
print('\n== Clearance of changed copper to other-net copper, same layer (0.0762; SDRAM inner 0.1/0.2)')
changed = [o for o in objs if getattr(o, 'new', 0) or getattr(o, 'moved', 0)]
bylayer = collections.defaultdict(list)
for o in objs:
    if o.kind != 'pour':
        bylayer[o.layer].append(o)
fails, tight, pour_hits, same_touch = [], [], [], []
for c in changed:
    for o in bylayer[c.layer]:
        if o is c:
            continue
        if o.bb[0] > c.bb[2] + 0.6 or o.bb[2] < c.bb[0] - 0.6 or o.bb[1] > c.bb[3] + 0.6 or o.bb[3] < c.bb[1] - 0.6:
            continue
        if c.kind == 'pad' and o.kind == 'pad' and getattr(o, 'ref', 1) == getattr(c, 'ref', 2):
            continue
        dd = dist(c, o, R=1.0)
        same = (o.net == c.net and c.net not in ('', '-'))
        if same:
            if dd <= 1e-4:
                same_touch.append((LN[c.layer], c.desc, o.desc))
            continue
        lim = 0.0762
        if c.layer in (2, 3) and (o.net == 'SDRAM-CLK'):
            lim = 0.2
        if dd < lim - 1e-4:
            fails.append((round(dd, 4), LN[c.layer], c.desc, o.desc))
        elif dd < 0.13:
            tight.append((round(dd, 4), LN[c.layer], c.desc, o.desc))
    for p in b['pours']:
        if p.layer == c.layer and p.net != c.net:
            dd = dist(c, p, R=1.0)
            if dd < 0.20:
                pour_hits.append((round(dd, 4), LN[c.layer], c.desc, p.desc))
for f in sorted(fails):
    print(' FAIL', f)
print(' fails:', len(fails))
for t in sorted(tight):
    print(' tight', t)
print(' other-net pour overlap/proximity (the pour repours; antipads):')
for t in sorted(pour_hits):
    print('   ', t)
json.dump([list(x) for x in same_touch], open('same_net_touch.json', 'w'), indent=0)
# ---------------------------------------------------------------- 4. board edge
def edge_dist(o):
    segs = [(o.a, o.b)] if isinstance(o, Cap) else o._e
    best = 9
    for (p, q) in segs:
        for k in range(41):
            x = p[0] + (q[0] - p[0]) * k / 40
            y = p[1] + (q[1] - p[1]) * k / 40
            dW = x if y <= 20.32 else math.hypot(x, y - 20.32) if x <= 0 else 9
            dT = 22.86 - y if x >= 2.54 else 9
            dA = 2.54 - math.hypot(x - 2.54, y - 20.32) if (x <= 2.54 and y >= 20.32) else 9
            best = min(best, dW - o.r, dT - o.r, dA - o.r)
    return best
print('\n== Board-edge distance of changed copper (outline: x=0, top y=22.86, corner arc r2.54 at hole B)')
for e in sorted((round(edge_dist(c), 4), c.desc) for c in changed)[:6]:
    print('  ', e)
# ---------------------------------------------------------------- 5. via types / via in pad / hole-to-hole
print('\n== Via types, via-in-pad, hole-to-hole (0.24, stacked microvias allowed)')
plan = json.load(open(_ASAR + 'Rev_2/tools/route/mount_fix/holeB/rev1/plan.json'))
B = json.load(open(_ASAR + 'Rev_1/tools/route/mount_fix/model_base.json'))
btypes = collections.Counter((v['size'], v['hole'], tuple(v['span'])) for v in B['vias'])
for v in plan['vias']:
    a, z = sorted((SN.index(v['from']), SN.index(v['to'])))
    k = (v['size'], v['hole'], tuple(SN[a:z + 1]))
    print('  new via %-10s (%.3f,%.3f) %s on board x%d' % (v['net'], v['x'], v['y'], (k[0], k[1], k[2][0][:3] + '-' + k[2][-1][:3]), btypes.get(k, 0)))
padobjs = [o for o in objs if o.kind == 'pad' and o.layer in (1, 32)]
padobjs0 = [o for o in b0['objs'] if o.kind == 'pad' and o.layer in (1, 32)]
def vip(v, pads):
    hits = []
    for p in pads:
        if p.layer != v.layer:
            continue
        if p.bb[0] > v.a[0] + 1 or p.bb[2] < v.a[0] - 1 or p.bb[1] > v.a[1] + 1 or p.bb[3] < v.a[1] - 1:
            continue
        if dist(v, p, R=1.0) < 0:
            hits.append(p)
    return hits
inpad = collections.Counter()
for o in b0['objs']:
    if o.kind == 'via' and o.layer in (1, 32):
        for p in vip(o, padobjs0):
            inpad[(round(o.r * 2, 3), o.span)] += 1
for o in objs:
    if o.kind == 'via' and o.layer in (1, 32) and getattr(o, 'new', 0):
        for p in vip(o, padobjs):
            cen = dist(Cap(o.a[0], o.a[1], o.a[0], o.a[1], 0), p, R=1) < 0
            full = all(dist(Cap(o.a[0] + o.r * math.cos(t), o.a[1] + o.r * math.sin(t), o.a[0] + o.r * math.cos(t), o.a[1] + o.r * math.sin(t), 0), p, R=1) <= 1e-6 for t in [k * math.pi / 8 for k in range(16)])
            print('  VIP %s in %s (net %s) centre-in %s land-fully-in %s; same type in pads on base: %d%s' % (
                o.desc, p.desc, p.net, cen, full, inpad.get((round(o.r * 2, 3), o.span), 0), '  THROUGH-IN-PAD!' if o.span == (1, 32) else ''))
        if not vip(o, padobjs):
            print('  via not in a pad:', o.desc)
for o in objs:
    if o.kind == 'via' and o.layer in (1, 32) and not getattr(o, 'new', 0):
        for p in vip(o, padobjs):
            if getattr(p, 'moved', 0):
                print('  EXISTING via under MOVED pad:', o.desc, p.desc, 'through' if o.span == (1, 32) else '')
# hole-to-hole: new via drills vs all drills (vias, PTH pads, NPTH); spans overlap considered
drills = []
for o in objs:
    if o.kind == 'via' and o.layer == o.span[0]:
        hole = getattr(o, 'hole', None)
        if hole is None:
            hole = [v for v in B['vias'] if abs(v['x'] - o.a[0]) < 1e-3 and abs(v['y'] - o.a[1]) < 1e-3]
            hole = hole[0]['hole'] if hole else 0.15
        drills.append((o.a[0], o.a[1], hole / 2, o.span, o.net, getattr(o, 'new', 0), o.desc))
for q in b['pads']:
    if q['hole'] > 0:
        drills.append((q['x'], q['y'], q['hole'] / 2, (1, 32), q['net'], 0, 'pad hole %s-%s' % (q['ref'], q['pad'])))
ORDER = [1, 4, 2, 3, 5, 32]
def ov(s1, s2):
    a1, b1 = ORDER.index(s1[0]), ORDER.index(s1[1])
    a2, b2 = ORDER.index(s2[0]), ORDER.index(s2[1])
    return not (b1 < a2 or b2 < a1)
for d1 in drills:
    if not d1[5]:
        continue
    for d2 in drills:
        if d2 is d1:
            continue
        g = math.hypot(d1[0] - d2[0], d1[1] - d2[1]) - d1[2] - d2[2]
        if g < 0.30:
            stacked = math.hypot(d1[0] - d2[0], d1[1] - d2[1]) < 1e-3 and d1[4] == d2[4]
            print('  h2h %.4f %s | %s | spans overlap %s%s' % (g, d1[6], d2[6], ov(d1[3], d2[3]), ' (stacked same net)' if stacked else ''))
