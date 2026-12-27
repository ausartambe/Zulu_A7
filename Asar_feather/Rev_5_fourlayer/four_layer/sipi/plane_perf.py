"""SI/PI study of a four-layer Asar, step 3: how much of the L2 GND plane the via antipads remove, Rev 4 against 1+2+1.

Every Rev 4 non-GND via site that passes through L2 (an L2>L3 laser or a through via) is taken as a site that a
four-layer 1+2+1 board also needs (a buried L2-L3 via in 4L). Antipad diameters:
  Rev 4 laser land on L2:     land (0.25 or 0.30) + 2 x 0.0762 (3 mil plane clearance)
  Rev 4 through via on L2:    0.35 + 2 x 0.175 (Clearance_Plane_ThruVia)
  4L buried via on L2:        max(land + 2 x 0.0762, hole + 2 x 0.152)  (PCBWay hole-to-inner-copper 6 mil)
Union area is rasterised at 10 um inside the U1 field (19.6-29.2 x 6.63-16.23 mm) and over the whole board.
Also counts the plane webs narrower than 0.0762 mm between neighbouring antipads (copper a fab cannot hold).

    python -B plane_perf.py
"""
import json, math, os, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
M = json.load(open(os.path.join(HERE, '..', 'rev4_model.json')))
sites = {}
for v in M['vias']:
    if v['net'] == 'GND' or 'L2-GND' not in v['span']: continue
    if v['span'] == ['Top Layer', 'L2-GND']: continue          # stops on L2: lands on a pad (non-GND pad isolated anyway)
    k = (round(v['x'], 3), round(v['y'], 3))
    thru = len(v['span']) == 6
    sites[k] = max(sites.get(k, (0, 0, False)), (v['size'], v['hole'], thru))
print('non-GND via sites through L2 in Rev 4: %d (through vias %d)' % (len(sites), sum(1 for s in sites.values() if s[2])))


def antipad(kind, land, hole):
    if kind == 'rev4':
        return 0.35 + 2 * 0.175 if hole >= 0.2 else land + 2 * 0.0762
    if kind == 's12':
        return max(0.27 + 2 * 0.0762, 0.15 + 2 * 0.152) if hole < 0.2 else 0.35 + 2 * 0.175
    if kind == 's16':
        return max(0.35 + 2 * 0.0762, 0.20 + 2 * 0.152) if hole < 0.2 else 0.35 + 2 * 0.175


res = {}
for kind in ('rev4', 's12', 's16'):
    for name, (x0, x1, y0, y1) in (('U1 field', (19.6, 29.2, 6.63, 16.23)), ('board', (0, 50.8, 0, 22.86))):
        st = 0.01
        xs = np.arange(x0, x1, st) + st / 2; ys = np.arange(y0, y1, st) + st / 2
        X, Y = np.meshgrid(xs, ys)
        hole = np.zeros_like(X, bool)
        for (x, y), (land, h, thru) in sites.items():
            if not (x0 - 1 < x < x1 + 1 and y0 - 1 < y < y1 + 1): continue
            r = antipad(kind, land, h) / 2
            i0, i1 = np.searchsorted(xs, x - r), np.searchsorted(xs, x + r)
            j0, j1 = np.searchsorted(ys, y - r), np.searchsorted(ys, y + r)
            hole[j0:j1, i0:i1] |= (X[j0:j1, i0:i1] - x) ** 2 + (Y[j0:j1, i0:i1] - y) ** 2 <= r * r
        a = hole.sum() * st * st
        res[(kind, name)] = (round(a, 2), round(100 * a / ((x1 - x0) * (y1 - y0)), 1))
    # slivers: pairs of sites whose antipads leave a web below 0.0762 (but do not overlap fully)
    ks = list(sites.items()); sl = 0; merged = 0
    for i in range(len(ks)):
        (xa, ya), a = ks[i]
        for j in range(i + 1, len(ks)):
            (xb, yb), b = ks[j]
            d = math.hypot(xa - xb, ya - yb)
            if d > 1.2: continue
            web = d - (antipad(kind, a[0], a[1]) + antipad(kind, b[0], b[1])) / 2
            if web < 0: merged += 1
            elif web < 0.0762: sl += 1
    res[(kind, 'slivers')] = sl; res[(kind, 'merged')] = merged
    print('%-5s L2 removed: U1 field %6.2f mm2 (%4.1f %%), board %6.2f mm2 (%4.1f %%); webs < 0.0762 mm: %d, antipads merged: %d'
          % (kind, res[(kind, 'U1 field')][0], res[(kind, 'U1 field')][1], res[(kind, 'board')][0], res[(kind, 'board')][1], sl, merged))
json.dump({'%s|%s' % k: v for k, v in res.items()}, open(os.path.join(HERE, 'plane_perf.json'), 'w'), indent=1)
