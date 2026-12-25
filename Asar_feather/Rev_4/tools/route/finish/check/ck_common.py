"""ck_common.py -- shared loaders and rasteriser for the independent PI / thermal / return-path review of the Asar Rev 4 finishing
pass (2026-12-24).  Read-only: opens the PcbDoc with olefile through ../regions.py and the route-model JSON files; writes nothing.

Frames: board mm, origin = lower-left board corner, y up (route_model.py and regions.py use the same frame).
Grids: arrays are indexed [j, i] with x = x0 + i*g, y = y0 + j*g (cell centres).
"""
import tempfile
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/')
FIN = os.path.dirname(HERE)
REV = os.path.abspath(FIN + '/../../..').replace(chr(92), '/')
sys.path.insert(0, FIN)
import regions as RG  # noqa: E402  (../regions.py, read-only olefile reader)

SAVED_PCB = REV + '/Asar_feather.PrjPcb/asar_feather.PcbDoc'
BEFORE_PCB = REV + '/backups/pre-finish_2026-12-24/asar_feather.PcbDoc'
SAVED_MODEL = FIN + '/after/saved_model.json'
BEFORE_MODEL = REV + '/tools/route/human_route/saved_model.json'
SCRATCH = os.path.join(os.environ.get('ASAR_FINISH_SCRATCH', os.path.join(tempfile.gettempdir(), 'asar_finish')), 'saved_check')

STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
# PcbDoc V9 stack (human_route/lib/asar_facts.json, docs/outer_prepreg.md)
THICK = {'Top Layer': 0.035, 'L2-GND': 0.018, 'L3-SIG': 0.015, 'L4-SIG': 0.015, 'L5-VCC3V3': 0.018, 'Bottom Layer': 0.035}
DIEL = [0.071, 0.0714, 1.065, 0.0711, 0.071]          # between STACK[k] and STACK[k+1]
RHO = 1.72e-5                                          # ohm mm, copper 20 C (same as human_route/lib/copper.py)
PLATE = 0.020                                          # mm barrel plating, through / buried (copper.py assumption); lasers filled
W, H = 50.8, 22.86


def load_model(path):
    M = json.load(open(path))
    for v in M['vias']:
        a, b = STACK.index(v['span'][0]), STACK.index(v['span'][-1])
        v['layers'] = STACK[min(a, b):max(a, b) + 1]
    for p in M['pads']:
        p['all'] = p['drill'] > 0 and len(p['layers']) >= 2
        if p['all']:
            p['layers'] = list(STACK)
    return M


def load_regions(path):
    """copper regions (fills, planes, teardrops) of the PcbDoc: ShapeBasedRegions6 only, copper layers only, cut-outs and keep-outs
    excluded.  -> list of dict(layer, net, name, pts, holes)"""
    R, P, nets = RG.load(path)
    out = []
    for r in R:
        if r['stream'] != 'ShapeBasedRegions6' or r['layer'] not in STACK or r['keepout'] or r['kind'] not in ('0', ''):
            continue
        nm = P[r['poly']]['name'] if r['poly'] is not None and r['poly'] < len(P) else ('teardrop' if not r['comp'] else 'comp:' + r['comp'])
        out.append(dict(layer=r['layer'], net=r['net'], name=nm, pts=r['pts'], holes=r['holes']))
    return out


def cutouts(path):
    R, P, nets = RG.load(path)
    return [dict(layer=r['layer'], pts=r['pts']) for r in R if r['stream'] == 'ShapeBasedRegions6' and r['layer'] in STACK and r['kind'] == '1']


def poly_area(P):
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(P, P[1:] + P[:1]))) / 2


class Grid:
    def __init__(s, x0, y0, x1, y1, g):
        s.x0, s.y0, s.g = x0, y0, g
        s.nx, s.ny = int(math.ceil((x1 - x0) / g)), int(math.ceil((y1 - y0) / g))

    def xy(s, i, j):
        return s.x0 + (i + .5) * s.g, s.y0 + (j + .5) * s.g

    def ij(s, x, y):
        return int((x - s.x0) / s.g), int((y - s.y0) / s.g)

    def zeros(s, dt=float):
        return np.zeros((s.ny, s.nx), dt)

    # ---- painting: coverage in [0, 1] by signed distance (objects) or supersampled polygon fill (regions)
    def _win(s, b, pad=2):
        i0 = max(0, int((b[0] - s.x0) / s.g) - pad); i1 = min(s.nx, int((b[2] - s.x0) / s.g) + pad + 1)
        j0 = max(0, int((b[1] - s.y0) / s.g) - pad); j1 = min(s.ny, int((b[3] - s.y0) / s.g) + pad + 1)
        return i0, i1, j0, j1

    def paint_sd(s, A, b, fsd):
        i0, i1, j0, j1 = s._win(b)
        if i0 >= i1 or j0 >= j1:
            return
        xx, yy = np.meshgrid(s.x0 + (np.arange(i0, i1) + .5) * s.g, s.y0 + (np.arange(j0, j1) + .5) * s.g)
        c = np.clip(0.5 - fsd(xx, yy) / s.g, 0, 1)
        A[j0:j1, i0:i1] = np.maximum(A[j0:j1, i0:i1], c)

    def track(s, A, t):
        w = t['w'] / 2
        b = (min(t['x1'], t['x2']) - w, min(t['y1'], t['y2']) - w, max(t['x1'], t['x2']) + w, max(t['y1'], t['y2']) + w)
        dx, dy = t['x2'] - t['x1'], t['y2'] - t['y1']; L2 = dx * dx + dy * dy

        def f(xx, yy):
            u = 0.0 if L2 == 0 else np.clip(((xx - t['x1']) * dx + (yy - t['y1']) * dy) / L2, 0, 1)
            return np.hypot(xx - t['x1'] - u * dx, yy - t['y1'] - u * dy) - w
        s.paint_sd(A, b, f)

    def disc(s, A, x, y, d):
        r = d / 2
        s.paint_sd(A, (x - r, y - r, x + r, y + r), lambda xx, yy: np.hypot(xx - x, yy - y) - r)

    def pad(s, A, p):
        if p['shape'] == 'circle':
            s.disc(A, p['x'], p['y'], min(p['w'], p['h']))
            return
        hw, hh = p['w'] / 2, p['h'] / 2
        s.paint_sd(A, (p['x'] - hw, p['y'] - hh, p['x'] + hw, p['y'] + hh),
                   lambda xx, yy: np.maximum(np.abs(xx - p['x']) - hw, np.abs(yy - p['y']) - hh))

    def polys(s, A, rings_list, ss=4):
        """rings_list: list of (outer, holes) in mm; even-odd fill of outer minus holes, supersampled ss x ss"""
        if not rings_list:
            return
        img = Image.new('L', (s.nx * ss, s.ny * ss), 0)
        d = ImageDraw.Draw(img)
        k = ss / s.g
        for outer, holes in rings_list:
            d.polygon([((x - s.x0) * k, (y - s.y0) * k) for x, y in outer], fill=255)
            for h in holes:
                if len(h) >= 3:
                    d.polygon([((x - s.x0) * k, (y - s.y0) * k) for x, y in h], fill=0)
        a = np.asarray(img, float).reshape(s.ny, ss, s.nx, ss).mean(axis=(1, 3)) / 255.0
        np.maximum(A, a, out=A)


def layer_copper(G, M, regs, layer, net=None, exclude_regions=False, region_filter=None):
    """coverage of one layer's copper (one net, or every net when net is None)"""
    A = G.zeros()
    for t in M['tracks']:
        if t['layer'] == layer and (net is None or t['net'] == net):
            G.track(A, t)
    for p in M['pads']:
        if layer in p['layers'] and (net is None or p['net'] == net):
            G.pad(A, p)
    for v in M['vias']:
        if layer in v['layers'] and (net is None or v['net'] == net):
            G.disc(A, v['x'], v['y'], v['size'])
    if not exclude_regions:
        rl = [(r['pts'], r['holes']) for r in regs if r['layer'] == layer and (net is None or r['net'] == net) and (region_filter is None or region_filter(r))]
        G.polys(A, rl)
    return A


def via_stacks(M, net):
    """GND (or any net) via stacks: vias at the same xy merged; returns list of dict(x, y, layers set, parts)"""
    S = {}
    for v in M['vias']:
        if v['net'] != net:
            continue
        k = (round(v['x'], 3), round(v['y'], 3))
        S.setdefault(k, {'x': v['x'], 'y': v['y'], 'layers': set(), 'parts': []})
        S[k]['layers'] |= set(v['layers'])
        S[k]['parts'].append(v)
    return list(S.values())


def stack_reaches(st, a, b):
    """True when the stack's vias form one continuous chain from layer a to layer b"""
    ia, ib = STACK.index(a), STACK.index(b)
    cov = [set(range(STACK.index(v['layers'][0]), STACK.index(v['layers'][-1]) + 1)) for v in st['parts']]   # a via joins every layer it spans
    reach = {ia}
    changed = True
    while changed:
        changed = False
        for s in cov:
            if s & reach and not s <= reach:
                reach |= s; changed = True
    return ib in reach


def barrel_g(hole, filled, h):
    """siemens of a via barrel of length h mm"""
    a = math.pi * (hole / 2) ** 2 if filled else math.pi * (hole - PLATE) * PLATE
    return a / (RHO * h)


def is_filled(v):
    """lasers (0.10 / 0.15 holes on one dielectric, not the core) are copper filled; buried core and through vias are plated barrels"""
    return v['hole'] < 0.16 and v['layers'] != ['L3-SIG', 'L4-SIG']


def seg_h(la, lb):
    a, b = sorted((STACK.index(la), STACK.index(lb)))
    return sum(DIEL[a:b])


def dump(name, obj):
    os.makedirs(SCRATCH, exist_ok=True)
    json.dump(obj, open(SCRATCH + '/' + name, 'w'), indent=1, default=str)
