"""south_B site search: every legal Top position for one R0201 (0.30 x 0.30 pads at 0.60 centres, body box
0.66 x 0.36) in the zone, on model_rip0.json (D8..D15 copper removed), plus a Top shortest-path length from each
U3 DQ ball (bits 8-15) to each candidate pad.

    python sites.py [--rippable BTN,LED1,FPGA-CCLK] -> sites.json

Static rules per candidate (all mandatory gates of the job, made a little stricter where cheap):
  body box >= 0.26 from every other Top body (body_check bodies; U1 / U3 included, so never under them);
  body box >= 0.10 from every other part's Top pad (body_check body_pad);
  pads >= 0.20 from every other part's Top pad (pad_gate web 0.10 with 0.05 expansion each; 0.15 to U1 lands);
  pads >= 0.26 from every printing Top Overlay box (silk.json);
  pads >= 0.09 from other-net Top copper (tracks, vias reaching Top): copper of a rippable net is listed as a rip,
      anything else rejects the site;
  through vias (any net): land >= 0.0762 from the pad and hole edge >= 0.10 from the 0.05-grown mask opening
      (vip_tight);  board edge 0.30.
Length: 8-connected Dijkstra on a 0.025 grid on Top, track centre >= 0.0381 + 0.077 from every obstacle copper
(other-net pads incl. the other U3 balls, fixed tracks / vias; rippable nets ignored), from the ball centre to the
nearer pad centre (pad 1 is that end).
"""
import heapq
import json
import math
import os
import sys

import numpy as np
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, TOOLS)
import body_check  # noqa: E402
import route_conn as C  # noqa: E402

BALL = {'D8': 'E1', 'D9': 'D2', 'D10': 'D1', 'D11': 'C2', 'D12': 'C1', 'D13': 'B2', 'D14': 'B1', 'D15': 'A2'}
X0, X1, Y0, Y1 = 28.0, 37.5, 4.8, 12.5
G = 0.025
BODY = (0.66, 0.36)


def rect(cx, cy, w, h):
    return (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)


def gap(a, b):
    dx = max(a[0] - b[2], b[0] - a[2])
    dy = max(a[1] - b[3], b[1] - a[3])
    if dx < 0 and dy < 0:
        return max(dx, dy)
    return math.hypot(max(dx, 0), max(dy, 0))


def pbox(p):
    return rect(p['x'], p['y'], p['w'], p['h'])


def seg_box(t, b):
    """distance from segment centreline to box"""
    n = max(2, int(math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) / 0.01) + 1)
    best = 9
    for i in range(n):
        x = t['x1'] + (t['x2'] - t['x1']) * i / (n - 1)
        y = t['y1'] + (t['y2'] - t['y1']) * i / (n - 1)
        best = min(best, math.hypot(max(b[0] - x, x - b[2], 0), max(b[1] - y, y - b[3], 0)))
    return best


def candidates(M, rippable):
    """raster version: gap fields from obstacle masks dilated by the pad / body rectangle (exact to ~GR)"""
    GR = 0.0125
    W, H = int((X1 - X0) / GR) + 1, int((Y1 - Y0) / GR) + 1
    yy, xx = np.mgrid[0:H, 0:W]
    X, Y = X0 + xx * GR, Y0 + yy * GR

    def box_mask(b):
        return (X >= b[0] - 1e-9) & (X <= b[2] + 1e-9) & (Y >= b[1] - 1e-9) & (Y <= b[3] + 1e-9)

    def seg_mask(t, r):
        vx, vy = t['x2'] - t['x1'], t['y2'] - t['y1']
        L = vx * vx + vy * vy
        u = np.zeros_like(X) if L == 0 else np.clip(((X - t['x1']) * vx + (Y - t['y1']) * vy) / L, 0, 1)
        return (X - t['x1'] - u * vx) ** 2 + (Y - t['y1'] - u * vy) ** 2 <= r * r

    def circ(x, y, r):
        return (X - x) ** 2 + (Y - y) ** 2 <= r * r

    def gapf(mask, hw, hh):
        """gap from a hw x hh half-size rectangle centred on each cell to the mask"""
        if not mask.any():
            return np.full(mask.shape, 99.0)
        st = np.ones((2 * int(round(hh / GR)) + 1, 2 * int(round(hw / GR)) + 1), bool)
        d = ndimage.binary_dilation(mask, structure=st)
        return ndimage.distance_transform_edt(~d) * GR

    inz = lambda x, y, m=1.5: X0 - m < x < X1 + m and Y0 - m < y < Y1 + m  # noqa: E731
    top = body_check.load(os.path.join(HERE, 'model_rip0.json'))['Top']
    m_body = np.zeros((H, W), bool)
    for r, v in top.items():
        for b in v['body']:
            m_body |= box_mask(b)
    m_pad, m_padu1 = np.zeros((H, W), bool), np.zeros((H, W), bool)
    for p in M['pads']:
        if (p['drill'] or 'Top Layer' in p['layers']) and inz(p['x'], p['y']):
            if p['ref'] == 'U1':
                m_padu1 |= box_mask(pbox(p))
            else:
                m_pad |= box_mask(pbox(p))
    m_silk = np.zeros((H, W), bool)
    for s in json.load(open(os.path.join(HERE, 'silk.json'))):
        m_silk |= box_mask(s[1:])
    m_cu = np.zeros((H, W), bool)
    m_rip = {n: np.zeros((H, W), bool) for n in rippable}
    for t in M['tracks']:
        if t['layer'] == 'Top Layer' and (inz(t['x1'], t['y1'], 4) or inz(t['x2'], t['y2'], 4)):
            (m_rip[t['net']] if t['net'] in rippable else m_cu)[...] |= seg_mask(t, t['w'] / 2)
    m_land, m_hole = np.zeros((H, W), bool), np.zeros((H, W), bool)
    for v in M['vias']:
        if 'Top Layer' in v['span'] and inz(v['x'], v['y']):
            (m_rip[v['net']] if v['net'] in rippable else m_cu)[...] |= circ(v['x'], v['y'], v['size'] / 2)
        if v['span'][0] == 'Top Layer' and v['span'][-1] == 'Bottom Layer' and inz(v['x'], v['y']):
            m_land |= circ(v['x'], v['y'], v['size'] / 2)
            m_hole |= circ(v['x'], v['y'], v['hole'] / 2)
    E = 0.01   # raster allowance
    padok = ((gapf(m_pad, 0.15, 0.15) >= 0.20 + E) & (gapf(m_padu1, 0.15, 0.15) >= 0.15 + E) &
             (gapf(m_body, 0.15, 0.15) >= 0.10 + E) & (gapf(m_silk, 0.15, 0.15) >= 0.26 + E) &
             (gapf(m_cu, 0.15, 0.15) >= 0.09 + E) & (gapf(m_land, 0.15, 0.15) >= 0.0762 + E) &
             (gapf(m_hole, 0.15, 0.15) >= 0.15 + E))
    padrip = {n: gapf(m, 0.15, 0.15) < 0.09 + E for n, m in m_rip.items()}
    out = []
    sh = int(round(0.3 / GR))
    for orient in ('h', 'v'):
        bw, bh = BODY if orient == 'h' else BODY[::-1]
        bodyok = (gapf(m_body, bw / 2, bh / 2) >= 0.26 + E) & (gapf(m_pad | m_padu1, bw / 2, bh / 2) >= 0.10 + E)

        def shifted(a, di, dj, fill):
            o = np.full(a.shape, fill)
            si = slice(max(0, di), H + min(0, di))
            so = slice(max(0, -di), H + min(0, -di))
            sj = slice(max(0, dj), W + min(0, dj))
            sk = slice(max(0, -dj), W + min(0, -dj))
            o[so, sk] = a[si, sj]
            return o
        d = (0, sh) if orient == 'h' else (sh, 0)
        e0 = shifted(padok, -d[0], -d[1], False)
        e1 = shifted(padok, d[0], d[1], False)
        ok = bodyok & e0 & e1 & (X > 0.8) & (Y > 0.8)
        rips = {n: shifted(m, -d[0], -d[1], False) | shifted(m, d[0], d[1], False) for n, m in padrip.items()}
        step = int(round(0.025 / GR))
        for i, j in zip(*np.nonzero(ok)):
            if i % step or j % step:
                continue
            cx, cy = round(float(X[i, j]), 4), round(float(Y[i, j]), 4)
            ends = [(round(cx - 0.3, 4), cy), (round(cx + 0.3, 4), cy)] if orient == 'h' else                 [(cx, round(cy - 0.3, 4)), (cx, round(cy + 0.3, 4))]
            out.append(dict(cx=cx, cy=cy, o=orient, ends=ends, rips=sorted(n for n, m in rips.items() if m[i, j]),
                            body=rect(cx, cy, bw, bh)))
    return out


def length_fields(M, rippable):
    W, H = int((X1 - X0) / G) + 1, int((Y1 - Y0) / G) + 1
    keep = 0.0381 + 0.077
    obst = {}
    yy, xx = np.mgrid[0:H, 0:W]
    X, Y = X0 + xx * G, Y0 + yy * G
    fields = {}
    for bit, ball in BALL.items():
        net = 'SDRAM-' + bit
        blocked = np.zeros((H, W), bool)
        for p in M['pads']:
            if not (p['drill'] or 'Top Layer' in p['layers']) or p['net'] == net:
                continue
            if not (X0 - 1 < p['x'] < X1 + 1 and Y0 - 1 < p['y'] < Y1 + 1):
                continue
            if C.pad_round(p):
                r = min(p['w'], p['h']) / 2 + keep
                blocked |= (X - p['x']) ** 2 + (Y - p['y']) ** 2 <= r * r
            else:
                blocked |= (np.abs(X - p['x']) <= p['w'] / 2 + keep) & (np.abs(Y - p['y']) <= p['h'] / 2 + keep)
        for t in M['tracks']:
            if t['layer'] != 'Top Layer' or t['net'] in rippable or t['net'] == net:
                continue
            if max(t['x1'], t['x2']) < X0 - 1 or min(t['x1'], t['x2']) > X1 + 1 or max(t['y1'], t['y2']) < Y0 - 1 or min(t['y1'], t['y2']) > Y1 + 1:
                continue
            vx, vy = t['x2'] - t['x1'], t['y2'] - t['y1']
            L = vx * vx + vy * vy
            u = np.zeros_like(X) if L == 0 else np.clip(((X - t['x1']) * vx + (Y - t['y1']) * vy) / L, 0, 1)
            r = t['w'] / 2 + keep
            blocked |= (X - t['x1'] - u * vx) ** 2 + (Y - t['y1'] - u * vy) ** 2 <= r * r
        for v in M['vias']:
            if 'Top Layer' not in v['span'] or v['net'] in rippable or v['net'] == net:
                continue
            r = v['size'] / 2 + keep
            blocked |= (X - v['x']) ** 2 + (Y - v['y']) ** 2 <= r * r
        b = [p for p in M['pads'] if p['ref'] == 'U3' and p['pad'] == ball][0]
        si, sj = int(round((b['y'] - Y0) / G)), int(round((b['x'] - X0) / G))
        D = np.full((H, W), np.inf)
        D[si, sj] = 0
        pq = [(0.0, si, sj)]
        steps = [(-1, 0, G), (1, 0, G), (0, -1, G), (0, 1, G), (-1, -1, G * 1.41421), (-1, 1, G * 1.41421),
                 (1, -1, G * 1.41421), (1, 1, G * 1.41421)]
        while pq:
            d, i, j = heapq.heappop(pq)
            if d > D[i, j] or d > 5.0:
                continue
            for di, dj, c in steps:
                a, bb = i + di, j + dj
                if 0 <= a < H and 0 <= bb < W and not blocked[a, bb]:
                    nd = d + c
                    if nd < D[a, bb]:
                        D[a, bb] = nd
                        heapq.heappush(pq, (nd, a, bb))
                elif 0 <= a < H and 0 <= bb < W and math.hypot(X[a, bb] - b['x'], Y[a, bb] - b['y']) < 0.2:
                    nd = d + c                       # inside the own ball land
                    if nd < D[a, bb]:
                        D[a, bb] = nd
                        heapq.heappush(pq, (nd, a, bb))
        fields[bit] = D
    return fields


def main():
    a = sys.argv[1:]
    rippable = set()
    if '--rippable' in a:
        rippable = set(a[a.index('--rippable') + 1].split(','))
    M = json.load(open(os.path.join(HERE, 'model_rip0.json')))
    cands = candidates(M, rippable)
    print('%d candidate positions' % len(cands))
    F = length_fields(M, rippable)

    def at(D, x, y):
        # a track may end anywhere inside the 0.30 pad: best cell within the pad box
        i0, i1 = int(round((y - 0.15 - Y0) / G)), int(round((y + 0.15 - Y0) / G))
        j0, j1 = int(round((x - 0.15 - X0) / G)), int(round((x + 0.15 - X0) / G))
        sub = D[max(0, i0):i1 + 1, max(0, j0):j1 + 1]
        return float(sub.min()) + 0.15 if sub.size else np.inf
    for c in cands:
        c['len'] = {}
        for bit, D in F.items():
            l0, l1 = at(D, *c['ends'][0]), at(D, *c['ends'][1])
            c['len'][bit] = (round(min(l0, l1), 3), 0 if l0 <= l1 else 1)
    json.dump(dict(rippable=sorted(rippable), cands=cands), open(os.path.join(HERE, 'sites.json'), 'w'))
    for bit in BALL:
        best = sorted(cands, key=lambda c: c['len'][bit][0])
        print('== %s (%s): %d sites reachable < 3.5 mm' % (bit, BALL[bit], sum(1 for c in cands if c['len'][bit][0] < 3.5)))
        shown = []
        for c in best:
            if c['len'][bit][0] > 3.5 or len(shown) >= 8:
                break
            if any(abs(c['cx'] - s['cx']) < 0.3 and abs(c['cy'] - s['cy']) < 0.3 for s in shown):
                continue
            shown.append(c)
            print('   %s (%.3f, %.3f) len %.2f pad1 end %d rips %s' % (c['o'], c['cx'], c['cy'], c['len'][bit][0], c['len'][bit][1], c['rips']))


if __name__ == '__main__':
    main()
