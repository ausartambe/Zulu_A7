"""SDRAM-Dn route length per bit: U3 ball centre -> R pad 1 centre, along the net's copper (shortest path over the
track graph; vias add their layer-to-layer drop, nominal stack: Top-L2 0.1016, L2-L3 0.071, L3-L4 1.065, L4-L5 0.071,
L5-Bot 0.1016 mm).  Also the Dn length R pad 2 -> U1 ball.

    python stub_len.py <model_with_plan_applied.json> parts.json
"""
import heapq
import json
import math
import sys
from collections import defaultdict

STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
DZ = [0.1016, 0.071, 1.065, 0.071, 0.1016]
BALL = {8: 'E1', 9: 'D2', 10: 'D1', 11: 'C2', 12: 'C1', 13: 'B2', 14: 'B1', 15: 'A2'}


def inside(p, x, y, tol=1e-3):
    if p['ref'] in ('U1', 'U3'):
        return math.hypot(x - p['x'], y - p['y']) <= p['w'] / 2 + tol
    return abs(x - p['x']) <= p['w'] / 2 + tol and abs(y - p['y']) <= p['h'] / 2 + tol


def net_len(M, net, a_pad, b_pad):
    """shortest path length from pad a centre to pad b centre over tracks (+ via drops)"""
    G = defaultdict(list)
    def key(l, x, y):
        return (l, round(x, 4), round(y, 4))
    tr = [t for t in M['tracks'] if t['net'] == net]
    vs = [v for v in M['vias'] if v['net'] == net]
    nodes = set()
    for t in tr:
        a, b = key(t['layer'], t['x1'], t['y1']), key(t['layer'], t['x2'], t['y2'])
        d = math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1'])
        G[a].append((b, d)); G[b].append((a, d)); nodes |= {a, b}
    # points that touch each other on a layer (endpoints within the track half-widths, or on a segment)
    pts = list(nodes)
    for v in vs:
        sp = v.get('span') or STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]
        for i in range(len(sp) - 1):
            a, b = key(sp[i], v['x'], v['y']), key(sp[i + 1], v['x'], v['y'])
            d = DZ[STACK.index(sp[i])]
            G[a].append((b, d)); G[b].append((a, d))
        for l in sp:
            k = key(l, v['x'], v['y'])
            for q in pts:
                if q[0] == l and math.hypot(q[1] - v['x'], q[2] - v['y']) <= v['size'] / 2:
                    dd = math.hypot(q[1] - v['x'], q[2] - v['y'])
                    G[k].append((q, dd)); G[q].append((k, dd))
    for t in tr:                                   # endpoints lying on another track (T junctions)
        for q in pts:
            if q[0] != t['layer']:
                continue
            vx, vy = t['x2'] - t['x1'], t['y2'] - t['y1']
            L2 = vx * vx + vy * vy
            if L2 == 0:
                continue
            s = max(0, min(1, ((q[1] - t['x1']) * vx + (q[2] - t['y1']) * vy) / L2))
            px, py = t['x1'] + s * vx, t['y1'] + s * vy
            if math.hypot(q[1] - px, q[2] - py) <= t['w'] / 2 + 1e-4 and 0 < s < 1:
                a, b = key(t['layer'], t['x1'], t['y1']), key(t['layer'], t['x2'], t['y2'])
                G[q].append((a, s * math.sqrt(L2))); G[a].append((q, s * math.sqrt(L2)))
                G[q].append((b, (1 - s) * math.sqrt(L2))); G[b].append((q, (1 - s) * math.sqrt(L2)))
    for t in tr:                                   # overlapping endpoints of two tracks
        pass
    allp = list(G.keys())
    for i, a in enumerate(allp):
        for b in allp[i + 1:]:
            if a[0] == b[0] and a != b and math.hypot(a[1] - b[1], a[2] - b[2]) < 0.04:
                d = math.hypot(a[1] - b[1], a[2] - b[2])
                G[a].append((b, d)); G[b].append((a, d))
    src, dst = 'SRC', 'DST'
    for k in list(G.keys()):
        for p, tag in ((a_pad, src), (b_pad, dst)):
            if k[0] in (p['layers'] or STACK) and inside(p, k[1], k[2]):
                d = math.hypot(k[1] - p['x'], k[2] - p['y'])
                G[tag].append((k, d)); G[k].append((tag, d))
    best = {src: 0.0}
    pq = [(0.0, src)]
    while pq:
        d, u = heapq.heappop(pq)
        if u == dst:
            return d
        if d > best.get(u, 1e9):
            continue
        for v, w in G[u]:
            if d + w < best.get(v, 1e9):
                best[v] = d + w
                heapq.heappush(pq, (d + w, v))
    return None


def main():
    M = json.load(open(sys.argv[1]))
    parts = json.load(open(sys.argv[2]))
    rows = []
    for q in parts:
        b = q['bit']
        ball = [p for p in M['pads'] if p['ref'] == 'U3' and p['pad'] == BALL[b]][0]
        p1 = [p for p in M['pads'] if p['ref'] == q['ref'] and p['pad'] == '1'][0]
        p2 = [p for p in M['pads'] if p['ref'] == q['ref'] and p['pad'] == '2'][0]
        u1 = [p for p in M['pads'] if p['ref'] == 'U1' and p['net'] == 'D%d' % b][0]
        s = net_len(M, 'SDRAM-D%d' % b, ball, p1)
        d = net_len(M, 'D%d' % b, p2, u1)
        nv = sum(1 for v in M['vias'] if v['net'] == 'SDRAM-D%d' % b)
        rows.append((b, q['ref'], s, nv, d))
        print('D%-2d %s  SDRAM-D%d ball %s -> pad1: %s mm (%d via objects)   D%d pad2 -> U1 %s: %s mm' % (
            b, q['ref'], b, BALL[b], '%.3f' % s if s is not None else 'OPEN', nv, b, u1['pad'],
            '%.3f' % d if d is not None else 'OPEN'))
    return rows


if __name__ == '__main__':
    main()
