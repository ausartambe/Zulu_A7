"""hc.py: hand-copper helpers for strategy C (read-only on the project; used by C/scripts/*.py).

Exact checks of NEW copper against a board model with the rev2 judge's rules (router.clearance incl. SDRAM-D0..15,
hole-to-hole 0.24 incl. other-net drilled pads as circles, same-net pad holes skipped as judge does), the edge
(default 0.40 = router EDGE for new copper), and the owner rule: no THROUGH via whose land overlaps an SMD pad.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
C_DIR = os.path.dirname(HERE)
REV3 = os.path.dirname(C_DIR)
PREP = os.path.join(REV3, 'prep')
TOOLS = os.path.abspath(os.path.join(REV3, '..', '..'))
sys.path.insert(0, TOOLS)
sys.path.insert(0, os.path.join(TOOLS, 'route', 'rev2', 'judge'))
import route_conn as RC  # noqa: E402
import router as R  # noqa: E402
import judge as J  # noqa: E402

R.SDRAM |= {'SDRAM-D%d' % i for i in range(16)}
STACK = R.STACK
L = {'T': 'Top Layer', 'L2': 'L2-GND', 'L3': 'L3-SIG', 'L4': 'L4-SIG', 'L5': 'L5-VCC3V3', 'B': 'Bottom Layer'}
VT = {   # via kinds -> list of (from, to, size, hole)
    'uvt': [('Top Layer', 'L2-GND', 0.30, 0.15)],
    'uvb': [('L5-VCC3V3', 'Bottom Layer', 0.30, 0.15)],
    'st': [('Top Layer', 'L2-GND', 0.30, 0.15), ('L2-GND', 'L3-SIG', 0.30, 0.15)],
    'sb': [('L4-SIG', 'L5-VCC3V3', 0.30, 0.15), ('L5-VCC3V3', 'Bottom Layer', 0.30, 0.15)],
    'bur': [('L3-SIG', 'L4-SIG', 0.27, 0.15)],
    'thr': [('Top Layer', 'Bottom Layer', 0.35, 0.20)],
    'tie': [('Top Layer', 'L2-GND', 0.30, 0.15), ('L2-GND', 'L3-SIG', 0.30, 0.15), ('L3-SIG', 'L4-SIG', 0.27, 0.15),
            ('L4-SIG', 'L5-VCC3V3', 0.30, 0.15)],
    'bgnd': [('L5-VCC3V3', 'Bottom Layer', 0.30, 0.15), ('L4-SIG', 'L5-VCC3V3', 0.30, 0.15),
             ('L3-SIG', 'L4-SIG', 0.27, 0.15), ('L2-GND', 'L3-SIG', 0.30, 0.15)],
}


def span(v):
    if 'span' in v:
        return list(v['span'])
    return STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]


def load(path):
    M = json.load(open(path))
    for v in M['vias']:
        v['span'] = span(v)
    return M


def T(net, lay, w, *pts):
    """a polyline -> tracks"""
    out = []
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        out.append({'net': net, 'layer': L.get(lay, lay), 'w': w, 'x1': round(x1, 4), 'y1': round(y1, 4),
                    'x2': round(x2, 4), 'y2': round(y2, 4)})
    return out


def V(net, kind, x, y):
    return [{'net': net, 'x': round(x, 4), 'y': round(y, 4), 'size': s, 'hole': h, 'from': a, 'to': b,
             'span': STACK[STACK.index(a):STACK.index(b) + 1]} for a, b, s, h in VT[kind]]


def tkey(t):
    a = (round(t['x1'], 3), round(t['y1'], 3))
    b = (round(t['x2'], 3), round(t['y2'], 3))
    return (t['net'], t['layer'], round(t['w'], 3), tuple(sorted((a, b))))


def vkey(v):
    s = span(v)
    return (v['net'], round(v['x'], 3), round(v['y'], 3), s[0], s[-1])


def find_tracks(M, net=None, layer=None, near=None, tol=0.01):
    out = []
    for t in M['tracks']:
        if net and t['net'] != net:
            continue
        if layer and t['layer'] != L.get(layer, layer):
            continue
        if near:
            x, y = near
            if RC.seg_dist(t['x1'], t['y1'], t['x2'], t['y2'], x, y) > tol:
                continue
        out.append(t)
    return out


def find_vias(M, net=None, near=None, tol=0.01):
    return [v for v in M['vias'] if (not net or v['net'] == net) and
            (not near or math.hypot(v['x'] - near[0], v['y'] - near[1]) <= tol)]


def apply(M, rm_t=(), rm_v=(), add_t=(), add_v=()):
    rk = {tkey(t) for t in rm_t}
    rv = {vkey(v) for v in rm_v}
    N = dict(M)
    N['tracks'] = [t for t in M['tracks'] if tkey(t) not in rk] + [dict(t) for t in add_t]
    N['vias'] = [v for v in M['vias'] if vkey(v) not in rv] + [dict(v, span=span(v)) for v in add_v]
    miss_t = len(rk - {tkey(t) for t in M['tracks']})
    miss_v = len(rv - {vkey(v) for v in M['vias']})
    if miss_t or miss_v:
        raise SystemExit('apply: %d tracks / %d vias to remove not found' % (miss_t, miss_v))
    return N


def _items(M, layer):
    for p in M['pads']:
        ls = p['layers'] or (STACK if p['drill'] > 0 else [])
        if layer in ls:
            yield 'p', p
    for t in M['tracks']:
        if t['layer'] == layer:
            yield 't', t
    for v in M['vias']:
        if layer in v['span']:
            yield 'v', v


def edge_gap(M, k, o):
    """min distance to the board edge (negative inside the 1.2 mm corner squares, as judge's edge_ok_pt)"""
    W, H = M['board']['w'], M['board']['h']
    if k == 't':
        pts = [(o['x1'], o['y1']), (o['x2'], o['y2'])]
        r = o['w'] / 2
    else:
        pts = [(o['x'], o['y'])]
        r = o['size'] / 2
    g = 99
    for x, y in pts:
        g = min(g, x - r, y - r, W - x - r, H - y - r)
        for cx, cy in ((0, 0), (W, 0), (0, H), (W, H)):
            if abs(x - cx) < 1.2 + r and abs(y - cy) < 1.2 + r:
                g = -1
    return g


class Index:
    """per-layer spatial hash of the model's objects (cell 0.5 mm)"""
    CELL = 0.5

    def __init__(self, M):
        self.M = M
        self.g = {l: {} for l in STACK}
        for k, lst in (('p', M['pads']), ('t', M['tracks']), ('v', M['vias'])):
            for o in lst:
                self.add(k, o)

    def layers(self, k, o):
        if k == 'p':
            return o['layers'] or (STACK if o['drill'] > 0 else [])
        if k == 't':
            return [o['layer']]
        return o.get('span') or span(o)

    def add(self, k, o):
        x0, y0, x1, y1 = J.bbox(k, o)
        c = self.CELL
        for l in self.layers(k, o):
            G = self.g[l]
            for gx in range(int(math.floor(x0 / c)), int(math.floor(x1 / c)) + 1):
                for gy in range(int(math.floor(y0 / c)), int(math.floor(y1 / c)) + 1):
                    G.setdefault((gx, gy), []).append((k, o))

    def near(self, layer, box, marg=0.6):
        x0, y0, x1, y1 = box
        c = self.CELL
        seen = set()
        G = self.g[layer]
        for gx in range(int(math.floor((x0 - marg) / c)), int(math.floor((x1 + marg) / c)) + 1):
            for gy in range(int(math.floor((y0 - marg) / c)), int(math.floor((y1 + marg) / c)) + 1):
                for k, o in G.get((gx, gy), ()):
                    if id(o) not in seen:
                        seen.add(id(o))
                        yield k, o


def check(M, new_t=(), new_v=(), edge=0.40, verbose=True, idx=None):
    """exact violations of the new items against everything else in M (+ the other new items).
    The new items may or may not already be in M."""
    bad = []
    for v in new_v:
        v.setdefault('span', span(v))
    if idx is None:
        idx = Index(M)
    ids_in = set()
    for k, o in (('t', t) for t in new_t):
        ids_in.add(id(o))
    newobjs = [('t', t) for t in new_t] + [('v', v) for v in new_v]

    def cands(layer, k, o):
        seen = set()
        for kk, oo in idx.near(layer, J.bbox(k, o)):
            seen.add(id(oo))
            yield kk, oo
        for kk, oo in newobjs:
            if id(oo) not in seen and layer in idx.layers(kk, oo):
                yield kk, oo

    def cl(a, b, l):
        return max(R.clearance(a or '', l), R.clearance(b or '', l))
    for t in new_t:
        if t['w'] < R.width(t['net'], t['layer']) - 1e-6 and t['net'] not in ('GND',):
            bad.append('width %s %s %.4f < %.4f' % (t['net'], t['layer'], t['w'], R.width(t['net'], t['layer'])))
        for k, o in cands(t['layer'], 't', t):
            if o is t or (o.get('net') and o['net'] == t['net']):
                continue
            g = J.gap('t', t, k, o)
            c = cl(t['net'], o.get('net'), t['layer'])
            if g < c - 1e-4:
                bad.append('clr %.4f<%.2f %s | %s %s' % (g, c, J.desc('t', t), k, J.desc(k, dict(o, span=span(o)) if k == 'v' else o)))
        if edge_gap(M, 't', t) < edge - 1e-4:
            bad.append('edge %.3f %s' % (edge_gap(M, 't', t), J.desc('t', t)))
    smd = [p for p in M['pads'] if not p['drill'] and p['layers']]
    allv = list(M['vias']) + [v for v in new_v if not any(v is u for u in M['vias'])]
    for v in new_v:
        v.setdefault('span', span(v))
        sp = v['span']
        for l in sp:
            for k, o in cands(l, 'v', v):
                if o is v or (o.get('net') and o['net'] == v['net']):
                    continue
                g = J.gap('v', v, k, o)
                c = cl(v['net'], o.get('net'), l)
                if g < c - 1e-4:
                    bad.append('clr %.4f<%.2f %s on %s | %s %s' % (g, c, J.desc('v', v), l, k, J.desc(k, dict(o, span=span(o)) if k == 'v' else o)))
        for o in allv:
            if o is v or abs(o['x'] - v['x']) > 1 or abs(o['y'] - v['y']) > 1:
                continue
            if not (set(span(o)) & set(sp)):
                continue
            dd = math.hypot(o['x'] - v['x'], o['y'] - v['y'])
            if dd < 1e-6:
                continue
            d = dd - o['hole'] / 2 - v['hole'] / 2
            if d < R.HOLE_HOLE - 1e-4:
                bad.append('hole %.4f %s | %s' % (d, J.desc('v', v), J.desc('v', dict(o, span=span(o)))))
        for p in M['pads']:
            if p['drill'] > 0 and not (p['net'] and p['net'] == v['net']):
                d = math.hypot(p['x'] - v['x'], p['y'] - v['y']) - p['drill'] / 2 - v['hole'] / 2
                if d < R.HOLE_HOLE - 1e-4:
                    bad.append('hole-pad %.4f %s | %s-%s' % (d, J.desc('v', v), p['ref'], p['pad']))
        if edge_gap(M, 'v', v) < edge - 1e-4:
            bad.append('edge %.3f %s' % (edge_gap(M, 'v', v), J.desc('v', v)))
        if sp == STACK and J.via_pad_hits(v, smd):
            bad.append('THROUGH via in SMD pad %s %s' % (J.desc('v', v), J.via_pad_hits(v, smd)))
    bad = sorted(set(bad))
    if verbose:
        for b in bad:
            print('  VIOL', b)
    return bad


def vsearch(M, net, kind, cx, cy, rad=0.6, step=0.025, idx=None, extra_t=(), n=8, want=None):
    """legal positions for a via stack of `kind` near (cx, cy), nearest first; extra_t: tracks that must be legal too
    (a function (x, y) -> list of tracks)"""
    idx = idx or Index(M)
    out = []
    k = int(rad / step)
    pts = sorted(((i * step, j * step) for i in range(-k, k + 1) for j in range(-k, k + 1)
                  if math.hypot(i * step, j * step) <= rad + 1e-9), key=lambda p: math.hypot(*p))
    for dx, dy in pts:
        x, y = round(cx + dx, 4), round(cy + dy, 4)
        vs = V(net, kind, x, y)
        ts = extra_t(x, y) if callable(extra_t) else []
        if not check(M, ts, vs, verbose=False, idx=idx):
            out.append((x, y))
            if len(out) >= n:
                break
    return out


def opens(M):
    oc = RC.open_count(RC.islands(M))
    return oc


def tlen(t):
    return math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1'])


def show(M, x0, y0, x1, y1, layers=None, nets=None):
    layers = [L.get(l, l) for l in layers] if layers else None
    for t in M['tracks']:
        if (layers is None or t['layer'] in layers) and (nets is None or t['net'] in nets) and \
                max(t['x1'], t['x2']) > x0 and min(t['x1'], t['x2']) < x1 and max(t['y1'], t['y2']) > y0 and \
                min(t['y1'], t['y2']) < y1:
            print('  T %-13s %-6s w%.3f (%.4f,%.4f)-(%.4f,%.4f)' % (t['net'], t['layer'][:6], t['w'], t['x1'], t['y1'],
                                                                   t['x2'], t['y2']))
    for v in M['vias']:
        if (layers is None or set(v['span']) & set(layers)) and (nets is None or v['net'] in nets) and \
                x0 < v['x'] < x1 and y0 < v['y'] < y1:
            print('  V %-13s (%.4f,%.4f) %s-%s %.2f/%.2f' % (v['net'], v['x'], v['y'], v['span'][0][:3],
                                                             v['span'][-1][:3], v['size'], v['hole']))
    for p in M['pads']:
        pl = p['layers'] or STACK
        if (layers is None or set(pl) & set(layers)) and (nets is None or p['net'] in nets) and \
                x0 < p['x'] < x1 and y0 < p['y'] < y1:
            print('  P %s-%s %s (%.4f,%.4f) %.3fx%.3f %s %s' % (p['ref'], p['pad'], p['net'], p['x'], p['y'], p['w'],
                                                               p['h'], p['shape'], pl[0][:3] if len(pl) < 6 else 'ALL'))
