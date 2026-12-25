"""fill_dfm.py -- the poured copper of the saved board as a fab would see it.  Read-only.

    python -B fill_dfm.py

Per poured area (GND_TOP, GND_BOTTOM, V1_MID) and for the teardrops on Top / Bottom:
  pieces     count, smallest piece (island threshold of the pass: 1.5 mm2)
  necks      copper narrower than 0.14 mm (opening by a 0.14 mm disk, raster 0.005 mm, per piece crop; relief spokes are
             0.15 so they survive); then copper narrower than 0.29 mm away from pads (Altium was told to remove necks < 0.30)
  tips       sharp copper corners (copper angle < 45 deg) on the region outlines
  traps      air wedges with an angle < 60 deg next to the poured copper (acid traps): narrow air (< 0.12 mm, opening of the
             air by a 0.12 mm disk) within 0.03 mm of the fill, deeper than 0.10 mm
  edge       nearest region point to the routed outline; inside the panel tab windows (1.0 mm deep)
  holes      nearest outer-layer region (fill or teardrop) to a mounting-hole centre (Level 1 keep-out r 2.50)
  fids       nearest region to each fiducial centre
"""
import collections
import math
import sys

import numpy as np
from scipy import ndimage

sys.dont_write_bytecode = True
import rd  # noqa: E402

C = 0.005
B = rd.load(rd.SAVED)
FID = {p['pad']: (p['layer'], p['x'], p['y'], 0.5 + p['mask']) for p in B['pads'] if p['ref'] is None and p['pad'].startswith('FD')}
REG = [r for r in B['regions'] if isinstance(r['layer'], str) and r['layer'] in rd.STACK and r['kind'] in ('0', '') and not r['keepout']]
fills = [r for r in REG if r['pname'] in ('GND_TOP', 'GND_BOTTOM', 'V1_MID')]
tear = [r for r in REG if r['pname'] is None and r['net'] and not r['comp'] and r['layer'] in ('Top Layer', 'Bottom Layer')]
print('pieces:', collections.Counter(r['pname'] for r in fills), 'outer teardrops:', collections.Counter(r['layer'] for r in tear))
for nm in ('GND_TOP', 'GND_BOTTOM', 'V1_MID'):
    a = sorted(rd.regions.area(r['pts']) - sum(map(rd.regions.area, r['holes'])) for r in fills if r['pname'] == nm)
    print('  %-10s %2d pieces, total %.2f mm2, smallest %s' % (nm, len(a), sum(a), ['%.2f' % x for x in a[:4]]))


def crop(r, pad=0.2):
    xs = [p[0] for p in r['pts']]
    ys = [p[1] for p in r['pts']]
    box = (min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad)
    R = rd.Raster(C, box)
    im = R.img()
    from PIL import ImageDraw
    dr = ImageDraw.Draw(im)
    R.poly(dr, r['pts'], 1)
    for h in r['holes']:
        R.poly(dr, h, 0)
    return R, R.arr(im)


def opening(m, rad):
    """binary opening by a disk of radius rad (cells) with distance transforms"""
    er = ndimage.distance_transform_edt(m) > rad
    return ndimage.distance_transform_edt(~er) <= rad


def cxy(R, ys, xs):
    return R.x0 + (xs.mean() + .5) * R.c, R.y0 + (ys.mean() + .5) * R.c


# pad copper per layer (to tell relief spokes from necks)
from PIL import ImageDraw  # noqa: E402
necks, wide, tips = [], [], []
for r in fills:
    R, m = crop(r)
    o = opening(m, 0.07 / C)
    rem = m & ~o
    lab, n = ndimage.label(rem, structure=np.ones((3, 3)))
    for k, sl in enumerate(ndimage.find_objects(lab), 1):
        ys, xs = np.nonzero(lab[sl] == k)
        if len(ys) * C * C < 0.0015:
            continue
        ext = math.hypot((sl[0].stop - sl[0].start) * C, (sl[1].stop - sl[1].start) * C)
        x, y = cxy(R, ys + sl[0].start, xs + sl[1].start)
        if ext > 0.10:
            necks.append((r['pname'], round(x, 3), round(y, 3), round(len(ys) * C * C, 4), round(ext, 3)))
    # < 0.29 mm away from pads of the same layer
    im = R.img()
    dr = ImageDraw.Draw(im)
    for p in B['pads']:
        q = rd.pad_poly(p, r['layer'], grow=0.36)
        if q and min(x for x, _ in q) < R.x1 and max(x for x, _ in q) > R.x0 and min(y for _, y in q) < R.y1 and max(y for _, y in q) > R.y0:
            R.poly(dr, q, 1)
    near_pad = R.arr(im)
    o2 = opening(m, 0.145 / C)
    rem2 = m & ~o2 & ~near_pad
    lab, n = ndimage.label(rem2, structure=np.ones((3, 3)))
    for k, sl in enumerate(ndimage.find_objects(lab), 1):
        ys, xs = np.nonzero(lab[sl] == k)
        a = len(ys) * C * C
        ext = math.hypot((sl[0].stop - sl[0].start) * C, (sl[1].stop - sl[1].start) * C)
        if a < 0.01 or ext < 0.3:
            continue
        x, y = cxy(R, ys + sl[0].start, xs + sl[1].start)
        dmin = ndimage.distance_transform_edt(lab[sl] == k).max() * 2 * C
        wide.append((r['pname'], round(x, 3), round(y, 3), round(a, 3), round(ext, 2), round(dmin, 3)))
print('necks < 0.14 mm in the poured areas (area > 0.0015 mm2, extent > 0.10 mm): %d' % len(necks))
for z in necks[:30]:
    print('   ', z)
print('copper < 0.29 mm wide away from pads (area > 0.01 mm2, extent > 0.3 mm): %d  (name, x, y, mm2, extent, max width inside)' % len(wide))
for z in sorted(wide, key=lambda z: -z[3])[:30]:
    print('   ', z)

# sharp copper corners on the outlines (raster lookup of the bisector side)
for r in fills + tear:
    R, m = crop(r, 0.05)
    for ring in [r['pts']] + r['holes']:
        n = len(ring)
        for i in range(n):
            a, b, c = ring[i - 1], ring[i], ring[(i + 1) % n]
            u = (a[0] - b[0], a[1] - b[1])
            v = (c[0] - b[0], c[1] - b[1])
            lu, lv = math.hypot(*u), math.hypot(*v)
            if lu < 0.01 or lv < 0.01:
                continue
            th = math.degrees(math.acos(max(-1, min(1, (u[0] * v[0] + u[1] * v[1]) / lu / lv))))
            if th > 60:
                continue
            bx, by = u[0] / lu + v[0] / lv, u[1] / lu + v[1] / lv
            lb = math.hypot(bx, by) or 1
            px, py = b[0] + 0.02 * bx / lb, b[1] + 0.02 * by / lb
            ix, iy = int((px - R.x0) / C), int((py - R.y0) / C)
            cu = 0 <= iy < m.shape[0] and 0 <= ix < m.shape[1] and m[iy, ix]
            if cu and th < 45:
                tips.append((r['pname'] or 'teardrop ' + r['net'], r['layer'], round(b[0], 3), round(b[1], 3), round(th, 1), round(min(lu, lv), 3)))
print('sharp copper corners < 45 deg on fill / teardrop outlines: %d  (area, layer, x, y, angle, shorter leg mm)' % len(tips))
for z in sorted(tips, key=lambda z: z[4])[:40]:
    print('   ', z)

# acid traps: narrow air wedges against the fill (whole outer layers, all copper)
traps = []
for L, nm in (('Top Layer', 'GND_TOP'), ('Bottom Layer', 'GND_BOTTOM'), ('Bottom Layer', 'V1_MID')):
    R = rd.Raster(C)
    cu = rd.layer_copper(B, L, R)
    im = R.img()
    dr = ImageDraw.Draw(im)
    for r in fills:
        if r['pname'] == nm:
            R.poly(dr, r['pts'], 1)
            [R.poly(dr, h, 0) for h in r['holes']]
    f = R.arr(im)
    air = ~cu & rd.outline_mask(R)
    narrow = air & ~opening(air, 0.06 / C)
    nearf = ndimage.distance_transform_edt(~f) <= 0.03 / C
    cand = narrow & nearf
    lab, n = ndimage.label(cand, structure=np.ones((3, 3)))
    for k, sl in enumerate(ndimage.find_objects(lab), 1):
        ys, xs = np.nonzero(lab[sl] == k)
        ext = math.hypot((sl[0].stop - sl[0].start) * C, (sl[1].stop - sl[1].start) * C)
        if ext < 0.10:
            continue
        x, y = cxy(R, ys + sl[0].start, xs + sl[1].start)
        traps.append((nm, round(x, 3), round(y, 3), round(ext, 3), round(len(ys) * C * C, 4)))
    del cu, air, narrow, nearf, cand, lab
print('narrow air wedges (< 0.12 mm) at the fill deeper than 0.10 mm: %d  (area, x, y, extent mm, mm2)' % len(traps))
for z in sorted(traps, key=lambda z: -z[3])[:40]:
    print('   ', z)

# distances: outline, tab windows, mounting holes, fiducials
def rings(r):
    return [r['pts']] + r['holes']


def min_edge(r):
    return min((rd.edge_dist(x, y), x, y) for x, y in r['pts'])


print('nearest to the routed outline:')
for grp, rr in (('GND_TOP', [r for r in fills if r['pname'] == 'GND_TOP']), ('GND_BOTTOM', [r for r in fills if r['pname'] == 'GND_BOTTOM']),
                ('V1_MID', [r for r in fills if r['pname'] == 'V1_MID']), ('teardrops T/B', tear)):
    d = min(min_edge(r) for r in rr)
    print('   %-14s %.3f mm at (%.3f, %.3f)' % (grp, d[0], d[1], d[2]))
print('inside the panel tab windows (copper of regions within 1.0 mm of the edge in the window span):')
for x0, y0, x1, y1, nm in rd.TABS:
    hit = []
    for r in fills + tear:
        for x, y in r['pts']:
            if x0 <= x <= x1 and y0 <= y <= y1:
                hit.append((round(rd.edge_dist(x, y), 3), r['pname'] or 'teardrop ' + r['net'], r['layer']))
    print('   %-8s %s' % (nm, sorted(hit)[:3] if hit else 'none'))
print('outer-layer regions vs mounting-hole centres (keep-out r 2.50):')
for hx, hy in rd.HOLES:
    best = min((rd.ring_pt_dist(rings(r), hx, hy), r['pname'] or 'teardrop ' + r['net'], r['layer']) for r in fills + tear)
    print('   hole (%.2f, %.2f): nearest region %.3f mm (%s, %s)' % (hx, hy, best[0], best[1], best[2]))
print('regions vs fiducial centres (opening radius R; same side):')
for n, (L, x, y, Ro) in sorted(FID.items()):
    best = min((rd.ring_pt_dist(rings(r), x, y), r['pname'] or 'teardrop ' + r['net']) for r in REG if r['layer'] == L)
    print('   %s %s R %.2f: nearest region %.3f from centre (%.3f beyond the opening) %s' % (n, L[:3], Ro, best[0], best[0] - Ro, best[1]))
