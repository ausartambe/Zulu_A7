"""octi_round.py -- octilinear round 2026-12-11 (Fab B Rev 4 JTAG row, plan C after the fix round).  A verifier found 45
of the fix-round plan's 99 added tracks off 0 / 45 / 90 deg (19 by more than 10 deg), against the stated octilinear rule.
This tool re-draws every chain of added tracks that holds an off-45 track as an octilinear path between the same two
terminals and writes the new plan.  Vias, removals and placement are untouched.  Read-only on the project except
final/final_plan.json and final/octi_round.json.

    python -B tools/route/rev4/jtag/final/octi_round.py

  in   final/final_plan_v2.json (the fix-round plan, md5 6a7741f2, byte copy of the old final_plan.json),
       final/base_moved.json (273f5f2c), the PcbDoc's X3 keep-outs (jtaglib.x3_keepouts, read-only olefile)
  out  final/final_plan.json (LF, indent 1), final/octi_round.json (per chain: old / new points, terminals, lengths,
       minimum gap to other nets, problems; the VU probe)

  chains      the plan's added tracks are cut into chains per net / layer between terminals: a node where the number of
              same-net same-layer tracks (added + kept) is not 2, a via of the net on that layer, or a node on another
              same-net track's interior (T).  A chain with at least one off-45 track (> 0.01 deg, fix_checks' test) is
              re-drawn whole, between the same two terminals; every other chain is kept byte for byte.
  terminals   a terminal that only the chain's own track reaches and that lies inside a pad of the net is a REGION
              terminal: the new path may end anywhere inside that pad's copper on that layer (JP Bottom = the 1.30
              land), shrunk by w/2, so the track's end cap stays inside the pad.  Every other terminal is a FIXED point
              (via centre, junction) and the new path must leave it at >= 90 deg to every same-net track that meets it.
  router      A* on a 0.025 mm grid anchored at a fixed terminal, 8 directions, turns of 45 deg (cost +0.10 mm) or 90 deg
              (+0.30 mm) only, every straight run >= 0.10 mm (the state carries the run length), corridor 1.5 mm around
              the old chain, a cell is free when its exact distance to every object on the layer minus that object's
              clearance is >= w/2 + 0.004: other nets 0.10 (the aim; SDRAM rules on L3 / L4: 0.10, SDRAM-CLK 0.20), X3
              keep-outs 0.10, same-net objects not at a terminal 0.03 (no new same-net contact); JP pads at 1.524 on
              every layer like the gate; board edge >= 0.40 + w/2 (corners blocked like the gate); non-JTAG nets stay
              inside the row area (x <= 17.5, y >= 15.0, indep_jtag's census box); a run within 0.50 mm (edge to
              edge) of the HS USB pair USB_D_P / USB_D_N on its layer costs 3x per mm (soft keep-away, not a rule).
  exact check every new track against every object on its layer with judge.gap: other nets >= 0.10 (SDRAM rules), X3
              keep-outs >= 0.10, same-net non-terminal objects not touched, edge >= 0.40, row area; no bend under 90
              deg, no run under 0.10 mm, every direction exactly 0 / 45 / 90 deg in the 4-decimal coordinates written.
              Any problem: nothing is written, exit 1.
  VU (kept)   the fix-round VU branch (G3) leaves the released VU trunk (8.775, 13.7)-(9.325, 18.3), which is tilted
              6.8 deg off vertical, at Q (9.2975, 18.07) along the trunk's exact perpendicular (a 0.2316 mm stub, 6.818
              deg off 45).  No octilinear branch can join that released copper at >= 90 deg on both sides: on the trunk
              interior the best octilinear branch (180 deg) meets it at 83.2 / 96.8 deg; at the trunk end (9.325, 18.3)
              the released continuation to U7-3 leaves at 63.4 deg, and no octilinear direction is >= 90 deg from both
              263.2 and 63.4; at the next bend (9.5, 18.65) the same holds for 243.4 / 67.4; a 135 deg exit from the trunk
              end hits the released GND through via (8.575, 18.65) (gap measured below).  Re-drawing the trunk changes
              released VU copper outside the row area (the census criterion that ranked C over B).  The chain is kept;
              the probe numbers are written to octi_round.json.
"""
import heapq
import json
import math
import os
import sys
from collections import defaultdict

import numpy as np

sys.dont_write_bytecode = True
JT = 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Zulu_A7_Fab_B/Rev_4/tools/route/rev4/jtag'
sys.path.insert(0, JT + '/harness')
import jtaglib as L  # noqa: E402
sys.path.insert(1, L.TOOLS)
import judge as J  # noqa: E402
import route_conn as C  # noqa: E402
import compose_plan as CP  # noqa: E402

G = 0.025
AIM = 0.10
EDGE = 0.40
BW, BH = 69.85, 25.4
CORNER = 1.2
MARG = 0.004
LMIN = 0.10
P45, P90 = 0.10, 0.30
CORR = 1.5
AVOID = ('USB_D_P', 'USB_D_N')   # soft keep-away: the HS USB pair
AVOID_D = 0.50                   # edge-to-edge distance below which a step costs more
AVOID_K = 2.0                    # extra cost per mm of run inside that band (x3 in all)
SAME = 0.03
INNER = ('L3-SIG', 'L4-SIG')
JTAG = ('TCK', 'TMS', 'TDI', 'TDO')
ROW = (17.5, 15.0)
DIRS = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]
SQ2 = math.sqrt(2.0)
STEP = [G if d[0] == 0 or d[1] == 0 else G * SQ2 for d in DIRS]
NEED = [int(math.ceil(LMIN / s - 1e-9)) for s in STEP]          # 4 orth, 3 diag
RCAP = max(NEED)
VU_TRUNK_END = (9.325, 18.3)
VU_Q = (9.2975, 18.07)
VU_BEND2 = (9.5, 18.65)
VU_STUB = ('VU', 'Bottom Layer', 0.4, 9.2975, 18.07, 9.0675, 18.0975)
HERE = os.path.dirname(os.path.abspath(__file__))
PLAN_IN = os.path.join(HERE, 'final_plan_v2.json')
PLAN_IN_MD5 = '6a7741f20fd449a5670586b28accd66c'
BASE = os.path.join(HERE, 'base_moved.json')
BASE_MD5 = '273f5f2c0312ccc36f14b3bfea72df2a'
PLAN_OUT = os.path.join(HERE, 'final_plan.json')
REPORT = os.path.join(HERE, 'octi_round.json')
SDRAM = set(['D%d' % i for i in range(16)] + ['A%d' % i for i in range(13)] +
            ['BS0', 'BS1', 'CAS#', 'RAS#', 'WE#', 'CKE', 'LDQM', 'UDQM', 'SDRAM-CS#', 'SDRAM-CLK'])


def key(x, y):
    return (round(x, 4), round(y, 4))


def off45(t):
    a = math.degrees(math.atan2(t['y2'] - t['y1'], t['x2'] - t['x1'])) % 360.0
    return abs(((a + 22.5) % 45.0) - 22.5)


def dang(dx, dy):
    return math.degrees(math.atan2(dy, dx)) % 360.0


def adiff(a, b):
    d = abs(a - b) % 360.0
    return min(d, 360.0 - d)


def req(net, onet, layer):
    if onet == net:
        return SAME
    r = AIM
    if layer in INNER and 'SDRAM-CLK' in (net, onet):
        r = max(r, 0.20)
    elif layer in INNER and (net in SDRAM or onet in SDRAM):
        r = max(r, 0.10)
    return r


def layers_of(k, o):
    if k == 'p':
        return J.pad_layers(o)
    if k == 't':
        return [o['layer']]
    return L.span(o)


# ------------------------------------------------------------------------------------------------ chains
def chains(Res, P):
    out = []
    groups = defaultdict(list)
    for i, t in enumerate(P['tracks']):
        groups[(t['net'], t['layer'])].append(i)
    for (net, layer), idxs in groups.items():
        allt = [t for t in Res['tracks'] if t['net'] == net and t['layer'] == layer]
        deg = defaultdict(int)
        for t in allt:
            deg[key(t['x1'], t['y1'])] += 1
            deg[key(t['x2'], t['y2'])] += 1
        term = set(n for n in deg if deg[n] != 2)
        for v in Res['vias']:
            if v['net'] == net and layer in L.span(v):
                term.add(key(v['x'], v['y']))
        anodes = set()
        for i in idxs:
            t = P['tracks'][i]
            anodes |= {key(t['x1'], t['y1']), key(t['x2'], t['y2'])}
        for n in anodes:
            for t in allt:
                if key(t['x1'], t['y1']) == n or key(t['x2'], t['y2']) == n:
                    continue
                if C.seg_dist(t['x1'], t['y1'], t['x2'], t['y2'], n[0], n[1]) <= t['w'] / 2 + 1e-4:
                    term.add(n)
        adj = defaultdict(list)
        for i in idxs:
            t = P['tracks'][i]
            a, b = key(t['x1'], t['y1']), key(t['x2'], t['y2'])
            adj[a].append((i, b))
            adj[b].append((i, a))
        used = set()
        for s in sorted(set(adj) & term) + sorted(adj):
            for i, nb in adj[s]:
                if i in used:
                    continue
                pts, idx, cur = [s, nb], [i], nb
                used.add(i)
                while cur not in term:
                    nxt = [(j, n2) for j, n2 in adj[cur] if j not in used]
                    if not nxt:
                        break
                    j, cur = nxt[0]
                    used.add(j)
                    idx.append(j)
                    pts.append(cur)
                ws = {P['tracks'][j]['w'] for j in idx}
                assert len(ws) == 1, ('mixed widths in a chain', net, layer, ws)
                out.append({'net': net, 'layer': layer, 'w': ws.pop(), 'pts': pts, 'idx': idx,
                            'off': [j for j in idx if off45(P['tracks'][j]) > 0.01]})
    return out


def touching_dirs(Res, net, layer, pt, skip):
    """directions (deg) of same-net same-layer tracks meeting pt (end within 0.01, or pt on the interior: both ways)"""
    dirs = []
    for t in Res['tracks']:
        if t['net'] != net or t['layer'] != layer or id(t) in skip:
            continue
        e1 = math.hypot(t['x1'] - pt[0], t['y1'] - pt[1]) <= 0.01
        e2 = math.hypot(t['x2'] - pt[0], t['y2'] - pt[1]) <= 0.01
        if e1 and not e2:
            dirs.append(dang(t['x2'] - t['x1'], t['y2'] - t['y1']))
        elif e2 and not e1:
            dirs.append(dang(t['x1'] - t['x2'], t['y1'] - t['y2']))
        elif not e1 and not e2:
            dx, dy = t['x2'] - t['x1'], t['y2'] - t['y1']
            Ln = math.hypot(dx, dy)
            if Ln > 0:
                k = ((pt[0] - t['x1']) * dx + (pt[1] - t['y1']) * dy) / Ln
                d = abs((pt[0] - t['x1']) * dy - (pt[1] - t['y1']) * dx) / Ln
                if d <= t['w'] / 2 + 1e-4 and 0.01 < k < Ln - 0.01:
                    dirs += [dang(dx, dy), dang(-dx, -dy)]
    return dirs


def terminal(Res, ch, end, skip):
    pt = ch['pts'][0] if end == 0 else ch['pts'][-1]
    net, layer = ch['net'], ch['layer']
    dirs = touching_dirs(Res, net, layer, pt, skip)
    vias = [v for v in Res['vias'] if v['net'] == net and layer in L.span(v) and math.hypot(v['x'] - pt[0], v['y'] - pt[1]) < 1e-4]
    pads = [p for p in Res['pads'] if p['net'] == net and layer in J.pad_layers(p) and C.pad_point(L.pad_on_layer(p, layer), pt[0], pt[1]) <= 1e-9]
    if not dirs and not vias and pads:
        return {'kind': 'region', 'pt': pt, 'pad': L.pad_on_layer(pads[0], layer), 'ref': '%s-%s' % (pads[0]['ref'], pads[0]['pad']), 'dirs': []}
    return {'kind': 'fixed', 'pt': pt, 'dirs': dirs, 'via': bool(vias), 'pads': ['%s-%s' % (p['ref'], p['pad']) for p in pads]}


# ------------------------------------------------------------------------------------------------ field
def build_field(Res, kos, ch, anchor, window, skip_objs, term_pts, region_pads):
    net, layer, w = ch['net'], ch['layer'], ch['w']
    ax, ay = anchor
    x0, y0, x1, y1 = window
    kx0, kx1 = int(math.floor((x0 - ax) / G)), int(math.ceil((x1 - ax) / G))
    ky0, ky1 = int(math.floor((y0 - ay) / G)), int(math.ceil((y1 - ay) / G))
    xs = ax + G * np.arange(kx0, kx1 + 1)
    ys = ay + G * np.arange(ky0, ky1 + 1)
    X, Y = np.meshgrid(xs, ys)
    F = np.full(X.shape, 99.0)
    reach = w / 2 + 0.25 + MARG
    objs = [('p', p) for p in Res['pads'] if layer in J.pad_layers(p)] + \
           [('p', p) for p in kos if layer in p['layers']] + \
           [('t', t) for t in Res['tracks'] if t['layer'] == layer] + \
           [('v', v) for v in Res['vias'] if layer in L.span(v)]
    for k, o in objs:
        if id(o) in skip_objs:
            continue
        onet = o.get('net') or ''
        if onet == net:
            # same-net objects at a terminal are the connection: not obstacles
            if any(J.gap(k, o, 't', {'x1': px, 'y1': py, 'x2': px, 'y2': py, 'w': 0.0}) <= w / 2 + SAME + 1e-6 for px, py in term_pts):
                continue
            if k == 'p' and any(o is rp or (o['ref'], o['pad']) == (rp['ref'], rp['pad']) for rp in region_pads):
                continue
        r = req(net, onet, layer)
        b = J.bbox(k, o)
        if b[0] > x1 + reach + r or b[2] < x0 - reach - r or b[1] > y1 + reach + r or b[3] < y0 - reach - r:
            continue
        j0 = max(0, int(math.floor((b[0] - r - reach - xs[0]) / G)))
        j1 = min(len(xs) - 1, int(math.ceil((b[2] + r + reach - xs[0]) / G)))
        i0 = max(0, int(math.floor((b[1] - r - reach - ys[0]) / G)))
        i1 = min(len(ys) - 1, int(math.ceil((b[3] + r + reach - ys[0]) / G)))
        if j1 < j0 or i1 < i0:
            continue
        Xs, Ys = X[i0:i1 + 1, j0:j1 + 1], Y[i0:i1 + 1, j0:j1 + 1]
        if k == 'p':
            q = o
            if q.get('ref') != 'KO' and C.pad_round(q):
                d = np.maximum(np.hypot(Xs - q['x'], Ys - q['y']) - min(q['w'], q['h']) / 2, 0.0)
            else:
                d = np.hypot(np.maximum(np.abs(Xs - q['x']) - q['w'] / 2, 0.0), np.maximum(np.abs(Ys - q['y']) - q['h'] / 2, 0.0))
        elif k == 't':
            vx, vy = o['x2'] - o['x1'], o['y2'] - o['y1']
            LL = vx * vx + vy * vy
            tt = np.zeros_like(Xs) if LL == 0 else np.clip(((Xs - o['x1']) * vx + (Ys - o['y1']) * vy) / LL, 0, 1)
            d = np.hypot(Xs - o['x1'] - tt * vx, Ys - o['y1'] - tt * vy) - o['w'] / 2
        else:
            d = np.hypot(Xs - o['x'], Ys - o['y']) - o['size'] / 2
        F[i0:i1 + 1, j0:j1 + 1] = np.minimum(F[i0:i1 + 1, j0:j1 + 1], d - r)
    E = np.minimum(np.minimum(X, Y), np.minimum(BW - X, BH - Y)) - EDGE
    for cx, cy in ((0, 0), (BW, 0), (0, BH), (BW, BH)):
        E = np.where((np.abs(X - cx) < CORNER + w / 2) & (np.abs(Y - cy) < CORNER + w / 2), -1.0, E)
    F = np.minimum(F, E)
    # soft keep-away band around the USB pair (cost only, not a rule)
    U = np.full(X.shape, 99.0)
    if net not in AVOID:
        for t in Res['tracks']:
            if t['net'] in AVOID and t['layer'] == layer:
                vx, vy = t['x2'] - t['x1'], t['y2'] - t['y1']
                LL = vx * vx + vy * vy
                tt = np.zeros_like(X) if LL == 0 else np.clip(((X - t['x1']) * vx + (Y - t['y1']) * vy) / LL, 0, 1)
                U = np.minimum(U, np.hypot(X - t['x1'] - tt * vx, Y - t['y1'] - tt * vy) - t['w'] / 2)
    soft = U < AVOID_D + w / 2
    if net not in JTAG:
        F = np.where((X + w / 2 <= ROW[0] + 1e-9) & (Y - w / 2 >= ROW[1] - 1e-9), F, -1.0)
    return xs, ys, F, soft


def poly_dist(xs, ys, pts):
    X, Y = np.meshgrid(xs, ys)
    D = np.full(X.shape, 99.0)
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        vx, vy = x2 - x1, y2 - y1
        LL = vx * vx + vy * vy
        tt = np.zeros_like(X) if LL == 0 else np.clip(((X - x1) * vx + (Y - y1) * vy) / LL, 0, 1)
        D = np.minimum(D, np.hypot(X - x1 - tt * vx, Y - y1 - tt * vy))
    return D


# ------------------------------------------------------------------------------------------------ A*
def astar(free, soft, start_cells, start_dirs, goal_fn, goal_box, end_dirs_ok, max_pops=6000000):
    ny, nx = free.shape
    gx0, gy0, gx1, gy1 = goal_box

    def h(ix, iy):
        dx = 0 if gx0 <= ix <= gx1 else min(abs(ix - gx0), abs(ix - gx1))
        dy = 0 if gy0 <= iy <= gy1 else min(abs(iy - gy0), abs(iy - gy1))
        return G * (max(dx, dy) - min(dx, dy)) + G * SQ2 * min(dx, dy)
    best = {}
    par = {}
    hq = []
    cnt = 0
    for (ix, iy) in start_cells:
        s = (ix, iy, 8, 0)
        best[s] = 0.0
        par[s] = None
        heapq.heappush(hq, (h(ix, iy), 0.0, cnt, s))
        cnt += 1
    pops = 0
    while hq:
        f, gc, _, s = heapq.heappop(hq)
        if gc > best.get(s, 9e9) + 1e-12:
            continue
        pops += 1
        if pops > max_pops:
            return None, pops
        ix, iy, d, r = s
        if d != 8 and r >= NEED[d] and goal_fn(ix, iy) and end_dirs_ok((d + 4) % 8):
            path = [s]
            while par[path[-1]] is not None:
                path.append(par[path[-1]])
            return path[::-1], pops
        for nd in range(8):
            if d == 8:
                if nd not in start_dirs:
                    continue
                nr, pen = 1, 0.0
            else:
                t = (nd - d) % 8
                t = min(t, 8 - t)
                if t == 0:
                    nr, pen = min(r + 1, RCAP), 0.0
                elif t <= 2:
                    if r < NEED[d]:
                        continue
                    nr, pen = 1, (P45 if t == 1 else P90)
                else:
                    continue
            jx, jy = ix + DIRS[nd][0], iy + DIRS[nd][1]
            if not (0 <= jx < nx and 0 <= jy < ny) or not free[jy, jx]:
                continue
            ns = (jx, jy, nd, nr)
            ng = gc + STEP[nd] * (1.0 + AVOID_K * soft[jy, jx]) + pen
            if ng < best.get(ns, 9e9) - 1e-12:
                best[ns] = ng
                par[ns] = s
                heapq.heappush(hq, (ng + h(jx, jy), ng, cnt, ns))
                cnt += 1
    return None, pops


def corners(path):
    """state path -> corner cells: the start, every cell where the direction changes, the end"""
    pts = [path[0][:2]]
    for k in range(2, len(path)):
        if path[k][2] != path[k - 1][2]:
            pts.append(path[k - 1][:2])
    pts.append(path[-1][:2])
    return pts


# ------------------------------------------------------------------------------------------------ exact check
def exact_check(Res, kos, ch, segs, skip_objs, term_pts, region_pads):
    net, layer, w = ch['net'], ch['layer'], ch['w']
    probs = []
    worst = (9.0, '')
    objs = [('p', p) for p in Res['pads'] if layer in J.pad_layers(p)] + \
           [('p', p) for p in kos if layer in p['layers']] + \
           [('t', t) for t in Res['tracks'] if t['layer'] == layer] + \
           [('v', v) for v in Res['vias'] if layer in L.span(v)]
    for s in segs:
        bx = J.bbox('t', s)
        for (x, y) in ((s['x1'], s['y1']), (s['x2'], s['y2'])):
            eg = min(x, y, BW - x, BH - y) - w / 2
            if eg < EDGE - 1e-9:
                probs.append('edge %.4f at (%.4f, %.4f)' % (eg, x, y))
            for cx, cy in ((0, 0), (BW, 0), (0, BH), (BW, BH)):
                if abs(x - cx) < CORNER + w / 2 and abs(y - cy) < CORNER + w / 2:
                    probs.append('corner at (%.4f, %.4f)' % (x, y))
            if net not in JTAG and not (x + w / 2 <= ROW[0] + 1e-9 and y - w / 2 >= ROW[1] - 1e-9):
                probs.append('outside the row area at (%.4f, %.4f)' % (x, y))
        for k, o in objs:
            if id(o) in skip_objs:
                continue
            onet = o.get('net') or ''
            if onet == net:
                if any(J.gap(k, o, 't', {'x1': px, 'y1': py, 'x2': px, 'y2': py, 'w': 0.0}) <= w / 2 + SAME + 1e-6 for px, py in term_pts):
                    continue
                if k == 'p' and any((o['ref'], o['pad']) == (rp['ref'], rp['pad']) for rp in region_pads):
                    continue
            b = J.bbox(k, o)
            if b[0] > bx[2] + 0.3 or bx[0] > b[2] + 0.3 or b[1] > bx[3] + 0.3 or bx[1] > b[3] + 0.3:
                continue
            oo = o
            g = J.gap('t', s, k, oo)
            r = req(net, onet, layer)
            if onet != net and g < worst[0]:
                worst = (round(g, 4), J.desc(k, oo) if o.get('ref') != 'KO' else 'KO ' + o['pad'])
            if g < r - 1e-9:
                probs.append('gap %.4f < %.2f to %s' % (g, r, J.desc(k, oo) if o.get('ref') != 'KO' else 'KO ' + o['pad']))
    return probs, worst


def geometry_check(segs, t0, t1):
    probs = []
    for s in segs:
        if off45(s) > 1e-6:
            probs.append('off-45 %.6f deg %s' % (off45(s), s))
        if math.hypot(s['x2'] - s['x1'], s['y2'] - s['y1']) < LMIN - 1e-6:
            probs.append('run %.4f < %.2f %s' % (math.hypot(s['x2'] - s['x1'], s['y2'] - s['y1']), LMIN, s))
    for a, b in zip(segs, segs[1:]):
        da = dang(a['x1'] - a['x2'], a['y1'] - a['y2'])
        db = dang(b['x2'] - b['x1'], b['y2'] - b['y1'])
        if adiff(da, db) < 90.0 - 1e-6:
            probs.append('bend %.3f deg at (%.4f, %.4f)' % (adiff(da, db), a['x2'], a['y2']))
    for tm, s, rev in ((t0, segs[0], False), (t1, segs[-1], True)):
        if tm['kind'] != 'fixed':
            continue
        d = dang(s['x1'] - s['x2'], s['y1'] - s['y2']) if rev else dang(s['x2'] - s['x1'], s['y2'] - s['y1'])
        for e in tm['dirs']:
            if adiff(d, e) < 90.0 - 1e-6:
                probs.append('junction %.3f deg at %s' % (adiff(d, e), tm['pt']))
    return probs


# ------------------------------------------------------------------------------------------------ one chain
def route_chain(Res, kos, ch, log):
    net, layer, w = ch['net'], ch['layer'], ch['w']
    old = [Res['_plan_tracks'][i] for i in ch['idx']]
    skip = {id(t) for t in old}
    pts = list(ch['pts'])
    ch2 = dict(ch, pts=pts)
    t0, t1 = terminal(Res, ch2, 0, skip), terminal(Res, ch2, 1, skip)
    # anchor: a fixed terminal routes towards the other one
    if t0['kind'] == 'region' and t1['kind'] == 'fixed':
        t0, t1 = t1, t0
    if t0['kind'] != 'fixed':
        raise RuntimeError('chain without a fixed terminal %s' % ch)
    A = t0['pt']
    region_pads = [t['pad'] for t in (t0, t1) if t['kind'] == 'region']
    term_pts = [t['pt'] for t in (t0, t1)]
    allx = [p[0] for p in pts] + [p['x'] - p['w'] / 2 for p in region_pads] + [p['x'] + p['w'] / 2 for p in region_pads]
    ally = [p[1] for p in pts] + [p['y'] - p['h'] / 2 for p in region_pads] + [p['y'] + p['h'] / 2 for p in region_pads]
    pad_ = CORR + 0.5
    window = (max(0.0, min(allx) - pad_), max(0.0, min(ally) - pad_), min(BW, max(allx) + pad_), min(BH, max(ally) + pad_))
    xs, ys, F, soft = build_field(Res, kos, ch2, A, window, skip, term_pts, region_pads)
    D = poly_dist(xs, ys, pts)
    free = (F >= w / 2 + MARG) & (D <= CORR)
    kx = int(round((A[0] - xs[0]) / G))
    ky = int(round((A[1] - ys[0]) / G))
    assert abs(xs[kx] - A[0]) < 1e-9 and abs(ys[ky] - A[1]) < 1e-9
    free[ky, kx] = True
    sdirs = [d for d in range(8) if all(adiff(dang(*DIRS[d]), e) >= 90.0 - 1e-6 for e in t0['dirs'])]
    X, Y = np.meshgrid(xs, ys)
    if t1['kind'] == 'fixed':
        bx, by = t1['pt']
        gxf, gyf = (bx - xs[0]) / G, (by - ys[0]) / G
        gx, gy = int(round(gxf)), int(round(gyf))
        if abs(gxf - gx) > 1e-6 or abs(gyf - gy) > 1e-6:
            raise RuntimeError('fixed end off the anchor grid %s -> %s' % (A, t1['pt']))
        free[gy, gx] = True

        def goal_fn(ix, iy):
            return ix == gx and iy == gy
        goal_box = (gx, gy, gx, gy)
        edirs = t1['dirs']
    else:
        q = t1['pad']
        if C.pad_round(q):
            inside = np.hypot(X - q['x'], Y - q['y']) <= min(q['w'], q['h']) / 2 - w / 2 + 1e-9
        else:
            inside = (np.abs(X - q['x']) <= q['w'] / 2 - w / 2 + 1e-9) & (np.abs(Y - q['y']) <= q['h'] / 2 - w / 2 + 1e-9)
        inside &= free
        iy_, ix_ = np.nonzero(inside)
        if len(ix_) == 0:
            raise RuntimeError('no free cell inside the end pad %s' % t1['ref'])
        gset = set(zip(ix_.tolist(), iy_.tolist()))

        def goal_fn(ix, iy):
            return (ix, iy) in gset
        goal_box = (int(ix_.min()), int(iy_.min()), int(ix_.max()), int(iy_.max()))
        edirs = []

    def end_ok(dd):
        return all(adiff(dang(*DIRS[dd]), e) >= 90.0 - 1e-6 for e in edirs)
    path, pops = astar(free, soft, [(kx, ky)], sdirs, goal_fn, goal_box, end_ok)
    if path is None:
        raise RuntimeError('no octilinear path for %s %s (%d pops)' % (net, layer, pops))
    cs = corners(path)
    cpts = [(round(xs[ix], 4), round(ys[iy], 4)) for ix, iy in cs]
    segs = [{'net': net, 'layer': layer, 'w': w, 'x1': a[0], 'y1': a[1], 'x2': b[0], 'y2': b[1]} for a, b in zip(cpts, cpts[1:])]
    # orient like the old chain (start at the chain's first point when it is the anchor)
    probs, worst = exact_check(Res, kos, ch2, segs, skip, term_pts, region_pads)
    probs += geometry_check(segs, t0, t1)
    oldlen = sum(math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) for t in old)
    newlen = sum(math.hypot(s['x2'] - s['x1'], s['y2'] - s['y1']) for s in segs)
    rec = {'net': net, 'layer': layer, 'w': w, 'old_pts': [list(p) for p in ch['pts']], 'new_pts': [list(p) for p in cpts],
           'old_n': len(old), 'old_off45': len(ch['off']), 'new_n': len(segs), 'old_len': round(oldlen, 4),
           'new_len': round(newlen, 4), 'pops': pops, 'min_gap_other_net': worst, 'terminals': [
               {k: v for k, v in t.items() if k != 'pad'} | ({'pad': t['ref']} if t['kind'] == 'region' else {}) for t in (t0, t1)],
           'problems': probs}
    log.append(rec)
    return old, segs, probs


def vu_probe(Res):
    """why the VU interface stub stays: octilinear directions that meet the released VU copper at >= 90 deg"""
    out = {}
    octs = [d * 45.0 for d in range(8)]
    for name, pt in (('Q on the trunk interior', VU_Q), ('trunk end', VU_TRUNK_END), ('next bend', VU_BEND2)):
        skip = {id(t) for t in Res['_plan_tracks'] if t['net'] == 'VU'}
        dirs = touching_dirs(Res, 'VU', 'Bottom Layer', key(*pt), skip)
        best = max(octs, key=lambda d: min(adiff(d, e) for e in dirs))
        out[name] = {'at': list(pt), 'released_dirs': [round(e, 2) for e in sorted(dirs)],
                     'octilinear_dirs_ge_90': [d for d in octs if all(adiff(d, e) >= 90.0 - 1e-6 for e in dirs)],
                     'best_octilinear': best, 'best_min_angle': round(min(adiff(best, e) for e in dirs), 3)}
    # a 0.40 VU exit from the trunk end at 135 deg (the only westward direction >= 90 deg from the trunk) vs the GND via
    gv = [v for v in Res['vias'] if v['net'] == 'GND' and abs(v['x'] - 8.575) < 1e-4 and abs(v['y'] - 18.65) < 1e-4][0]
    x0, y0 = VU_TRUNK_END
    exit135 = {'net': 'VU', 'layer': 'Bottom Layer', 'w': 0.4, 'x1': x0, 'y1': y0, 'x2': x0 - 1.0, 'y2': y0 + 1.0}
    out['exit_135_from_trunk_end_gap_to_GND_via'] = round(J.gap('t', exit135, 'v', gv), 4)
    return out


def main():
    assert L.md5(PLAN_IN) == PLAN_IN_MD5, ('final_plan_v2.json changed', L.md5(PLAN_IN))
    assert L.md5(BASE) == BASE_MD5, ('base_moved.json changed', L.md5(BASE))
    Bn, _ = L.strip_ko(json.load(open(BASE)))
    P = json.load(open(PLAN_IN))
    kos = L.ko_pads(L.x3_keepouts()[0])
    Res = CP.apply(Bn, P)
    for v in Res['vias']:
        v['span'] = L.span(v)
    nb = len(Res['tracks']) - len(P['tracks'])
    plan_tracks = Res['tracks'][nb:]                 # the added tracks, in plan order, as objects of Res
    Res['_plan_tracks'] = plan_tracks
    chs = [c for c in chains(Res, P) if c['off']]
    log = []
    replaced = {}
    bad = []
    kept = []
    probe = vu_probe(Res)
    for ch in chs:
        if (ch['net'], ch['layer']) == ('VU', 'Bottom Layer'):
            offs = [P['tracks'][i] for i in ch['off']]
            assert len(offs) == 1 and tuple(offs[0][k] for k in ('net', 'layer', 'w', 'x1', 'y1', 'x2', 'y2')) == VU_STUB, offs
            kept.append({'net': 'VU', 'layer': 'Bottom Layer', 'pts': [list(p) for p in ch['pts']], 'off45_track': offs[0],
                         'off45_deg': round(off45(offs[0]), 3), 'why': 'interface stub to the released 6.8 deg VU trunk (header)'})
            print('VU       Bottom Layer kept: %d tracks, the 0.2316 mm stub %.3f deg off 45 is the interface to the released trunk'
                  % (len(ch['idx']), off45(offs[0])))
            continue
        old, segs, probs = route_chain(Res, kos, ch, log)
        r = log[-1]
        print('%-8s %-12s w%.4f  %2d tracks (%d off-45) %.3f mm -> %2d tracks %.3f mm  min gap %s  pops %d  %s' % (
            r['net'], r['layer'], r['w'], r['old_n'], r['old_off45'], r['old_len'], r['new_n'], r['new_len'],
            r['min_gap_other_net'], r['pops'], ('PROBLEMS ' + '; '.join(probs)) if probs else 'ok'), flush=True)
        if probs:
            bad.append(r)
        # commit into Res: the next chains see the new copper
        ids = {id(t) for t in old}
        Res['tracks'] = [t for t in Res['tracks'] if id(t) not in ids] + [dict(s) for s in segs]
        for i in ch['idx']:
            replaced[i] = segs
    newP = {k: P[k] for k in ('moves', 'remove', 'remove_vias')}
    tr = []
    done = set()
    for i, t in enumerate(P['tracks']):
        if i in replaced:
            if id(replaced[i]) not in done:
                done.add(id(replaced[i]))
                tr += [dict(s) for s in replaced[i]]
            continue
        tr.append(t)
    newP['tracks'] = tr
    newP['vias'] = P['vias']
    summary = {'plan_in': PLAN_IN_MD5, 'chains_redrawn': len(log), 'chains_with_problems': len(bad), 'tracks_in': len(P['tracks']),
               'tracks_out': len(tr), 'off45_in_gt_0.01deg': sum(off45(t) > 0.01 for t in P['tracks']),
               'off45_out_gt_0.01deg': sum(off45(t) > 0.01 for t in tr),
               'off45_out_gt_1e-6deg': sum(off45(t) > 1e-6 for t in tr)}
    if not bad:
        open(PLAN_OUT, 'w', newline='\n').write(json.dumps(newP, indent=1) + '\n')
        summary['plan_out'] = L.md5(PLAN_OUT)
    open(REPORT, 'w', newline='\n').write(json.dumps({'summary': summary, 'chains': log, 'kept': kept, 'vu_probe': probe},
                                                      indent=1, default=str) + '\n')
    print('VU probe: %s' % json.dumps(probe))
    print('chains re-drawn %d, with problems %d; tracks %d -> %d; off-45 (> 0.01 deg) %d -> %d; plan %s' % (
        len(log), len(bad), len(P['tracks']), len(tr), summary['off45_in_gt_0.01deg'], summary['off45_out_gt_0.01deg'],
        summary.get('plan_out', 'NOT written')))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
