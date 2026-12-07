"""SD routed lengths, U1 ball to X3 contact pad, per net (read-only).

    python -B sd_len.py [model.json ...]      default: model_base.json and model_placed.json

The net's copper is turned into a graph: track pieces (split wherever another track end, a via or a pad of the net
sits on them), via-to-copper links (a track end inside a via land on a layer of the via's span; stacked vias that
share a layer), pad links (a track or via land touching the pad copper, at zero length). Dijkstra from the U1 ball
to the X3 contact pad gives the planar routed copper length between the two pads (via barrels are not counted; the
largest stack is 6 layers, about 0.8 mm, the same for every SD net). The net's stub copper (R34 / R35 pull-up
branches) is reported as the rest of the net's track length."""
import heapq
import json
import math
import os
import sys
from collections import defaultdict

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', '..')))
import route_conn as RC  # noqa: E402

SD = ['SD-CLK', 'SD-CMD', 'SD-DAT0', 'SD-DAT1', 'SD-DAT2', 'SD-DAT3']
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
EPS = 1e-3


def span(v):
    return v['span'] if 'span' in v else STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]


def net_length(M, net):
    pads = [p for p in M['pads'] if p['net'] == net]
    tracks = [t for t in M['tracks'] if t['net'] == net]
    vias = [dict(v, span=span(v)) for v in M['vias'] if v['net'] == net]
    G = defaultdict(list)

    def edge(a, b, d):
        G[a].append((b, d))
        G[b].append((a, d))
    for i, t in enumerate(tracks):
        L = math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1'])
        pts = [(0.0, ('t', i, 0)), (1.0, ('t', i, 1))]

        def par(x, y):
            return 0.0 if L == 0 else max(0.0, min(1.0, ((x - t['x1']) * (t['x2'] - t['x1']) + (y - t['y1']) * (t['y2'] - t['y1'])) / (L * L)))
        for j, o in enumerate(tracks):
            if j == i or o['layer'] != t['layer']:
                continue
            for e, (x, y) in enumerate(((o['x1'], o['y1']), (o['x2'], o['y2']))):
                if RC.seg_dist(t['x1'], t['y1'], t['x2'], t['y2'], x, y) <= (t['w'] + o['w']) / 2 + EPS:
                    s = par(x, y)
                    k = ('m', i, round(s, 6))
                    pts.append((s, k))
                    px, py = t['x1'] + s * (t['x2'] - t['x1']), t['y1'] + s * (t['y2'] - t['y1'])
                    edge(k, ('t', j, e), math.hypot(px - x, py - y))
        for j, v in enumerate(vias):
            if t['layer'] in v['span'] and RC.seg_dist(t['x1'], t['y1'], t['x2'], t['y2'], v['x'], v['y']) <= (t['w'] + v['size']) / 2 + EPS:
                s = par(v['x'], v['y'])
                k = ('m', i, round(s, 6))
                pts.append((s, k))
                px, py = t['x1'] + s * (t['x2'] - t['x1']), t['y1'] + s * (t['y2'] - t['y1'])
                edge(k, ('v', j), math.hypot(px - v['x'], py - v['y']))
        for j, p in enumerate(pads):
            if t['layer'] in (p['layers'] or STACK) and RC.pad_seg(p, (t['x1'], t['y1'], t['x2'], t['y2'])) <= t['w'] / 2 + EPS:
                # the point of the track nearest the pad centre joins the pad centre
                s = par(p['x'], p['y'])
                k = ('m', i, round(s, 6))
                pts.append((s, k))
                px, py = t['x1'] + s * (t['x2'] - t['x1']), t['y1'] + s * (t['y2'] - t['y1'])
                edge(k, ('p', j), 0.0)                 # touching the pad copper = at the pad
        pts.sort()
        for (s0, a), (s1, b) in zip(pts, pts[1:]):
            edge(a, b, (s1 - s0) * L)
    for i, v in enumerate(vias):
        for j, o in enumerate(vias):
            if j > i and set(v['span']) & set(o['span']) and math.hypot(v['x'] - o['x'], v['y'] - o['y']) <= (v['size'] + o['size']) / 2 + EPS:
                edge(('v', i), ('v', j), math.hypot(v['x'] - o['x'], v['y'] - o['y']))
        for j, p in enumerate(pads):
            if set(v['span']) & set(p['layers'] or STACK) and RC.pad_point(p, v['x'], v['y']) <= v['size'] / 2 + EPS:
                edge(('v', i), ('p', j), 0.0)
    src = [('p', j) for j, p in enumerate(pads) if p['ref'] == 'U1']
    dst = {('p', j) for j, p in enumerate(pads) if p['ref'] == 'X3'}
    dist = {s: 0.0 for s in src}
    pq = [(0.0, s) for s in src]
    best = None
    while pq:
        d, n = heapq.heappop(pq)
        if d > dist.get(n, 1e9):
            continue
        if n in dst:
            best = d
            break
        for m, w in G[n]:
            if d + w < dist.get(m, 1e9):
                dist[m] = d + w
                heapq.heappush(pq, (d + w, m))
    total = sum(math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) for t in tracks)
    by_layer = defaultdict(float)
    for t in tracks:
        by_layer[t['layer']] += math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1'])
    return best, total, len(vias), dict(by_layer)


def lengths(path):
    M = json.load(open(path))
    return {n: net_length(M, n) for n in SD}


def main():
    files = sys.argv[1:] or ['model_base.json', 'model_placed.json']
    res = {f: lengths(os.path.join(HERE, f) if not os.path.isabs(f) else f) for f in files}
    print('SD routed length U1 ball -> X3 pad (mm); total net copper (mm, incl. pull-up branch); via objects')
    print('%-8s ' % 'net' + ''.join('%-36s' % os.path.basename(f) for f in files))
    for n in SD:
        row = []
        for f in files:
            b, tot, nv, _ = res[f][n]
            row.append('%-36s' % ('%s / %.2f / %d vias' % ('OPEN' if b is None else '%.2f' % b, tot, nv)))
        print('%-8s ' % n + ''.join(row))
    if len(files) == 2:
        a, b = (res[f] for f in files)
        pa = [a[n][0] for n in SD if a[n][0] is not None]
        pb = [b[n][0] for n in SD if b[n][0] is not None]
        if pa and pb:
            print('spread (max - min): %.2f -> %.2f mm; longest %.2f mm (%.0f ps at ~6.9 ps/mm)' % (
                max(pa) - min(pa), max(pb) - min(pb), max(pb), max(pb) * 6.9))
    return res


if __name__ == '__main__':
    main()
