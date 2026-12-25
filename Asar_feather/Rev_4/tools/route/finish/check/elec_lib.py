"""elec_lib.py -- read-only loader and exact copper geometry for the electrical spot checks of the Asar Rev 4 finishing pass.

Everything comes straight from a saved PcbDoc with olefile (never from a plan file):
  pads / vias / tracks   tools/fab_facts.py read_board() (record offsets documented there; board origin 0,0, mm)
  copper regions         ShapeBasedRegions6 (pours, teardrops, cut-outs), parsed here; flags1 bit 0x10 = teardrop (measured:
                         0 such regions on the pre-finish board, 809 on the saved board, all net copper without polygon owner)
  outline                human_route/lib/asar_facts.json (50.80 x 22.86, four 2.54 mm corner arcs)
Geometry: a copper object on one layer is a capsule (via land, track, round/obround pad) or a polygon with holes (rect / octagon
pad, region).  dist() is the exact edge-to-edge copper distance (<= 0: touching or overlapping).
"""
import tempfile
import collections
import json
import math
import os
import struct
import sys

import olefile

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/')
REV = os.path.abspath(HERE + '/../../../..').replace(chr(92), '/')
TOOLS = REV + '/tools'
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import fab_facts as FF  # noqa: E402  (read-only helpers; its main() is never called)

AFTER = REV + '/Asar_feather.PrjPcb/asar_feather.PcbDoc'
BEFORE = REV + '/backups/pre-finish_2026-12-24/asar_feather.PcbDoc'
FACTS = json.load(open(TOOLS + '/route/human_route/lib/asar_facts.json'))
W, H = FACTS['outline']['w'], FACTS['outline']['h']
ARCS = FACTS['outline']['arcs']
STACK = FF.STACK                       # ['Top', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom']
LAYID = {1: 'Top', 4: 'L2-GND', 2: 'L3-SIG', 3: 'L4-SIG', 5: 'L5-VCC3V3', 32: 'Bottom'}
U = 2.54e-6
SCRATCH = os.path.join(os.environ.get('ASAR_FINISH_SCRATCH', os.path.join(tempfile.gettempdir(), 'asar_finish')), 'saved_check')


def md5(path):
    import hashlib
    return hashlib.md5(open(path, 'rb').read()).hexdigest()


# ------------------------------------------------------------------------------------------------ primitive geometry
def seg_pt(ax, ay, bx, by, px, py):
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L))
    return math.hypot(ax + t * dx - px, ay + t * dy - py)


def seg_seg(a, b):
    """distance between segments a=(x1,y1,x2,y2), b; 0 when they cross"""
    def orient(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    p1, p2, p3, p4 = (a[0], a[1]), (a[2], a[3]), (b[0], b[1]), (b[2], b[3])
    d1, d2, d3, d4 = orient(p3, p4, p1), orient(p3, p4, p2), orient(p1, p2, p3), orient(p1, p2, p4)
    if ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0)) and d1 and d2 and d3 and d4:
        return 0.0
    return min(seg_pt(*b, *p1), seg_pt(*b, *p2), seg_pt(*a, *p3), seg_pt(*a, *p4))


class Cap:
    """capsule: segment (x1,y1)-(x2,y2) grown by r (a circle when the ends coincide)"""
    kind = 'cap'

    def __init__(s, x1, y1, x2, y2, r):
        s.x1, s.y1, s.x2, s.y2, s.r = x1, y1, x2, y2, r
        s.bb = (min(x1, x2) - r, min(y1, y2) - r, max(x1, x2) + r, max(y1, y2) + r)

    @property
    def seg(s):
        return (s.x1, s.y1, s.x2, s.y2)

    def pts(s):
        return [(s.x1, s.y1), (s.x2, s.y2)]


class Poly:
    """polygon with holes (even-odd over all rings); edges indexed in a 0.25 mm grid"""
    kind = 'poly'
    G = 0.25

    def __init__(s, rings):
        s.rings = [list(r) for r in rings if len(r) >= 3]
        s.E = [(a[0], a[1], b[0], b[1]) for q in s.rings for a, b in zip(q, q[1:] + q[:1]) if a != b]
        xs = [p[0] for p in s.rings[0]]
        ys = [p[1] for p in s.rings[0]]
        s.bb = (min(xs), min(ys), max(xs), max(ys))
        s.grid = collections.defaultdict(list)
        s.rows = collections.defaultdict(list)
        g = s.G
        for i, e in enumerate(s.E):
            for x in range(int(math.floor(min(e[0], e[2]) / g)), int(math.floor(max(e[0], e[2]) / g)) + 1):
                for y in range(int(math.floor(min(e[1], e[3]) / g)), int(math.floor(max(e[1], e[3]) / g)) + 1):
                    s.grid[(x, y)].append(i)
            for y in range(int(math.floor(min(e[1], e[3]) / g)), int(math.floor(max(e[1], e[3]) / g)) + 1):
                s.rows[y].append(i)

    def inside(s, x, y):
        c = False
        for i in s.rows.get(int(math.floor(y / s.G)), ()):
            x1, y1, x2, y2 = s.E[i]
            if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
                c = not c
        return c

    def near_edges(s, bb, lim):
        g = s.G
        out = set()
        for x in range(int(math.floor((bb[0] - lim) / g)), int(math.floor((bb[2] + lim) / g)) + 1):
            for y in range(int(math.floor((bb[1] - lim) / g)), int(math.floor((bb[3] + lim) / g)) + 1):
                out.update(s.grid.get((x, y), ()))
        return out

    def pts(s):
        return [p for q in s.rings for p in q]

    def area(s):
        ar = [abs(sum(p[0] * r[1] - r[0] * p[1] for p, r in zip(q, q[1:] + q[:1]))) / 2 for q in s.rings]
        return ar[0] - sum(ar[1:])


def bb_gap(a, b):
    return math.hypot(max(a[0] - b[2], b[0] - a[2], 0.0), max(a[1] - b[3], b[1] - a[3], 0.0))


def dist(A, B, lim=1.0):
    """edge-to-edge copper distance (<= 0 touching / overlapping); returns 99 when the boxes are farther apart than lim"""
    if bb_gap(A.bb, B.bb) > lim:
        return 99.0
    if A.kind == 'cap' and B.kind == 'cap':
        return seg_seg(A.seg, B.seg) - A.r - B.r
    if A.kind == 'poly' and B.kind == 'cap':
        A, B = B, A
    if A.kind == 'cap':                                   # capsule against polygon
        if B.inside(A.x1, A.y1) or B.inside(A.x2, A.y2):
            return -A.r if A.r > 0 else 0.0
        d = 99.0
        for i in B.near_edges(A.bb, lim + A.r):
            d = min(d, seg_seg(A.seg, B.E[i]))
            if d <= 0:
                break
        return d - A.r
    a, b = (A, B) if len(A.E) <= len(B.E) else (B, A)     # polygon against polygon: one inside the other, or edges meet / cross
    if b.inside(*a.rings[0][0]) or a.inside(*b.rings[0][0]):
        return 0.0
    d = 99.0
    for e in a.E:
        for i in b.near_edges((min(e[0], e[2]), min(e[1], e[3]), max(e[0], e[2]), max(e[1], e[3])), lim):
            d = min(d, seg_seg(e, b.E[i]))
            if d <= 0:
                return 0.0
    return d


# ------------------------------------------------------------------------------------------------ board reading
def _recs(d):
    i = 0
    while i + 4 <= len(d):
        n = struct.unpack_from('<I', d, i)[0]
        yield d[i + 4:i + 4 + n]
        i += 4 + n


def _props(b):
    return dict(x.split('=', 1) for x in b.decode('latin1').strip('\0').split('|') if '=' in x)


def _arc_pts(c, r, a, b):
    if b < a:
        b += 360
    n = max(2, int(math.ceil((b - a) / 5.0)) + 1)
    return [(c[0] + r * math.cos(math.radians(a + (b - a) * i / (n - 1))), c[1] + r * math.sin(math.radians(a + (b - a) * i / (n - 1))))
            for i in range(n)]


def read_regions(path):
    """every ShapeBasedRegions6 record: layer, net, polygon name, component, kind, teardrop flag, rings (mm)"""
    o = olefile.OleFileIO(path)
    st = lambda s: o.openstream(s + '/Data').read()  # noqa: E731
    nets = [_props(r).get('NAME', '') for r in _recs(st('Nets6'))]
    comps = [_props(r).get('SOURCEDESIGNATOR', '') for r in _recs(st('Components6'))]
    polys = [_props(r) for r in _recs(st('Polygons6'))]
    pname = lambda p: ''.join(chr(int(x)) for x in p.get('NAME', '').split(',') if x.strip().isdigit()) or p.get('NAME', '')  # noqa: E731
    d = st('ShapeBasedRegions6')
    out = []
    i = 0
    while i < len(d):
        assert d[i] == 11, (i, d[i])
        n = struct.unpack_from('<I', d, i + 1)[0]
        q = d[i + 5:i + 5 + n]
        i += 5 + n
        layer, f1, f2, net, poly, comp = struct.unpack_from('<BBBHHH', q, 0)
        holes = struct.unpack_from('<H', q, 14)[0]
        m = struct.unpack_from('<I', q, 18)[0]
        p = _props(q[22:22 + m])
        j = 22 + m
        k = struct.unpack_from('<I', q, j)[0]
        j += 4
        V = [struct.unpack_from('<Biiiiidd', q, j + 37 * z) for z in range(k + 1)]
        j += 37 * (k + 1)
        pts = []
        for z in range(k):
            a = V[z]
            A = (a[1] * U, a[2] * U)
            if a[0]:
                P = _arc_pts((a[3] * U, a[4] * U), a[5] * U, a[6], a[7])
                if math.dist(P[-1], A) < math.dist(P[0], A):
                    P.reverse()
                pts += P
            else:
                pts.append(A)
        HH = []
        for _ in range(holes):
            kk = struct.unpack_from('<I', q, j)[0]
            j += 4
            HH.append([tuple(x * U for x in struct.unpack_from('<dd', q, j + 16 * z)) for z in range(kk)])
            j += 16 * kk
        nm = nets[net] if net < len(nets) else ''
        pn = pname(polys[poly]) if poly != 65535 and poly < len(polys) else None
        if not nm and pn is not None:
            nm = nets[int(polys[poly]['NET'])]
        out.append(dict(layer=LAYID.get(layer, layer), net=nm, poly=pn, comp=comps[comp] if comp < len(comps) else '',
                        kind=p.get('KIND', ''), teardrop=bool(f1 & 0x10), f1=f1, keepout=(f2 == 2), rings=[pts] + HH))
    o.close()
    return out


def pad_shape(p, layer):
    """copper shape of pad p on one layer (None if it has no copper there)"""
    if p['layer'] not in ('Multi', layer):
        return None
    q = FF.pad_view(p, layer)
    sx, sy, sh = q['sx'], q['sy'], q['shape']
    if sx <= 0 or sy <= 0:
        return None
    a = math.radians(p['rot'])
    c, s_ = math.cos(a), math.sin(a)
    tr = lambda u, v: (p['x'] + u * c - v * s_, p['y'] + u * s_ + v * c)  # noqa: E731
    if sh == 1:                                            # round / obround
        r = min(sx, sy) / 2
        h = abs(sx - sy) / 2
        (x1, y1), (x2, y2) = (tr(-h, 0), tr(h, 0)) if sx >= sy else (tr(0, -h), tr(0, h))
        return Cap(x1, y1, x2, y2, r)
    hx, hy = sx / 2, sy / 2
    if sh == 3:                                            # octagon, 45 degree corners of min/4 (approximation; never larger than the rect)
        k = min(hx, hy) / 2
        ring = [(-hx + k, -hy), (hx - k, -hy), (hx, -hy + k), (hx, hy - k), (hx - k, hy), (-hx + k, hy), (-hx, hy - k), (-hx, -hy + k)]
    else:                                                  # rect (round-rect is drawn as its rect: conservative)
        ring = [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]
    return Poly([[tr(u, v) for u, v in ring]])


def vspan(v):
    a, b = sorted((STACK.index(v['span'][0]), STACK.index(v['span'][1])))
    return STACK[a:b + 1]


class Board:
    """one saved PcbDoc: raw lists plus per-layer copper objects with a 1 mm bounding-box grid"""

    def __init__(s, path):
        s.path = path
        s.md5 = md5(path)
        B = FF.read_board(path)
        s.raw = B
        s.pads, s.vias, s.tracks = B['pads'], B['vias'], B['tracks']
        s.regions = read_regions(path)
        s.obj = {L: [] for L in STACK}
        for i, p in enumerate(s.pads):
            for L in STACK:
                g = pad_shape(p, L)
                if g is not None:
                    s.obj[L].append(dict(k='p', i=i, net=p['net'], g=g, src=p, smd=p['hole'] <= 0))
        for i, v in enumerate(s.vias):
            for L in vspan(v):
                s.obj[L].append(dict(k='v', i=i, net=v['net'], g=Cap(v['x'], v['y'], v['x'], v['y'], v['size'] / 2), src=v))
        for i, t in enumerate(s.tracks):
            s.obj[t['layer']].append(dict(k='t', i=i, net=t['net'], g=Cap(t['x1'], t['y1'], t['x2'], t['y2'], t['width'] / 2), src=t))
        for i, r in enumerate(s.regions):
            if r['layer'] in s.obj and not r['keepout'] and r['kind'] == '0':
                s.obj[r['layer']].append(dict(k='r', i=i, net=r['net'], g=Poly(r['rings']), src=r))
        s.grid = {}
        for L, objs in s.obj.items():
            g = collections.defaultdict(list)
            for j, o in enumerate(objs):
                b = o['g'].bb
                for x in range(int(math.floor(b[0])), int(math.floor(b[2])) + 1):
                    for y in range(int(math.floor(b[1])), int(math.floor(b[3])) + 1):
                        g[(x, y)].append(j)
            s.grid[L] = g

    def near(s, L, bb, lim=0.5):
        seen = set()
        for x in range(int(math.floor(bb[0] - lim)), int(math.floor(bb[2] + lim)) + 1):
            for y in range(int(math.floor(bb[1] - lim)), int(math.floor(bb[3] + lim)) + 1):
                for j in s.grid[L].get((x, y), ()):
                    if j not in seen:
                        seen.add(j)
                        yield s.obj[L][j]


def desc(o):
    s = o['src']
    if o['k'] == 'p':
        return 'pad %s-%s [%s] (%.3f, %.3f)%s' % (s['ref'] or '(free)', s['pad'], s['net'], s['x'], s['y'], '' if o['smd'] else ' TH')
    if o['k'] == 'v':
        return 'via [%s] (%.3f, %.3f) %s %.2f/%.2f' % (s['net'], s['x'], s['y'], fab_span(s), s['size'], s['hole'])
    if o['k'] == 't':
        return 'track [%s] %s w%.3f (%.3f,%.3f)-(%.3f,%.3f)' % (s['net'], s['layer'], s['width'], s['x1'], s['y1'], s['x2'], s['y2'])
    return 'region [%s] %s %s%s bb (%.3f,%.3f)-(%.3f,%.3f)' % (s['net'], s['layer'], s['poly'] or ('teardrop' if s['teardrop'] else 'free'),
                                                            ' ' + s['comp'] if s['comp'] else '', *o['g'].bb)


def fab_span(v):
    return FF.SPAN_SHORT.get(tuple(v['span']), '%s-%s' % tuple(v['span']))


def vkey(v):
    return (v['net'], round(v['x'], 3), round(v['y'], 3), tuple(v['span']), round(v['size'], 3), round(v['hole'], 3))


def tkey(t):
    a, b = (round(t['x1'], 3), round(t['y1'], 3)), (round(t['x2'], 3), round(t['y2'], 3))
    return (t['net'], t['layer'], round(t['width'], 3)) + tuple(sorted((a, b)))


def pkey(p):
    return (p['ref'], p['pad'], p['layer'], p['net'], round(p['x'], 3), round(p['y'], 3), round(p['sx'], 3), round(p['sy'], 3), round(p['hole'], 3))


def edge_gap_pts(pts):
    """smallest distance from a set of copper points (a convex shape's vertices) to the outline, corner arcs included"""
    g = 99.0
    for x, y in pts:
        d = min(x, y, W - x, H - y)
        for a in ARCS:
            inq = (x <= a['cx'] if a['cx'] < W / 2 else x >= a['cx']) and (y <= a['cy'] if a['cy'] < H / 2 else y >= a['cy'])
            if inq:
                d = min(d, a['r'] - math.hypot(x - a['cx'], y - a['cy']))
        g = min(g, d)
    return g


def shape_edge_gap(g):
    if g.kind == 'cap':
        n = 16
        pts = [(cx + g.r * math.cos(2 * math.pi * k / n), cy + g.r * math.sin(2 * math.pi * k / n)) for cx, cy in g.pts() for k in range(n)]
        return edge_gap_pts(pts) - g.r * (1 - math.cos(math.pi / n))
    return edge_gap_pts(g.rings[0])


class UF:
    def __init__(s):
        s.p = {}

    def f(s, a):
        s.p.setdefault(a, a)
        while s.p[a] != a:
            s.p[a] = s.p[s.p[a]]
            a = s.p[a]
        return a

    def u(s, a, b):
        a, b = s.f(a), s.f(b)
        if a != b:
            s.p[a] = b


def pad_mask_manual(path):
    """{(ref or '', pad name, round x, round y): manual solder-mask expansion mm} for pads whose mask mode is manual (Pads6 main block:
    mask expansion i32 @90, mask mode byte @102 = 2 manual; offsets as KiCad's Altium importer reads APAD6)"""
    o = olefile.OleFileIO(path)
    comps = {i: kv.get('SOURCEDESIGNATOR') for i, kv in enumerate(FF.kvs(o, 'Components6/Data', 'SOURCEDESIGNATOR='))}
    d = o.openstream('Pads6/Data').read()
    o.close()
    out = {}
    i = 0
    while i + 5 <= len(d):
        if d[i] != 2:
            break
        ln = struct.unpack('<I', d[i + 1:i + 5])[0]
        name = d[i + 6:i + 6 + d[i + 5]].decode('latin-1')
        i += 5 + ln
        for _ in range(3):
            i += 4 + struct.unpack('<I', d[i:i + 4])[0]
        l2 = struct.unpack('<I', d[i:i + 4])[0]
        b = d[i + 4:i + 4 + l2]
        i += 4 + l2
        i += 4 + struct.unpack('<I', d[i:i + 4])[0]
        if len(b) > 102 and b[102] == 2:
            comp = struct.unpack('<h', b[7:9])[0]
            out[(comps.get(comp, '') if comp >= 0 else '', name, round(struct.unpack('<i', b[13:17])[0] * U, 3),
                 round(struct.unpack('<i', b[17:21])[0] * U, 3))] = struct.unpack('<i', b[90:94])[0] * U
    return out
