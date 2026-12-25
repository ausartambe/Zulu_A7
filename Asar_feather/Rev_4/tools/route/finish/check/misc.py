"""misc.py -- new vias, teardrops, tab windows and the moved print of the saved board against the board before (read-only).

    python -B misc.py
  vias      added / removed (span, land, hole); new ones: nearest mounting-hole centre less the land radius (Level 1 keep-out
            2.50), routed edge, panel tab windows (within 1.0 mm of the edge in a window span)
  teardrops on which kind of object each outer-layer teardrop sits (via / drilled pad / SMD pad / track only); teardrop copper
            exposed inside a pad's mask opening (SMD lands change shape there)
  print     texts that moved or changed; for each: ink box, nearest pad mask opening (and fiducial opening) on its side, the
            routed edge and the nearest other print
"""
import collections
import math
import sys

sys.dont_write_bytecode = True
import rd  # noqa: E402
from fid_check import ink_box, box_dist, mask_of  # noqa: E402

A, Z = rd.load(rd.BEFORE), rd.load(rd.SAVED)
vk = lambda v: (v['net'], round(v['x'], 3), round(v['y'], 3), v['span'][0], v['span'][-1], round(v['size'], 3), round(v['hole'], 3))
va, vz = collections.Counter(vk(v) for v in A['vias']), collections.Counter(vk(v) for v in Z['vias'])
add, rem = vz - va, va - vz
print('vias: before %d, after %d; added %d, removed %d' % (len(A['vias']), len(Z['vias']), sum(add.values()), sum(rem.values())))
print('  added by type:', dict(collections.Counter((k[3][:3] + '-' + k[4][:3], k[5], k[6]) for k in add.elements())))
print('  removed:', sorted(rem.elements()))
print('new vias reaching an outer layer:')
for k in sorted(add.elements()):
    net, x, y, a, b, s, h = k
    if a != 'Top Layer' and b != 'Bottom Layer':
        continue
    dh = min(math.hypot(x - p, y - q) for p, q in rd.HOLES) - s / 2
    tab = [t[4] for t in rd.TABS if t[0] - s / 2 <= x <= t[2] + s / 2 and t[1] - s / 2 <= y <= t[3] + s / 2]
    print('  %s %s-%s %.2f/%.2f at (%.3f, %.3f): hole centre %.3f (keep 2.50), edge %.3f%s' % (net, a[:3], b[:3], s, h, x, y, dh, rd.edge_dist(x, y) - s / 2, ', IN ' + str(tab) if tab else ''))
# teardrops
tear = [r for r in Z['regions'] if r['pname'] is None and r['net'] and not r['comp'] and r['layer'] in rd.STACK and r['kind'] in ('0', '')]
print('teardrops: %s' % dict(collections.Counter(r['layer'] for r in tear)))
kind = collections.Counter()
smd = []
for r in tear:
    L = r['layer']
    xs = [p[0] for p in r['pts']]
    ys = [p[1] for p in r['pts']]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    on = None
    for v in Z['vias']:
        if L in v['span'] and v['net'] == r['net'] and abs(v['x'] - cx) < 0.6 and abs(v['y'] - cy) < 0.6:
            if min(math.hypot(v['x'] - x, v['y'] - y) for x, y in r['pts']) <= v['size'] / 2 + 0.01:
                on = 'via'
                break
    if not on:
        for p in Z['pads']:
            if p['net'] == r['net'] and abs(p['x'] - cx) < 1.5 and abs(p['y'] - cy) < 1.5:
                g = rd.pad_poly(p, L)
                if g and min(rd.ring_pt_dist([g], x, y) for x, y in r['pts']) <= 0.01:
                    on = 'drilled pad' if p['hole'] > 0 else 'SMD pad'
                    if on == 'SMD pad':
                        smd.append((p['ref'], p['pad'], L, round(cx, 3), round(cy, 3)))
                    break
    kind[(L, on or 'none found')] += 1
print('  teardrops by host:', dict(kind))
print('  on SMD pads: %d %s' % (len(smd), smd[:10]))
# teardrop copper inside pad mask openings (raster 0.005 around each opening)
import numpy as np  # noqa: E402
from PIL import ImageDraw  # noqa: E402
exp = []
for p in Z['pads']:
    for L in ('Top Layer', 'Bottom Layer'):
        q = rd.pad_poly(p, L, mask_of(p) if p['ref'] else p['mask'])
        if not q or (p['layer'] not in (L, 'Multi-Layer')):
            continue
        xs = [a for a, _ in q]
        ys = [b for _, b in q]
        box = (min(xs) - .01, min(ys) - .01, max(xs) + .01, max(ys) + .01)
        near = [r for r in tear if r['layer'] == L and not (min(a for a, _ in r['pts']) > box[2] or max(a for a, _ in r['pts']) < box[0] or
                                                             min(b for _, b in r['pts']) > box[3] or max(b for _, b in r['pts']) < box[1])]
        if not near:
            continue
        R = rd.Raster(0.005, box)
        im = R.img()
        dr = ImageDraw.Draw(im)
        R.poly(dr, q, 1)
        o = R.arr(im)
        im = R.img()
        dr = ImageDraw.Draw(im)
        for r in near:
            R.poly(dr, r['pts'], 1)
        t = R.arr(im)
        im = R.img()
        dr = ImageDraw.Draw(im)
        R.poly(dr, rd.pad_poly(p, L), 1)
        pc = R.arr(im)
        a = (o & t & ~pc).sum() * 2.5e-5
        if a > 0.0005:
            exp.append((round(a, 4), p['ref'], p['pad'], L[:3], 'drilled' if p['hole'] > 0 else 'SMD', round((p['top'][0]), 2), round(p['top'][1], 2),
                        sorted({r['net'] for r in near}) == [p['net']]))
print('teardrop copper exposed inside a pad mask opening (beyond the pad), > 0.0005 mm2: %d' % len(exp))
for z in sorted(exp, reverse=True)[:25]:
    print('   %.4f mm2 %s-%s %s %s land %.2f x %.2f same net %s' % z)
# print
tk = lambda t: (t['layer'], t['text'], round(t['x'], 3), round(t['y'], 3), t['rot'], round(t['h'], 3), t['owner'])
ta, tz = collections.Counter(tk(t) for t in A['texts']), collections.Counter(tk(t) for t in Z['texts'])
print('texts: before %d, after %d; gone %s; new %s' % (len(A['texts']), len(Z['texts']), sorted((ta - tz).elements()), sorted((tz - ta).elements())))
newt = [t for t in Z['texts'] if (tz - ta)[tk(t)]]
for t in newt:
    if t['layer'] not in ('Top Overlay', 'Bottom Overlay') or not t['shown']:
        print('   (not printed: %s %r shown %s)' % (t['layer'], t['text'], t['shown']))
        continue
    b = ink_box(t)
    L = 'Top Layer' if t['layer'] == 'Top Overlay' else 'Bottom Layer'
    op = []
    for p in Z['pads']:
        if p['layer'] in (L, 'Multi-Layer'):
            q = rd.pad_poly(p, L, mask_of(p) if p['ref'] else p['mask'])
            if q:
                bq = (min(a for a, _ in q), min(c for _, c in q), max(a for a, _ in q), max(c for _, c in q))
                dx = max(b[0] - bq[2], bq[0] - b[2], 0)
                dy = max(b[1] - bq[3], bq[1] - b[3], 0)
                op.append((math.hypot(dx, dy) if p['ref'] or True else 0, '%s-%s' % (p['ref'], p['pad'])))
    op.sort()
    other = []
    for u in Z['texts']:
        if u is not t and u['layer'] == t['layer'] and u['shown'] and u['text'].strip():
            c = ink_box(u)
            dx = max(b[0] - c[2], c[0] - b[2], 0)
            dy = max(b[1] - c[3], c[1] - b[3], 0)
            other.append((math.hypot(dx, dy), repr(u['text'])))
    for u in Z['tracks'] + Z['arcs']:
        if u['layer'] == t['layer']:
            if 'x1' in u:
                d = min(box_dist(b, x, y) for x, y in ((u['x1'], u['y1']), (u['x2'], u['y2']), ((u['x1'] + u['x2']) / 2, (u['y1'] + u['y2']) / 2))) - u['w'] / 2
            else:
                d = max(0, box_dist(b, u['x'], u['y']) - u['r']) - u['w'] / 2
            other.append((d, 'line ' + str(u['comp'])))
    other.sort()
    edge = min(rd.edge_dist(x, y) for x in (b[0], b[2]) for y in (b[1], b[3]))
    print('   %s %r at (%.3f, %.3f) rot %d h %.3f stroke %.3f: ink box (%.3f, %.3f)-(%.3f, %.3f); nearest mask opening (box) %.3f %s; '
          'nearest other print %.3f %s; routed edge %.3f' % (t['layer'], t['text'], t['x'], t['y'], t['rot'], t['h'], t['stroke'], *b, op[0][0], op[0][1], other[0][0], other[0][1], edge))
