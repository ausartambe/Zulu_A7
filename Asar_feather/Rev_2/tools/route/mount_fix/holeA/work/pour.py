"""Raster re-pour of L2-GND / L5-VCC3V3 in the hole-A corner (x 0-13, y 0-11, 0.01 mm), base vs placed. Read-only.
Pour = board inset 0.25, minus the NPTH pullback (r 1.25 + 0.40), minus every other-net object grown by its clearance
(0.0762; through vias 0.175, rule Clearance_Plane_ThruVia). Reports pour fragments not joined to the window's east /
north edge (where the pour continues into the board) and whether a same-net via lands in them, and the narrowest pour
neck (erosion test) near the changed vias."""
import json, math, os, sys
import numpy as np
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__))
FIX = os.path.dirname(HERE)
RES = 0.01
X1, Y1 = 13.0, 11.0
nx, ny = int(X1 / RES), int(Y1 / RES)
xs = (np.arange(nx) + 0.5) * RES
ys = (np.arange(ny) + 0.5) * RES
XX, YY = np.meshgrid(xs, ys)


def segmask(x1, y1, x2, y2, r):
    vx, vy = x2 - x1, y2 - y1
    L = vx * vx + vy * vy
    t = np.zeros_like(XX) if L == 0 else np.clip(((XX - x1) * vx + (YY - y1) * vy) / L, 0, 1)
    return np.hypot(XX - x1 - t * vx, YY - y1 - t * vy) <= r


def pour(M, layer, net):
    m = (XX >= 0.25) & (YY >= 0.25)
    for hx, hy in ((2.54, 2.54),):
        m &= np.hypot(XX - hx, YY - hy) > 1.25 + 0.40
    # board corner arc r 2.54 about the hole: inset 0.25
    m &= ~((XX < 2.54) & (YY < 2.54) & (np.hypot(XX - 2.54, YY - 2.54) > 2.54 - 0.25))
    same = []
    for p in M['pads']:
        ls = p['layers'] or (['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer'] if p['drill'] else [])
        if layer not in ls or p['x'] > X1 + 2 or p['y'] > Y1 + 2:
            continue
        if p['net'] == net:
            same.append((p['x'], p['y']))
            continue
        c = 0.0762
        if p['shape'] == 'circle':
            m &= ~(np.hypot(XX - p['x'], YY - p['y']) <= p['w'] / 2 + c)
        else:
            m &= ~((np.abs(XX - p['x']) <= p['w'] / 2 + c) & (np.abs(YY - p['y']) <= p['h'] / 2 + c))
    for t in M['tracks']:
        if t['layer'] != layer or min(t['x1'], t['x2']) > X1 + 1 or min(t['y1'], t['y2']) > Y1 + 1:
            continue
        if t['net'] == net:
            continue
        m &= ~segmask(t['x1'], t['y1'], t['x2'], t['y2'], t['w'] / 2 + 0.0762)
    for v in M['vias']:
        if layer not in v['span'] or v['x'] > X1 + 1 or v['y'] > Y1 + 1:
            continue
        if v['net'] == net:
            same.append((v['x'], v['y']))
            continue
        thru = len(v['span']) == 6
        m &= ~(np.hypot(XX - v['x'], YY - v['y']) <= v['size'] / 2 + (0.175 if thru else 0.0762))
    return m, same


def report(M, label):
    out = []
    for layer, net in (('L2-GND', 'GND'), ('L5-VCC3V3', 'VCC3V3')):
        m, same = pour(M, layer, net)
        lab, n = ndimage.label(m)
        edge = set(np.unique(lab[:, -1])) | set(np.unique(lab[-1, :]))
        edge.discard(0)
        frags = []
        for k in range(1, n + 1):
            if k in edge:
                continue
            area = (lab == k).sum() * RES * RES
            iy, ix = np.argwhere(lab == k)[0]
            vias = [s for s in same if 0 <= int(s[0] / RES) < nx and 0 <= int(s[1] / RES) < ny and lab[int(s[1] / RES), int(s[0] / RES)] == k]
            frags.append((round(float(area), 4), (round(float(xs[ix]), 2), round(float(ys[iy]), 2)), len(vias)))
        # neck: erode by 0.05 mm (a 0.1 mm wide neck vanishes) and count pieces again
        er = ndimage.binary_erosion(m, iterations=5, border_value=1)
        lab2, n2 = ndimage.label(er)
        edge2 = set(np.unique(lab2[:, -1])) | set(np.unique(lab2[-1, :]))
        edge2.discard(0)
        cut = [(round(float((lab2 == k).sum() * RES * RES), 4)) for k in range(1, n2 + 1) if k not in edge2]
        out.append('%s %s %s: pour fragments not joined to the board: %s; after a 0.05 mm erosion: %d pieces cut off, areas %s' % (
            label, layer, net, frags or 'none', len(cut), sorted(cut)[-6:]))
    return out


if __name__ == '__main__':
    B = json.load(open(os.path.join(FIX, '..', 'model_base.json')))
    P = json.load(open(os.path.join(FIX, 'model_placed.json')))
    for line in report(B, 'base') + report(P, 'placed'):
        print(line)
