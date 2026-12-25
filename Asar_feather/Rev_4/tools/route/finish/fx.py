"""fx.py -- Asar Rev 4 finishing pass, offline: base + part files -> model; a raster forecast of the Top / Bottom GND fill and the supply
areas; ties to L2; pictures.  A MODEL of Altium's pour, not Altium: the saved board is checked again after the pour.

    python -B fx.py stat  CFG.json PART.json ...            fill pieces per layer: area, ties, pieces with fewer than two ties
    python -B fx.py show  CFG.json OUT.png LAYER PART.json ...

Base   tools/route/human_route/saved_model.json (the saved Rev 4 board b2df0b2c).
PART   {"name", "remove": [track], "remove_vias": [via], "tracks": [...], "vias": [{net x y size hole span | from to}],
        "pads_remove": [ref], "pads": [pad as in the model], "fids": [{"name", "layer", "x", "y", "keep"}],
        "polys": [{"name", "net", "layer", "clr", "outline": [[x, y], ...]}]}   (mm, origin lower left, seen from the top)
CFG    {"gap": .20, "gap_th": .25, "gap_usb": .30, "gap_nets": {"NET": g}, "gap_refs": {"REF": g}, "edge": .40, "neck": .20, "amin": .80,
        "hole_keep": 2.50, "keepout": {"Top Layer": [[x0, y0, x1, y1, "why"]], "Bottom Layer": [...]}}
       a fiducial keeps the fill at its "keep" radius (mm from the dot centre) on its layer
Grid 0.02 mm.  GND pads join the fill (relief spokes are not drawn).  A tie = a GND via in the piece with a vertical path to L2-GND
(lasers, buried vias, staggers, short inner tracks; not a route over an outer layer).
"""
import json
import os
import sys

import numpy as np
from scipy import ndimage

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/')
HR = HERE + '/../human_route'
sys.path.insert(0, HR + '/lib')
import geo as G  # noqa: E402

CELL = 0.02
T, B = 'Top Layer', 'Bottom Layer'
KO_X3 = json.load(open(HERE + '/../x3_molex/final/keepouts.json'))['areas']
HOLES = [(p['x'], p['y'], p['drill']) for p in G.FACTS['clearance']['npth_pads']]
USB = ('USB_D_P', 'USB_D_N')
EIGHT = np.ones((3, 3))


def span(v):
    if 'span' in v:
        return v['span']
    i, j = G.STACK.index(v['from']), G.STACK.index(v['to'])
    return G.STACK[min(i, j):max(i, j) + 1]


r3 = lambda v: round(v + 0.0, 3)
tkey = lambda t: (t['net'], t['layer'], r3(t['w'])) + tuple(sorted([(r3(t['x1']), r3(t['y1'])), (r3(t['x2']), r3(t['y2']))]))
vkey = lambda v: (v['net'], r3(v['x']), r3(v['y']), span(v)[0], span(v)[-1])


def load(parts):
    M = json.load(open(HR + '/saved_model.json'))
    M['polys'] = []
    for f in parts:
        P = json.load(open(f)) if isinstance(f, str) else f
        rt = {tkey(t) for t in P.get('remove', [])}
        rv = {vkey(v) for v in P.get('remove_vias', [])}
        n0t, n0v = len(M['tracks']), len(M['vias'])
        M['tracks'] = [t for t in M['tracks'] if tkey(t) not in rt]
        M['vias'] = [v for v in M['vias'] if vkey(v) not in rv]
        assert n0t - len(M['tracks']) == len(rt) and n0v - len(M['vias']) == len(rv), (P.get('name'), 'removal not found')
        M['tracks'] += [dict(t, new=P.get('name')) for t in P.get('tracks', [])]
        M['vias'] += [dict(v, span=span(v), new=P.get('name')) for v in P.get('vias', [])]
        M['polys'] += [dict(p, part=P.get('name')) for p in P.get('polys', [])]
        gone = set(P.get('pads_remove', []))
        assert all(any(q['ref'] == r for q in M['pads']) for r in gone), (P.get('name'), 'pad owner not found')
        M['pads'] = [q for q in M['pads'] if q['ref'] not in gone] + [dict(q, new=P.get('name')) for q in P.get('pads', [])]
        M.setdefault('fids', []).extend(P.get('fids', []))
    M.setdefault('fids', [])
    return M


class Grid:
    def __init__(s, M):
        s.W, s.H = M['board']['w'], M['board']['h']
        s.nx, s.ny = int(s.W / CELL) + 1, int(s.H / CELL) + 1
        s.X, s.Y = np.meshgrid(np.arange(s.nx) * CELL, np.arange(s.ny) * CELL)

    def empty(s):
        return np.zeros((s.ny, s.nx), bool)

    def win(s, x0, y0, x1, y1):
        i0, i1 = max(0, int(x0 / CELL) - 1), min(s.nx, int(x1 / CELL) + 2)
        j0, j1 = max(0, int(y0 / CELL) - 1), min(s.ny, int(y1 / CELL) + 2)
        return slice(j0, j1), slice(i0, i1)

    def seg(s, a, x0, y0, x1, y1, r):
        """mark everything within r of the segment"""
        sl = s.win(min(x0, x1) - r, min(y0, y1) - r, max(x0, x1) + r, max(y0, y1) + r)
        xx, yy = s.X[sl], s.Y[sl]
        dx, dy = x1 - x0, y1 - y0
        L2 = dx * dx + dy * dy
        t = 0.0 if L2 == 0 else np.clip(((xx - x0) * dx + (yy - y0) * dy) / L2, 0, 1)
        a[sl] |= (xx - x0 - t * dx) ** 2 + (yy - y0 - t * dy) ** 2 <= r * r

    def rect(s, a, x, y, w, h, r):
        sl = s.win(x - w / 2 - r, y - h / 2 - r, x + w / 2 + r, y + h / 2 + r)
        dx = np.maximum(np.abs(s.X[sl] - x) - w / 2, 0)
        dy = np.maximum(np.abs(s.Y[sl] - y) - h / 2, 0)
        a[sl] |= dx * dx + dy * dy <= r * r

    def poly(s, a, pts):
        from matplotlib.path import Path
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        sl = s.win(min(xs), min(ys), max(xs), max(ys))
        q = np.c_[s.X[sl].ravel(), s.Y[sl].ravel()]
        a[sl] |= Path(pts).contains_points(q).reshape(s.X[sl].shape)

    def pad(s, a, p, r):
        c = G.capsule(p)
        if c is not None:
            s.seg(a, c[0], c[1], c[2], c[3], c[4] + r)
        elif G.C.pad_round(p):
            s.seg(a, p['x'], p['y'], p['x'], p['y'], min(p['w'], p['h']) / 2 + r)
        else:
            s.rect(a, p['x'], p['y'], p['w'], p['h'], r)

    def board(s, setback):
        a = (s.X >= setback) & (s.X <= s.W - setback) & (s.Y >= setback) & (s.Y <= s.H - setback)
        for c in G.ARCS:
            q = G._corner_box(c, s.W, s.H)
            m = (s.X >= q[0]) & (s.X <= q[2]) & (s.Y >= q[1]) & (s.Y <= q[3])
            a &= ~m | (np.hypot(s.X - c['cx'], s.Y - c['cy']) <= c['r'] - setback)
        return a


def edt(a):
    """distance (mm) of every cell to the nearest True cell of a"""
    return ndimage.distance_transform_edt(~a) * CELL if a.any() else np.full(a.shape, 99.)


def foreign(g, M, L, net, cfg):
    """cells closer to foreign copper than the fill may come, on layer L"""
    a = g.empty()
    gap, gth, gusb, gn, gr = cfg['gap'], cfg['gap_th'], cfg['gap_usb'], cfg.get('gap_nets', {}), cfg.get('gap_refs', {})
    gg = lambda n, base: max(base, gn.get(n, 0))
    for t in M['tracks']:
        if t['layer'] == L and t['net'] != net:
            g.seg(a, t['x1'], t['y1'], t['x2'], t['y2'], t['w'] / 2 + gg(t['net'], gusb if t['net'] in USB else gap))
    for v in M['vias']:
        if L in v['span'] and v['net'] != net:
            g.seg(a, v['x'], v['y'], v['x'], v['y'], v['size'] / 2 + gg(v['net'], gap))
    for p in M['pads']:
        if p['drill'] > 0 and not p['plated']:
            continue
        if L in G.pad_layers(p) and p['net'] != net:
            g.pad(a, p, max(gr.get(p['ref'], 0), gg(p['net'], gth if p['drill'] > 0 else (gusb if p['net'] in USB else gap))))
    for q in M['polys']:
        if q['layer'] == L and q['net'] != net:
            m = g.empty()
            g.poly(m, q['outline'])
            a |= edt(m) <= max(gap, q.get('clr', gap))
    for f in M.get('fids', []):
        if f['layer'] == L:
            g.seg(a, f['x'], f['y'], f['x'], f['y'], f['keep'])
    return a


def own(g, M, L, net):
    a = g.empty()
    for t in M['tracks']:
        if t['layer'] == L and t['net'] == net:
            g.seg(a, t['x1'], t['y1'], t['x2'], t['y2'], t['w'] / 2)
    for v in M['vias']:
        if L in v['span'] and v['net'] == net:
            g.seg(a, v['x'], v['y'], v['x'], v['y'], v['size'] / 2)
    for p in M['pads']:
        if L in G.pad_layers(p) and p['net'] == net and not (p['drill'] > 0 and not p['plated']):
            g.pad(a, p, 0.0)
    return a


def region(g, M, L, cfg):
    """where the GND fill of L may pour (before necks, islands and dead copper)"""
    a = g.board(cfg['edge'])
    for x, y, d in HOLES:
        a &= np.hypot(g.X - x, g.Y - y) >= cfg['hole_keep']
    for z in cfg['keepout'].get(L, []):
        a &= ~((g.X > z[0]) & (g.X < z[2]) & (g.Y > z[1]) & (g.Y < z[3]))
    if L == B:
        for z in KO_X3:
            a &= ~((g.X > z[0] - cfg['gap']) & (g.X < z[2] + cfg['gap']) & (g.Y > z[1] - cfg['gap']) & (g.Y < z[3] + cfg['gap']))
    return a


def ties(M, L):
    """GND vias on L with a vertical path to L2-GND: through GND vias and GND tracks of the inner layers only"""
    obj = [('v', v) for v in M['vias'] if v['net'] == 'GND'] + \
          [('t', t) for t in M['tracks'] if t['net'] == 'GND' and t['layer'] not in (T, B)]
    up = list(range(len(obj)))

    def root(i):
        while up[i] != i:
            up[i] = up[up[i]]
            i = up[i]
        return i
    cell = {}
    for i, (k, o) in enumerate(obj):
        b = G.bbox(k, o)
        for x in range(int(b[0] / .5), int(b[2] / .5) + 1):
            for y in range(int(b[1] / .5), int(b[3] / .5) + 1):
                cell.setdefault((x, y), []).append(i)
    for c in cell.values():
        for ii, i in enumerate(c):
            for j in c[ii + 1:]:
                (ka, a), (kb, b) = obj[i], obj[j]
                if (G.layers_of(ka, a) & G.layers_of(kb, b)) - {T, B} and G.gap(ka, a, kb, b) <= 1e-6:
                    up[root(i)] = root(j)
    l2 = {root(i) for i, (k, o) in enumerate(obj) if 'L2-GND' in G.layers_of(k, o)}
    return [o for i, (k, o) in enumerate(obj) if k == 'v' and L in o['span'] and root(i) in l2]


def fill(M, L, cfg, g=None):
    """the forecast: bool copper of the GND fill on L, its labels (with the own copper it merges with), kept flags, areas"""
    g = g or Grid(M)
    a = region(g, M, L, cfg) & ~foreign(g, M, L, 'GND', cfg)
    r = cfg['neck'] / 2 / CELL                                   # neck removal: an opening by a disc of the neck width
    core = ndimage.distance_transform_edt(np.pad(a, 1))[1:-1, 1:-1] > r
    a = ndimage.distance_transform_edt(~core) <= r
    o = own(g, M, L, 'GND')
    lab, n = ndimage.label(a | o, structure=EIGHT)
    area = ndimage.sum(a, lab, np.arange(n + 1)) * CELL * CELL
    keep = np.zeros(n + 1, bool)
    keep[np.unique(lab[o & (lab > 0)])] = True                   # RemoveDead: a piece that touches no GND object goes
    keep &= area >= cfg['amin']                                  # RemoveIslandsByArea
    keep[0] = False
    return g, a & keep[lab], lab, keep, area


def stat(M, cfg, L, quiet=False):
    g, f, lab, keep, area = fill(M, L, cfg)
    tied = {}
    for v in ties(M, L):
        q = lab[int(round(v['y'] / CELL)), int(round(v['x'] / CELL))]
        if q and keep[q]:
            tied.setdefault(int(q), []).append(v)
    out = []
    for q in range(1, len(keep)):
        if keep[q]:
            ys, xs = np.nonzero((lab == q) & f)
            out.append({'piece': q, 'mm2': round(float(area[q]), 2), 'ties': len(tied.get(q, [])),
                        'box': [round(float(xs.min()) * CELL, 2), round(float(ys.min()) * CELL, 2),
                                round(float(xs.max()) * CELL, 2), round(float(ys.max()) * CELL, 2)]})
    out.sort(key=lambda d: -d['mm2'])
    if not quiet:
        print('%s: %.1f mm2 of fill in %d pieces; %d with no tie to L2, %d with one' % (
            L, sum(d['mm2'] for d in out), len(out), sum(1 for d in out if d['ties'] == 0), sum(1 for d in out if d['ties'] == 1)))
        for d in out:
            if d['ties'] < 2:
                print('   piece %4d  %6.2f mm2  ties %d  box %s' % (d['piece'], d['mm2'], d['ties'], d['box']))
    return g, f, lab, out


def show(M, cfg, png, L):
    from PIL import Image
    g, f, lab, out = stat(M, cfg, L, quiet=True)
    img = np.full((g.ny, g.nx, 3), 245, np.uint8)
    o = own(g, M, L, 'GND')
    fo = foreign(g, M, L, 'GND', dict(cfg, gap=0, gap_th=0, gap_usb=0, gap_nets={}))
    img[f] = (120, 170, 120)
    img[o] = (40, 110, 40)
    img[fo] = (190, 120, 60)
    tv = g.empty()
    for v in ties(M, L):
        g.seg(tv, v['x'], v['y'], v['x'], v['y'], v['size'] / 2)
    img[tv] = (20, 20, 160)
    Image.fromarray(img[::-1]).resize((g.nx * 2, g.ny * 2), Image.NEAREST).save(png)
    print(png)


if __name__ == '__main__':
    cmd, cfg = sys.argv[1], json.load(open(sys.argv[2]))
    if cmd == 'stat':
        M = load(sys.argv[3:])
        for L in (T, B):
            stat(M, cfg, L)
    elif cmd == 'show':
        show(load(sys.argv[5:]), cfg, sys.argv[3], sys.argv[4])
