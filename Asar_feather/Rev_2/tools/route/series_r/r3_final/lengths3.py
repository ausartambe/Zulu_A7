"""r3_final per-bit + per-net lengths on the whole combined board (graph/plength copied from r3_north_C/lengths.py:
Dijkstra over the net's copper, track ends split at every same-net touch point, vias join layers with 0 length, pads join
what lies inside them).  before = model_base.json (original board, no series R), after = model_placed.json.
    python lengths3.py"""
import heapq, math, sys
from collections import defaultdict, Counter
from common import *
import route_conn as C

def graph(M, net):
    T = [t for t in M['tracks'] if t['net'] == net]
    V = [v for v in M['vias'] if v['net'] == net]
    P = [p for p in M['pads'] if p['net'] == net]
    nodes = {}

    def nid(x, y, l):
        k = (round(x, 4), round(y, 4), l)
        if k not in nodes:
            nodes[k] = len(nodes)
        return nodes[k]
    adj = defaultdict(list)

    def edge(a, b, w):
        adj[a].append((b, w)); adj[b].append((a, w))
    # split points per track: own ends + other tracks' ends / via centres / pad centres lying on it
    pts = defaultdict(list)
    for i, t in enumerate(T):
        pts[i] += [(t['x1'], t['y1']), (t['x2'], t['y2'])]
        cand = [(u['x1'], u['y1']) for u in T if u['layer'] == t['layer']] + [(u['x2'], u['y2']) for u in T if u['layer'] == t['layer']]
        cand += [(v['x'], v['y']) for v in V if t['layer'] in vspan(v)]
        for x, y in cand:
            if C.seg_dist(t['x1'], t['y1'], t['x2'], t['y2'], x, y) < t['w'] / 2:
                vx, vy = t['x2'] - t['x1'], t['y2'] - t['y1']
                L = vx * vx + vy * vy
                s = 0 if L == 0 else max(0, min(1, ((x - t['x1']) * vx + (y - t['y1']) * vy) / L))
                pts[i].append((t['x1'] + s * vx, t['y1'] + s * vy))
                # the touching end joins the projected point
                edge(nid(x, y, t['layer']), nid(t['x1'] + s * vx, t['y1'] + s * vy, t['layer']),
                     math.hypot(x - t['x1'] - s * vx, y - t['y1'] - s * vy))
    for i, t in enumerate(T):
        q = sorted(set((round(x, 5), round(y, 5)) for x, y in pts[i]), key=lambda p: (p[0] - t['x1']) ** 2 + (p[1] - t['y1']) ** 2)
        for a, b in zip(q, q[1:]):
            edge(nid(a[0], a[1], t['layer']), nid(b[0], b[1], t['layer']), math.hypot(b[0] - a[0], b[1] - a[1]))
    for v in V:
        sp = vspan(v)
        for a, b in zip(sp, sp[1:]):
            edge(nid(v['x'], v['y'], a), nid(v['x'], v['y'], b), 0.0)
    for p in P:
        for l in (p['layers'] or STACK):
            c = nid(p['x'], p['y'], l)
            for (x, y, ll), k in list(nodes.items()):
                if ll == l and k != c and C.pad_point(p, x, y) < 1e-6:
                    edge(c, k, math.hypot(x - p['x'], y - p['y']))
    return nodes, adj, nid


def plength(M, net, a, b):
    """shortest copper length between pad centres a=(x, y) and b"""
    nodes, adj, nid = graph(M, net)
    src = [k for (x, y, l), k in nodes.items() if abs(x - a[0]) < 1e-3 and abs(y - a[1]) < 1e-3]
    dst = set(k for (x, y, l), k in nodes.items() if abs(x - b[0]) < 1e-3 and abs(y - b[1]) < 1e-3)
    dist = {s: 0.0 for s in src}
    pq = [(0.0, s) for s in src]
    while pq:
        d, u = heapq.heappop(pq)
        if u in dst:
            return d
        if d > dist.get(u, 1e18):
            continue
        for v, w in adj[u]:
            if d + w < dist.get(v, 1e18):
                dist[v] = d + w
                heapq.heappush(pq, (d + w, v))
    return float('nan')


def total(M, net):
    L = sum(math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) for t in M['tracks'] if t['net'] == net)
    vs = [v for v in M['vias'] if v['net'] == net]
    sites = len({(round(v['x'], 3), round(v['y'], 3)) for v in vs})
    return L, len(vs), sites


def padxy(M, ref, pad):
    p = [q for q in M['pads'] if q['ref'] == ref and q['pad'] == pad][0]
    return (p['x'], p['y'])


BALL16 = {0: 'A8', 1: 'B9', 2: 'B8', 3: 'C9', 4: 'C8', 5: 'D9', 6: 'D8', 7: 'E9',
          8: 'E1', 9: 'D2', 10: 'D1', 11: 'C2', 12: 'C1', 13: 'B2', 14: 'B1', 15: 'A2'}
BEFORE = load(os.path.join(SR, 'model_base.json'))
AFTER = load(os.path.join(HERE, 'model_placed.json'))
parts = load(os.path.join(HERE, 'parts.json'))
plan = load(os.path.join(HERE, 'plan.json'))


def u1ball(M, net):
    return [p for p in M['pads'] if p['ref'] == 'U1' and p['net'] == net][0]['pad']


print('per bit: SDRAM-Dn = U3 ball centre -> R pad 1 centre along copper (vias 0 length); Dn = R pad 2 -> U1 ball;')
print('"before" = original board U1 ball -> U3 ball (no R).  via counts = via objects on the net (sites in brackets)')
print('bit  ref   U3  U1   centre (x, y)      rot | SDRAM-Dn mm vias | Dn before mm vias(sites) | Dn after mm vias(sites) | total after')
worst = 0; rows = []
for q in parts:
    b = q['bit']; n = 'D%d' % b
    ball = padxy(AFTER, 'U3', BALL16[b]); ub = u1ball(AFTER, n); u1 = padxy(AFTER, 'U1', ub)
    ls = plength(AFTER, 'SDRAM-' + n, ball, tuple(q['pad1'])); ns = total(AFTER, 'SDRAM-' + n)
    lb = plength(BEFORE, n, u1, ball); nb = total(BEFORE, n)
    la = plength(AFTER, n, tuple(q['pad2']), u1); na = total(AFTER, n)
    worst = max(worst, ls)
    print('D%-2d  %-5s %-3s %-4s (%6.3f, %6.3f)  %3d | %6.3f      %d    | %6.3f  %2d (%d)          | %6.3f  %2d (%d)         | %6.3f mm' % (
        b, q['ref'], BALL16[b], ub, q['cx'], q['cy'], q['rot'], ls, ns[1], lb, nb[1], nb[2], la, na[1], na[2], ls + la + 0.6))
print('worst SDRAM-Dn %.3f mm (target <= 2, hard limit 3): %s' % (worst, 'PASS' if worst <= 3 else 'FAIL'))
print()
print('ripped command/address + collateral nets: path between the named pads, before (original board) -> after; net copper and via objects')
CA = [('A0', ('U1', 'T2'), ('U3', 'H7')), ('A1', ('U1', 'T3'), ('U3', 'H8')), ('A2', ('U1', 'U2'), ('U3', 'J8')),
      ('A3', ('U1', 'T1'), ('U3', 'J7')), ('BS1', ('U1', 'V8'), ('U3', 'G8')), ('LDQM', ('U1', 'U8'), ('U3', 'E8')),
      ('RAS#', ('U1', 'V4'), ('U3', 'F8')), ('WE#', ('U1', 'V5'), ('U3', 'F9')),
      ('SD-CMD', ('U1', 'V16'), ('X3', '3')), ('SD-CMD', ('U1', 'V16'), ('R35', '1')), ('SD-CMD', ('R35', '1'), ('X3', '3')),
      ('CHAN20', ('U1', 'V13'), ('X2', '26')), ('FLASH-D01', ('U1', 'D19'), ('U4', '2'))]
for net, a, b in CA:
    pa, pb = padxy(AFTER, *a), padxy(AFTER, *b)
    l0, l1 = plength(BEFORE, net, pa, pb), plength(AFTER, net, pa, pb)
    t0, t1 = total(BEFORE, net), total(AFTER, net)
    print('  %-10s %s-%s -> %s-%s path %6.3f -> %6.3f mm (%+.3f) | net copper %6.3f -> %6.3f mm, via objects %2d -> %2d, sites %d -> %d' % (
        net, a[0], a[1], b[0], b[1], l0, l1, l1 - l0, t0[0], t1[0], t0[1], t1[1], t0[2], t1[2]))
print()
print('south collateral nets (r2_south_B) and GND, net copper / via objects before -> after:')
for net in ('A4', 'BTN', 'LED1', 'N$LD1A', 'LED0_B', 'FPGA-CCLK', 'GND'):
    t0, t1 = total(BEFORE, net), total(AFTER, net)
    print('  %-10s copper %7.3f -> %7.3f mm (%+.3f), via objects %3d -> %3d' % (net, t0[0], t1[0], t1[0] - t0[0], t0[1], t1[1]))
