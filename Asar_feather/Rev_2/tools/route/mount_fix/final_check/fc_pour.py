"""Repour simulation of L2-GND and L5-VCC3V3 (5 um raster) in every region the mount_fix delta touches, base and
after, from the raw PcbDoc + plan/parts (no model files). READ-ONLY.

    python -B fc_pour.py Rev_2

Pour = polygon outline (Polygons6: board inset 0.25, corner arcs r 2.29 on the holes) minus r 1.65 at each NPTH
(Clearance_Plane_NPTH 0.40) minus other-net copper grown by its clearance (through via 0.175 Clearance_Plane_ThruVia,
everything else 0.0762), then REMOVENECKS (opening with a 0.0762 probe) and REMOVEDEAD (islands touching no
same-net object go). The base simulation is first scored against the SAVED pour (Regions6) of the same window, so the
after simulation can be trusted to the same degree. Reports per window and layer: pour-net objects whose copper does
not reach the frame-connected pour (main pour) before/after, islands kept only by a same-net object, and the net
connectivity of GND/VCC3V3 when the plane links only objects that really touch the main pour.
"""
import collections
import math
import os
import struct
import sys

import numpy as np
from scipy import ndimage

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.argv = sys.argv[:2] if len(sys.argv) > 1 else [sys.argv[0], 'Rev_2']
REV = sys.argv[1]
import io  # noqa: E402
import contextlib  # noqa: E402

# reuse fc_check's independent after-state (it prints its report; silence it)
_buf = io.StringIO()
with contextlib.redirect_stdout(_buf):
    import fc_check as C  # noqa: E402
import fc_raw  # noqa: E402

RES = 0.005
CL_THRU, CL_OTHER, NPTH_R = 0.175, 0.0762, 1.25 + 0.40
NET = {'L2-GND': 'GND', 'L5-VCC3V3': 'VCC3V3'}
LIDN = {'L2-GND': 4, 'L5-VCC3V3': 5}


def saved_regions():
    d = fc_raw.load(C.BOARD)
    out = {}
    for _, (s,) in fc_raw.split_bin(d['Regions6/Data'], 1):
        L = s[0]
        if L not in (4, 5):
            continue
        holes = struct.unpack_from('<H', s, 14)[0]
        i = 18
        n = struct.unpack_from('<I', s, i)[0]
        i += 4 + n
        nv = struct.unpack_from('<I', s, i)[0]
        i += 4
        rings = [[(x * fc_raw.U, y * fc_raw.U) for x, y in [struct.unpack_from('<2d', s, i + 16 * k) for k in range(nv)]]]
        i += 16 * nv
        for _h in range(holes):
            m = struct.unpack_from('<I', s, i)[0]
            i += 4
            rings.append([(x * fc_raw.U, y * fc_raw.U) for x, y in [struct.unpack_from('<2d', s, i + 16 * k) for k in range(m)]])
            i += 16 * m
        out[fc_raw.LID[L]] = rings
    return out


def raster_rings(rings, X, Y):
    """even-odd fill of polygon rings on the pixel-centre grid X (cols) x Y (rows)"""
    E = []
    for r in rings:
        n = len(r)
        for k in range(n):
            (x1, y1), (x2, y2) = r[k], r[(k + 1) % n]
            if y1 != y2:
                E.append((x1, y1, x2, y2))
    E = np.array(E)
    out = np.zeros((len(Y), len(X)), bool)
    ys = Y[:, None]
    x1, y1, x2, y2 = E[:, 0][None], E[:, 1][None], E[:, 2][None], E[:, 3][None]
    hit = (y1 > ys) != (y2 > ys)
    xc = x1 + (ys - y1) * (x2 - x1) / np.where(y2 == y1, 1, (y2 - y1))
    for i in range(len(Y)):
        c = np.sort(xc[i][hit[i]])
        for a, b in zip(c[0::2], c[1::2]):
            j0 = np.searchsorted(X, a)
            j1 = np.searchsorted(X, b)
            out[i, j0:j1] = True
    return out


def outline_mask(X, Y):
    xx, yy = np.meshgrid(X, Y)
    m = (xx >= 0.25) & (xx <= 50.55) & (yy >= 0.25) & (yy <= 22.61)
    for hx, hy in C.HOLES.values():
        corner = (np.abs(xx - hx) <= 2.29 + 1e-9) & (np.abs(yy - hy) <= 2.29 + 1e-9) & (
            ((xx < hx) if hx < 25 else (xx > hx)) & ((yy < hy) if hy < 11 else (yy > hy)))
        m &= ~(corner & (np.hypot(xx - hx, yy - hy) > 2.29))
        m &= np.hypot(xx - hx, yy - hy) > NPTH_R
    return m


def paint(mask, S, X, Y, grow):
    """set mask where the shape S grown by 'grow' covers the pixel centre"""
    b = S.bb
    j0, j1 = np.searchsorted(X, b[0] - grow), np.searchsorted(X, b[2] + grow)
    i0, i1 = np.searchsorted(Y, b[1] - grow), np.searchsorted(Y, b[3] + grow)
    if j0 >= j1 or i0 >= i1:
        return
    xx, yy = np.meshgrid(X[j0:j1], Y[i0:i1])
    if isinstance(S, C.Cap):
        (ax, ay), (bx, by) = S.a, S.b
        vx, vy = bx - ax, by - ay
        L2 = vx * vx + vy * vy
        t = np.zeros_like(xx) if L2 == 0 else np.clip(((xx - ax) * vx + (yy - ay) * vy) / L2, 0, 1)
        d = np.hypot(xx - ax - t * vx, yy - ay - t * vy) - S.r
    else:
        P = S.p
        n = len(P)
        inside = np.ones_like(xx, bool)
        dmin = np.full(xx.shape, 1e9)
        for k in range(n):
            (x1, y1), (x2, y2) = P[k], P[(k + 1) % n]
            cr = (x2 - x1) * (yy - y1) - (y2 - y1) * (xx - x1)
            inside &= cr >= 0
            vx, vy = x2 - x1, y2 - y1
            L2 = vx * vx + vy * vy
            t = np.clip(((xx - x1) * vx + (yy - y1) * vy) / L2, 0, 1)
            dmin = np.minimum(dmin, np.hypot(xx - x1 - t * vx, yy - y1 - t * vy))
        if not inside.any():       # polygon may be clockwise
            inside = np.ones_like(xx, bool)
            for k in range(n):
                (x1, y1), (x2, y2) = P[k], P[(k + 1) % n]
                inside &= (x2 - x1) * (yy - y1) - (y2 - y1) * (xx - x1) <= 0
        d = np.where(inside, -1.0, dmin) - S.r
    mask[i0:i1, j0:j1] |= d <= grow


def simulate(olist, layer, box):
    x0, y0, x1, y1 = box
    X = np.arange(x0 + RES / 2, x1, RES)
    Y = np.arange(y0 + RES / 2, y1, RES)
    pour = outline_mask(X, Y)
    keep_out = np.zeros_like(pour)
    same = []
    net = NET[layer]
    for o in olist:
        if layer not in o['layers']:
            continue
        S = C.shapes(o)[layer]
        if S.bb[2] < x0 - 0.5 or S.bb[0] > x1 + 0.5 or S.bb[3] < y0 - 0.5 or S.bb[1] > y1 + 0.5:
            continue
        if o['net'] == net:
            same.append(o)
            continue
        thru = o['kind'] == 'via' and o['layers'][0] == 'Top Layer' and o['layers'][-1] == 'Bottom Layer'
        paint(keep_out, S, X, Y, CL_THRU if thru else CL_OTHER)
    pour &= ~keep_out
    r = int(round(CL_OTHER / 2 / RES))
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    disk = (xx * xx + yy * yy) <= r * r
    pour = ndimage.binary_opening(pour, structure=disk)
    lab, n = ndimage.label(pour)
    frame = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    # same-net object footprints
    objpix = {}
    for o in same:
        m = np.zeros_like(pour)
        paint(m, C.shapes(o)[layer], X, Y, 0.0)
        objpix[o['id']] = (o, set(np.unique(lab[m])) - {0})
    touched = set()
    for o, ls in objpix.values():
        touched |= ls
    dead = [k for k in range(1, n + 1) if k not in touched and k not in frame]
    for k in dead:
        pour[lab == k] = False
    islands_kept = [k for k in range(1, n + 1) if k in touched and k not in frame]
    return {'X': X, 'Y': Y, 'pour': pour, 'lab': lab, 'frame': frame, 'objpix': objpix, 'dead': dead,
            'islands_kept': islands_kept}


def windows():
    pts = collections.defaultdict(list)
    for t in C.plan['tracks'] + C.plan['remove']:
        pts[nearest(t['x1'], t['y1'])].append((t['x1'], t['y1']))
        pts[nearest(t['x1'], t['y1'])].append((t['x2'], t['y2']))
    for v in C.plan['vias'] + C.plan['remove_vias']:
        pts[nearest(v['x'], v['y'])].append((v['x'], v['y']))
    for p in C.parts:
        for q in list(p['from']['pads'].values()) + list(p['to']['pads'].values()):
            pts[p['hole']].append(tuple(q))
    out = {}
    for h, P in pts.items():
        xs, ys = [p[0] for p in P], [p[1] for p in P]
        out[h] = (max(0.0, min(xs) - 1.5), max(0.0, min(ys) - 1.5), min(50.8, max(xs) + 1.5), min(22.86, max(ys) + 1.5))
    return out


def nearest(x, y):
    return min(C.HOLES, key=lambda h: math.hypot(x - C.HOLES[h][0], y - C.HOLES[h][1]) if True else 0) if False else _region(x, y)


def _region(x, y):
    # the four delta regions are far apart (>= 6.4 mm): assign by the nearer board end, then top/bottom by the
    # moved parts' own holes (A/B west, C/D east); y split at the board middle
    if x < 25.4:
        return 'A' if y < 11.0 else 'B'
    return 'C' if y < 9.2 else 'D'


SAVED = saved_regions()
W = windows()
print('=== fc_pour %s (raster %.3f mm)' % (REV, RES))
main_ok = {'base': collections.defaultdict(set), 'after': collections.defaultdict(set)}
in_window = {'base': collections.defaultdict(set), 'after': collections.defaultdict(set)}
FAILS = []
for h in sorted(W):
    box = W[h]
    for layer in ('L2-GND', 'L5-VCC3V3'):
        res = {}
        for tag, olist in (('base', C.base_objs), ('after', C.after)):
            res[tag] = simulate(olist, layer, box)
        sb = res['base']
        sv = raster_rings(SAVED[layer], sb['X'], sb['Y']) & outline_mask(sb['X'], sb['Y'])
        xor = np.logical_xor(sv, sb['pour'])
        lab_x, nx = ndimage.label(xor)
        big = 0
        if nx:
            sizes = ndimage.sum(xor, lab_x, range(1, nx + 1))
            big = int((sizes * RES * RES > 0.002).sum())
        agree = 1 - xor.sum() / max(1, sv.sum())
        print('\n[%s %s] window x %.2f-%.2f y %.2f-%.2f | base sim vs SAVED pour: %.4f agreement, %d differing blobs > 0.002 mm2' % (
            h, layer, box[0], box[2], box[1], box[3], agree, big))
        if nx:
            for k in np.argsort(-sizes)[:6]:
                if sizes[k] * RES * RES <= 0.002:
                    break
                ii, jj = np.nonzero(lab_x == k + 1)
                print('     diff blob %.4f mm2 at x %.3f-%.3f y %.3f-%.3f (saved %s, sim %s)' % (
                    sizes[k] * RES * RES, sb['X'][jj.min()], sb['X'][jj.max()], sb['Y'][ii.min()], sb['Y'][ii.max()],
                    'pour' if sv[ii[0], jj[0]] else 'empty', 'pour' if sb['pour'][ii[0], jj[0]] else 'empty'))
        for tag in ('base', 'after'):
            s = res[tag]
            lab = s['lab']
            bad = []
            for oid, (o, ls) in s['objpix'].items():
                S = C.shapes(o)[layer]
                if not (box[0] + 0.3 < S.bb[0] and S.bb[2] < box[2] - 0.3 and box[1] + 0.3 < S.bb[1] and S.bb[3] < box[3] - 0.3):
                    continue          # straddles the window frame: judged by the neighbouring pour, linked as before
                in_window[tag][layer].add(oid if tag == 'after' else ('b', oid))
                if ls & s['frame']:
                    main_ok[tag][layer].add(oid if tag == 'after' else ('b', oid))
                else:
                    bad.append('%s%s' % (C.desc(o), ' NEW' if o['changed'] else ''))
            print('  %-5s dead islands removed %d, islands kept only by an object %d, pour-net objects off the main pour: %d' % (
                tag, len(s['dead']), len(s['islands_kept']), len(bad)))
            for b in bad[:12]:
                print('        off main pour: ' + b)
        # narrowest neck of the after pour vs base around the changed objects: report min distance-transform ridge
        for tag in ('base', 'after'):
            s = res[tag]
            dt = ndimage.distance_transform_edt(s['pour']) * RES
            ok = s['pour'] & np.isin(s['lab'], list(s['frame']))
            # width of pour at its thinnest frame-connected point, sampled on the medial axis (local maxima of dt)
            mx = ndimage.maximum_filter(dt, size=5)
            ridge = ok & (dt >= mx - 1e-9) & (dt > 0)
            vals = np.sort(dt[ridge]) * 2
            print('  %-5s thinnest frame-connected pour ridge width ~%.3f mm (5th smallest %.3f)' % (tag, vals[0] if len(vals) else 0,
                                                                                               vals[4] if len(vals) > 4 else 0))
        # objects that touched main in base and do not after (same object id in both lists for unchanged objects)
# connectivity with the plane linking only main-pour objects inside the windows
print('\n[net connectivity with the simulated pours] (outside the windows every pour-net object is linked as before)')


def plane_islands(olist, G, tag):
    par = {}

    def f(x):
        while par[x] != x:
            par[x] = par[par[x]]
            x = par[x]
        return x

    def u(a, b):
        ra, rb = f(a), f(b)
        if ra != rb:
            par[ra] = rb
    for o in olist:
        if o['net'] in ('GND', 'VCC3V3'):
            par[o['id']] = o['id']
    for L in NET:
        par['P' + L] = 'P' + L
    for o in olist:
        if o['net'] not in ('GND', 'VCC3V3'):
            continue
        for L, S in C.shapes(o).items():
            if NET.get(L) == o['net']:
                key = o['id'] if tag == 'after' else ('b', o['id'])
                inside = key in in_window[tag][L]
                if (not inside) or key in main_ok[tag][L]:
                    u(o['id'], 'P' + L)
            for q in C.around(G, L, S.bb, 0.01):
                if q['id'] <= o['id'] or q['net'] != o['net']:
                    continue
                if C.dist(S, C.shapes(q)[L]) <= 1e-4:
                    u(o['id'], q['id'])
    out = {}
    for net in ('GND', 'VCC3V3'):
        pads = set(f(o['id']) for o in olist if o['net'] == net and o['kind'] == 'pad')
        allc = set(f(o['id']) for o in olist if o['net'] == net)
        out[net] = (len(pads), len(allc))
    return out


pb = plane_islands(C.base_objs, C.GB, 'base')
pa = plane_islands(C.after, C.GA, 'after')
for net in ('GND', 'VCC3V3'):
    print('  %-7s pad islands base %d after %d | copper islands base %d after %d' % (net, pb[net][0], pa[net][0], pb[net][1], pa[net][1]))
    if pa[net][0] > pb[net][0]:
        FAILS.append('%s splits once the pours are simulated' % net)
    if pa[net][1] > pb[net][1]:
        print('  NOTE %s gains %d copper island(s) not reaching the main pour (removed as dead copper or floating)' % (net, pa[net][1] - pb[net][1]))
print('\n=== fc_pour %s: %d FAIL' % (REV, len(FAILS)))
for f_ in FAILS:
    print('  FAIL', f_)
