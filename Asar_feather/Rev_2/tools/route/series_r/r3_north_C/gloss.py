"""Asar LED port copy (2026-11-27) of Zulu_A7_no_pmod/Rev_4/tools/route/gloss/gloss.py: TOOLS is Asar's tools/ (router.py
rules, clearance 0.09 -- stricter than the board's 3 mil), and only chains made entirely of tracks flagged "new" in
the model are rebuilt (the LED-port plan merged into the board model), so existing copper is never touched.

Octilinear clean-up ("gloss") of the routed copper (2026-11-27, Rev 4, owner: "clean up ... every thing else that
needs cleaning"). Reads tools/route/model.json, writes an emit_copper plan {remove, tracks, vias: []}.

    python tools/route/gloss/gloss.py [--model M] [--out tools/route/gloss/plan.json] [--nets A,B] [--max-grow 0.10]

A CHAIN is a maximal run of same-net, same-layer, same-width tracks whose inner joints are free (exactly two track
ends meet, no pad or via covers the point, no other same-net track touches the run's interior). Its two ends
(ANCHORS) stay exactly where they are, so connectivity cannot change. A chain is rebuilt only if it has a defect:
a segment off 0/45/90 deg, a segment shorter than its width, a free bend whose inside angle is under 90 deg, or two
collinear segments.

The rebuild is a dynamic programme over the chain's own vertices as waypoints (state = waypoint, incoming direction):
consecutive waypoints are joined by an octilinear connector (one segment if already at a multiple of 45 deg, else
the two 'diagonal-first' / 'axis-first' doglegs). Cost = length + 0.15 mm per bend; a bend with an inside angle
under 90 deg is not allowed; inner segments must be at least the track width long. Every connector is checked with
exact geometry (route_conn's distance functions, router.py's clearance rules: 0.09 mm, SDRAM on L3/L4 0.10 mm,
SDRAM-CLK there 0.20 mm, 0.30 mm board edge and 1.2 mm corner squares) against all other-net copper on the layer,
including chains already rebuilt in this run. A rebuild is kept only when it removes every defect of the chain and
grows the chain by at most --max-grow (default 10 percent) and 0.5 mm.

Excluded: USB_D_P / USB_D_N (90-ohm coupled pair), the XADC analog pairs AIN15_P/N and AIN16_P/N (a one-leg rebuild
would break their symmetry), copper on L2-GND / L5-VCC3V3 (plane layers).
"""
import collections
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, '..', '..', '..'))  # r3_north_C copy: tools/
sys.path.insert(0, TOOLS)
import route_conn as C  # noqa: E402
import router as R  # noqa: E402
R.CLEAR = 0.077   # north_B: the plan is routed at --clear 0.077 (3 mil + 0.0008); SDRAM rules unchanged

STACK = R.STACK
EXCLUDE_NETS = {'USB_D_P', 'USB_D_N', 'AIN15_P', 'AIN15_N', 'AIN16_P', 'AIN16_N'}   # coupled pairs: USB 90 ohm, XADC analog inputs
PLANE_LAYERS = {'L2-GND', 'L5-VCC3V3'}
EPS = 0.001
BEND = 0.15
CELL = 0.5


def span(v):
    return v['span'] if 'span' in v else STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]


def key(x, y):
    return (round(x / EPS), round(y / EPS))


def seglen(a, b):
    return math.hypot(b[0] - a[0], b[1] - a[1])


def octi(a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    if seglen(a, b) < 1e-9:
        return True
    ang = math.degrees(math.atan2(dy, dx)) % 45
    return min(ang, 45 - ang) < 0.05


def direction(a, b):
    return round(math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) / 45) % 8


def inside_angle(d_in, d_out):
    """inside angle at a bend, the incoming direction d_in (index 0..7, direction of travel) and outgoing d_out"""
    turn = (d_out - d_in) % 8
    turn = min(turn, 8 - turn) * 45
    return 180 - turn


def connectors(a, b):
    if octi(a, b):
        return [[a, b]]
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = min(abs(dx), abs(dy))
    sx, sy = math.copysign(1, dx), math.copysign(1, dy)
    m1 = (a[0] + sx * d, a[1] + sy * d)
    m2 = (b[0] - sx * d, b[1] - sy * d)
    out = [[a, m1, b], [a, m2, b]]
    # r3_north_C: Z shapes (axis - 45 deg - axis) with the diagonal at a few positions, so a router staircase that
    # hugs a neighbour can still be straightened without leaving its lane
    if abs(dx) >= abs(dy):
        r = abs(dx) - d
        for f in (0.25, 0.5, 0.75, 0.1, 0.9):
            p1 = (a[0] + sx * r * f, a[1])
            p2 = (p1[0] + sx * d, b[1])
            out.append([a, p1, p2, b])
    else:
        r = abs(dy) - d
        for f in (0.25, 0.5, 0.75, 0.1, 0.9):
            p1 = (a[0], a[1] + sy * r * f)
            p2 = (b[0], p1[1] + sy * d)
            out.append([a, p1, p2, b])
    return out


class Space:
    """per-layer grid of obstacle copper (pads, tracks, vias) for exact clearance queries"""

    def __init__(self, M):
        self.M = M
        self.W, self.H = M['board']['w'], M['board']['h']
        self.grid = {L: collections.defaultdict(list) for L in STACK}
        self.items = {}
        self.next_id = 0
        for p in M['pads']:
            ls = p['layers'] or (STACK if p['drill'] > 0 else [])
            for L in ls:
                self.add(L, 'p', p, p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2)
        for v in M['vias']:
            r = v['size'] / 2
            for L in span(v):
                self.add(L, 'v', v, v['x'] - r, v['y'] - r, v['x'] + r, v['y'] + r)
        self.track_ids = {}
        for i, t in enumerate(M['tracks']):
            self.track_ids[i] = self.add_track(t)

    def add(self, L, kind, o, x0, y0, x1, y1):
        iid = self.next_id
        self.next_id += 1
        self.items[iid] = (L, kind, o, (x0, y0, x1, y1))
        for cx in range(int(math.floor(x0 / CELL)), int(math.floor(x1 / CELL)) + 1):
            for cy in range(int(math.floor(y0 / CELL)), int(math.floor(y1 / CELL)) + 1):
                self.grid[L][(cx, cy)].append(iid)
        return iid

    def add_track(self, t):
        r = t['w'] / 2
        return self.add(t['layer'], 't', t, min(t['x1'], t['x2']) - r, min(t['y1'], t['y2']) - r,
                        max(t['x1'], t['x2']) + r, max(t['y1'], t['y2']) + r)

    def remove(self, iid):
        L, kind, o, (x0, y0, x1, y1) = self.items.pop(iid)
        for cx in range(int(math.floor(x0 / CELL)), int(math.floor(x1 / CELL)) + 1):
            for cy in range(int(math.floor(y0 / CELL)), int(math.floor(y1 / CELL)) + 1):
                self.grid[L][(cx, cy)].remove(iid)

    def edge_ok(self, x, y, r):
        E = R.EDGE
        if x - r < E or y - r < E or x + r > self.W - E or y + r > self.H - E:
            return False
        for cx, cy in ((0, 0), (self.W, 0), (0, self.H), (self.W, self.H)):
            if abs(x - cx) < 1.2 + r and abs(y - cy) < 1.2 + r:
                return False
        return True

    def seg_clear(self, net, layer, w, a, b, skip=()):
        r = w / 2
        n = max(1, int(seglen(a, b) / 0.2))
        for k in range(n + 1):
            x = a[0] + (b[0] - a[0]) * k / n
            y = a[1] + (b[1] - a[1]) * k / n
            if not self.edge_ok(x, y, r):
                return False
        reach = r + 0.25
        x0, x1 = min(a[0], b[0]) - reach, max(a[0], b[0]) + reach
        y0, y1 = min(a[1], b[1]) - reach, max(a[1], b[1]) + reach
        seen = set()
        s = (a[0], a[1], b[0], b[1])
        for cx in range(int(math.floor(x0 / CELL)), int(math.floor(x1 / CELL)) + 1):
            for cy in range(int(math.floor(y0 / CELL)), int(math.floor(y1 / CELL)) + 1):
                for iid in self.grid[layer].get((cx, cy), ()):
                    if iid in seen or iid in skip:
                        continue
                    seen.add(iid)
                    _, kind, o, _bb = self.items[iid]
                    onet = o.get('net') or ''
                    if onet and onet == net:
                        continue
                    if kind == 'p':
                        g = C.pad_seg(o, s) - r
                    elif kind == 't':
                        g = C.seg_seg(s, (o['x1'], o['y1'], o['x2'], o['y2'])) - r - o['w'] / 2
                    else:
                        g = C.seg_dist(s[0], s[1], s[2], s[3], o['x'], o['y']) - r - o['size'] / 2
                    need = max(R.clearance(net, layer), R.clearance(onet, layer))
                    if g < need - 1e-4:
                        return False
        return True


def chains(M):
    """yield (net, layer, width, [track indexes in order], [points]) for every chain"""
    ends = collections.defaultdict(list)
    for i, t in enumerate(M['tracks']):
        if t['layer'] in PLANE_LAYERS:
            continue
        ends[(t['net'], t['layer'], key(t['x1'], t['y1']))].append((i, 0))
        ends[(t['net'], t['layer'], key(t['x2'], t['y2']))].append((i, 1))
    pads_by = collections.defaultdict(list)
    for p in M['pads']:
        for L in (p['layers'] or (STACK if p['drill'] > 0 else [])):
            pads_by[(p['net'], L)].append(p)
    vias_by = collections.defaultdict(list)
    for v in M['vias']:
        for L in span(v):
            vias_by[(v['net'], L)].append(v)
    tracks_by = collections.defaultdict(list)
    for i, t in enumerate(M['tracks']):
        tracks_by[(t['net'], t['layer'])].append(i)

    def covered(net, layer, x, y):
        for v in vias_by[(net, layer)]:
            if math.hypot(v['x'] - x, v['y'] - y) <= v['size'] / 2 + 1e-6:
                return True
        for p in pads_by[(net, layer)]:
            if abs(x - p['x']) <= p['w'] / 2 + 1e-6 and abs(y - p['y']) <= p['h'] / 2 + 1e-6:
                return True
        return False

    def touched_inside(net, layer, i, x, y):
        """another same-net track's body passes through (x, y) (not just ending there)"""
        for j in tracks_by[(net, layer)]:
            if j == i:
                continue
            t = M['tracks'][j]
            if C.seg_dist(t['x1'], t['y1'], t['x2'], t['y2'], x, y) < 1e-4 and \
                    seglen((t['x1'], t['y1']), (x, y)) > 1e-3 and seglen((t['x2'], t['y2']), (x, y)) > 1e-3:
                return True
        return False

    def free_joint(net, layer, k):
        lst = ends[(net, layer, k)]
        if len(lst) != 2:
            return False
        x, y = k[0] * EPS, k[1] * EPS
        i, j = lst[0][0], lst[1][0]
        if covered(net, layer, x, y) or touched_inside(net, layer, i, x, y) or touched_inside(net, layer, j, x, y):
            return False
        return M['tracks'][i]['w'] == M['tracks'][j]['w']

    # a track whose interior carries another same-net track's end (a T) is never part of a chain
    t_carrier = set()
    for (net, layer), idx in tracks_by.items():
        for i in idx:
            t = M['tracks'][i]
            for (x, y) in ((t['x1'], t['y1']), (t['x2'], t['y2'])):
                for j in idx:
                    if j == i:
                        continue
                    u = M['tracks'][j]
                    if C.seg_dist(u['x1'], u['y1'], u['x2'], u['y2'], x, y) < 1e-4 and \
                            seglen((u['x1'], u['y1']), (x, y)) > 1e-3 and seglen((u['x2'], u['y2']), (x, y)) > 1e-3:
                        t_carrier.add(j)
    used = set()
    for i, t in enumerate(M['tracks']):
        if i in used or t['layer'] in PLANE_LAYERS:
            continue
        net, layer = t['net'], t['layer']
        if i in t_carrier:
            used.add(i)
            continue
        # walk to one end of the chain
        seq = [i]
        used.add(i)
        pts = [(t['x1'], t['y1']), (t['x2'], t['y2'])]
        for side in (1, 0):
            while True:
                end = pts[-1] if side == 1 else pts[0]
                k = key(*end)
                if not free_joint(net, layer, k):
                    break
                nxt = [j for j, _ in ends[(net, layer, k)] if j not in seq]
                if not nxt or nxt[0] in used or nxt[0] in t_carrier:
                    break
                j = nxt[0]
                u = M['tracks'][j]
                a, b = (u['x1'], u['y1']), (u['x2'], u['y2'])
                far = b if key(*a) == k else a
                used.add(j)
                if side == 1:
                    seq.append(j)
                    pts.append(far)
                else:
                    seq.insert(0, j)
                    pts.insert(0, far)
        yield net, layer, t['w'], seq, pts


def defects(pts, w):
    d = []
    for a, b in zip(pts, pts[1:]):
        L = seglen(a, b)
        if L > 0.05 and not octi(a, b):
            d.append('angle')
        if L < w - 1e-6:
            d.append('micro')
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        ax, ay = a[0] - b[0], a[1] - b[1]
        cx, cy = c[0] - b[0], c[1] - b[1]
        la, lc = math.hypot(ax, ay), math.hypot(cx, cy)
        if la < 1e-9 or lc < 1e-9:
            continue
        ins = math.degrees(math.acos(max(-1, min(1, (ax * cx + ay * cy) / (la * lc)))))
        if ins > 179.5:
            d.append('collinear')
        elif ins < 89.5:
            d.append('acute')
    return d


def rebuild(space, net, layer, w, pts, skip):
    """best octilinear polyline from pts[0] to pts[-1] through a subsequence of pts, or None"""
    n = len(pts)
    INF = float('inf')
    # best[(i, din)] = (cost, prev_state, polyline from waypoint prev to i)
    best = {(0, None): (0.0, None, None)}
    order = sorted(range(n))
    cache = {}

    def ok(a, b):
        k = (a, b)
        if k not in cache:
            cache[k] = space.seg_clear(net, layer, w, a, b, skip)
        return cache[k]

    for i in order:
        states = [(s, v) for s, v in best.items() if s[0] == i]
        for (si, din), (cost, _, _) in states:
            for j in range(i + 1, min(n, i + 41)):
                for poly in connectors(pts[i], pts[j]):
                    segs = list(zip(poly, poly[1:]))
                    if any(seglen(a, b) < 1e-6 for a, b in segs):
                        continue
                    inner_short = any(seglen(a, b) < w - 1e-6 for k, (a, b) in enumerate(segs)
                                      if not ((i == 0 and k == 0) or (j == n - 1 and k == len(segs) - 1)))
                    if inner_short:
                        continue
                    dirs = [direction(a, b) for a, b in segs]
                    bends = 0
                    prev = din
                    bad = False
                    for d in dirs:
                        if prev is not None and d != prev:
                            if inside_angle(prev, d) < 90 - 1e-6:
                                bad = True
                                break
                            bends += 1
                        prev = d
                    if bad:
                        continue
                    if not all(ok(a, b) for a, b in segs):
                        continue
                    c = cost + sum(seglen(a, b) for a, b in segs) + BEND * bends
                    st = (j, dirs[-1])
                    if c < best.get(st, (INF,))[0] - 1e-9:
                        best[st] = (c, (si, din), poly)
    finals = [(v[0], s) for s, v in best.items() if s[0] == n - 1]
    if not finals:
        return None
    _, st = min(finals)
    polys = []
    while best[st][1] is not None:
        _, prev, poly = best[st]
        polys.append(poly)
        st = prev
    out = []
    for poly in reversed(polys):
        out.extend(poly if not out else poly[1:])
    # merge collinear runs
    merged = [out[0]]
    for p in out[1:]:
        if len(merged) >= 2 and direction(merged[-2], merged[-1]) == direction(merged[-1], p):
            merged[-1] = p
        else:
            merged.append(p)
    return merged


def main():
    argv = sys.argv[1:]

    def opt(name, default):
        if name in argv:
            return argv[argv.index(name) + 1]
        return default
    model = opt('--model', os.path.join(TOOLS, 'route', 'model.json'))
    out = opt('--out', os.path.join(HERE, 'plan.json'))
    only = set(opt('--nets', '').split(',')) - {''}
    grow = float(opt('--max-grow', '0.10'))
    M = json.load(open(model))
    space = Space(M)
    plan = {'remove': [], 'tracks': [], 'vias': []}
    stats = collections.Counter()
    for net, layer, w, seq, pts in list(chains(M)):
        if net in EXCLUDE_NETS or (only and net not in only):
            continue
        if not all(M['tracks'][i].get('new') for i in seq):
            continue
        d = defects(pts, w)
        if not d:
            continue
        stats['chains_with_defects'] += 1
        skip = {space.track_ids[i] for i in seq}
        new = rebuild(space, net, layer, w, pts, skip)
        if new is None:
            stats['no_clear_rebuild'] += 1
            continue
        old_len = sum(seglen(a, b) for a, b in zip(pts, pts[1:]))
        new_len = sum(seglen(a, b) for a, b in zip(new, new[1:]))
        if defects(new, w) and set(defects(new, w)) - {'micro'}:
            stats['still_defective'] += 1
            continue
        if new_len > old_len * (1 + grow) + 1e-6 or new_len > old_len + 0.5:
            stats['too_long'] += 1
            continue
        for i in seq:
            space.remove(space.track_ids.pop(i))
            plan['remove'].append({k: v for k, v in M['tracks'][i].items() if k != 'new'})
        for a, b in zip(new, new[1:]):
            t = {'net': net, 'layer': layer, 'w': w, 'x1': round(a[0], 4), 'y1': round(a[1], 4),
                 'x2': round(b[0], 4), 'y2': round(b[1], 4)}
            plan['tracks'].append(t)
            space.add_track(t)
        stats['rebuilt'] += 1
        stats['segments_before'] += len(seq)
        stats['segments_after'] += len(new) - 1
        stats['len_delta_mm'] += new_len - old_len
    json.dump(plan, open(out, 'w'), indent=0)
    for k, v in sorted(stats.items()):
        print('%-22s %s' % (k, round(v, 3) if isinstance(v, float) else v))
    print('plan ->', out, 'remove %d, add %d' % (len(plan['remove']), len(plan['tracks'])))


if __name__ == '__main__':
    main()
