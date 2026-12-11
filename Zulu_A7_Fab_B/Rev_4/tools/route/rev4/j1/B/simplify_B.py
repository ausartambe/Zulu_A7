"""octilinear clean-up of router chains with exact clearance checks.
python -B simplify_B.py <cfg.json> <routes.json> <out.json> [aim]
A chain = consecutive new same-net same-layer router tracks through degree-2 nodes that are not on a via, a pad or
other copper of the net.  Greedy farthest reach: a shortcut is one straight 0/45/90 segment or two segments (diagonal
then straight, or straight then diagonal), kept only if every segment stays >= aim (0.10) from all other-net copper on
its layer (J1 pads as their model squares), >= 0.40 + w/2 from the board edge, and no corner of the result is
under 90 degrees (chain ends included, against the net's other tracks there)."""
import json, math, sys
from collections import defaultdict
sys.dont_write_bytecode = True
import blib as BL
sys.path.insert(0, BL.TOOLS + '/route/rev2/judge')
sys.path.insert(0, BL.TOOLS)
import judge as J
import route_conn as C

cfg = json.load(open(sys.argv[1]))
R = json.load(open(sys.argv[2]))
out_p = sys.argv[3]
aim = float(sys.argv[4]) if len(sys.argv) > 4 else 0.10
STEP = 0.05
M = BL.load(BL.BDIR + '/' + cfg['place'] + '/model.json')
tup = lambda L: [(a[0], a[1], tuple(a[2]), tuple(a[3])) for a in L]
rt, rv = BL.rip_set(M, extra_t=tup(cfg.get('extra_rip_t', [])), extra_v=[tuple(v) for v in cfg.get('extra_rip_v', [])],
                    skip_t=tup(cfg.get('skip_rip_t', [])), skip_v=[tuple(v) for v in cfg.get('skip_rip_v', [])])
M = BL.without(M, rt, rv)
man = R['manual']
fixed_t = M['tracks'] + man['tracks']
vias = M['vias'] + [dict(v, span=BL.span(v)) for v in man['vias']] + [dict(v, span=BL.span(v)) for v in R['vias']]
BW, BH = M['board']['w'], M['board']['h']
K = lambda x, y: (round(x, 4), round(y, 4))


def grid_index(objs):
    g = defaultdict(list)
    for k, o in objs:
        b = J.bbox(k, o)
        for gx in range(int(math.floor(b[0])), int(math.floor(b[2])) + 1):
            for gy in range(int(math.floor(b[1])), int(math.floor(b[3])) + 1):
                g[(gx, gy)].append((k, o))
    return g


def obstacles(net, layer, new_t):
    o = []
    for p in M['pads']:
        if (p['net'] or '') != net and layer in J.pad_layers(p):
            o.append(('p', p))
    for t in fixed_t + new_t:
        if t['net'] != net and t['layer'] == layer:
            o.append(('t', t))
    for v in vias:
        if v['net'] != net and layer in v['span']:
            o.append(('v', v))
    return grid_index(o)


def seg_ok(seg, G):
    w = seg['w'] / 2
    for x, y in ((seg['x1'], seg['y1']), (seg['x2'], seg['y2'])):
        if min(x, y, BW - x, BH - y) < 0.40 + w - 1e-6:
            return False
    bx = J.bbox('t', seg)
    seen = set()
    for gx in range(int(math.floor(bx[0] - aim)), int(math.floor(bx[2] + aim)) + 1):
        for gy in range(int(math.floor(bx[1] - aim)), int(math.floor(bx[3] + aim)) + 1):
            for k, o in G.get((gx, gy), ()):
                if id(o) in seen:
                    continue
                seen.add(id(o))
                b = J.bbox(k, o)
                if b[0] > bx[2] + aim or bx[0] > b[2] + aim or b[1] > bx[3] + aim or bx[1] > b[3] + aim:
                    continue
                if J.gap('t', seg, k, o) < aim - 1e-6:
                    return False
    return True


def octi(a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    if abs(dx) < 1e-9 or abs(dy) < 1e-9 or abs(abs(dx) - abs(dy)) < 1e-9:
        return [[a, b]]
    d = min(abs(dx), abs(dy))
    sx, sy = math.copysign(1, dx), math.copysign(1, dy)
    m1 = K(a[0] + sx * d, a[1] + sy * d)           # diagonal first
    m2 = K(b[0] - sx * d, b[1] - sy * d)           # straight first
    return [[a, m1, b], [a, m2, b]]


def angle_ok(p, q, r):
    """interior angle at q of p-q-r >= 90 deg"""
    v1 = (p[0] - q[0], p[1] - q[1])
    v2 = (r[0] - q[0], r[1] - q[1])
    n1, n2 = math.hypot(*v1), math.hypot(*v2)
    if n1 < 1e-9 or n2 < 1e-9:
        return True
    return (v1[0] * v2[0] + v1[1] * v2[1]) / (n1 * n2) <= 1e-6


new_tracks = []
stats = []
groups = defaultdict(list)
for t in R['tracks']:
    groups[(t['net'], t['layer'])].append(t)
for (net, layer), ts in sorted(groups.items()):
    others_new = [t for t in R['tracks'] if t['net'] != net] + new_tracks
    G = obstacles(net, layer, [t for t in R['tracks'] if t['net'] != net and t not in new_tracks] + new_tracks)
    deg = defaultdict(int)
    adj = defaultdict(list)
    for i, t in enumerate(ts):
        a, b = K(t['x1'], t['y1']), K(t['x2'], t['y2'])
        deg[a] += 1
        deg[b] += 1
        adj[a].append((i, b))
        adj[b].append((i, a))
    term = set(n for n in deg if deg[n] != 2)
    own_fixed = [t for t in fixed_t if t['net'] == net and t['layer'] == layer]
    for n in deg:
        x, y = n
        if any(v['net'] == net and layer in v['span'] and math.hypot(v['x'] - x, v['y'] - y) <= v['size'] / 2 + 1e-6 for v in vias):
            term.add(n)
        if deg[n] != 2 and any(p['net'] == net and layer in J.pad_layers(p) and C.pad_point(p, x, y) <= 1e-6 for p in M['pads']):
            term.add(n)
        if any(C.seg_dist(t['x1'], t['y1'], t['x2'], t['y2'], x, y) <= t['w'] / 2 + 1e-6 for t in own_fixed):
            term.add(n)
    used = set()
    chains = []
    for s in sorted(term) + sorted(deg):
        for i, nb in adj[s]:
            if i in used:
                continue
            pts, cur = [s], nb
            used.add(i)
            pts.append(cur)
            while cur not in term and deg[cur] == 2:
                nxt = [(j, n2) for j, n2 in adj[cur] if j not in used]
                if not nxt:
                    break
                j, cur = nxt[0]
                used.add(j)
                pts.append(cur)
            chains.append(pts)
    w = ts[0]['w']
    nb_ = len(ts)
    outl = []

    def ends_angle_ok(pt, nxt):
        """corner at a chain end pt against the net's other tracks ending there"""
        for t in own_fixed + outl:
            for e, o in (((t['x1'], t['y1']), (t['x2'], t['y2'])), ((t['x2'], t['y2']), (t['x1'], t['y1']))):
                if math.hypot(e[0] - pt[0], e[1] - pt[1]) < 1e-6:
                    if not angle_ok(o, pt, nxt):
                        return False
        return True

    for pts0 in chains:
        pts = [pts0[0]]                                 # densify: a point every STEP along the chain
        for a, b in zip(pts0, pts0[1:]):
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            n = max(1, int(L / STEP))
            for k in range(1, n + 1):
                pts.append(K(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) if k < n else b)
        own_pads = [p for p in M['pads'] if p['net'] == net and layer in J.pad_layers(p)]

        def inside(pt, p):
            return C.pad_point(p, pt[0], pt[1]) <= 1e-6

        def to_centre(pts, rev):
            """chain end inside a same-net pad: cut at the first entry, then an octilinear dog-leg to the pad centre"""
            q = pts[::-1] if rev else pts
            for p in own_pads:
                if inside(q[-1], p):
                    k = next(i for i in range(len(q)) if all(inside(q[m], p) for m in range(i, len(q))))
                    if k == 0:
                        return pts
                    c = (p['x'], p['y'])
                    head = q[:k + 1]
                    for path in octi(head[-1], c):
                        cand = head + path[1:]
                        if all(angle_ok(cand[m - 1], cand[m], cand[m + 1]) for m in range(max(1, len(head) - 1), len(cand) - 1)):
                            q = cand
                            break
                    return q[::-1] if rev else q
            return pts
        pts = to_centre(to_centre(pts, False), True)
        res = [pts[0]]
        i = 0
        while i < len(pts) - 1:
            done = False
            for j in range(len(pts) - 1, i, -1):
                for path in octi(pts[i], pts[j]):
                    segs = [{'net': net, 'layer': layer, 'w': w, 'x1': p[0], 'y1': p[1], 'x2': q[0], 'y2': q[1]}
                            for p, q in zip(path, path[1:])]
                    if j > i + 1 and not all(seg_ok(s, G) for s in segs):
                        continue
                    cand = res + path[1:]
                    if any(not angle_ok(cand[k - 1], cand[k], cand[k + 1]) for k in range(max(1, len(res) - 1), len(cand) - 1)):
                        if j > i + 1:
                            continue
                    res = cand
                    i = j
                    done = True
                    break
                if done:
                    break
        # merge collinear
        c = [res[0]]
        for q in range(1, len(res) - 1):
            (ax, ay), (bx, by), (cx, cy) = c[-1], res[q], res[q + 1]
            if abs((bx - ax) * (cy - by) - (by - ay) * (cx - bx)) > 1e-9:
                c.append(res[q])
        c.append(res[-1])
        for p, q in zip(c, c[1:]):
            if math.hypot(q[0] - p[0], q[1] - p[1]) > 1e-9:
                outl.append({'net': net, 'layer': layer, 'w': w, 'x1': p[0], 'y1': p[1], 'x2': q[0], 'y2': q[1]})
    new_tracks += outl
    stats.append('%s %s %d -> %d' % (net, layer, nb_, len(outl)))
R2 = dict(R)
R2['tracks'] = new_tracks
R2['log'] = R.get('log', []) + ['simplified (aim %.2f): ' % aim + '; '.join(stats)]
json.dump(R2, open(out_p, 'w', newline='\n'), indent=0)
print('\n'.join(stats))
print('tracks %d -> %d' % (len(R['tracks']), len(new_tracks)))
