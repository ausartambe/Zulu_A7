"""Placement comparison with a quick capacity estimate (exact geometry, read-only):
  (1) SDRAM-Dn stub lengths (U3 ball -> pad 1, octilinear, hand-drawn per place.py)
  (2) U1 east-column Top exits (y of the escape lane): room between U1's column-1 lands and the gap parts' pads for
      a Top->L3 laser via (0.30 land, 0.0762 clearance) -- every Top exit must change layer before the gap parts
  (3) raw lanes on cuts across the corridor on the RIPPED board (+ that variant's pads and stubs): Top at x 29.60 /
      29.95, L3 / L4 (SDRAM 0.10 / 0.10) at x 30.0 and under the strip at y 15.40 (x 31.3-35.2) / y 15.0
  (4) mask web between the two gap parts' facing pads (pad gap - 2 x 0.05 expansion >= 0.10)
  demand: 16 north connections cross x 30 (6 strip Dn + 2 gap Dn ends + A2 A3 BS1 LDQM RAS# WE# SD-CMD CHAN20)
    python compare.py"""
import copy, math
from common import *
import place
import route_conn as C

RIP = load(os.path.join(HERE, 'rip.json'))
BASE = load(START)
fix = {vk(v) for v in load(S1FIX)['remove_vias_add']}
BASE['vias'] = [v for v in BASE['vias'] if vk(v) not in fix]
rk = {tk(t) for t in RIP['remove']}
rv = {vk(v) for v in RIP['remove_vias']}
BASE['tracks'] = [t for t in BASE['tracks'] if tk(t) not in rk]
BASE['vias'] = [v for v in BASE['vias'] if vk(v) not in rv]
HAND = [t for t in load(os.path.join(HERE, 'hand.json'))['tracks'] if not t['net'].startswith('SDRAM-D')]
BASE['tracks'] += HAND   # the U1 escape extensions (same for every variant)
NORTH = {'SDRAM-D%d' % i for i in range(8)} | {'D%d' % i for i in range(8)}


def model(var):
    M = copy.deepcopy(BASE)
    P = place.parts(var)
    for ref, (bit, rot, cx, cy) in P.items():
        for n, net in ((1, 'SDRAM-D%d' % bit), (2, 'D%d' % bit)):
            x, y = place.pad_xy(P, ref, n)
            M['pads'].append(dict(ref=ref, pad=str(n), net=net, x=x, y=y, shape='rect', w=0.3, h=0.3, layers=[T], drill=0.0, plated=False))
    for b, pts in place.stubs(var).items():
        M['tracks'] += path('SDRAM-D%d' % b, pts, T)
    return M


def dist_obj(kind, o, x, y):
    if kind == 'p':
        return C.pad_point(o, x, y)
    if kind == 't':
        return max(0.0, C.seg_dist(o['x1'], o['y1'], o['x2'], o['y2'], x, y) - o['w'] / 2)
    return max(0.0, math.hypot(o['x'] - x, o['y'] - y) - o['size'] / 2)


def items(M, layer):
    out = [('p', p) for p in M['pads'] if layer in (p['layers'] or (STACK if p['drill'] > 0 else []))]
    out += [('t', t) for t in M['tracks'] if t['layer'] == layer]
    out += [('v', v) for v in M['vias'] if layer in vspan(v)]
    return out


def lanes(M, layer, fixed, a0, a1, vertical, w, c, skip=()):
    """count tracks (width w, clearance c) that fit across a cut: vertical cut at x=fixed over y a0..a1 (or horizontal)"""
    its = [(k, o) for k, o in items(M, layer) if (o.get('net') or '') not in skip]
    step = 0.005
    free = []
    s = a0
    while s <= a1 + 1e-9:
        x, y = (fixed, s) if vertical else (s, fixed)
        d = min((dist_obj(k, o, x, y) for k, o in its if abs((o.get('x', o.get('x1', 0))) - x) < 3 and abs((o.get('y', o.get('y1', 0))) - y) < 3), default=9)
        free.append(d >= w / 2 + c)
        s += step
    n, run = 0, 0
    for f in free + [False]:
        if f:
            run += 1
        elif run:
            n += int((run - 1) * step / (w + c)) + 1
            run = 0
    return n


def via_room(M, y, net):
    """x interval east of U1 at height y where a 0.30 laser land fits on Top (other-net copper only, the other
    exits' escape copper included)"""
    its = [(k, o) for k, o in items(M, T) if (o.get('net') or '') != net]
    xs = [round(29.0 + 0.01 * i, 3) for i in range(120)]
    ok = [x for x in xs if math.hypot(x - 28.9, 0) > 0 and min(dist_obj(k, o, x, y) for k, o in its if abs((o.get('x', o.get('x1', 0))) - x) < 2 and abs((o.get('y', o.get('y1', 0))) - y) < 2) >= 0.15 + 0.0762]
    return (min(ok), max(ok)) if ok else None


EXITS = [('FLASH-D01', 13.675), ('WE#', 14.175), ('A3', 14.43), ('SD-CMD', 14.675), ('D1', 14.93), ('D2', 15.675)]
print(__doc__.split('python')[0])
for var in place.VARIANTS:
    M = model(var)
    S = place.stubs(var)
    L = {b: plen(p) for b, p in S.items()}
    print('== %s  gap rot %d at x %.2f, D0 y %.2f, D2 y %.2f' % (var, place.GAPROT[var][0], place.GAPROT[var][1],
                                                               place.VARIANTS[var]['R119'], place.VARIANTS[var]['R121']))
    print('   stubs: ' + ' '.join('D%d %.2f' % (b, L[b]) for b in sorted(L)) + '  worst %.2f, sum %.2f, >2 mm: %s' % (
        max(L.values()), sum(L.values()), [b for b in L if L[b] > 2]))
    vr = []
    for n, y in EXITS:
        r = via_room(M, y, n)
        vr.append('%s@%.3f:%s' % (n, y, 'none' if r is None else '%.2f-%.2f' % r))
    print('   via room for U1 Top exits (x range of a legal 0.30 land centre): ' + '  '.join(vr))
    nv = sum(1 for n, y in EXITS if via_room(M, y, n) is None)
    tl = [lanes(M, T, x, 13.3, 16.6, True, 0.0762, 0.0762) for x in (29.60, 29.95)]
    il = [lanes(M, l, 30.0, 13.3, 16.8, True, 0.10, 0.10) for l in (L3, L4)]
    sl = [lanes(M, l, 15.40, 31.3, 35.2, False, 0.10, 0.10) for l in (L3, L4)]
    print('   raw lanes: Top x29.60 %d / x29.95 %d | L3/L4 at x 30.0: %d / %d | L3/L4 north-south across y 15.40 (x 31.3-35.2): %d / %d'
          % (tuple(tl) + tuple(il) + tuple(sl)))
    print('   -> U1 Top exits with NO via room before the gap parts: %d' % nv)
    P = place.parts(var)
    gp = [p for r in ('R119', 'R121') for p in ((r, 1), (r, 2))]
    g = min(max(abs(place.pad_xy(P, a[0], a[1])[0] - place.pad_xy(P, b[0], b[1])[0]),
                abs(place.pad_xy(P, a[0], a[1])[1] - place.pad_xy(P, b[0], b[1])[1])) - 0.3
            for a in gp for b in gp if a[0] != b[0])
    print('   gap-part pad-to-pad (different nets) %.3f mm -> mask web %.3f (rule 0.10) %s' % (g, g - 0.10, 'ok' if g - 0.10 > 0.1 + 1e-9 else 'FAIL'))
