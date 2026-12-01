"""Raster model of the L2-GND and L5-VCC3V3 pours (solid polygons, REMOVEDEAD, REMOVENECKS 3 mil) after Repour All,
base vs final, in the changed regions: pour = window minus (other-net via lands / TH pads + 0.0762 clearance; for through
vias 0.175 = Clearance_Plane_ThruVia), necks < 3 mil removed by a 0.0381 mm opening, dead islands = components not
touching a same-net via/pad. Reports pour area, number of islands, dead (removed) area and new voids under SDRAM tracks.
    python pour.py"""
import json, math, os
import numpy as np
from scipy import ndimage

SR = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
B = json.load(open(os.path.join(SR, 'model_base.json'))); F = json.load(open(os.path.join(SR, 'r3_final', 'model_placed.json')))
G = 0.005
WIN = {'north': (26.0, 12.0, 39.5, 18.6), 'south': (26.0, 3.2, 37.5, 10.2)}
PL = {'L2-GND': 'GND', 'L5-VCC3V3': 'VCC3V3'}


def raster(M, layer, w):
    x0, y0, x1, y1 = w
    nx, ny = int(round((x1 - x0) / G)), int(round((y1 - y0) / G))
    X = x0 + (np.arange(nx) + 0.5) * G; Y = y0 + (np.arange(ny) + 0.5) * G
    XX, YY = np.meshgrid(X, Y)
    blocked = np.zeros((ny, nx), bool); anchor = np.zeros((ny, nx), bool)
    net = PL[layer]
    for v in M['vias']:
        if layer not in v['span'] or not (x0 - 1 < v['x'] < x1 + 1 and y0 - 1 < v['y'] < y1 + 1):
            continue
        thru = v['span'][0] == 'Top Layer' and v['span'][-1] == 'Bottom Layer'
        d = np.hypot(XX - v['x'], YY - v['y'])
        if v['net'] == net:
            anchor |= d <= v['size'] / 2
        else:
            blocked |= d <= v['size'] / 2 + (0.175 if thru else 0.0762)
    for p in M['pads']:
        if layer not in p['layers'] or not (x0 - 1 < p['x'] < x1 + 1 and y0 - 1 < p['y'] < y1 + 1):
            continue
        d = np.hypot(XX - p['x'], YY - p['y'])
        if p['net'] == net:
            anchor |= d <= min(p['w'], p['h']) / 2
        else:
            blocked |= d <= max(p['w'], p['h']) / 2 + 0.25
    pour = ~blocked
    k = int(round(0.0381 / G))
    st = np.hypot(*np.mgrid[-k:k + 1, -k:k + 1]) <= k
    opened = ndimage.binary_opening(pour, structure=st)
    lab, n = ndimage.label(opened)
    live = set(np.unique(lab[anchor & opened])) - {0}
    # islands touching the window border count as live (they continue outside)
    border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    live |= border
    dead = np.isin(lab, list(set(range(1, n + 1)) - live))
    final = opened & ~dead
    return final, (XX, YY), n, dead.sum() * G * G, (pour & ~opened).sum() * G * G


def sdram_over_void(M, layer_pour, grid, win):
    """length of Top/L3 SDRAM-Dn / Dn track centreline over no-pour (L2) inside the window"""
    XX, YY = grid; x0, y0 = win[0], win[1]
    tot = {}
    for t in M['tracks']:
        if t['layer'] not in ('Top Layer', 'L3-SIG') or not (t['net'].startswith('SDRAM-D') or (t['net'][0] == 'D' and t['net'][1:].isdigit())):
            continue
        L = math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']); n = max(1, int(L / 0.01))
        for k in range(n):
            x = t['x1'] + (t['x2'] - t['x1']) * (k + 0.5) / n; y = t['y1'] + (t['y2'] - t['y1']) * (k + 0.5) / n
            i, j = int((y - y0) / G), int((x - x0) / G)
            if 0 <= i < layer_pour.shape[0] and 0 <= j < layer_pour.shape[1] and not layer_pour[i, j]:
                tot[t['net']] = tot.get(t['net'], 0) + L / n
    return tot


for wn, w in WIN.items():
    for layer in PL:
        rb = raster(B, layer, w); rf = raster(F, layer, w)
        ab, af = rb[0].sum() * G * G, rf[0].sum() * G * G
        print('%-5s %-10s pour area base %.3f -> final %.3f mm2 (%+.3f); necks removed %.4f -> %.4f mm2; dead islands removed %.4f -> %.4f mm2' % (
            wn, layer, ab, af, af - ab, rb[4], rf[4], rb[3], rf[3]))
        if layer == 'L2-GND':
            vb = sdram_over_void(B, rb[0], rb[1], w); vf = sdram_over_void(F, rf[0], rf[1], w)
            print('      DQ (Dn / SDRAM-Dn) Top+L3 centreline over L2 voids: base %.2f mm %s' % (sum(vb.values()), {k: round(v, 2) for k, v in sorted(vb.items())}))
            print('                                                     final %.2f mm %s' % (sum(vf.values()), {k: round(v, 2) for k, v in sorted(vf.items())}))
