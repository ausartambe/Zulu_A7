"""rd.py -- read-only reader + rasteriser for the Asar Rev 4 finishing-pass review (independent DFM/DFA check, 2026-12-24).

Reads a PcbDoc with olefile (never writes it): pads (per-layer size/shape, rotation, mask/paste expansion and the manual flags),
vias, tracks (copper + overlay), copper regions (poured polygon pieces, teardrops, planes, cut-outs) via ../regions.py, texts.
Board frame mm, origin lower-left (this board's origin is 0, 0), y up.
"""
import tempfile
import math
import os
import struct
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/')
sys.path.insert(0, HERE + '/..')
import regions  # noqa: E402  (finish/regions.py, read-only reader)

ROOT = HERE + '/../../../..'
SAVED = ROOT + '/Asar_feather.PrjPcb/asar_feather.PcbDoc'
BEFORE = ROOT + '/backups/pre-finish_2026-12-24/asar_feather.PcbDoc'
SCR = os.path.join(os.environ.get('ASAR_FINISH_SCRATCH', os.path.join(tempfile.gettempdir(), 'asar_finish')), 'saved_check') + '/'
U = 2.54e-6
LAYID = {1: 'Top Layer', 4: 'L2-GND', 2: 'L3-SIG', 3: 'L4-SIG', 5: 'L5-VCC3V3', 32: 'Bottom Layer', 74: 'Multi-Layer',
         33: 'Top Overlay', 34: 'Bottom Overlay', 35: 'Top Paste', 36: 'Bottom Paste', 37: 'Top Solder', 38: 'Bottom Solder'}
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
W, H = 50.8, 22.86
HOLES = [(2.54, 2.54), (2.54, 20.32), (48.26, 2.54), (48.26, 20.32)]
CORNER_R = 2.54
TABS = [[2.6, 0, 5.2, 1.0, 'tab S-W'], [45.6, 0, 48.2, 1.0, 'tab S-E'], [2.6, 21.86, 6.0, 22.86, 'tab N-W'],
        [45.6, 21.86, 48.2, 22.86, 'tab N-E'], [0, 2.6, 1.0, 5.2, 'tab W']]


def _subrecs(d, i, n):
    out = []
    for _ in range(n):
        k = struct.unpack_from('<I', d, i)[0]
        out.append(d[i + 4:i + 4 + k])
        i += 4 + k
    return out, i


def _simple(d, kind):
    i = 0
    while i + 5 <= len(d):
        t = d[i]
        n = struct.unpack_from('<I', d, i + 1)[0]
        b = d[i + 5:i + 5 + n]
        i += 5 + n
        if t == kind:
            yield b


def load(path):
    import olefile
    o = olefile.OleFileIO(path)
    st = lambda s: o.openstream(s + '/Data').read()
    nets = [regions.props(r).get('NAME', '') for r in regions.recs(st('Nets6'))]
    comps = [regions.props(r) for r in regions.recs(st('Components6'))]
    cref = [c.get('SOURCEDESIGNATOR', '') for c in comps]
    I = lambda b, k: struct.unpack_from('<i', b, k)[0] * U
    # pads
    d = st('Pads6')
    pads, i = [], 0
    while i < len(d):
        n = struct.unpack_from('<I', d, i + 1)[0]
        name = d[i + 6:i + 6 + d[i + 5]].decode('latin1')
        i += 5 + n
        subs, i = _subrecs(d, i, 5)
        b = subs[3]
        net = struct.unpack_from('<H', b, 3)[0]
        c = struct.unpack_from('<H', b, 7)[0]
        lay = LAYID.get(b[0], b[0])
        pads.append(dict(ref=None if c == 0xFFFF else cref[c], pad=name, layer=lay, net=nets[net] if net < len(nets) else None,
                         x=I(b, 13), y=I(b, 17),
                         top=(I(b, 21), I(b, 25), b[49]), mid=(I(b, 29), I(b, 33), b[50]), bot=(I(b, 37), I(b, 41), b[51]),
                         hole=I(b, 45), rot=struct.unpack_from('<d', b, 52)[0], plated=bool(b[60]) if len(b) > 60 else True,
                         paste=I(b, 86), mask=I(b, 90), flags=(b[101], b[102]) if len(b) > 102 else None, raw=bytes(b)))
    vias = []
    for b in _simple(st('Vias6'), 3):
        net = struct.unpack_from('<H', b, 3)[0]
        a, z = sorted((STACK.index(LAYID[b[29]]), STACK.index(LAYID[b[30]])))
        vias.append(dict(net=nets[net] if net < len(nets) else None, x=I(b, 13), y=I(b, 17), size=I(b, 21), hole=I(b, 25),
                         span=STACK[a:z + 1], raw=bytes(b)))
    tracks = []
    for b in _simple(st('Tracks6'), 4):
        net = struct.unpack_from('<H', b, 3)[0]
        c = struct.unpack_from('<H', b, 7)[0]
        tracks.append(dict(layer=LAYID.get(b[0], b[0]), net=nets[net] if net < len(nets) else None,
                           comp=None if c == 0xFFFF else cref[c], x1=I(b, 13), y1=I(b, 17), x2=I(b, 21), y2=I(b, 25), w=I(b, 29)))
    arcs = []
    for b in _simple(st('Arcs6'), 1):
        c = struct.unpack_from('<H', b, 7)[0]
        arcs.append(dict(layer=LAYID.get(b[0], b[0]), comp=None if c == 0xFFFF else cref[c], x=I(b, 13), y=I(b, 17), r=I(b, 21),
                         a0=struct.unpack_from('<d', b, 25)[0], a1=struct.unpack_from('<d', b, 33)[0], w=I(b, 41)))
    fills = []
    for b in _simple(st('Fills6'), 6):
        c = struct.unpack_from('<H', b, 7)[0]
        fills.append(dict(layer=LAYID.get(b[0], b[0]), comp=None if c == 0xFFFF else cref[c],
                          box=[v * U for v in struct.unpack_from('<4i', b, 13)]))
    texts = []
    d = st('Texts6')
    i = 0
    while i + 5 <= len(d):
        i += 1
        (b, s), i = _subrecs(d, i, 2)
        c = struct.unpack_from('<H', b, 7)[0]
        txt = s[1:1 + s[0]].decode('latin-1', 'replace') if s else ''
        shown = True
        owner = None
        if c != 0xFFFF:
            owner = cref[c]
            shown = comps[c].get('NAMEON' if b[41] == 1 else 'COMMENTON') == 'TRUE'
        texts.append(dict(layer=LAYID.get(b[0], b[0]), text=txt, owner=owner, shown=shown, x=I(b, 13), y=I(b, 17), h=I(b, 21),
                          rot=round(struct.unpack_from('<d', b, 27)[0]) % 360, stroke=I(b, 36), mirror=b[35]))
    o.close()
    R, P, _ = regions.load(path)
    R = [r for r in R if r['stream'] == 'ShapeBasedRegions6']
    for r in R:
        r['pname'] = P[r['poly']]['name'] if r['poly'] is not None and r['poly'] < len(P) else None
    return dict(pads=pads, vias=vias, tracks=tracks, arcs=arcs, fills=fills, texts=texts, regions=R, polys=P,
                comps=comps, nets=nets)


def pad_on(p, L):
    """(sx, sy, shape) of pad p on copper layer L, or None"""
    if p['layer'] == 'Multi-Layer':
        if L == 'Top Layer':
            return p['top']
        if L == 'Bottom Layer':
            return p['bot']
        return p['mid']
    return p['top'] if p['layer'] == L else None


def pad_poly(p, L, grow=0.0, n=24):
    """outline points of pad p on layer L grown by grow (round / obround as round-ended, others as rectangles)"""
    s = pad_on(p, L)
    if s is None:
        return None
    sx, sy, sh = s
    sx, sy = sx + 2 * grow, sy + 2 * grow
    ro = math.radians(p['rot'])
    c, si = math.cos(ro), math.sin(ro)
    pts = []
    if sh == 1:
        r = min(sx, sy) / 2
        ax, ay = (sx / 2 - r, 0) if sx >= sy else (0, sy / 2 - r)
        # capsule: two centres +-(ax, ay)
        for sgn, a0 in ((1, -90), (-1, 90)) if sx >= sy else ((1, 0), (-1, 180)):
            cx, cy = sgn * ax, sgn * ay
            for k in range(n // 2 + 1):
                a = math.radians(a0 + 180.0 * k / (n // 2))
                pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    else:
        pts = [(-sx / 2, -sy / 2), (sx / 2, -sy / 2), (sx / 2, sy / 2), (-sx / 2, sy / 2)]
    return [(p['x'] + x * c - y * si, p['y'] + x * si + y * c) for x, y in pts]


def capsule(x1, y1, x2, y2, r, n=16):
    a = math.atan2(y2 - y1, x2 - x1)
    pts = []
    for k in range(n + 1):
        t = a - math.pi / 2 - math.pi * k / n
        pts.append((x1 + r * math.cos(t), y1 + r * math.sin(t)))
    for k in range(n + 1):
        t = a + math.pi / 2 - math.pi * k / n
        pts.append((x2 + r * math.cos(t), y2 + r * math.sin(t)))
    return pts


class Raster:
    """boolean raster of the board, cell c mm, row 0 = y 0 (flipped from image rows on output)"""
    def __init__(s, c=0.01, box=(0, 0, W, H)):
        s.c = c
        s.x0, s.y0, s.x1, s.y1 = box
        s.nx, s.ny = int(round((s.x1 - s.x0) / c)), int(round((s.y1 - s.y0) / c))

    def img(s):
        return Image.new('1', (s.nx, s.ny), 0)

    def px(s, pts):
        return [((x - s.x0) / s.c - 0.5, (y - s.y0) / s.c - 0.5) for x, y in pts]

    def poly(s, dr, pts, v=1):
        if len(pts) >= 3:
            dr.polygon(s.px(pts), fill=v, outline=v)

    def arr(s, im):
        return np.array(im, dtype=bool)


def layer_copper(B, L, R, what=('tracks', 'vias', 'pads', 'regions'), net=None, exclude_net=None):
    im = R.img()
    dr = ImageDraw.Draw(im)
    keep = lambda n: (net is None or n == net) and (exclude_net is None or n != exclude_net)
    if 'regions' in what:
        for r in B['regions']:
            if r['layer'] == L and not r['keepout'] and r['kind'] in ('0', '') and keep(r['net']):
                R.poly(dr, r['pts'], 1)
        for r in B['regions']:
            if r['layer'] == L and not r['keepout'] and r['kind'] in ('0', '') and keep(r['net']):
                for h in r['holes']:
                    R.poly(dr, h, 0)
    if 'tracks' in what:
        for t in B['tracks']:
            if t['layer'] == L and keep(t['net']):
                R.poly(dr, capsule(t['x1'], t['y1'], t['x2'], t['y2'], t['w'] / 2), 1)
    if 'vias' in what:
        for v in B['vias']:
            if L in v['span'] and keep(v['net']):
                R.poly(dr, capsule(v['x'], v['y'], v['x'], v['y'], v['size'] / 2), 1)
    if 'pads' in what:
        for p in B['pads']:
            if p['hole'] > 0 and not p['plated']:
                continue
            q = pad_poly(p, L)
            if q and keep(p['net']):
                R.poly(dr, q, 1)
    return R.arr(im)


def outline_mask(R):
    """inside of the routed outline (rounded corners r 2.54 on the hole centres), minus the four 2.5 mm holes"""
    X = R.x0 + (np.arange(R.nx) + 0.5) * R.c
    Y = R.y0 + (np.arange(R.ny) + 0.5) * R.c
    XX, YY = np.meshgrid(X, Y)
    m = (XX >= 0) & (XX <= W) & (YY >= 0) & (YY <= H)
    for cx, cy in HOLES:
        corner = (np.abs(XX - W / 2) > W / 2 - CORNER_R) & (np.abs(YY - H / 2) > H / 2 - CORNER_R) & \
                 ((XX - cx) * np.sign(cx - W / 2) > 0) & ((YY - cy) * np.sign(cy - H / 2) > 0)
        m &= ~(corner & ((XX - cx) ** 2 + (YY - cy) ** 2 > CORNER_R ** 2))
        m &= (XX - cx) ** 2 + (YY - cy) ** 2 > 1.25 ** 2
    return m


def edge_dist(x, y):
    """distance of a point inside the board to the routed outline"""
    d = min(x, y, W - x, H - y)
    for cx, cy in HOLES:
        if (x - cx) * (cx - W / 2) > 0 and (y - cy) * (cy - H / 2) > 0:
            d = min(d, CORNER_R - math.hypot(x - cx, y - cy))
    return d


def seg_pt(ax, ay, bx, by, px, py):
    vx, vy = bx - ax, by - ay
    L = vx * vx + vy * vy
    t = 0 if L == 0 else max(0, min(1, ((px - ax) * vx + (py - ay) * vy) / L))
    return math.hypot(px - ax - t * vx, py - ay - t * vy)


def ring_pt_dist(rings, px, py):
    """distance of a point to a polygon with holes (0 inside the copper)"""
    ins = False
    m = 1e9
    for q in rings:
        for a, b in zip(q, q[1:] + q[:1]):
            m = min(m, seg_pt(a[0], a[1], b[0], b[1], px, py))
            if (a[1] > py) != (b[1] > py) and px < a[0] + (py - a[1]) * (b[0] - a[0]) / (b[1] - a[1]):
                ins = not ins
    return 0.0 if ins else m
