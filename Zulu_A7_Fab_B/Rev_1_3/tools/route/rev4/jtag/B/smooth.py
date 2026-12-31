"""smooth.py -- planner B: octilinear clean-up of the router's JTAG branches (cell staircases -> 0/45/90 runs).

    python -B smooth.py <router_plan.json> <composed_plan.json> <out_router_plan.json>

Geometry = place/model.json + the composed plan (every other net's copper exactly as the twin plan leaves it) + the
X3 / U2 keep-out pads of stage1_router_model_ko.json.  Each router chain between fixed nodes (vias, pads, branch
points, track ends that touch other copper) is rebuilt greedily: from each kept point, the farthest later point that
a straight octilinear run or a two-segment octilinear dog-leg reaches with full clearance (0.10 to other nets, 0.20 to
SDRAM-CLK and 0.15 to the USB pair on any layer, 0.40 to the board edge) and without an acute corner.  Vias and chain
end points never move, so the connectivity is unchanged; the gate re-measures everything.
"""
import json
import math
import os
import sys

import numpy as np

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import blib as B  # noqa: E402

JTAG = ('TCK', 'TMS', 'TDI', 'TDO')
CLR, EDGE = 0.10, 0.40
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
EPS = 1e-6


def clr_of(net, layer):
    if net == 'SDRAM-CLK':
        return 0.20
    if net in ('USB_D_P', 'USB_D_N'):
        return 0.15
    return CLR


def key(x, y):
    return (round(x, 4), round(y, 4))


def pseg(px, py, ax, ay, bx, by):
    """vectorised point-to-segment distance (p arrays or scalars, segment arrays or scalars)"""
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    with np.errstate(invalid='ignore', divide='ignore'):
        t = np.where(L2 > 0, ((px - ax) * dx + (py - ay) * dy) / np.where(L2 > 0, L2, 1), 0.0)
    t = np.clip(t, 0, 1)
    return np.hypot(px - (ax + t * dx), py - (ay + t * dy))


def cross(ax, ay, bx, by, cx, cy):
    return (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)


def segseg(a, b, X1, Y1, X2, Y2):
    """distance from segment a-b to each segment (X1,Y1)-(X2,Y2) (arrays)"""
    ax, ay = a
    bx, by = b
    d = np.minimum.reduce([pseg(ax, ay, X1, Y1, X2, Y2), pseg(bx, by, X1, Y1, X2, Y2),
                           pseg(X1, Y1, ax, ay, bx, by), pseg(X2, Y2, ax, ay, bx, by)])
    d1, d2 = cross(ax, ay, bx, by, X1, Y1), cross(ax, ay, bx, by, X2, Y2)
    d3, d4 = cross(X1, Y1, X2, Y2, ax, ay), cross(X1, Y1, X2, Y2, bx, by)
    inter = (d1 * d2 < 0) & (d3 * d4 < 0)
    return np.where(inter, 0.0, d)


class Obst:
    """other-net copper on one layer: segments with a half width (tracks, rect pad edges), circles, rect interiors"""

    def __init__(self):
        self.seg = []     # x1, y1, x2, y2, halfwidth, clearance, net
        self.circ = []    # x, y, r, clearance, net
        self.rect = []    # x0, y0, x1, y1, clearance, net  (interior containment test)

    def freeze(self):
        self.S = np.array([s[:6] for s in self.seg]) if self.seg else np.zeros((0, 6))
        self.Sn = [s[6] for s in self.seg]
        self.C = np.array([c[:4] for c in self.circ]) if self.circ else np.zeros((0, 4))
        self.Cn = [c[4] for c in self.circ]
        self.R = np.array([r[:5] for r in self.rect]) if self.rect else np.zeros((0, 5))
        self.Rn = [r[5] for r in self.rect]


def build(M, net_skip_tracks):
    """per-layer obstacles from model M; tracks whose id() is in net_skip_tracks are left out"""
    obs = {l: Obst() for l in STACK}
    for t in M['tracks']:
        if id(t) in net_skip_tracks:
            continue
        obs[t['layer']].seg.append((t['x1'], t['y1'], t['x2'], t['y2'], t['w'] / 2, clr_of(t['net'], t['layer']),
                                    t['net']))
    for v in M['vias']:
        for l in v['span']:
            obs[l].circ.append((v['x'], v['y'], v['size'] / 2, clr_of(v['net'], l), v['net']))
    for p in M['pads']:
        layers = STACK if (p.get('drill', 0) > 0 or 'Multi-Layer' in p['layers']) else p['layers']
        for l in layers:
            if l not in obs:
                continue
            w, h = p['w'], p['h']
            if p.get('layer_wh') and l in p['layer_wh']:
                w, h = p['layer_wh'][l]
            c = clr_of(p['net'], l)
            if p['shape'] == 'circle':
                obs[l].circ.append((p['x'], p['y'], max(w, h) / 2, c, p['net']))
            else:
                x0, y0, x1, y1 = p['x'] - w / 2, p['y'] - h / 2, p['x'] + w / 2, p['y'] + h / 2
                for e in ((x0, y0, x1, y0), (x1, y0, x1, y1), (x1, y1, x0, y1), (x0, y1, x0, y0)):
                    obs[l].seg.append(e + (0.0, c, p['net']))
                obs[l].rect.append((x0, y0, x1, y1, c, p['net']))
    for o in obs.values():
        o.freeze()
    return obs


def seg_clear(obs, net, layer, w, a, b, W, H):
    hw = w / 2
    for (x, y) in (a, b):
        if min(x - hw, y - hw, W - x - hw, H - y - hw) < EDGE - EPS:
            return False
    o = obs[layer]
    lo_x, hi_x = min(a[0], b[0]) - 0.6, max(a[0], b[0]) + 0.6
    lo_y, hi_y = min(a[1], b[1]) - 0.6, max(a[1], b[1]) + 0.6
    S = o.S
    if len(S):
        m = ~((np.maximum(S[:, 0], S[:, 2]) < lo_x) | (np.minimum(S[:, 0], S[:, 2]) > hi_x) |
              (np.maximum(S[:, 1], S[:, 3]) < lo_y) | (np.minimum(S[:, 1], S[:, 3]) > hi_y))
        idx = np.nonzero(m)[0]
        idx = [i for i in idx if o.Sn[i] != net]
        if idx:
            s = S[idx]
            d = segseg(a, b, s[:, 0], s[:, 1], s[:, 2], s[:, 3]) - s[:, 4] - hw
            if np.any(d < s[:, 5] - EPS):
                return False
    C = o.C
    if len(C):
        m = ~((C[:, 0] < lo_x) | (C[:, 0] > hi_x) | (C[:, 1] < lo_y) | (C[:, 1] > hi_y))
        idx = [i for i in np.nonzero(m)[0] if o.Cn[i] != net]
        if idx:
            c = C[idx]
            d = pseg(c[:, 0], c[:, 1], a[0], a[1], b[0], b[1]) - c[:, 2] - hw
            if np.any(d < c[:, 3] - EPS):
                return False
    Rr = o.R
    if len(Rr):
        for (x, y) in (a, b):
            inside = (Rr[:, 0] <= x) & (x <= Rr[:, 2]) & (Rr[:, 1] <= y) & (y <= Rr[:, 3])
            if any(o.Rn[i] != net for i in np.nonzero(inside)[0]):
                return False
    return True


def octi(a, b):
    """candidate octilinear connections a -> b: [b] if a-b is 0/45/90, else the two dog-legs"""
    dx, dy = b[0] - a[0], b[1] - a[1]
    ax_, ay_ = abs(dx), abs(dy)
    if ax_ < 1e-6 or ay_ < 1e-6 or abs(ax_ - ay_) < 1e-6:
        return [[b]]
    d = min(ax_, ay_)
    sx, sy = math.copysign(1, dx), math.copysign(1, dy)
    m1 = (round(a[0] + sx * d, 4), round(a[1] + sy * d, 4))    # diagonal first
    m2 = (round(b[0] - sx * d, 4), round(b[1] - sy * d, 4))    # orthogonal first
    return [[m1, b], [m2, b]]


def turn_ok(u, v):
    """interior angle >= 90 degrees: the turn from direction u to v is at most 90"""
    if u is None:
        return True
    return u[0] * v[0] + u[1] * v[1] >= -1e-9


def unit(a, b):
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    return ((b[0] - a[0]) / L, (b[1] - a[1]) / L) if L > 0 else None


def smooth_chain(obs, net, layer, w, pts, W, H):
    out = [pts[0]]
    prev = None
    i, n = 0, len(pts) - 1
    while i < n:
        done = False
        for j in range(n, i, -1):
            for cand in octi(pts[i], pts[j]):
                seq = [pts[i]] + cand
                if any(math.hypot(q[0] - p[0], q[1] - p[1]) < 1e-6 for p, q in zip(seq, seq[1:])):
                    continue
                ok, u = True, prev
                for p, q in zip(seq, seq[1:]):
                    v = unit(p, q)
                    if not turn_ok(u, v) or not seg_clear(obs, net, layer, w, p, q, W, H):
                        ok = False
                        break
                    u = v
                if ok:
                    out += cand
                    prev = u
                    i = j
                    done = True
                    break
            if done:
                break
        if not done:                                    # keep the router's own segment
            out.append(pts[i + 1])
            prev = unit(pts[i], pts[i + 1]) or prev
            i += 1
    return out


def chains(rtracks, M, net):
    """maximal router-track paths per layer between fixed nodes"""
    deg = {}
    for t in M['tracks']:
        if t['net'] != net:
            continue
        for k in (key(t['x1'], t['y1']), key(t['x2'], t['y2'])):
            deg[(t['layer'], k)] = deg.get((t['layer'], k), 0) + 1
    fixed = set()
    for v in M['vias']:
        if v['net'] == net:
            for l in v['span']:
                fixed.add((l, key(v['x'], v['y'])))
    for p in M['pads']:
        if p['net'] == net:
            for l in STACK:
                fixed.add((l, key(p['x'], p['y'])))
    # a node inside another same-net track (T-junction) is fixed
    same = [t for t in M['tracks'] if t['net'] == net]

    def on_interior(l, k, own):
        for t in same:
            if t['layer'] != l or t is own:
                continue
            if float(pseg(k[0], k[1], t['x1'], t['y1'], t['x2'], t['y2'])) < 1e-3 and \
                    key(t['x1'], t['y1']) != k and key(t['x2'], t['y2']) != k:
                return True
        return False
    adj = {}
    for t in rtracks:
        a, b = key(t['x1'], t['y1']), key(t['x2'], t['y2'])
        adj.setdefault((t['layer'], a), []).append((t, b))
        adj.setdefault((t['layer'], b), []).append((t, a))

    def is_fixed(l, k, own=None):
        if (l, k) in fixed or deg.get((l, k), 0) != 2 or len(adj.get((l, k), [])) != 2:
            return True
        return any(on_interior(l, k, t) for t, _ in adj[(l, k)])
    used, out = set(), []
    for t in rtracks:
        if id(t) in used:
            continue
        l = t['layer']
        # walk to a fixed end
        a = key(t['x1'], t['y1'])
        cur, came = a, t
        seen = {id(t)}
        while not is_fixed(l, cur):
            nxt = [(tt, o) for tt, o in adj[(l, cur)] if tt is not came]
            if not nxt or id(nxt[0][0]) in seen:
                break
            came, cur = nxt[0][0], nxt[0][1]
            seen.add(id(came))
        # walk forward from that end collecting points
        start = cur
        pts, trs = [start], []
        prev_t = None
        node = start
        first = True
        while True:
            nxt = [(tt, o) for tt, o in adj.get((l, node), []) if tt is not prev_t and id(tt) not in used]
            if not first and is_fixed(l, node):
                break
            if not nxt:
                break
            tt, o = nxt[0]
            used.add(id(tt))
            trs.append(tt)
            pts.append(o)
            prev_t, node = tt, o
            first = False
            if is_fixed(l, node):
                break
        if trs:
            out.append((l, trs[0]['w'], pts, trs))
    return out


def main():
    rp = json.load(open(sys.argv[1]))
    plan = json.load(open(sys.argv[2]))
    outp = sys.argv[3]
    M = B.apply(B.load(B.ROUTER_MODEL), plan)
    K = json.load(open(os.path.join(HERE, 'stage1_router_model_ko.json')))
    M['pads'] = M['pads'] + [p for p in K['pads'] if p['ref'] == 'KO' and
                             not any(q['ref'] == 'KO' and q['pad'] == p['pad'] for q in M['pads'])]
    W, H = M['board']['w'], M['board']['h']
    rkeys = {(t['net'], t['layer'], key(t['x1'], t['y1']), key(t['x2'], t['y2'])) for t in rp['tracks']}
    new_tracks = []
    for net in JTAG:
        rtr = [t for t in M['tracks'] if t['net'] == net and
               ((net, t['layer'], key(t['x1'], t['y1']), key(t['x2'], t['y2'])) in rkeys or
                (net, t['layer'], key(t['x2'], t['y2']), key(t['x1'], t['y1'])) in rkeys)]
        obs = build(M, set())
        ch = chains(rtr, M, net)
        before, after = len(rtr), 0
        repl = []
        for l, w, pts, trs in ch:
            sp = smooth_chain(obs, net, l, w, pts, W, H)
            for p, q in zip(sp, sp[1:]):
                repl.append({'net': net, 'layer': l, 'w': w, 'x1': p[0], 'y1': p[1], 'x2': q[0], 'y2': q[1]})
            after += len(sp) - 1
        covered = {id(t) for _, _, _, trs in ch for t in trs}
        left = [t for t in rtr if id(t) not in covered]
        Lb = sum(math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) for t in rtr)
        La = sum(math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) for t in repl + left)
        print('%s: router tracks %d -> %d (%d chains, %d untouched), %.2f -> %.2f mm' % (
            net, before, after + len(left), len(ch), len(left), Lb, La), flush=True)
        # update M so later nets see this net's new copper
        rid = {id(t) for t in rtr}
        M['tracks'] = [t for t in M['tracks'] if id(t) not in rid] + repl + left
        new_tracks += [{k: t[k] for k in ('net', 'layer', 'w', 'x1', 'y1', 'x2', 'y2')} for t in repl + left]
    json.dump({'tracks': new_tracks, 'vias': rp['vias'], 'remove': rp.get('remove', [])}, open(outp, 'w', newline='\n'),
              indent=0)
    print('wrote', outp, len(new_tracks), 'tracks', len(rp['vias']), 'via objs')


if __name__ == '__main__':
    main()
