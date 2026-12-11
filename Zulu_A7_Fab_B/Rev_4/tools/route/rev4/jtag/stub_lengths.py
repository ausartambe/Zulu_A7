# -*- coding: utf-8 -*-
"""JTAG stub lengths on JP3 / JP4, Rev 2 against Rev 4 (2026-12-11 recheck N4; read-only).

    python -B tools/route/rev4/jtag/stub_lengths.py

Method (one for every row of the DECISION.md correction table): a net graph per JTAG net from the copper model
(Rev 2: backups/illustration_rev2/base.json; Rev 4: tools/route/rev4/j1/final/model_saved_j1.json). Track ends,
T-junctions and via centres are nodes; a track is split at every node lying on it; the vias of a stack join at zero
length; a pad joins every copper node inside its land at that node's distance from the PAD CENTRE (pad centre to pad
centre). With a = U2 -> R4, b = U2 -> JP and c = R4 -> JP (shortest paths), the tee is (a + b - c) / 2 from U2 and the
stub (b + c - a) / 2. If the tee lies inside the land of U2 or R4 (closer to that pad's centre than half its land
diagonal), the stub is taken from that pad's centre (b or c). b + c = a means the JP pad is in line (stub 0).
The 'edge' columns exclude pad entry (a pad joins its copper at zero length) and are printed for reference only.
"""
import heapq
import json
import math
import os

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..'))
MODELS = (('Rev 2', os.path.join(ROOT, 'backups', 'illustration_rev2', 'base.json')),
          ('Rev 4', os.path.join(ROOT, 'tools', 'route', 'rev4', 'j1', 'final', 'model_saved_j1.json')))
NETS = (('TCK', '16', ('JP3', '1')), ('TMS', '19', ('JP3', '2')), ('TDI', '17', ('JP4', '1')),
        ('TDO', '18', ('JP4', '2')))
LAY = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
EPS = 1e-3


def seg_d(px, py, t):
    vx, vy = t['x2'] - t['x1'], t['y2'] - t['y1']
    ll = vx * vx + vy * vy
    u = 0 if ll == 0 else max(0.0, min(1.0, ((px - t['x1']) * vx + (py - t['y1']) * vy) / ll))
    return math.hypot(t['x1'] + u * vx - px, t['y1'] + u * vy - py), u


def graph(m, net, pad_entry):
    adj = {}

    def add(a, b, w):
        adj.setdefault(a, []).append((b, w))
        adj.setdefault(b, []).append((a, w))
    tr = [t for t in m['tracks'] if t['net'] == net]
    vias = [v for v in m['vias'] if v['net'] == net]
    pads = [p for p in m['pads'] if p['net'] == net]
    nodes = []
    for i, t in enumerate(tr):
        nodes += [(('T', i, 0), t['x1'], t['y1'], t['layer']), (('T', i, 1), t['x2'], t['y2'], t['layer'])]
    for j, v in enumerate(vias):
        i0, i1 = LAY.index(v['span'][0]), LAY.index(v['span'][-1])
        for k in range(i0, i1 + 1):
            nodes.append((('V', j, LAY[k]), v['x'], v['y'], LAY[k]))
            if k < i1:
                add(('V', j, LAY[k]), ('V', j, LAY[k + 1]), 0.0)
    for i, t in enumerate(tr):
        on = sorted((seg_d(n[1], n[2], t)[1], n[0]) for n in nodes
                    if n[3] == t['layer'] and seg_d(n[1], n[2], t)[0] <= t['w'] / 2 + EPS)
        length = math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1'])
        for (u0, a), (u1, b) in zip(on, on[1:]):
            add(a, b, (u1 - u0) * length)
    for j, v in enumerate(vias):
        span = LAY[LAY.index(v['span'][0]):LAY.index(v['span'][-1]) + 1]
        for n in nodes:
            if n[0][:2] != ('V', j) and n[3] in span:
                d = math.hypot(n[1] - v['x'], n[2] - v['y'])
                if d <= v['size'] / 2 + EPS:
                    add(n[0], ('V', j, n[3]), d)
    for p in pads:
        for n in nodes:
            if n[3] not in p['layers']:
                continue
            if p['shape'] == 'circle':
                inside = math.hypot(n[1] - p['x'], n[2] - p['y']) <= p['w'] / 2 + EPS
            else:
                inside = abs(n[1] - p['x']) <= p['w'] / 2 + EPS and abs(n[2] - p['y']) <= p['h'] / 2 + EPS
            if inside:
                add(('PAD', p['ref'], p['pad']), n[0], math.hypot(n[1] - p['x'], n[2] - p['y']) if pad_entry else 0.0)
    return adj, {(p['ref'], p['pad']): p for p in pads}, sum(math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1'])
                                                             for t in tr)


def dijkstra(adj, s):
    d, pq, k = {s: 0.0}, [(0.0, 0, s)], 1
    while pq:
        c, _, u = heapq.heappop(pq)
        if c > d[u]:
            continue
        for v, w in adj.get(u, []):
            if c + w < d.get(v, 1e9):
                d[v] = c + w
                heapq.heappush(pq, (c + w, k, v))
                k += 1
    return d


def measure(m, net, drv, jp, pad_entry):
    adj, pads, total = graph(m, net, pad_entry)
    r4 = [k for k in pads if k[0] == 'R4']
    if len(r4) != 1:
        raise SystemExit('%s: R4 pads %s' % (net, r4))
    du, dr = dijkstra(adj, ('PAD', 'U2', drv)), dijkstra(adj, ('PAD',) + r4[0])
    a, b, c = du.get(('PAD',) + r4[0]), du.get(('PAD',) + jp), dr.get(('PAD',) + jp)
    if None in (a, b, c):
        raise SystemExit('%s: the net graph is not connected (U2-R4 %s, U2-JP %s, R4-JP %s)' % (net, a, b, c))
    tee = (a + b - c) / 2
    half_diag = lambda p: math.hypot(p['w'], p['h']) / 2  # noqa: E731
    if abs(b + c - a) < EPS:
        stub, where = 0.0, 'in line'
    elif pad_entry and tee <= half_diag(pads[('U2', drv)]):
        stub, where = b, 'at U2-%s' % drv
    elif pad_entry and a - tee <= half_diag(pads[r4[0]]):
        stub, where = c, 'at R4-%s' % r4[0][1]
    else:
        stub, where = (b + c - a) / 2, '%.1f mm from U2-%s' % (tee, drv)
    return stub, where, total


def main():
    models = {tag: json.load(open(path)) for tag, path in MODELS}
    print('net  | %-36s | %-36s | net total Rev 2 -> Rev 4 | edge (no pad entry) Rev 2 / Rev 4'
          % ('Rev 2 stub (pad centre)', 'Rev 4 stub (pad centre)'))
    for net, drv, jp in NETS:
        row, edge, totals = [], [], []
        for tag, _ in MODELS:
            stub, where, total = measure(models[tag], net, drv, jp, True)
            row.append('%.2f mm, %s' % (stub, where))
            totals.append(total)
            edge.append('%.2f' % measure(models[tag], net, drv, jp, False)[0])
        print('%-4s | %-36s | %-36s | %.2f -> %.2f mm | %s' % (net, row[0], row[1], totals[0], totals[1], ' / '.join(edge)))


if __name__ == '__main__':
    main()
