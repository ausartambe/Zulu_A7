"""Check 4 (pours): my own raster re-pour of L2-GND and L5-VCC3V3 in the hole-A corner window, base and after.
1. calibrate the pour pullback per object class from the saved fill (KiCad dump of the Altium pour);
2. re-pour base (compare with the saved fill) and after;
3. islands (components not reaching the window's interior border), dead / starved same-net lands, thin necks.
Writes pour_after.json: for every same-net via land / pad on a pour layer in the window, whether it touches the main
pour (used by check3_conn.py)."""
import json
import math

import numpy as np
from scipy import ndimage

from geo import dist, Cap
import world as W

G = 0.005
X0, X1, Y0, Y1 = 0.0, 11.5, 0.0, 9.6
xs = np.arange(X0 + G / 2, X1, G)
ys = np.arange(Y0 + G / 2, Y1, G)
NX, NY = len(xs), len(ys)
base, bholes, _ = W.build(False)
after, aholes, _ = W.build(True)
Z = W.zones()
edge = W.outline()


def seg_d(px, py, a, b):
    vx, vy = b[0] - a[0], b[1] - a[1]
    L = vx * vx + vy * vy
    if L == 0:
        return np.hypot(px - a[0], py - a[1])
    t = np.clip(((px - a[0]) * vx + (py - a[1]) * vy) / L, 0, 1)
    return np.hypot(px - a[0] - t * vx, py - a[1] - t * vy)


def sub(bb, grow):
    i0 = max(0, int((bb[0] - grow - X0) / G) - 1)
    i1 = min(NX, int((bb[2] + grow - X0) / G) + 2)
    j0 = max(0, int((bb[1] - grow - Y0) / G) - 1)
    j1 = min(NY, int((bb[3] + grow - Y0) / G) + 2)
    return i0, i1, j0, j1


def paint(mask, shape, grow, value=True):
    """mask[j, i] = value where the point is within `grow` of the shape (Cap or Poly)."""
    i0, i1, j0, j1 = sub(shape.bb, grow)
    if i0 >= i1 or j0 >= j1:
        return
    PX, PY = np.meshgrid(xs[i0:i1], ys[j0:j1])
    if isinstance(shape, Cap):
        m = seg_d(PX, PY, shape.a, shape.b) <= shape.r + grow
    else:
        d = np.full(PX.shape, np.inf)
        for p, q in shape.edges:
            d = np.minimum(d, seg_d(PX, PY, p, q))
        ins = np.zeros(PX.shape, bool)
        for ring in [shape.outline] + shape.holes:
            n = len(ring)
            for k in range(n):
                (x1, y1), (x2, y2) = ring[k], ring[(k + 1) % n]
                c = ((y1 > PY) != (y2 > PY))
                with np.errstate(divide='ignore', invalid='ignore'):
                    xi = x1 + (PY - y1) * (x2 - x1) / (y2 - y1)
                ins ^= c & (PX < xi)
        m = ins | (d <= shape.r + grow)
    mask[j0:j1, i0:i1][m] = value


def raster_poly(polys):
    """even-odd scanline fill of rings (outline + holes) at the cell centres."""
    acc = np.zeros((NY, NX + 1), np.int32)
    for P in polys:
        for ring in [P.outline] + P.holes:
            a = np.array(ring)
            b = np.roll(a, -1, axis=0)
            for (x1, y1), (x2, y2) in zip(a, b):
                if y1 == y2:
                    continue
                lo, hi = min(y1, y2), max(y1, y2)
                j0 = max(0, int(np.ceil((lo - Y0) / G - 0.5)))
                j1 = min(NY - 1, int(np.floor((hi - Y0) / G - 0.5)))
                if j1 < j0:
                    continue
                jj = np.arange(j0, j1 + 1)
                yc = ys[jj]
                sel = (yc >= lo) & (yc < hi)
                jj, yc = jj[sel], yc[sel]
                xi = x1 + (yc - y1) * (x2 - x1) / (y2 - y1)
                ii = np.clip(np.ceil((xi - X0) / G - 0.5).astype(int), 0, NX)
                np.add.at(acc, (jj, ii), 1)
    return (np.cumsum(acc, axis=1)[:, :NX] % 2) == 1


EDGE_W = [s_ for s_ in edge if s_.bb[0] < X1 + 1 and s_.bb[1] < Y1 + 1]


def board_mask(pull):
    PX, PY = np.meshgrid(xs, ys)
    d = np.full(PX.shape, np.inf)
    for s in EDGE_W:
        d = np.minimum(d, seg_d(PX, PY, s.a, s.b))
    # inside the board: corner arc centred on (2.54, 2.54) r 2.54, plus x>=0, y>=0
    inside = (PX >= 0) & (PY >= 0) & ~((PX < 2.54) & (PY < 2.54) & (np.hypot(PX - 2.54, PY - 2.54) > 2.54))
    return inside & (d >= pull)


def classify(o):
    if o.kind == 'via':
        return 'thruvia' if o.span == W.STACK else ('buried' if o.span[0] not in ('Top Layer', 'Bottom Layer') and o.span[-1] not in ('Top Layer', 'Bottom Layer') and len(o.span) > 2 else 'uvia')
    return o.kind


def calibrate(L):
    """gap from each other-net object (window only) to the SAVED fill, via a distance transform of the raster."""
    net, polys = Z[L]
    S = raster_poly(polys)
    D = ndimage.distance_transform_edt(~S) * G
    out = {}
    for o in base:
        if o.layer != L or o.net == net:
            continue
        if o.bb[0] < X0 + 0.3 or o.bb[1] < Y0 - 5 or o.bb[2] > X1 - 0.6 or o.bb[3] > Y1 - 0.6:
            continue
        mm = np.zeros(S.shape, bool)
        paint(mm, o, 0.0)
        if not mm.any():
            continue
        out.setdefault(classify(o), []).append(float(D[mm].min()) - G / 2)
    for h in bholes:
        if h['kind'] == 'npth' and h['x'] < X1 and h['y'] < Y1:
            mm = np.zeros(S.shape, bool)
            paint(mm, Cap((h['x'], h['y']), (h['x'], h['y']), h['r']), 0.0)
            out.setdefault('npth', []).append(float(D[mm].min()) - G / 2)
    PX, PY = np.meshgrid(xs, ys)
    dE = np.full(PX.shape, np.inf)
    for s_ in EDGE_W:
        dE = np.minimum(dE, seg_d(PX, PY, s_.a, s_.b))
    e = float(dE[S].min()) - G / 2
    return {k: (round(min(v), 4), round(float(np.median(v)), 4), len(v)) for k, v in out.items()}, round(e, 4)


def label(m):
    lab, n = ndimage.label(m)
    return lab


def pour(objs, holes, L, cl):
    net, _ = Z[L]
    m = board_mask(cl['edge'])
    for h in holes:
        if h['kind'] == 'npth':
            paint(m, Cap((h['x'], h['y']), (h['x'], h['y']), h['r']), cl['npth'], False)
    for o in objs:
        if o.layer != L or o.net == net:
            continue
        if o.bb[0] > X1 + 1 or o.bb[1] > Y1 + 1:
            continue
        paint(m, o, cl[classify(o)], False)
    return m


res = {}
for L in ('L2-GND', 'L5-VCC3V3'):
    cal, e = calibrate(L)
    print('== %s (%s) saved-fill pullback per class (min, median, n): %s; edge %.4f' % (L, Z[L][0], cal, e))
    cl = {k: v[0] for k, v in cal.items()}
    cl['edge'] = e
    for k in ('pad', 'track', 'uvia', 'thruvia', 'buried', 'npth'):
        cl.setdefault(k, 0.0762)
    cl['npth'] = max(cl['npth'], 0.40)
    saved = raster_poly(Z[L][1])
    mb = pour(base, bholes, L, cl)
    ma = pour(after, aholes, L, cl)
    np.savez_compressed('pour_%s.npz' % L[:2], saved=saved, base=mb, after=ma)
    diff = saved ^ mb
    print('   my base re-pour vs saved fill: %d differing cells of %d filled (%.3f%%)' % (diff.sum(), saved.sum(), 100.0 * diff.sum() / max(1, saved.sum())))
    for name, m in (('saved', saved), ('base', mb), ('after', ma)):
        lab = label(m)
        border = set(np.unique(np.concatenate([lab[-1, :], lab[:, -1]]))) - {0}
        comps = set(np.unique(lab)) - {0}
        isl = comps - border
        sizes = sorted([(int((lab == c).sum()) * G * G) for c in isl], reverse=True)
        print('   %-5s: filled %.4f mm2, components %d, reaching the window border %d, islands %d %s' % (
            name, m.sum() * G * G, len(comps), len(border), len(isl), [round(s, 4) for s in sizes[:6]]))
        if name == 'after':
            # thin-neck probe: erode by 0.05 (removes copper narrower than 0.10) and recount
            k = int(round(0.05 / G))
            yy, xx = np.mgrid[-k:k + 1, -k:k + 1]
            er = ndimage.binary_erosion(m, structure=(xx * xx + yy * yy <= k * k))
            labe = label(er)
            bord = set(np.unique(np.concatenate([labe[-1 - k, :], labe[:, -1 - k]]))) - {0}
            comps_e = set(np.unique(labe)) - {0}
            print('          eroded 0.05: components %d, reaching border %d, islands %d' % (len(comps_e), len(bord), len(comps_e - bord)))
            main = border
            touch = []
            for o in after:
                if o.layer != L or o.net != Z[L][0]:
                    continue
                if o.bb[0] > X1 - 0.5 or o.bb[1] > Y1 - 0.5:
                    continue
                mm = np.zeros(m.shape, bool)
                paint(mm, o, 0.0)
                labs = set(np.unique(lab[mm])) - {0}
                ok = bool(labs & main)
                touch.append({'id': o.id, 'ok': ok, 'changed': o.changed})
                if o.changed or not ok:
                    print('          same-net %-70s touches main pour: %s' % (o.id[:70], ok))
            res[L] = touch
    # base-vs-after difference area
    d2 = mb ^ ma
    if d2.any():
        jj, ii = np.nonzero(d2)
        print('   base->after changed cells: %d, x %.3f..%.3f y %.3f..%.3f' % (d2.sum(), xs[ii.min()], xs[ii.max()], ys[jj.min()], ys[jj.max()]))
json.dump(res, open('pour_after.json', 'w'), indent=0)
