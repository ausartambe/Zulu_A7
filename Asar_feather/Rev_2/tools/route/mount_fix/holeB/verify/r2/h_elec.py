"""Check 5 (electrical lens), own code, Rev 2 placed model vs base.
  - sensitive new copper (FB3, FB1, CLPROG, EE-*, VU): nearest other-net copper on the same layer and on the adjacent
    layers (plan view), switch nodes and clocks flagged
  - switch-node distance of every FB / comp node, base vs after (any layer, plan view on shared/adjacent layers)
  - centreline path lengths of the changed connections (shortest path over the net's copper graph)
  - tombstone balance of moved 0402 / 0603 parts: copper leaving each pad (width), and what it reaches
  - C161 / C168 / C148 orientation vs the radius from hole B, and pad / body r, base vs after
"""
# 2026-12-02 privacy fix (public repository): the local absolute paths are computed at run time, not written.
import os as _os
_ASAR = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', '..', '..', '..')).replace(chr(92), '/') + '/'   # Asar_feather/
import collections
import heapq
import math

from g import HOLE_B, REV, SH, STACK, Grid, S, dist, jl, key_t, key_v, pt_dist, shapes

HERE = _ASAR + 'Rev_2/tools/route/mount_fix/holeB/verify/r2'
B = jl(REV[2]['base'])
A = jl(HERE + '/placed_rev2.json')
SW = {'PWR_SW', 'PWR_SW1', 'PWR_SW2', 'PWR_SWAB3', 'PWR_SWCD3', 'NetL3_1'}
CLK = {'CHAN-CLK', 'CLK-12M-FPGA', 'CLK-12M-FT', 'CLK-12M-SHARED', 'SDRAM-CLK', 'FPGA-CCLK', 'EE-CLK', 'SD-CLK', 'TCK', 'FPGA-TCK'}
ADJ = {L: [STACK[i] for i in (STACK.index(L) - 1, STACK.index(L) + 1) if 0 <= i < len(STACK)] for L in STACK}
bt = collections.Counter(key_t(t) for t in B['tracks'])
bv = collections.Counter(key_v(v) for v in B['vias'])
SA, SB = shapes(A), shapes(B)
GA, GB = Grid(SA, 0.5), Grid(SB, 0.5)


def flat(s):
    """the same shape, layer-agnostic, for plan-view distance."""
    return s


print('== new copper of sensitive nets: neighbours within 0.35 (same layer) / 0.25 plan view (adjacent layers)')
for s in SA:
    if s.kind == 'track' and bt[key_t(s.o)] == 0 or s.kind == 'via' and bv[key_v(s.o)] == 0:
        if s.net not in ('PWR_FB3', 'PWR_FB1', 'PWR_CLPROG', 'EE-CS', 'EE-CLK', 'EE-DATA', 'EE-DATA-DO', 'VU'):
            continue
        rows = []
        for o in GA.near(s, 0.4):
            if o.net == s.net or (o.layer != s.layer and o.layer not in ADJ[s.layer]):
                continue
            if o.layer in A['planes'] and A['planes'][o.layer] == o.net:
                continue
            d = dist(s, o)
            lim = 0.35 if o.layer == s.layer else 0.25
            if d < lim:
                tag = 'SWITCH' if o.net in SW else ('CLOCK' if o.net in CLK else '')
                rows.append((round(d, 3), SH[o.layer], o.desc, tag))
        if rows:
            print(' ', s.desc)
            for r in sorted(rows)[:6]:
                print('      ', r)


def nearest(SS, G, net, nets):
    best = (9, '', '')
    for s in SS:
        if s.net != net:
            continue
        for o in G.near(s, 2.0):
            if o.net in nets and (o.layer == s.layer or o.layer in ADJ[s.layer]):
                d = dist(s, o)
                if d < best[0]:
                    best = (round(d, 3), s.desc, o.desc)
    return best


print('\n== switch-node / clock proximity (same or adjacent layer), base -> after')
for n in ('PWR_FB3', 'PWR_VC3', 'PWR_FB1', 'PWR_CLPROG', 'EE-DATA', 'EE-DATA-DO', 'EE-CS'):
    print('  %-11s SW   base %s\n              after %s' % (n, nearest(SB, GB, n, SW), nearest(SA, GA, n, SW)))
print('  %-11s CLK  base %s\n              after %s' % ('PWR_FB3', nearest(SB, GB, 'PWR_FB3', CLK), nearest(SA, GA, 'PWR_FB3', CLK)))


def graph(M, net):
    """nodes: object ids; edges between touching same-net objects (weight = centre distance); pours: zero-cost hub."""
    SS = [s for s in shapes(M) if s.net == net]
    G = Grid(SS, 0.5)
    adj = collections.defaultdict(list)

    def cen(s):
        if s.kind == 'track':
            return None
        return (s.o['x'], s.o['y'])
    pts = {}
    for s in SS:
        if s.kind == 'track':
            for i, p in enumerate(s.pts):
                pts[(id(s), i)] = p
            adj[(id(s), 0)].append(((id(s), 1), math.hypot(s.pts[0][0] - s.pts[1][0], s.pts[0][1] - s.pts[1][1])))
            adj[(id(s), 1)].append(((id(s), 0), math.hypot(s.pts[0][0] - s.pts[1][0], s.pts[0][1] - s.pts[1][1])))
        else:
            pts[(id(s.o), 'c')] = (s.o['x'], s.o['y'])
    for s in SS:
        for o in G.near(s, 0.01):
            if o is s or o.layer != s.layer or dist(s, o) > 1e-6:
                continue
            for a in ([(id(s), 0), (id(s), 1)] if s.kind == 'track' else [(id(s.o), 'c')]):
                for b in ([(id(o), 0), (id(o), 1)] if o.kind == 'track' else [(id(o.o), 'c')]):
                    pa, pb = pts[a], pts[b]
                    if s.kind == 'track' and pt_dist(pa[0], pa[1], o) > 1e-6:
                        continue
                    if o.kind == 'track' and pt_dist(pb[0], pb[1], s) > 1e-6:
                        continue
                    w = math.hypot(pa[0] - pb[0], pa[1] - pb[1])
                    adj[a].append((b, w))
                    adj[b].append((a, w))
    return adj, pts


def path(M, net, p1, p2):
    adj, pts = graph(M, net)
    src = [k for k in pts if k[1] == 'c' and any(p['ref'] + '-' + p['pad'] == p1 and id(p) == k[0] for p in M['pads'])]
    dst = {k for k in pts if k[1] == 'c' and any(p['ref'] + '-' + p['pad'] == p2 and id(p) == k[0] for p in M['pads'])}
    dd = {s: 0.0 for s in src}
    h = [(0.0, i, s) for i, s in enumerate(src)]
    c = len(h)
    while h:
        d, _, u = heapq.heappop(h)
        if u in dst:
            return round(d, 3)
        if d > dd.get(u, 1e9):
            continue
        for v, w in adj[u]:
            nd = d + w
            if nd < dd.get(v, 1e9):
                dd[v] = nd
                c += 1
                heapq.heappush(h, (nd, c, v))
    return None


print('\n== centreline paths (same-net copper graph, no plane hops), base -> after')
for net, a, b in (('PWR_FB3', 'R115-2', 'C164-1'), ('PWR_FB3', 'R115-2', 'U8-7'), ('PWR_FB1', 'C168-2', 'L9-2'), ('PWR_FB1', 'C168-2', 'U8-6'),
                  ('VU', 'C149-2', 'U8-1'), ('VU', 'C148-2', 'U8-5'), ('PWR_CLPROG', 'C161-2', 'R103-1'), ('PWR_CLPROG', 'C161-2', 'U8-2'),
                  ('EE-CS', 'U10-1', 'U2-?'), ):
    if b.endswith('?'):
        continue
    print('  %-10s %s -> %s: %s -> %s' % (net, a, b, path(B, net, a, b), path(A, net, a, b)))
for net in ('EE-CS', 'EE-CLK', 'EE-DATA', 'EE-DATA-DO'):
    pads = [p['ref'] + '-' + p['pad'] for p in A['pads'] if p['net'] == net]
    others = [q for q in pads if not q.startswith('U10')]
    u = [q for q in pads if q.startswith('U10')][0]
    print('  %-10s %s -> %s' % (net, u, ['%s: %s -> %s' % (q, path(B, net, u, q), path(A, net, u, q)) for q in others]))

print('\n== moved passives: copper leaving each pad (tombstone balance), after')
for ref in ('C161', 'C168'):
    for p in A['pads']:
        if p['ref'] != ref:
            continue
        ps = [s for s in SA if s.kind == 'pad' and s.o is p][0]
        conn = []
        for o in GA.near(ps, 0.01):
            if o is ps or o.layer != ps.layer or o.net != ps.net:
                continue
            if dist(ps, o) <= 1e-6:
                conn.append((o.kind, round(o.o.get('w', o.o.get('size', 0)), 3), o.desc))
        print('  %s-%s %s: %s' % (ref, p['pad'], p['net'], conn))

print('\n== orientation vs radius from hole B, pad / body r')
for M, tag in ((B, 'base'), (A, 'after')):
    for ref in ('C161', 'C168', 'C148', 'C164'):
        ps = [p for p in M['pads'] if p['ref'] == ref]
        cx = sum(p['x'] for p in ps) / 2
        cy = sum(p['y'] for p in ps) / 2
        ax = (ps[1]['x'] - ps[0]['x'], ps[1]['y'] - ps[0]['y'])
        rad = (cx - HOLE_B[0], cy - HOLE_B[1])
        ang = math.degrees(math.acos(abs(ax[0] * rad[0] + ax[1] * rad[1]) / math.hypot(*ax) / math.hypot(*rad)))
        H = S([HOLE_B], 0)
        rmin = min(dist(H, s) for s in (SA if tag == 'after' else SB) if s.kind == 'pad' and s.o in ps)
        print('  %-5s %-5s centre (%.3f,%.3f) long axis vs radius %.1f deg (%s), pad r %.3f' % (
            tag, ref, cx, cy, ang, 'tangential' if ang > 60 else 'RADIAL' if ang < 30 else 'oblique', rmin))
