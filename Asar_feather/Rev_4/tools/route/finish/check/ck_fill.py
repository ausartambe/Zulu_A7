"""ck_fill.py -- outer GND fill pieces of the saved board: area, L2 ties, farthest fill point from a tie (geodesic inside the layer's GND
copper); plane changes on L2 / L5 between the board before the pass and the saved board, and the L4 / Bottom tracks over new L5 voids;
fill near the XADC / analog nets; fill beside each USB leg.

    python -B ck_fill.py            prints, and writes <scratch>/ck_fill.json
"""
import collections
import math
import sys

import numpy as np
from scipy import ndimage
from scipy.sparse import csgraph, coo_matrix

sys.dont_write_bytecode = True
import ck_common as K  # noqa: E402

g = 0.025
G = K.Grid(0, 0, K.W, K.H, g)
out = {}

Ms = K.load_model(K.SAVED_MODEL)
Mb = K.load_model(K.BEFORE_MODEL)
Rs = K.load_regions(K.SAVED_PCB)
Rb = K.load_regions(K.BEFORE_PCB)
print('regions saved:', collections.Counter((r['layer'], r['name']) for r in Rs if r['name'] != 'teardrop'))
print('regions before:', collections.Counter((r['layer'], r['name']) for r in Rb if r['name'] != 'teardrop'))
print('teardrops saved / before:', sum(r['name'] == 'teardrop' for r in Rs), sum(r['name'] == 'teardrop' for r in Rb))

# ---------------------------------------------------------------- 1. fill pieces and their L2 ties
ties = {L: [] for L in ('Top Layer', 'Bottom Layer')}
# a tie = a GND via on the outer layer with a path to L2 that does not use outer-layer copper: same-xy stacks, staggered stacks joined
# by L3 / L4 / L5 GND copper (union-find over the inner-layer GND copper pieces and the via parts)
INNER = ['L3-SIG', 'L4-SIG', 'L5-VCC3V3']
labs = {}
for Li in INNER:
    labs[Li] = ndimage.label(K.layer_copper(G, Ms, Rs, Li, 'GND') > .5, structure=np.ones((3, 3)))[0]
par = {}


def find(a):
    par.setdefault(a, a)
    while par[a] != a:
        par[a] = par[par[a]]; a = par[a]
    return a


def union(a, b):
    par[find(a)] = find(b)


gv = [v for v in Ms['vias'] if v['net'] == 'GND']
for k, v in enumerate(gv):
    if 'L2-GND' in v['layers']:
        union(('V', k), 'L2')
    for Li in INNER:
        if Li in v['layers']:
            i, j = G.ij(v['x'], v['y'])
            lb = int(labs[Li][j, i])
            if lb:
                union(('V', k), (Li, lb))
seen = set()
for k, v in enumerate(gv):
    for L in ties:
        if L in v['layers'] and find(('V', k)) == find('L2'):
            key = (L, round(v['x'], 3), round(v['y'], 3))
            if key not in seen:
                seen.add(key)
                ties[L].append((v['x'], v['y'], v['size'], 'via'))
for p in Ms['pads']:
    if p['net'] == 'GND' and p['all']:
        for L in ties:
            ties[L].append((p['x'], p['y'], min(p['w'], p['h']), 'pad ' + p['ref'] + '-' + p['pad']))
FILL = {'Top Layer': 'GND_TOP', 'Bottom Layer': 'GND_BOTTOM'}
pieces = []
for L, nm in FILL.items():
    cop = K.layer_copper(G, Ms, Rs, L, 'GND') > 0.5
    lab, n = ndimage.label(cop, structure=np.ones((3, 3)))
    # geodesic distance from the ties inside the GND copper of this layer
    idx = np.full(cop.shape, -1, np.int64); m = cop; idx[m] = np.arange(int(m.sum()))
    rows, cols, val = [], [], []
    ny, nx = idx.shape
    for dj, di, w in ((0, 1, 1.0), (1, 0, 1.0), (1, 1, math.sqrt(2)), (1, -1, math.sqrt(2))):
        i0, i1 = max(0, -di), nx - max(0, di)
        a = idx[0:ny - dj, i0:i1]
        b = idx[dj:ny, i0 + di:i1 + di]
        q = (a >= 0) & (b >= 0)
        rows.append(a[q]); cols.append(b[q]); val.append(np.full(int(q.sum()), w * g))
    N = int(m.sum())
    Gr = coo_matrix((np.concatenate(val), (np.concatenate(rows), np.concatenate(cols))), shape=(N, N)).tocsr()
    src = set()
    for x, y, d, why in ties[L]:
        i, j = G.ij(x, y)
        if 0 <= j < G.ny and 0 <= i < G.nx and idx[j, i] >= 0:
            src.add(int(idx[j, i]))
    dist = csgraph.dijkstra(Gr, directed=False, indices=sorted(src), min_only=True)
    D = np.full(cop.shape, np.inf); D[m] = dist
    for r in [r for r in Rs if r['layer'] == L and r['name'] == nm]:
        A = G.zeros(); G.polys(A, [(r['pts'], r['holes'])]); pm = A > 0.5
        if not pm.any():
            continue
        comps = set(np.unique(lab[pm])) - {0}
        own = [t for t in ties[L] if pm[min(G.ny - 1, max(0, G.ij(t[0], t[1])[1])), min(G.nx - 1, max(0, G.ij(t[0], t[1])[0]))]]
        far = float(np.max(D[pm])) if np.isfinite(D[pm]).any() else float('inf')
        jj, ii = np.unravel_index(np.argmax(np.where(pm, np.where(np.isfinite(D), D, 1e9), -1)), pm.shape)
        cx, cy = G.xy(ii, jj)
        pc = dict(layer=L, area=round(K.poly_area(r['pts']) - sum(K.poly_area(h) for h in r['holes']), 2), ties_inside=len(own),
                  farthest_mm=round(far, 2), farthest_at=(round(cx, 2), round(cy, 2)), bbox=[round(min(p[0] for p in r['pts']), 2), round(min(p[1] for p in r['pts']), 2),
                                                                                           round(max(p[0] for p in r['pts']), 2), round(max(p[1] for p in r['pts']), 2)])
        pieces.append(pc)
for pc in sorted(pieces, key=lambda p: (p['layer'], -p['area'])):
    print('piece %-12s area %7.2f mm2  ties inside %3d  farthest point %5.2f mm (geodesic in GND copper) at %s  bbox %s' % (
        pc['layer'][:6], pc['area'], pc['ties_inside'], pc['farthest_mm'], pc['farthest_at'], pc['bbox']))
out['pieces'] = pieces
out['ties'] = {L: len(v) for L, v in ties.items()}
print('L2 ties: Top %d, Bottom %d (via stacks reaching L2 + through GND pads)' % (len(ties['Top Layer']), len(ties['Bottom Layer'])))

# ---------------------------------------------------------------- 2. planes before / after
for L, pn in (('L2-GND', 'L2_GND_FEATHER'), ('L5-VCC3V3', 'L5_VCC3V3_FEATHER')):
    Ab, As = G.zeros(), G.zeros()
    G.polys(Ab, [(r['pts'], r['holes']) for r in Rb if r['layer'] == L and r['name'] == pn])
    G.polys(As, [(r['pts'], r['holes']) for r in Rs if r['layer'] == L and r['name'] == pn])
    lost, gained = (Ab > .5) & (As <= .5), (As > .5) & (Ab <= .5)
    print('%s plane: before %.2f mm2, after %.2f mm2; lost %.2f mm2, gained %.2f mm2 (raster %.3f mm)' % (
        L, (Ab > .5).sum() * g * g, (As > .5).sum() * g * g, lost.sum() * g * g, gained.sum() * g * g, g))
    blobs, n = ndimage.label(lost, structure=np.ones((3, 3)))
    res = []
    if L == 'L5-VCC3V3':
        over = {}
        for Lx in ('L4-SIG', 'Bottom Layer'):
            for t in Ms['tracks']:
                if t['layer'] == Lx and t['net'] not in ('GND', 'VCC3V3'):
                    A = G.zeros(); G.track(A, t)
                    hit = set(np.unique(blobs[(A > .5) & lost])) - {0}
                    for b in hit:
                        over.setdefault(int(b), []).append('%s %s w%.3f (%.3f,%.3f)-(%.3f,%.3f)' % (Lx[:6], t['net'], t['w'], t['x1'], t['y1'], t['x2'], t['y2']))
        for b in range(1, n + 1):
            jj, ii = np.nonzero(blobs == b)
            x, y = G.xy(ii.mean(), jj.mean())
            res.append(dict(at=(round(x, 3), round(y, 3)), area=round(len(ii) * g * g, 3), dx=round((ii.max() - ii.min() + 1) * g, 3),
                            dy=round((jj.max() - jj.min() + 1) * g, 3), over=over.get(b, [])))
        for r in sorted(res, key=lambda r: -r['area']):
            print('   new L5 void at %s  %.3f mm2  %.2f x %.2f mm  signal tracks over it: %s' % (r['at'], r['area'], r['dx'], r['dy'], r['over'] or 'none'))
        gb, ng = ndimage.label(gained, structure=np.ones((3, 3)))
        for b in range(1, ng + 1):
            jj, ii = np.nonzero(gb == b)
            x, y = G.xy(ii.mean(), jj.mean())
            print('   L5 copper regained at (%.3f, %.3f)  %.3f mm2' % (x, y, len(ii) * g * g))
    out['plane_' + L] = res

# ---------------------------------------------------------------- 3. fill near the analog nets
AN = ['GNDADC', 'VCCADC', 'AIN15_P', 'AIN15_N', 'AIN16_P', 'AIN16_N', 'ANALOG-IO0', 'ANALOG-IO1', 'NODE_P0', 'NODE_P1', 'AREF', 'FT-REF']
an = []
for L, nm in FILL.items():
    F = G.zeros(); G.polys(F, [(r['pts'], r['holes']) for r in Rs if r['layer'] == L and r['name'] == nm]); fm = F > .5
    DF = ndimage.distance_transform_edt(~fm) * g
    for net in AN:
        C = K.layer_copper(G, Ms, Rs, L, net) > .5
        if not C.any():
            continue
        dmin = float(DF[C].min()) if C.any() else None
        # fill area within 1.0 mm of this net's copper
        DC = ndimage.distance_transform_edt(~C) * g
        near = float(((DC <= 1.0) & fm).sum() * g * g)
        an.append(dict(layer=L, net=net, min_gap=round(dmin - 0 * g, 3), fill_within_1mm=round(near, 2)))
        print('analog %-6s %-10s copper %.2f mm2   fill-edge to copper (raster) %.3f mm   fill within 1.0 mm: %.2f mm2' % (L[:6], net, C.sum() * g * g, dmin, near))
    # fill between the two legs of each AIN pair
    for pn in (('AIN15_P', 'AIN15_N'), ('AIN16_P', 'AIN16_N'), ('ANALOG-IO0', 'ANALOG-IO1'), ('USB_D_P', 'USB_D_N')):
        Cp = K.layer_copper(G, Ms, Rs, L, pn[0], exclude_regions=True) > .5
        Cn = K.layer_copper(G, Ms, Rs, L, pn[1], exclude_regions=True) > .5
        if not (Cp.any() and Cn.any()):
            continue
        dp, dn = ndimage.distance_transform_edt(~Cp) * g, ndimage.distance_transform_edt(~Cn) * g
        gap = float(dn[Cp].min())
        between = (dp + dn <= gap + 0.05) & fm
        print('   pair %s/%s on %s: leg-to-leg %.3f mm, fill between the legs %.3f mm2' % (pn[0], pn[1], L[:6], gap, between.sum() * g * g))
out['analog'] = an

# ---------------------------------------------------------------- 4. USB legs: fill on either side
F = G.zeros(); G.polys(F, [(r['pts'], r['holes']) for r in Rs if r['layer'] == 'Top Layer' and r['name'] == 'GND_TOP']); fm = F > .5
DF = ndimage.distance_transform_edt(~fm) * g
for net in ('USB_D_P', 'USB_D_N', 'CLK-12M-SHARED', 'CLK-12M-FPGA', 'CLK-12M-FT'):
    for L in ('Top Layer', 'Bottom Layer', 'L3-SIG', 'L4-SIG'):
        ts = [t for t in Ms['tracks'] if t['net'] == net and t['layer'] == L]
        if not ts:
            continue
        tot = sum(math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) for t in ts)
        if L == 'Top Layer' or L == 'Bottom Layer':
            nmL = 'GND_TOP' if L == 'Top Layer' else 'GND_BOTTOM'
            F2 = G.zeros(); G.polys(F2, [(r['pts'], r['holes']) for r in Rs if r['layer'] == L and r['name'] == nmL]); D2 = ndimage.distance_transform_edt(~(F2 > .5)) * g
            ds, near = [], 0.0
            for t in ts:
                Lt = math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']); k = max(2, int(Lt / 0.05))
                for u in np.linspace(0, 1, k):
                    x, y = t['x1'] + u * (t['x2'] - t['x1']), t['y1'] + u * (t['y2'] - t['y1'])
                    i, j = G.ij(x, y); d = D2[j, i] - t['w'] / 2
                    ds.append(d)
                    if d < 0.5:
                        near += Lt / k
            print('track %-15s %-6s length %6.2f mm  min centre-line gap to fill (minus half width) %.3f  length with fill within 0.5 mm %.2f mm' % (
                net, L[:6], tot, min(ds), near))
        else:
            print('track %-15s %-6s length %6.2f mm (inner layer, no fill)' % (net, L[:6], tot))
K.dump('ck_fill.json', out)
