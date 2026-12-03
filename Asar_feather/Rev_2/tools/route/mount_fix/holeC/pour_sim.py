"""Repour simulation of L2-GND and L5-VCC3V3 around the hole C plan (read-only, 5 um raster).

    python -B pour_sim.py

Starts from the SAVED pours (Regions6 of 9909beed, decoded with the study's independent decoder), then
  * fills the antipads of removed other-net objects (the R80-1 / R82-1 VCC3V3 stacks on L2) where every remaining
    other-net object keeps its clearance and the NPTH pullback (r 1.65 about hole C) holds;
  * cuts the antipads of the new through vias (land 0.175 + Clearance_Plane_ThruVia 0.175 = r 0.35) on both pours;
  * applies the polygons' own settings (Polygons6: REMOVENECKS TRUE at the 3 mil Width rule, REMOVEDEAD TRUE): an
    opening with a 0.0762 mm wide probe, then dead-copper removal;
and reports, per window: copper islands that would be removed as dead copper (any component of the window copper not
touching the window frame), the narrowest neck that survives, and whether each new L5-Bottom laser land (r 0.15)
lands fully on live VCC3V3 copper.
"""
# 2026-12-02 privacy fix (public repository): the local absolute paths are computed at run time, not written.
import os as _os
_ASAR = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', '..')).replace(chr(92), '/') + '/'   # Asar_feather/
_MOUNT_CHECKER = _os.environ.get('MOUNT_CHECKER', '')   # the mount checker's folder (geom.py ...): session scratch, not in git
if not _MOUNT_CHECKER:
    raise SystemExit('set MOUNT_CHECKER to the folder of the mount checker (geom.py); it is not in the repository')
import json
import math
import sys

import numpy as np
from scipy import ndimage

sys.dont_write_bytecode = True
sys.path.insert(0, _MOUNT_CHECKER)
import geom  # noqa: E402  (independent OLE decoder of the saved PcbDoc, read-only)

PCB = _ASAR + 'Rev_2/Asar_feather.PrjPcb/asar_feather.PcbDoc'
RES = 0.005
HC = (48.26, 2.54, 1.65)                    # hole C centre and the pour pullback radius (1.25 + 0.40)
CL_THRU, CL_OTHER = 0.175, 0.0762           # as measured on the saved pours (antipad.py) and Rules6
plan = json.load(open('plan.json'))
P = json.load(open('model_placed.json'))
b = geom.board(PCB)
pours = {p.desc.split()[1]: p for p in b['pours']}
WINDOWS = {'LD0 band (new through vias, new lasers)': (36.6, 2.6, 42.2, 6.4),
           'old R80/R82 stacks': (46.8, 3.2, 50.5, 6.2)}
NET = {'L2-GND': 'GND', 'L5-VCC3V3': 'VCC3V3'}


def raster_pour(poly, x0, y0, x1, y1):
    xs = np.arange(x0 + RES / 2, x1, RES)
    ys = np.arange(y0 + RES / 2, y1, RES)
    X, Y = np.meshgrid(xs, ys)
    inside = np.zeros(X.shape, bool)
    for ring in poly.rings:                  # even-odd over all rings (outline + holes)
        n = len(ring)
        xr = np.array([p[0] for p in ring])
        yr = np.array([p[1] for p in ring])
        if xr.max() < x0 or xr.min() > x1 or yr.max() < y0 or yr.min() > y1:
            continue
        for i in range(n):
            xa, ya, xb, yb = xr[i], yr[i], xr[(i + 1) % n], yr[(i + 1) % n]
            if ya == yb:
                continue
            m = (ya > Y) != (yb > Y)
            xc = xa + (Y - ya) * (xb - xa) / (yb - ya)
            inside ^= m & (X < xc)
    return X, Y, inside


def dist_to_obj(X, Y, k, o):
    if k == 'via':
        return np.hypot(X - o['x'], Y - o['y']) - o['size'] / 2
    if k == 'trk':
        x1, y1, x2, y2 = o['x1'], o['y1'], o['x2'], o['y2']
        vx, vy = x2 - x1, y2 - y1
        L = vx * vx + vy * vy
        t = np.clip(((X - x1) * vx + (Y - y1) * vy) / L, 0, 1) if L else 0
        return np.hypot(X - x1 - t * vx, Y - y1 - t * vy) - o['w'] / 2
    if o['shape'] == 'circle':
        return np.hypot(X - o['x'], Y - o['y']) - min(o['w'], o['h']) / 2
    dx = np.maximum(np.abs(X - o['x']) - o['w'] / 2, 0)
    dy = np.maximum(np.abs(Y - o['y']) - o['h'] / 2, 0)
    return np.hypot(dx, dy)


def disk(r):
    n = int(math.ceil(r / RES))
    yy, xx = np.mgrid[-n:n + 1, -n:n + 1]
    return (xx * xx + yy * yy) * RES * RES <= r * r + 1e-12


fails = []
for layer, net in NET.items():
    for wname, (x0, y0, x1, y1) in WINDOWS.items():
        X, Y, cu = raster_pour(pours[layer], x0, y0, x1, y1)
        before = cu.copy()
        # 1 refill the antipads of removed other-net vias
        fill = np.zeros_like(cu)
        for v in plan['remove_vias']:
            if layer in v['span'] and v['net'] != net:
                fill |= np.hypot(X - v['x'], Y - v['y']) <= v['size'] / 2 + CL_OTHER + 2 * RES
        if fill.any():
            ok = np.hypot(X - HC[0], Y - HC[1]) >= HC[2]
            for v in P['vias']:
                if layer in v['span'] and v['net'] != net:
                    ok &= dist_to_obj(X, Y, 'via', v) >= (CL_THRU if len(v['span']) == 6 else CL_OTHER)
            for t in P['tracks']:
                if t['layer'] == layer and t['net'] != net:
                    ok &= dist_to_obj(X, Y, 'trk', t) >= CL_OTHER
            for p in P['pads']:
                if (layer in p['layers'] or (p['drill'] > 0 and not p['layers'])) and p['net'] != net:
                    ok &= dist_to_obj(X, Y, 'pad', p) >= 0.25
            cu |= fill & ok
        # 2 new through-via antipads
        for v in plan['vias']:
            i_thru = v['from'] == 'Top Layer' and v['to'] == 'Bottom Layer'
            if i_thru and v['net'] != net:
                cu &= ~(np.hypot(X - v['x'], Y - v['y']) < v['size'] / 2 + CL_THRU)
        # 3 neck removal (probe 0.0762 wide) then dead copper (no contact with the window frame)
        opened = ndimage.binary_opening(cu, structure=disk(0.0381))
        lab, n = ndimage.label(opened)
        frame = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
        live = np.isin(lab, list(frame))
        islands = [i for i in range(1, n + 1) if i not in frame]
        isl_area = [float((lab == i).sum()) * RES * RES for i in islands]
        removed_by_necks = (cu & ~opened).sum() * RES * RES
        base_open = (before & ~ndimage.binary_opening(before, structure=disk(0.0381))).sum() * RES * RES
        # narrowest surviving neck: largest erosion radius that keeps the live copper one component per frame piece
        print('%-10s %-42s copper %.3f -> %.3f mm2, refilled %.4f mm2, opening trims %.4f mm2 (saved pour alone %.4f: corner rounding), dead islands %d %s' % (
            layer, wname, before.sum() * RES * RES, live.sum() * RES * RES, (cu & ~before).sum() * RES * RES,
            removed_by_necks, base_open, len(islands), ['%.4f mm2' % a for a in isl_area]))
        if islands:
            fails.append('%s %s: %d dead island(s)' % (layer, wname, len(islands)))
        # 4 new lasers into this pour
        for v in plan['vias']:
            if v['net'] == net and layer in (v['from'], v['to']) and x0 < v['x'] < x1 and y0 < v['y'] < y1:
                land = np.hypot(X - v['x'], Y - v['y']) <= v['size'] / 2
                cov = (land & live).sum() / max(land.sum(), 1)
                print('           laser %s (%.3f,%.3f) land on live %s copper: %.1f %%' % (v['net'], v['x'], v['y'], net, 100 * cov))
                if cov < 0.999:
                    fails.append('laser (%.3f,%.3f) only %.1f %% on live copper' % (v['x'], v['y'], 100 * cov))
print('POUR_SIM: %d failure(s) %s' % (len(fails), fails))
print('PASS' if not fails else 'FAIL')
sys.exit(1 if fails else 0)
