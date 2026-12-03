"""Check 3 (connectivity, my own union-find on exact shapes, whole board): every pad keeps its net, every net is one
island (pads + pour), no floating copper, no shorts, no dangling track ends; base vs after.
Pours: the saved fill (whole board, rasterised) for base; for after, the saved fill outside the corner window and
check4's re-pour (pour_after.json) inside it."""
import collections
import json
import math
import os

import numpy as np

from geo import dist
import world as W

G = 0.005
NX, NY = int(50.8 / G) + 1, int(22.86 / G) + 1
WIN = (0.0, 0.0, 11.5, 9.6)
Z = W.zones()


def raster_fill(polys):
    acc = np.zeros((NY, NX + 1), np.int32)
    ys = (np.arange(NY) + 0.5) * G
    for P in polys:
        for ring in [P.outline] + P.holes:
            a = np.array(ring)
            b = np.roll(a, -1, axis=0)
            for (x1, y1), (x2, y2) in zip(a, b):
                if y1 == y2:
                    continue
                lo, hi = min(y1, y2), max(y1, y2)
                j0 = max(0, int(np.ceil(lo / G - 0.5)))
                j1 = min(NY - 1, int(np.floor(hi / G - 0.5)))
                if j1 < j0:
                    continue
                jj = np.arange(j0, j1 + 1)
                yc = ys[jj]
                sel = (yc >= lo) & (yc < hi)
                jj, yc = jj[sel], yc[sel]
                xi = x1 + (yc - y1) * (x2 - x1) / (y2 - y1)
                ii = np.clip(np.ceil(xi / G - 0.5).astype(int), 0, NX)
                np.add.at(acc, (jj, ii), 1)
    return (np.cumsum(acc, axis=1)[:, :NX] % 2) == 1


FILL = {L: raster_fill(v[1]) for L, v in Z.items()}
POUR_AFTER = json.load(open('pour_after.json')) if os.path.exists('pour_after.json') else None


def on_fill(o, L):
    """does a same-net object overlap the saved fill (centre or any sample point)?"""
    pts = []
    if hasattr(o, 'a'):
        n = max(2, int(math.hypot(o.b[0] - o.a[0], o.b[1] - o.a[1]) / 0.02))
        pts = [(o.a[0] + (o.b[0] - o.a[0]) * k / n, o.a[1] + (o.b[1] - o.a[1]) * k / n) for k in range(n + 1)]
    else:
        pts = list(o.outline) + [o.pos]
    F = FILL[L]
    for x, y in pts:
        i, j = int(x / G), int(y / G)
        if 0 <= i < NX and 0 <= j < NY and F[j, i]:
            return True
    return False


def in_win(o):
    return o.bb[2] < WIN[2] - 0.5 and o.bb[3] < WIN[3] - 0.5


def analyse(objs, after):
    n = len(objs)
    parent = list(range(n + 2))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def union(a, b):
        a, b = find(a), find(b)
        if a != b:
            parent[max(a, b)] = min(a, b)
    POUR = {'L2-GND': n, 'L5-VCC3V3': n + 1}
    grid = collections.defaultdict(list)
    C = 0.5
    for k, o in enumerate(objs):
        for i in range(int(math.floor(o.bb[0] / C)), int(math.floor(o.bb[2] / C)) + 1):
            for j in range(int(math.floor(o.bb[1] / C)), int(math.floor(o.bb[3] / C)) + 1):
                grid[(o.layer, i, j)].append(k)
    shorts = []
    touch = collections.defaultdict(set)
    for k, o in enumerate(objs):
        cand = set()
        for i in range(int(math.floor(o.bb[0] / C)), int(math.floor(o.bb[2] / C)) + 1):
            for j in range(int(math.floor(o.bb[1] / C)), int(math.floor(o.bb[3] / C)) + 1):
                cand.update(grid[(o.layer, i, j)])
        for m in cand:
            if m <= k:
                continue
            p = objs[m]
            d = dist(o, p, cap=0.01)
            if d > 1e-4:
                continue
            if p.net == o.net:
                union(k, m)
                touch[k].add(m)
                touch[m].add(k)
            else:
                shorts.append((o.id, p.id, round(d, 4)))
    # barrels / through pads
    vi = collections.defaultdict(list)
    pi = collections.defaultdict(list)
    for k, o in enumerate(objs):
        if o.kind == 'via':
            vi[o.vi].append(k)
        if o.kind == 'pad':
            pi[o.pi].append(k)
    for g in list(vi.values()) + list(pi.values()):
        for k in g[1:]:
            union(g[0], k)
    # pours
    pa = {}
    if after and POUR_AFTER:
        for L, lst in POUR_AFTER.items():
            for r in lst:
                pa[(L, r['id'])] = r['ok']
    pour_links = collections.Counter()
    for k, o in enumerate(objs):
        if o.layer in POUR and o.net == Z[o.layer][0]:
            if after and in_win(o) and (o.layer, o.id) in pa:
                ok = pa[(o.layer, o.id)]
            else:
                ok = on_fill(o, o.layer)
            if ok:
                union(k, POUR[o.layer])
                pour_links[o.layer] += 1
    comps = collections.defaultdict(list)
    for k in range(n):
        comps[find(k)].append(k)
    net_islands = collections.defaultdict(int)
    floating = []
    for r, ks in comps.items():
        net = objs[ks[0]].net
        has_pad = any(objs[k].kind == 'pad' for k in ks) or r in (find(POUR['L2-GND']), find(POUR['L5-VCC3V3']))
        if has_pad:
            net_islands[net] += 1
        else:
            floating.append((net, [objs[k].id for k in ks][:4], len(ks)))
    # dangling track ends: an end that touches nothing of its net but its own track
    dangling = []
    for k, o in enumerate(objs):
        if o.kind != 'track':
            continue
        for e in (o.a, o.b):
            hit = False
            for m in touch[k]:
                p = objs[m]
                from geo import Cap
                if dist(Cap(e, e, o.r), p) <= 1e-4:
                    hit = True
                    break
            if not hit:
                if o.layer in POUR and o.net == Z[o.layer][0]:
                    continue
                dangling.append((o.id, e))
    return net_islands, floating, shorts, dangling, pour_links


base, _, _ = W.build(False)
after, _, _ = W.build(True)
res = {}
for name, objs, af in (('BASE', base, False), ('AFTER', after, True)):
    isl, fl, sh, dg, pl = analyse(objs, af)
    res[name] = (isl, fl, sh, dg)
    multi = {k: v for k, v in isl.items() if v > 1}
    print('%s: nets %d, nets with >1 island %d %s; floating groups %d; shorts %d; dangling ends %d; pour links %s' % (
        name, len(isl), len(multi), sorted(multi.items())[:12], len(fl), len(sh), len(dg), dict(pl)))
    for f in fl[:10]:
        print('   floating', f)
    for s in sh[:10]:
        print('   SHORT', s)
    for d in dg[:20]:
        print('   dangling', d)
b, a = res['BASE'], res['AFTER']
changed_nets = {'PWR_PGOODALL', 'PWR_CHRG', 'LD4_A', 'NetLD5_A', 'NetLD6_A', 'VU', 'VCC3V3', 'GND'}
print()
for nnet in sorted(changed_nets):
    print('  net %-14s islands base %d after %d' % (nnet, b[0].get(nnet, 0), a[0].get(nnet, 0)))
newmulti = {k: v for k, v in a[0].items() if v > b[0].get(k, 0)}
print('nets with more islands after than base:', newmulti)
print('new floating groups:', [f for f in a[1] if f not in b[1]])
print('new dangling ends:', [d for d in a[3] if d not in b[3]])
print('new shorts:', [s for s in a[2] if s not in b[2]])
# pad nets
pb = sorted((o.ref, o.pad, o.net) for o in base if o.kind == 'pad')
pa = sorted((o.ref, o.pad, o.net) for o in after if o.kind == 'pad')
print('pad net table identical:', pb == pa, len(set(pb)))
ok = not newmulti and not [f for f in a[1] if f not in b[1]] and not [s for s in a[2] if s not in b[2]] and pb == pa
print('CHECK3', 'PASS' if ok else 'FAIL', '(pour_after.json used: %s)' % bool(POUR_AFTER))
