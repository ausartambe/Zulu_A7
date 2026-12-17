"""Second step of the search (route.py -> clean.py -> signals.py).  Pulls the routed signals tight: straight 45-degree runs instead of
grid stairs, vias slid to where they shorten the net.  Every candidate is checked with the exact geometry (0.10 to foreign copper, never
closer than it was where it is under that).   python -B clean.py IN.json OUT.json"""
import json
import math
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/')
MX = os.path.dirname(HERE)
for p in (HERE, MX, MX + '/lib'):
    sys.path.insert(0, p)
import build as BLD  # noqa: E402
import geo as G  # noqa: E402
import power as W  # noqa: E402

WT, AIM, HOLE = 0.0762, 0.10, 0.24
BEND = 0.06
r4 = lambda v: round(v, 4)


def two(a, b):
    """45-degree connections of two points with at most one bend"""
    dx, dy = b[0] - a[0], b[1] - a[1]
    if abs(dx) < 1e-6 or abs(dy) < 1e-6 or abs(abs(dx) - abs(dy)) < 1e-6:
        return [[a, b]]
    m = min(abs(dx), abs(dy))
    sx, sy = math.copysign(m, dx), math.copysign(m, dy)
    return [[a, (r4(a[0] + sx), r4(a[1] + sy)), b], [a, (r4(b[0] - sx), r4(b[1] - sy)), b]]


def three(a, b):
    """straight - diagonal - straight variants: the diagonal starts somewhere along the straight part"""
    dx, dy = b[0] - a[0], b[1] - a[1]
    m, n = min(abs(dx), abs(dy)), max(abs(dx), abs(dy))
    if m < 0.04 or n - m < 0.08:
        return []
    out, sx, sy = [], math.copysign(1, dx), math.copysign(1, dy)
    for k in range(1, 12):
        s = r4(round((n - m) * k / 12 / 0.025) * 0.025)
        if 0 < s < n - m:
            p = (r4(a[0] + sx * s), a[1]) if abs(dx) > abs(dy) else (a[0], r4(a[1] + sy * s))
            q = (r4(p[0] + sx * m), r4(p[1] + sy * m))
            out.append([a, p, q, b])
        s = r4(round(m * k / 12 / 0.025) * 0.025)                    # diagonal - straight - diagonal
        if 0 < s < m:
            p = (r4(a[0] + sx * s), r4(a[1] + sy * s))
            q = (r4(p[0] + sx * (n - m)), p[1]) if abs(dx) > abs(dy) else (p[0], r4(p[1] + sy * (n - m)))
            out.append([a, p, q, b])
    return out


def plen(pts):
    """length, plus a price on joints sharper than 90 degrees"""
    sharp = sum(1 for a, b, c in zip(pts, pts[1:], pts[2:]) if (b[0] - a[0]) * (c[0] - b[0]) + (b[1] - a[1]) * (c[1] - b[1]) < -1e-9)
    return sharp + sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))


class World:
    def __init__(self, M, nets):
        self.obs = {l: [(k, o, G.bbox(k, o)) for k, o in G.objs(M) if o.get('net') not in nets and l in G.layers_of(k, o) and
                        G.bbox(k, o)[0] < 19] for l in G.STACK}
        self.holes = [(v['x'], v['y'], v['hole'] / 2, set(v['span']), v['net']) for v in M['vias'] if v['net'] not in nets and v['x'] < 19]
        self.holes += [(p['x'], p['y'], p['drill'] / 2, set(G.STACK), None) for p in M['pads'] if p['drill'] > 0 and p['x'] < 19]
        self.nets = nets
        self.stay = {n: [(k, o) for k, o in G.objs(M) if o.get('net') == n and G.bbox(k, o)[0] < 19] for n in nets}
        self.kept_holes = [(v['x'], v['y'], v['hole'] / 2, set(v['span']), v['net']) for v in M['vias'] if v['net'] in nets and v['x'] < 19]
        self.ends = {n: {(r4(t['x%d' % i]), r4(t['y%d' % i])) for t in M['tracks'] if t['net'] == n for i in (1, 2)} for n in nets}
        self.areas = [dict(G.box_pad(b), net='', layers=['Top Layer'], drill=0.0) for b in BLD.PTB['ko']]

    def foreign(self, net, layer, box, routes):
        for k, o, b in self.obs[layer]:
            if b[0] < box[2] + 0.2 and b[2] > box[0] - 0.2 and b[1] < box[3] + 0.2 and b[3] > box[1] - 0.2:
                yield k, o
        for n in self.nets:
            if n == net:
                continue
            for k, o in self.stay[n]:
                if layer in G.layers_of(k, o):
                    yield k, o
            for t in routes[n].tracks():
                if t['layer'] == layer:
                    yield 't', t
            for v in routes[n].steps():
                if layer in v['span']:
                    yield 'v', v
        if layer == 'Top Layer':
            for a in self.areas:
                yield 'p', a

    def gap(self, net, kind, o, routes):
        g = 9.0
        for l in G.layers_of(kind, o):
            for k2, o2 in self.foreign(net, l, G.bbox(kind, o), routes):
                g = min(g, G.gap(kind, o, k2, o2))
        e = G.bbox(kind, o)
        return min(g, 9.0 if min(e[0], e[1]) >= 0.40 else -1.0)

    def hole_ok(self, net, x, y, span, routes, skip):
        for hx, hy, r, s, n in self.holes + self.kept_holes:
            if s & span and math.hypot(x - hx, y - hy) - r - 0.075 < HOLE - 1e-6 and not (n == net and math.hypot(x - hx, y - hy) < 1e-6):
                return False
        for n in self.nets:
            for q, sp in routes[n].vias.items():
                d = math.hypot(x - q[0], y - q[1])
                if not (n == net and (q == skip or d < 1e-6)) and sp & span and d - 0.15 < HOLE - 1e-6:
                    return False
        return True


class Route:
    """polylines of one net: [layer, [points]] plus via sites {(x, y): set of layers}"""

    def __init__(self, net, tracks, vias, fixed):
        self.net = net
        self.hold = set()                                            # points that sit on a kept via: they carry the branch
        self.vias = {}
        for v in vias:
            self.vias.setdefault((r4(v['x']), r4(v['y'])), set()).update(G.span(v))
        seg = [(t['layer'], (r4(t['x1']), r4(t['y1'])), (r4(t['x2']), r4(t['y2']))) for t in tracks]
        for x, y, sp in fixed or []:
            for l in sp:
                best = None
                for i, (m, a, b) in enumerate(seg):
                    if m != l or a == b:
                        continue
                    dx, dy = b[0] - a[0], b[1] - a[1]
                    k = max(0.0, min(1.0, ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy)))
                    q = (r4(a[0] + k * dx), r4(a[1] + k * dy))
                    d = math.hypot(x - q[0], y - q[1])
                    if d < 0.135 and (best is None or d < best[0]):
                        best = (d, i, q)
                if best:
                    _, i, q = best
                    m, a, b = seg.pop(i)
                    seg += [(m, u, v) for u, v in ((a, q), (q, b)) if u != v]
                    self.hold.add((l, q))
        deg = {}
        for l, a, b in seg:
            for p in (a, b):
                deg[(l, p)] = deg.get((l, p), 0) + 1
        node = lambda l, p: deg[(l, p)] != 2 or p in self.vias or (l, p) in self.hold
        self.lines, left = [], list(seg)
        while left:
            i = next((i for i, (l, a, b) in enumerate(left) if node(l, a) or node(l, b)), 0)
            l, a, b = left.pop(i)
            pts = [a, b] if node(l, a) else [b, a]
            while not node(l, pts[-1]):
                j = next((j for j, (m, a, b) in enumerate(left) if m == l and pts[-1] in (a, b)), None)
                if j is None:
                    break
                m, a, b = left.pop(j)
                pts.append(b if a == pts[-1] else a)
            self.lines.append([l, pts])

    def tracks(self):
        return [t for l, pts in self.lines for t in W.line(self.net, l, WT, *pts)]

    def steps(self):
        out = []
        for (x, y), s in self.vias.items():
            i = [G.STACK.index(l) for l in s]
            out += [dict(v, span=G.span(v)) for v in W.stack(self.net, x, y, G.STACK[min(i)], G.STACK[max(i)])]
        return out

    def cost(self):
        return sum(plen(p) + BEND * (len(p) - 2) for _, p in self.lines)


def fits(world, routes, net, layer, pts, floor, ends=()):
    """0.10 everywhere; only a piece that starts in one of the fixed ends may keep the smaller gap it had there"""
    for a, b in zip(pts, pts[1:]):
        need = min(AIM, floor) if a in ends or b in ends else AIM
        if any(world.gap(net, 't', t, routes) < need - 1e-6 for t in W.line(net, layer, WT, a, b)):
            return False
    return True


def tidy(pts):
    out = [pts[0]]
    for p in pts[1:]:
        if p == out[-1]:
            continue
        if len(out) > 1:
            a, b = out[-2], out[-1]
            if abs((b[0] - a[0]) * (p[1] - b[1]) - (b[1] - a[1]) * (p[0] - b[0])) < 1e-7 and \
               (b[0] - a[0]) * (p[0] - b[0]) + (b[1] - a[1]) * (p[1] - b[1]) > 0:
                out[-1] = p
                continue
        out.append(p)
    return out


def pull(world, routes, net):
    """shortcuts inside every polyline"""
    R, moved = routes[net], False
    for ln in R.lines:
        l, again = ln[0], True
        while again:
            again = False
            pts = ln[1]
            old = plen(pts) + BEND * (len(pts) - 2)
            n = len(pts)
            for i in range(n - 2):
                for j in range(n - 1, i + 1, -1):
                    cur = pts[i:j + 1]
                    for c in two(pts[i], pts[j]) + three(pts[i], pts[j]):
                        new = tidy(pts[:i] + c + pts[j + 1:])
                        if plen(new) + BEND * (len(new) - 2) > old - 1e-4:
                            continue
                        floor = min([world.gap(net, 't', t, routes) for t in W.line(net, l, WT, *cur)])
                        if fits(world, routes, net, l, c, floor, (pts[0], pts[-1])):
                            ln[1], again, moved = new, True, True
                            break
                    if again:
                        break
                if again:
                    break
    return moved


def slide(world, routes, net, frozen):
    """move each via site (and each free junction) by up to 0.5 mm if that shortens the net"""
    R, moved = routes[net], False
    sites = list(R.vias) + sorted({p for l, pts in R.lines for p in (pts[0], pts[-1])} - set(R.vias))
    for q in sites:
        if q in frozen:
            continue
        ends = [(i, 0 if pts[0] == q else -1) for i, (l, pts) in enumerate(R.lines) if q in (pts[0], pts[-1])]
        via = q in R.vias
        if not via and len(ends) < 3:
            continue
        before = sum(plen(R.lines[i][1]) + BEND * (len(R.lines[i][1]) - 2) for i, _ in ends)
        best = None
        for dx in range(-10, 11):
            for dy in range(-10, 11):
                if not dx and not dy:
                    continue
                p = (r4(q[0] + 0.05 * dx), r4(q[1] + 0.05 * dy))
                if via and not world.hole_ok(net, p[0], p[1], R.vias[q], routes, q):
                    continue
                lines, total, ok = [], 0.0, True
                for i, e in ends:
                    pts = R.lines[i][1] if e == 0 else R.lines[i][1][::-1]
                    opt = []
                    for k in range(1, len(pts)):
                        for c in two(p, pts[k]):
                            new = tidy(c + pts[k + 1:])
                            opt.append((plen(new) + BEND * (len(new) - 2), new))
                    c = min(opt, key=lambda o: o[0])
                    lines.append((i, e, sorted(opt, key=lambda o: o[0])[:6]))
                    total += c[0]
                if total > before - 0.02 or (best and total > best[0] - 1e-6):
                    continue
                if via:
                    tmp = Route(net, [], [], None)
                    tmp.vias = {p: R.vias[q]}
                    if any(world.gap(net, 'v', v, routes) < AIM - 1e-6 for v in tmp.steps()):
                        continue
                got, tot = [], 0.0
                for i, e, opt in lines:
                    for c, new in opt:
                        if fits(world, routes, net, R.lines[i][0], new, AIM):
                            got.append((i, new if e == 0 else new[::-1]))
                            tot += c
                            break
                    else:
                        ok = False
                        break
                if ok and tot < before - 0.02 and (best is None or tot < best[0]):
                    best = (tot, p, got)
        if best:
            _, p, got = best
            for i, new in got:
                R.lines[i][1] = new
            if via:
                R.vias[p] = R.vias.get(p, set()) | R.vias.pop(q)
            R.lines = [ln for ln in R.lines if len(ln[1]) > 1]
            moved = True
    return moved


def main():
    src, dst = sys.argv[1], sys.argv[2]
    sig = BLD.load_sig(src)
    nets = sorted({t['net'] for t in sig['tracks']})
    base = BLD.base()
    M0, _ = BLD.apply(base, BLD.plan(base, dict(sig, tracks=[], vias=[])))
    world = World(M0, nets)
    routes = {n: Route(n, [t for t in sig['tracks'] if t['net'] == n], [v for v in sig['vias'] if v['net'] == n],
                       [(v[0], v[1], v[3]) for v in world.kept_holes if v[4] == n]) for n in nets}
    pads = [p for p in M0['pads'] if p['ref'] == 'X3']
    c0 = sum(R.cost() for R in routes.values())
    for rnd in range(6):
        ch = False
        for n in nets:
            R = routes[n]
            frozen = {p for _, p in R.hold} | world.ends[n] | {
                q for q in R.vias if any(p['net'] == n and 'Top Layer' in R.vias[q] and G.C.pad_point(p, *q) < 1e-6 for p in pads)}
            ch |= pull(world, routes, n)
            ch |= slide(world, routes, n, frozen)
        now = routes.values()
        print('round %d cost %.2f -> %.2f, tracks %d' % (rnd, c0, sum(R.cost() for R in now), sum(len(R.tracks()) for R in now)), flush=True)
        if not ch:
            break
    strip = lambda v: {k: v[k] for k in ('net', 'x', 'y', 'size', 'hole', 'from', 'to')}
    out = {'rip_t': sorted([list(q) for q in sig['rip_t']], key=str), 'rip_v': sorted([list(q) for q in sig['rip_v']], key=str),
           'tracks': [t for n in nets for t in routes[n].tracks()], 'vias': [strip(v) for n in nets for v in routes[n].steps()]}
    with open(dst, 'w', newline='\n') as f:
        json.dump(out, f, indent=0)


if __name__ == '__main__':
    main()
