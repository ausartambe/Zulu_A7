"""ck_relief.py -- how each capacitor pad on GND (and VCC1V0) joins the new Top / Bottom fills on the saved board: the pad's outline is
walked 0.01 mm outside its edge and every point is tested against the poured regions of its net and layer.  Contact runs = relief spokes
(or one run = direct).  Spoke inductance is then the planar estimate L' = Z0_air / c of a strip of the spoke width over the nearest plane.

    python -B ck_relief.py          prints, and writes <scratch>/ck_relief.json
"""
import math
import sys

import numpy as np
from matplotlib.path import Path

sys.dont_write_bytecode = True
import ck_common as K  # noqa: E402

M = K.load_model(K.SAVED_MODEL)
R = K.load_regions(K.SAVED_PCB)
FILLS = {('Top Layer', 'GND'): 'GND_TOP', ('Bottom Layer', 'GND'): 'GND_BOTTOM', ('Bottom Layer', 'VCC1V0'): 'V1_MID'}
paths = {}
for r in R:
    for (L, n), nm in FILLS.items():
        if r['layer'] == L and r['name'] == nm:
            paths.setdefault((L, n), []).append((Path(r['pts']), [Path(h) for h in r['holes'] if len(h) >= 3]))


def inside(key, pts):
    res = np.zeros(len(pts), bool)
    for P, Hs in paths.get(key, []):
        m = P.contains_points(pts)
        for Hh in Hs:
            m &= ~Hh.contains_points(pts)
        res |= m
    return res


def ring(p, off=0.01, step=0.005):
    hw, hh = p['w'] / 2 + off, p['h'] / 2 + off
    per = []
    for (x0, y0), (x1, y1) in (((-hw, -hh), (hw, -hh)), ((hw, -hh), (hw, hh)), ((hw, hh), (-hw, hh)), ((-hw, hh), (-hw, -hh))):
        n = max(2, int(math.hypot(x1 - x0, y1 - y0) / step))
        for u in np.linspace(0, 1, n, endpoint=False):
            per.append((p['x'] + x0 + u * (x1 - x0), p['y'] + y0 + u * (y1 - y0)))
    return np.array(per)


def zair(w, h):
    u = w / h
    return 60 * math.log(8 / u + u / 4) if u < 1 else 376.73 / (u + 1.393 + 0.667 * math.log(u + 1.444))


rows = []
for p in M['pads']:
    if not p['ref'].startswith('C') or p['drill'] > 0:
        continue
    L = p['layers'][0]
    key = (L, p['net'])
    if key not in FILLS:
        continue
    pts = ring(p)
    m = inside(key, pts)
    if not m.any():
        continue
    runs = int(np.sum(m & ~np.roll(m, 1))) if not m.all() else 1
    frac = float(m.mean())
    other = [q for q in M['pads'] if q['ref'] == p['ref'] and q['pad'] != p['pad']][0]
    om = inside((other['layers'][0], other['net']), ring(other)) if (other['layers'][0], other['net']) in FILLS else np.zeros(1, bool)
    rows.append(dict(cap=p['ref'], pad=p['pad'], net=p['net'], layer=L[:3], size='%.2fx%.2f' % (p['w'], p['h']), contact=round(frac, 3),
                     runs=runs, kind='direct' if frac > 0.5 else 'relief', other_end=('fill %.0f%%' % (100 * om.mean())) if om.any() else 'track only'))
rows.sort(key=lambda r: (r['kind'], r['layer'], r['cap']))
for r in rows:
    print('%-5s pad %s %-6s %s %-10s contact %5.1f %% of the outline, %d run(s) -> %-6s other end: %s' % (
        r['cap'], r['pad'], r['net'], r['layer'], r['size'], 100 * r['contact'], r['runs'], r['kind'], r['other_end']))
print('pads in a fill: %d (direct %d, relief %d)' % (len(rows), sum(r['kind'] == 'direct' for r in rows), sum(r['kind'] == 'relief' for r in rows)))
# spoke inductance over the nearest plane (Top: L2 at 0.071 mm; Bottom: L5 at 0.071 mm), 0.15 mm wide, 0.20 mm long
lp = zair(0.15, 0.071) / 299792458.0 * 1e-3 * 1e9         # nH per mm
print('spoke 0.15 x 0.20 mm over a plane 0.071 mm below: L\' %.3f nH/mm -> %.3f nH per spoke; 2 in parallel %.3f nH, 4 in parallel %.3f nH' % (
    lp, lp * 0.2, lp * 0.2 / 2, lp * 0.2 / 4))
K.dump('ck_relief.json', rows)
