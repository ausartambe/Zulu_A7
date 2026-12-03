"""Verifier step 3: the L2-GND and L5-VCC3V3 pours (decoded from the saved board's Regions6) around the change.
  * void radius Altium actually cut around existing vias of the same kinds (so the new antipads are sized from fact)
  * new plane-net vias: is their land on poured copper (direct connect)?
  * new other-net vias on a pour layer: cut their antipad into the poured raster (conservative: removed vias' voids
    are NOT refilled), then compare connected components and the thinnest web the new antipads leave
"""
# 2026-12-02 privacy fix (public repository): the local absolute paths are computed at run time, not written.
import os as _os
_ASAR = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', '..', '..')).replace(chr(92), '/') + '/'   # Asar_feather/
_MOUNT_CHECKER = _os.environ.get('MOUNT_CHECKER', '')   # the mount checker's folder (geom.py ...): session scratch, not in git
if not _MOUNT_CHECKER:
    raise SystemExit('set MOUNT_CHECKER to the folder of the mount checker (geom.py); it is not in the repository')
import json
import math
import os
import sys

import numpy as np
from matplotlib.path import Path
from scipy import ndimage

sys.path.insert(0, _MOUNT_CHECKER)
from common import load, records, netnames, split_ascii, kv  # noqa: E402
from regions import region  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.dirname(HERE)
PCB = _ASAR + 'Rev_2/Asar_feather.PrjPcb/asar_feather.PcbDoc'
base = json.load(open(os.path.join(D, '..', 'model_base.json')))
plan = json.load(open(os.path.join(D, 'plan.json')))
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
LID = {4: 'L2-GND', 5: 'L5-VCC3V3'}
d = load(PCB)
N = netnames(d)
pours = {}
for r in records(d, 'Regions6/Data'):
    g = region(r[1][0], False)
    if g['layer'] in LID:
        pours.setdefault(LID[g['layer']], []).append([g['outline']] + g['holes'])
RES = 0.005
X0, Y0, X1, Y1 = 37.0, 10.5, 50.8, 22.86
xs = np.arange(X0, X1, RES) + RES / 2
ys = np.arange(Y0, Y1, RES) + RES / 2
GX, GY = np.meshgrid(xs, ys)
PTS = np.column_stack([GX.ravel(), GY.ravel()])


def raster(layer):
    acc = np.zeros(GX.shape, bool)
    for rings in pours[layer]:
        inside = np.zeros(GX.size, bool)
        for ring in rings:
            xr = [p[0] for p in ring]; yr = [p[1] for p in ring]
            if max(xr) < X0 or min(xr) > X1 or max(yr) < Y0 or min(yr) > Y1:
                continue
            inside ^= Path(np.array(ring)).contains_points(PTS)
        acc |= inside.reshape(GX.shape)
    return acc


def void_radius(R, x, y, rmax=0.6):
    """largest r with no poured copper within r of (x, y)"""
    m = (GX - x) ** 2 + (GY - y) ** 2
    cu = m[R]
    return math.sqrt(cu.min()) if cu.size else None


def disc(x, y, r):
    return (GX - x) ** 2 + (GY - y) ** 2 <= r * r


out = []
for layer, net in (('L2-GND', 'GND'), ('L5-VCC3V3', 'VCC3V3')):
    R = raster(layer)
    print('== %s (%s): %d pour region(s) in Regions6; window copper fraction %.3f' % (layer, net, len(pours[layer]), R.mean()))
    # measured void radius around existing other-net vias of each kind, near the change
    kinds = {}
    for v in base['vias']:
        if layer not in v['span'] or v['net'] == net or not (X0 + 0.7 < v['x'] < X1 - 0.7 and Y0 + 0.7 < v['y'] < Y1 - 0.7):
            continue
        k = ('thru' if v['span'] == STACK else 'blind/buried', v['size'], v['hole'])
        vr = void_radius(R, v['x'], v['y'])
        kinds.setdefault(k, []).append(round(vr - v['size'] / 2, 4))
    for k, g in sorted(kinds.items()):
        print('   existing other-net %s %.2f/%.2f: copper gap around the land, min %.4f median %.4f max %.4f (n=%d)' % (
            k[0], k[1], k[2], min(g), sorted(g)[len(g) // 2], max(g), len(g)))
    # removed vias on this layer
    for v in plan['remove_vias']:
        if layer in v['span']:
            vr = void_radius(R, v['x'], v['y'])
            print('   removed via [%s] (%.3f,%.3f) %s..%s: void radius %.4f (land r %.3f) -> %s' % (
                v['net'], v['x'], v['y'], v['span'][0], v['span'][-1], vr, v['size'] / 2,
                'direct-connected' if v['net'] == net and vr < 0.01 else 'antipad gap %.4f' % (vr - v['size'] / 2)))
    # new vias
    newR = R.copy()
    cuts = []
    for v in plan['vias']:
        span = STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]
        if layer not in span:
            continue
        land = disc(v['x'], v['y'], v['size'] / 2)
        cov = R[land].mean()
        if v['net'] == net:
            print('   new plane-net via [%s] (%.3f,%.3f) %s..%s: land on poured copper %.1f%%  (void radius there %.4f)' % (
                v['net'], v['x'], v['y'], v['from'], v['to'], 100 * cov, void_radius(R, v['x'], v['y'])))
            out.append(('connect', layer, v['net'], v['x'], v['y'], cov))
        else:
            thru = span == STACK
            gap = 0.175 if thru else max(kinds.get(('blind/buried', v['size'], v['hole']), [0.2]))
            rr = v['size'] / 2 + gap
            cuts.append((v, rr))
            newR &= ~disc(v['x'], v['y'], rr)
            print('   new other-net via [%s] (%.3f,%.3f) %s..%s: antipad r %.4f (gap %.4f); copper there before %.1f%%' % (
                v['net'], v['x'], v['y'], v['from'], v['to'], rr, gap, 100 * R[disc(v['x'], v['y'], rr)].mean()))
    # also cut any NEW other-net track on this layer (none expected: L2/L5 tracks)
    for t in plan['tracks']:
        if t['layer'] == layer and t['net'] != net:
            print('   NEW other-net TRACK on the pour layer', t)
    lb, nb = ndimage.label(R)
    la, na = ndimage.label(newR)
    big_b = sorted(np.bincount(lb.ravel())[1:], reverse=True)[:5]
    big_a = sorted(np.bincount(la.ravel())[1:], reverse=True)[:5]
    print('   components in the window: base %d %s; after the new antipads %d %s (pixel counts, %.3f mm px)' % (
        nb, big_b, na, big_a, RES))
    # web left by each new antipad: distance from the antipad circle to the nearest non-copper pixel outside it
    for v, rr in cuts:
        ring = disc(v['x'], v['y'], rr + 1.0) & ~disc(v['x'], v['y'], rr)
        holes = ring & ~R
        if holes.any():
            dd = np.sqrt((GX[holes] - v['x']) ** 2 + (GY[holes] - v['y']) ** 2) - rr
            print('   web from the new antipad of [%s] (%.3f,%.3f) to the nearest other void/edge: %.4f mm' % (
                v['net'], v['x'], v['y'], dd.min()))
    # erosion test: copper that survives a 0.0762 neck filter stays one component?
    k = int(round(0.0381 / RES))
    st = ndimage.generate_binary_structure(2, 1)
    er_b = ndimage.binary_opening(R, structure=st, iterations=k)
    er_a = ndimage.binary_opening(newR, structure=st, iterations=k)
    print('   after a 3-mil neck opening: base components %d, after %d' % (ndimage.label(er_b)[1], ndimage.label(er_a)[1]))
json.dump(out, open(os.path.join(HERE, 'v3_pour.json'), 'w'))


# ---- neck widths: open the copper with discs of growing diameter; a new component (vs base) = a new neck narrower
print('== neck test (binary opening with a disc of diameter w; components base -> after; conservative, old voids kept)')
for layer, net in (('L2-GND', 'GND'), ('L5-VCC3V3', 'VCC3V3')):
    R = raster(layer)
    newR = R.copy()
    for v in plan['vias']:
        span = STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]
        if layer in span and v['net'] != net:
            gap = 0.175 if span == STACK else 0.0765
            newR &= ~disc(v['x'], v['y'], v['size'] / 2 + gap)
    row = []
    for w in (0.10, 0.15, 0.20, 0.30, 0.40):
        rpx = int(round(w / 2 / RES))
        yy, xx = np.mgrid[-rpx:rpx + 1, -rpx:rpx + 1]
        st = xx * xx + yy * yy <= rpx * rpx
        cb = ndimage.label(ndimage.binary_opening(R, structure=st))[1]
        ca = ndimage.label(ndimage.binary_opening(newR, structure=st))[1]
        row.append('w%.2f: %d -> %d%s' % (w, cb, ca, '  <-- NEW NECK' if ca > cb else ''))
    print('  %s  %s' % (layer, ';  '.join(row)))
