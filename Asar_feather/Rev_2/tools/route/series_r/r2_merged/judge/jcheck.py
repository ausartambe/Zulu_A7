"""independent judge check: apply plan, full clearance of changed items, angles, lengths
python jcheck.py model plan parts out base"""
import json, math, sys, heapq
from collections import defaultdict, Counter
M = json.load(open(sys.argv[1])); P = json.load(open(sys.argv[2])); parts = json.load(open(sys.argv[3])); out = sys.argv[4]
base = json.load(open(sys.argv[5]))
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']


def r3(v):
    return round(v, 3)


def tkey(t):
    return (t['net'], t['layer'], frozenset({(r3(t['x1']), r3(t['y1'])), (r3(t['x2']), r3(t['y2']))}))


idx = defaultdict(list)
for i, t in enumerate(M['tracks']):
    idx[tkey(t)].append(i)
drop = set(); miss = 0
for r in P['remove']:
    l = idx.get(tkey(r), [])
    if not l:
        miss += 1
    drop.update(l)
print('remove tracks: %d entries, %d model tracks dropped, %d unmatched' % (len(P['remove']), len(drop), miss))


def vspan(v):
    return tuple(v['span']) if 'span' in v else tuple(STACK[STACK.index(v['from']):STACK.index(v['to']) + 1])


def vkey(v):
    return (v['net'], r3(v['x']), r3(v['y']), vspan(v))


vidx = defaultdict(list)
for i, v in enumerate(M['vias']):
    vidx[vkey(v)].append(i)
vdrop = set(); vmiss = 0
for r in P['remove_vias']:
    l = vidx.get(vkey(r), [])
    if not l:
        vmiss += 1
    vdrop.update(l)
print('remove vias: %d entries, %d model vias dropped, %d unmatched' % (len(P['remove_vias']), len(vdrop), vmiss))
print('removed by net:', dict(Counter(M['tracks'][i]['net'] for i in drop)), 'vias', dict(Counter(M['vias'][i]['net'] for i in vdrop)))
tracks = [dict(t, new=False) for i, t in enumerate(M['tracks']) if i not in drop] + [dict(t, new=True) for t in P['tracks']]
vias = [dict(v, new=False) for i, v in enumerate(M['vias']) if i not in vdrop]
for v in P['vias']:
    vias.append(dict(v, span=list(vspan(v)), new=True))
bpads = {(p['ref'], p['pad'], p['x'], p['y']): p['net'] for p in base['pads']}
pads = []
for p in M['pads']:
    k = (p['ref'], p['pad'], p['x'], p['y'])
    pads.append(dict(p, new=(k not in bpads or bpads[k] != p['net'])))
print('changed/new pads:', sum(p['new'] for p in pads))


def seg_pt(ax, ay, bx, by, px, py):
    dx, dy = bx - ax, by - ay; L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L))
    return math.hypot(ax + t * dx - px, ay + t * dy - py)


def ccw(a, b, c):
    return (c[1] - a[1]) * (b[0] - a[0]) - (b[1] - a[1]) * (c[0] - a[0])


def seg_seg(a, b, c, d):
    if a != b and c != d:
        d1, d2, d3, d4 = ccw(c, d, a), ccw(c, d, b), ccw(a, b, c), ccw(a, b, d)
        if d1 * d2 < 0 and d3 * d4 < 0:
            return 0.0
    return min(seg_pt(*c, *d, *a), seg_pt(*c, *d, *b), seg_pt(*a, *b, *c), seg_pt(*a, *b, *d))


def shape(o, kind):
    if kind == 't':
        return ([((o['x1'], o['y1']), (o['x2'], o['y2']))], o['w'] / 2, None)
    if kind == 'v':
        return ([((o['x'], o['y']), (o['x'], o['y']))], o['size'] / 2, None)
    if o['shape'] == 'circle' or o['ref'] in ('U1',):
        return ([((o['x'], o['y']), (o['x'], o['y']))], min(o['w'], o['h']) / 2, None)
    x0, x1, y0, y1 = o['x'] - o['w'] / 2, o['x'] + o['w'] / 2, o['y'] - o['h'] / 2, o['y'] + o['h'] / 2
    c = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    return ([(c[i], c[(i + 1) % 4]) for i in range(4)], 0.0, (x0, x1, y0, y1))


def inrect(p, r):
    return r is not None and r[0] <= p[0] <= r[1] and r[2] <= p[1] <= r[3]


def dist(A, B):
    sa, ra, qa = A; sb, rb, qb = B
    d = min(seg_seg(a, b, c, e) for a, b in sa for c, e in sb)
    if any(inrect(p, qa) for s in sb for p in s) or any(inrect(p, qb) for s in sa for p in s):
        d = 0
    return d - ra - rb


def layers_of(o, kind):
    if kind == 't':
        return {o['layer']}
    if kind == 'v':
        return set(o['span'])
    return set(o['layers'])


items = [('t', t) for t in tracks] + [('v', v) for v in vias] + [('p', p) for p in pads]
SIG = {'Top Layer', 'L3-SIG', 'L4-SIG', 'Bottom Layer'}


def bbox(o, k):
    if k == 't':
        return min(o['x1'], o['x2']) - o['w'], max(o['x1'], o['x2']) + o['w'], min(o['y1'], o['y2']) - o['w'], max(o['y1'], o['y2']) + o['w']
    s = o.get('size', max(o.get('w', 0), o.get('h', 0)))
    return o['x'] - s, o['x'] + s, o['y'] - s, o['y'] + s


G = 0.5
grid = defaultdict(list)
for i, (k, o) in enumerate(items):
    x0, x1, y0, y1 = bbox(o, k)
    for gx in range(int(x0 // G) - 1, int(x1 // G) + 2):
        for gy in range(int(y0 // G) - 1, int(y1 // G) + 2):
            grid[(gx, gy)].append(i)


def is_sd(n):
    return n.startswith('SDRAM-D') or (n[:1] == 'D' and n[1:].isdigit())


def nm(kk, oo):
    pos = (oo['x'], oo['y']) if kk != 't' else (oo['x1'], oo['y1'])
    return (oo.get('ref', '') + '-' + oo.get('pad', '') if kk == 'p' else kk) + '[' + oo['net'] + ']@%.3f,%.3f' % pos


bad = []; mins = []; seen = set()
for i, (k, o) in enumerate(items):
    if not o['new']:
        continue
    x0, x1, y0, y1 = bbox(o, k); A = shape(o, k); la = layers_of(o, k) & SIG
    cand = set()
    for gx in range(int(x0 // G) - 1, int(x1 // G) + 2):
        for gy in range(int(y0 // G) - 1, int(y1 // G) + 2):
            cand.update(grid[(gx, gy)])
    for j in cand:
        if j == i or (j, i) in seen:
            continue
        seen.add((i, j))
        k2, o2 = items[j]
        if o2['net'] == o['net']:
            continue
        sh = la & layers_of(o2, k2)
        if not sh:
            continue
        d = dist(A, shape(o2, k2))
        rule = 0.0762
        if (is_sd(o['net']) or is_sd(o2['net'])) and sh & {'L3-SIG', 'L4-SIG', 'Bottom Layer'} and k != 'p' and k2 != 'p':
            rule = 0.10
        mins.append((d, rule, nm(k, o), nm(k2, o2), sorted(sh)))
        if d < rule - 1e-6:
            bad.append(mins[-1])
mins.sort()
print('clearance: %d different-net pairs near changed copper; %d under rule' % (len(mins), len(bad)))
for m in sorted(bad)[:20]:
    print('  BAD %.4f (rule %.3f) %s | %s %s' % m)
for m in mins[:8]:
    print('  min %.4f (rule %.3f) %s | %s %s' % m)
# same-net short check: changed U3 balls must not touch old-net leftovers is covered above (net differs)
off = 0
for t in P['tracks']:
    dx, dy = t['x2'] - t['x1'], t['y2'] - t['y1']
    if abs(dx) < 1e-4 or abs(dy) < 1e-4 or abs(abs(dx) - abs(dy)) < 1e-3:
        continue
    off += 1; print('  off-angle', t)
print('new tracks %d, off 0/45/90: %d' % (len(P['tracks']), off))
print('new vias by type:', dict(Counter((v['from'][:3], v['to'][:3], v['size'], v['hole']) for v in P['vias'])))
print('new via sites: %d, through: %d' % (len({(r3(v['x']), r3(v['y'])) for v in P['vias']}),
      sum(1 for v in P['vias'] if v['from'] == 'Top Layer' and v['to'] == 'Bottom Layer')))
print('new track widths:', dict(Counter((t['net'] if t['net'].startswith('SDRAM') or is_sd(t['net']) else 'other', t['layer'][:3], t['w']) for t in P['tracks'] if is_sd(t['net']))))


def netgraph(net):
    nodes = defaultdict(list)
    def key(x, y, l):
        return (r3(x), r3(y), l)
    T = [t for t in tracks if t['net'] == net]; V = [v for v in vias if v['net'] == net]
    for t in T:
        a = key(t['x1'], t['y1'], t['layer']); b = key(t['x2'], t['y2'], t['layer']); L = math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1'])
        nodes[a].append((b, L)); nodes[b].append((a, L))
    pts = list(nodes.keys())
    for t in T:
        a = key(t['x1'], t['y1'], t['layer']); b = key(t['x2'], t['y2'], t['layer'])
        for p in pts:
            if p[2] != t['layer'] or p in (a, b):
                continue
            if seg_pt(t['x1'], t['y1'], t['x2'], t['y2'], p[0], p[1]) < 0.01:
                for e in (a, b):
                    L = math.hypot(e[0] - p[0], e[1] - p[1]); nodes[p].append((e, L)); nodes[e].append((p, L))
    for v in V:
        vn = ('via', r3(v['x']), r3(v['y']))
        for p in pts:
            if p[2] in v['span'] and math.hypot(p[0] - v['x'], p[1] - v['y']) < v['size'] / 2 + 1e-3:
                L = math.hypot(p[0] - v['x'], p[1] - v['y']); nodes[vn].append((p, L)); nodes[p].append((vn, L))
    # stacked vias at one point already share node vn
    return nodes, pts, T, V


def netlen(net, src, dst):
    nodes, pts, T, V = netgraph(net)
    def attach(name, x, y, lay, rad):
        for p in pts:
            if p[2] in lay and max(abs(p[0] - x), abs(p[1] - y)) <= rad + 0.04:
                L = math.hypot(p[0] - x, p[1] - y); nodes[name].append((p, L)); nodes[p].append((name, L))
        for v in V:
            if set(v['span']) & set(lay) and math.hypot(v['x'] - x, v['y'] - y) <= rad + 1e-3:
                vn = ('via', r3(v['x']), r3(v['y'])); L = math.hypot(v['x'] - x, v['y'] - y); nodes[name].append((vn, L)); nodes[vn].append((name, L))
    attach('S', *src); attach('D', *dst)
    tot = sum(math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) for t in T)
    dd = {'S': 0}; h = [(0, 0, 'S')]; cnt = 0
    while h:
        d, _, u = heapq.heappop(h)
        if u == 'D':
            return d, tot, len({(r3(v['x']), r3(v['y'])) for v in V})
        if d > dd.get(u, 1e9):
            continue
        for w, L in nodes[u]:
            if d + L < dd.get(w, 1e9):
                dd[w] = d + L; cnt += 1; heapq.heappush(h, (d + L, cnt, w))
    return None, tot, len({(r3(v['x']), r3(v['y'])) for v in V})


pad = {(p['ref'], p['pad']): p for p in pads}
u1 = {}
for p in pads:
    if p['ref'] == 'U1':
        u1.setdefault(p['net'], p)
print('per bit: ref bit ball | SDRAM-Dn path ball ctr->pad1 ctr / net copper total / via sites | Dn path pad2->U1 ball / total / via sites')
for pr in sorted(parts, key=lambda q: q['ref']):
    ref = pr['ref']; p1 = pad[(ref, '1')]; p2 = pad[(ref, '2')]; n = p2['net']; bit = int(n[1:])
    ball = [p for p in pads if p['ref'] == 'U3' and p['net'] == 'SDRAM-' + n][0]
    a = netlen('SDRAM-' + n, (ball['x'], ball['y'], ['Top Layer'], ball['w'] / 2), (p1['x'], p1['y'], ['Top Layer'], 0.15))
    ub = u1[n]
    b = netlen(n, (p2['x'], p2['y'], ['Top Layer'], 0.15), (ub['x'], ub['y'], ub['layers'], ub['w'] / 2))
    print('  %s D%-2d %s | %s / %.3f / %d | %s / %.3f / %d  (U1 %s) rot %s' % (
        ref, bit, ball['pad'], '%.3f' % a[0] if a[0] is not None else 'NOPATH', a[1], a[2],
        '%.3f' % b[0] if b[0] is not None else 'NOPATH', b[1], b[2], ub['pad'], pr.get('rot')))
json.dump({'board': M['board'], 'planes': M['planes'],
           'tracks': [{k: v for k, v in t.items() if k != 'new'} for t in tracks],
           'vias': [{k: v for k, v in v.items() if k != 'new'} for v in vias],
           'pads': [{k: v for k, v in p.items() if k != 'new'} for p in pads]}, open(out, 'w'))
