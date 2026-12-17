"""sites.py -- free sites for an 0201 on one side of a model, ranked by what it costs to tie both pads.  Library:
  scan(M, comps, side, box, ignore=nets, skip=refs, clear=.10) -> [(x, y, rot)] origins (grid 0.05) whose two 0.30 lands keep
      `clear` to copper, 0.20 to other pads, 1.0 to J1 lands (Bottom), bodies 0.26, 0.40 to the edge, no via under a land
  rank(D, side, box, net, refs) -> [(total, x, y, rot, pad1 side, cost to the net, cost to VCC3V3)] cheapest first; the signal
      pad may be either end (rot + 180)."""
import math

import numpy as np
from scipy import ndimage

from alib import COST, MARGIN, F, L, R      # first: it sets sys.path
import gate_ne as GT  # noqa: E402
G = R.G


def scan(M, comps, side, box, ignore=(), skip=(), clear=0.10, step=2):
    x0, y0, x1, y1 = box
    lay = side + ' Layer'
    i0, j0 = int(y0 / G), int(x0 / G)
    h, w = int((y1 - y0) / G) + 1, int((x1 - x0) / G) + 1
    yy, xx = np.mgrid[i0:i0 + h, j0:j0 + w]
    X, Y = xx * G, yy * G
    bad = np.zeros((h, w), bool)                                   # centre of a 0.30 land may not be here

    def stamp(cx, cy, hw, hh, r):                                  # land centres closer than r to the box (cx, cy) +-(hw, hh)
        q = .2 + r
        a = slice(max(0, int((cy - hh - q) / G) - i0), max(0, int((cy + hh + q) / G) - i0 + 2))
        b = slice(max(0, int((cx - hw - q) / G) - j0), max(0, int((cx + hw + q) / G) - j0 + 2))
        if a.start < h and b.start < w and a.stop > a.start and b.stop > b.start:
            bad[a, b] |= np.hypot(np.maximum(np.abs(X[a, b] - cx) - hw - .15, 0), np.maximum(np.abs(Y[a, b] - cy) - hh - .15, 0)) < r
    for p in M['pads']:
        if p['ref'] in skip or lay not in (p['layers'] or R.STACK) or not (x0 - 3 < p['x'] < x1 + 3 and y0 - 3 < p['y'] < y1 + 3):
            continue
        stamp(p['x'], p['y'], p['w'] / 2, p['h'] / 2, 1.0 if p['ref'] == 'J1' else 0.2)
    for v in M['vias']:
        if lay in v['span'] and x0 - 1 < v['x'] < x1 + 1 and y0 - 1 < v['y'] < y1 + 1:
            stamp(v['x'], v['y'], 0, 0, v['size'] / 2 + (0 if v['net'] in ignore else clear))
    for t in M['tracks']:
        if t['layer'] != lay or t['net'] in ignore or max(t['x1'], t['x2']) < x0 - 1 or min(t['x1'], t['x2']) > x1 + 1 or \
           max(t['y1'], t['y2']) < y0 - 1 or min(t['y1'], t['y2']) > y1 + 1:
            continue
        n = max(1, int(math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) / 0.05))
        for k in range(n + 1):
            px, py = t['x1'] + (t['x2'] - t['x1']) * k / n, t['y1'] + (t['y2'] - t['y1']) * k / n
            stamp(px, py, 0, 0, t['w'] / 2 + clear)
    bad |= (X < .55) | (Y < .55) | (X > L.W - .55) | (Y > L.H - .55)
    parts = GT.body_rows(M, comps)[0][side]
    out = []
    for rot in (0, 90):
        ok = np.zeros((h, w), bool)
        k = int(round(.30 / G))
        if rot == 0:
            ok[:, k:w - k] = ~bad[:, :w - 2 * k] & ~bad[:, 2 * k:]
        else:
            ok[k:h - k, :] = ~bad[:h - 2 * k, :] & ~bad[2 * k:, :]
        bx, by = (.33, .175) if rot == 0 else (.175, .33)
        for r, v in parts.items():
            if r.split('[')[0] in skip:
                continue
            for b in v['body']:
                ok &= ~(np.hypot(np.maximum(np.maximum(b[0] - X, X - b[2]) - bx, 0), np.maximum(np.maximum(b[1] - Y, Y - b[3]) - by, 0)) < (
                    .06 if r.startswith('X2') else .26))
        for i, j in np.argwhere(ok[::step, ::step]):
            out.append((round(float(X[0, j * step]), 3), round(float(Y[i * step, 0]), 3), rot))
    return out


def field(D, net, box, srcs=None, clear=0.10):
    """cheapest (length + 2 mm per hole) from the net's present copper to every cell -> (4, h, w), window"""
    R.CLEAR, R.MARGIN = clear, MARGIN
    for k, v in COST.items():
        R.VIA_COST[k] = v
    M = D.model()
    bd = R.Board(M)
    rr = R.Router(bd, 1)
    wi = (int(box[1] / G), min(bd.H, int(box[3] / G) + 1), int(box[0] / G), min(bd.W, int(box[2] / G) + 1))
    s = R.island_mask(bd, M, {'pads': [i for i, p in enumerate(M['pads']) if p['net'] == net and p['ref'] not in (srcs or ())],
                              'tracks': [i for i, t in enumerate(M['tracks']) if t['net'] == net],
                              'vias': [i for i, v in enumerate(M['vias']) if v['net'] == net]}, wi)
    if net == 'VCC3V3':                                             # plane net: a laser L5-Bottom / a through via (Top) anywhere legal
        ok, inpad = F.via_mask(rr, net, 'uvia_bot', rr.dist(net, wi), wi)
        th = F.via_mask(rr, net, 'through', rr.dist(net, wi), wi)[0]
        return s, ok & ~inpad, th, rr, wi
    f = F.route(rr, net, s, None, wi)
    R.CLEAR = 0.09
    return f, wi


def rank(D, side, box, net, refs=(), clear=0.10, ignore=(), other='VCC3V3', limit=12, sep=0.6):
    S = scan(D.model(), D.b['comps'], side, box, ignore=ignore, skip=refs, clear=clear)
    mg = (box[0] - 3, max(0, box[1] - 3), min(L.W, box[2] + 3), min(L.H, box[3] + 3))
    f, wi = field(D, net, mg, refs, clear)
    k = R.ROUTE.index(side + ' Layer')
    if other == 'VCC3V3':
        s, uv, th, rr, _ = field(D, 'VCC3V3', mg, refs, clear)
        own = s.get(side + ' Layer', np.zeros_like(uv))
        g = np.minimum(ndimage.distance_transform_edt(~own) * G if own.any() else 99, ndimage.distance_transform_edt(~(uv if side == 'Bottom' else th)) * G + 2.0)
    else:
        g = field(D, other, mg, refs, clear)[0][k]
    rows = []
    for x, y, rot in S:
        dx, dy = (.3, 0) if rot == 0 else (0, .3)
        for sg in (-1, 1):
            a, b = (x + sg * dx, y + sg * dy), (x - sg * dx, y - sg * dy)
            ca = float(f[k, int(round(a[1] / G)) - wi[0], int(round(a[0] / G)) - wi[2]])
            cb = float(g[int(round(b[1] / G)) - wi[0], int(round(b[0] / G)) - wi[2]])
            if np.isfinite(ca):
                rows.append((round(ca + cb, 2), x, y, rot, 'signal pad at (%.2f, %.2f)' % a, round(ca, 2), round(cb, 2)))
    rows.sort()
    out = []
    for r in rows:
        if all(math.hypot(r[1] - q[1], r[2] - q[2]) > sep for q in out):
            out.append(r)
        if len(out) >= limit:
            break
    return out, len(S)
