"""u8_ep.py -- U8 (LTC3556, QFN-28 4x5, Bottom) exposed pad 29 before / after the pass, and the planes the new GND columns
cut (read-only).

    python -B u8_ep.py
  * U8-29 pad record (raw bytes), mask / paste expansion, paste regions of U8 on the paste layers: equal before / after?
  * vias whose land touches U8-29 on the Bottom: before / after, span, land, hole, inset of the land from the pad edge,
    hole-to-hole gaps, stack depth per site
  * the copper share of the EP taken by via holes (voiding / wicking exposure if a hole is not filled)
  * L5-VCC3V3 and L3 / L4 copper around the new columns: narrowest plane web (raster 0.005 mm) in the U8 box, before / after
  * Bottom GND fill exposed inside the EP's mask opening (direct connect)
"""
import collections
import math
import sys

import numpy as np
from scipy import ndimage

sys.dont_write_bytecode = True
import rd  # noqa: E402

A, Z = rd.load(rd.BEFORE), rd.load(rd.SAVED)
ep = {k: [p for p in M['pads'] if p['ref'] == 'U8' and p['pad'] == '29'][0] for k, M in (('before', A), ('after', Z))}
print('U8-29 raw record equal before/after:', ep['before']['raw'] == ep['after']['raw'])
e = ep['after']
sx, sy = e['bot'][:2] if e['layer'] == 'Multi-Layer' else e['top'][:2]
print('U8-29 %s at (%.3f, %.3f) %.3f x %.3f, mask %+.3f paste %+.3f flags %s' % (e['layer'], e['x'], e['y'], sx, sy, e['mask'], e['paste'], e['flags']))
for k, M in (('before', A), ('after', Z)):
    pr = [r for r in M['regions'] if r['comp'] == 'U8' and r['layer'] in ('Bottom Paste', 'Top Paste', 36, 35)]
    print('  %s: U8 paste regions %d' % (k, len(pr)))
x0, x1, y0, y1 = e['x'] - sx / 2, e['x'] + sx / 2, e['y'] - sy / 2, e['y'] + sy / 2
for k, M in (('before', A), ('after', Z)):
    vs = [v for v in M['vias'] if 'Bottom Layer' in v['span'] and x0 - v['size'] / 2 < v['x'] < x1 + v['size'] / 2 and y0 - v['size'] / 2 < v['y'] < y1 + v['size'] / 2]
    sites = collections.defaultdict(list)
    for v in M['vias']:
        if x0 - 0.2 < v['x'] < x1 + 0.2 and y0 - 0.2 < v['y'] < y1 + 0.2:
            sites[(round(v['x'], 3), round(v['y'], 3))].append(v)
    print('  %s: %d Bottom-reaching vias in the EP; sites %d' % (k, len(vs), len(sites)))
    for s, l in sorted(sites.items()):
        inset = min(s[0] - x0, x1 - s[0], s[1] - y0, y1 - s[1]) - l[0]['size'] / 2
        print('     (%.3f, %.3f) %s inset of the land from the pad edge %.3f' % (s[0], s[1], ' + '.join(
            '%s-%s %.2f/%.2f %s' % (v['span'][0][:3], v['span'][-1][:3], v['size'], v['hole'], v['net']) for v in sorted(l, key=lambda v: rd.STACK.index(v['span'][0]))), inset))
    if k == 'after':
        pts = sorted(sites)
        g = min((math.dist(a, b) - 0.15, a, b) for i, a in enumerate(pts) for b in pts[:i])
        print('     smallest centre gap less one hole (0.15): %.3f mm %s %s' % g)
        holes = sum(math.pi * (0.15 / 2) ** 2 for s in sites)
        print('     EP area %.3f mm2; Bottom-L5 laser holes %d = %.4f mm2 (%.2f %% of the EP)' % (sx * sy, len(sites), holes, 100 * holes / sx / sy))
# planes around U8
box = (x0 - 0.8, y0 - 0.8, x1 + 0.8, y1 + 0.8)
for L in ('L5-VCC3V3', 'L4-SIG', 'L3-SIG'):
    for k, M in (('before', A), ('after', Z)):
        R = rd.Raster(0.005, box)
        if L == 'L5-VCC3V3':
            m = rd.layer_copper(M, L, R, what=('regions',), net='VCC3V3')
        else:
            m = rd.layer_copper(M, L, R)
        d = ndimage.distance_transform_edt(m)
        # narrowest web: medial-axis widths where the copper is a thin bridge (local maxima of the distance along ridges)
        er = d > 0.10 / 0.005
        op = ndimage.distance_transform_edt(~er) <= 0.10 / 0.005
        thin = m & ~op
        lab, n = ndimage.label(thin, structure=np.ones((3, 3)))
        big = [(lab == i).sum() * 2.5e-5 for i in range(1, n + 1)]
        print('%-9s %-6s copper %.3f mm2 in the U8 box; copper narrower than 0.20 mm: %d spots, %.4f mm2' % (L, k, m.sum() * 2.5e-5, sum(1 for b in big if b > 0.002), sum(big)))
# exposed fill in the EP mask opening
R = rd.Raster(0.005, box)
from PIL import ImageDraw  # noqa: E402
im = R.img()
dr = ImageDraw.Draw(im)
R.poly(dr, rd.pad_poly(e, 'Bottom Layer', 0.05), 1)
opn = R.arr(im)
im = R.img()
dr = ImageDraw.Draw(im)
R.poly(dr, rd.pad_poly(e, 'Bottom Layer', 0.0), 1)
padm = R.arr(im)
fill = rd.layer_copper(Z, 'Bottom Layer', R, what=('regions',), net='GND')
print('GND_BOTTOM copper inside the EP mask opening but outside the pad: %.4f mm2 (opening ring %.4f mm2)' % ((fill & opn & ~padm).sum() * 2.5e-5, (opn & ~padm).sum() * 2.5e-5))
