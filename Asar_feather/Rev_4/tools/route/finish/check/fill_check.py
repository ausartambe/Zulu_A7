"""fill_check.py -- Asar Feather Rev 4 finishing pass: the poured copper of the SAVED board, exact geometry, read-only.

    python -B fill_check.py [--after PcbDoc] [--before PcbDoc] [--out DIR] [--no-forecast]

Port of Zulu_A7_Fab_B/Rev_7/tools/route/expert/check_saved.py (Shape, region tests, loose GND pieces) and of the skeleton + radius
geometry of Fab B human_route/verify/geom/gl.py / conn.py.  What differs from Fab B:
  * every copper primitive is read from the PcbDoc itself (olefile): pads with their TRUE shapes (round / obround / rect / roundrect
    with the per-layer corner radius of Pads6 sub-record 6), tracks, vias, keep-out fills, the outline arcs (Board6), the clearance
    rules with their priorities and scopes (Rules6) and the net classes (Classes6).  The regions come from ../regions.py (load()).
    saved_model.json (KiCad's reading) is only cross-checked against the file (counts and coordinates).
  * the clearance a region needs against a foreign object is the rule ALTIUM applies: the scopes of the file's enabled Clearance
    rules are parsed and evaluated per pair, highest priority first (fill rules 0.20 / TH 0.25 / SENS 0.30 / X2 0.30 / NPTH 0.40,
    V1_MID 0.20 / 0.30, fiducial rules, SDRAM inner rules, plane rules, base 0.0762).  The design target 0.09 of the routing is
    reported for teardrops too (information).
  * connectivity: union-find over pads, tracks, vias AND regions (same net, same layer, copper meets).  Before-board = reference.

Tests (report in OUT/fill_check.json and on stdout):
  a  every copper region against foreign copper and other regions of its layer: smallest gap per region class vs the rule
  b  regions against the outline (cfg1 edge 0.40, measured to the corner arcs), NPTH walls (0.40), the keep-out fills of the file,
     the polygon cut-outs of the file (overlap) and the cfg1 keep-out boxes (overlap)
  c  nets with regions counted as copper: pad groups per net before / after, floating copper, every Top / Bottom GND piece joined to
     the L2 plane, its direct vertical ties (vias / through pads with a path to L2 that uses no outer-layer copper), V1_MID contacts
  d  area and pieces per layer / polygon, pieces under 1.5 mm2, necks under 0.25 mm and copper narrower than 0.10 mm (raster 0.01 mm)
  e  the planned stitch vias (parts/d_stitch.json): present / absent, inside their Top (and Bottom) GND piece, land margin, L2 contact
  forecast  (unless --no-forecast) fx.py's forecast of the GND fill against the saved pieces: where the saved fill is smaller
"""
import tempfile
import collections
import json
import math
import os
import re
import struct
import sys

sys.dont_write_bytecode = True
import numpy as np  # noqa: E402
import olefile  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402
from scipy import ndimage as ND  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/')
FIN = os.path.dirname(HERE)
REV = os.path.dirname(os.path.dirname(os.path.dirname(FIN)))
sys.path.insert(0, FIN)
import regions as RG  # noqa: E402

AFTER = REV + '/Asar_feather.PrjPcb/asar_feather.PcbDoc'
BEFORE = REV + '/backups/pre-finish_2026-12-24/asar_feather.PcbDoc'
MODEL_A = FIN + '/after/saved_model.json'
MODEL_B = REV + '/tools/route/human_route/saved_model.json'
CFG = json.load(open(FIN + '/cfg1.json'))
STITCH = FIN + '/parts/d_stitch.json'
OUT = os.path.join(os.environ.get('ASAR_FINISH_SCRATCH', os.path.join(tempfile.gettempdir(), 'asar_finish')), 'saved_check')

T, L2, L3, L4, L5, B = 'Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer'
STACK = [T, L2, L3, L4, L5, B]
SH = {T: 'Top', L2: 'L2', L3: 'L3', L4: 'L4', L5: 'L5', B: 'Bot'}
LAYID = {1: T, 4: L2, 2: L3, 3: L4, 5: L5, 32: B}
U = 2.54e-6
TOL = 0.001          # mm: region arcs are chords of 5 degrees (regions.arc_pts), a hole chord comes < 0.4 um nearer; 1 um margin
FILLS = ('GND_TOP', 'GND_BOTTOM')
PLANES = ('L2_GND_FEATHER', 'L5_VCC3V3_FEATHER')
DESIGN = 0.09        # design clearance of the routing (router.CLEAR), information only


# ============================================================================================== PcbDoc reader
def split_bin(s, nsub):
    i, out = 0, []
    while i < len(s):
        t = s[i]
        i += 1
        subs = []
        for _ in range(nsub):
            n = struct.unpack_from('<I', s, i)[0]
            i += 4
            subs.append(s[i:i + n])
            i += n
        out.append((t, subs))
    assert i == len(s)
    return out


def kv(b):
    return dict(p.split('=', 1) for p in b.decode('latin1').strip('\x00').split('|') if '=' in p)


def ascii_recs(d):
    i, out = 0, []
    while i + 4 <= len(d):
        n = struct.unpack_from('<I', d, i)[0]
        out.append(d[i + 4:i + 4 + n])
        i += 4 + n
    return out


def mil(v):
    v = v.strip()
    return float(v[:-3]) * 0.0254 if v.endswith('mil') else float(v[:-2]) if v.endswith('mm') else float(v) * 0.0254


class Doc:
    """the copper of one saved PcbDoc, board mm (origin of the file; the Asar origin is the lower-left board corner)"""

    def __init__(s, path):
        s.path = path
        o = olefile.OleFileIO(path)
        st = lambda n: o.openstream(n + '/Data').read()
        b = {}
        for r in ascii_recs(st('Board6')):
            for k, v in kv(r).items():
                b.setdefault(k, v)
        s.ox, s.oy = mil(b['ORIGINX']), mil(b['ORIGINY'])
        n = max(int(k[2:]) for k in b if k.startswith('VX') and k[2:].isdigit())
        s.outline = []                                    # (kind, x, y, cx, cy, r, sa, ea)
        for i in range(n + 1):
            s.outline.append((int(b['KIND%d' % i]), mil(b['VX%d' % i]) - s.ox, mil(b['VY%d' % i]) - s.oy, mil(b['CX%d' % i]) - s.ox,
                              mil(b['CY%d' % i]) - s.oy, mil(b['R%d' % i]), float(b['SA%d' % i]), float(b['EA%d' % i])))
        xs = [q[1] for q in s.outline]
        ys = [q[2] for q in s.outline]
        s.W, s.H = max(xs) - min(xs), max(ys) - min(ys)
        s.arcs = [dict(cx=q[3], cy=q[4], r=q[5], sa=q[6], ea=q[7]) for q in s.outline if q[0] == 1]
        s.nets = [kv(r).get('NAME', '') for r in ascii_recs(st('Nets6'))]
        s.comps = [kv(r).get('SOURCEDESIGNATOR', '') for r in ascii_recs(st('Components6'))]
        cls = [kv(r) for r in ascii_recs(st('Classes6'))]
        s.classes = collections.defaultdict(set)          # net -> net classes
        for c in cls:
            if c.get('KIND') == '0':
                for k, v in c.items():
                    if re.fullmatch(r'M\d+', k):
                        s.classes[v].add(c.get('NAME', ''))
        net = lambda i: s.nets[i] if i < len(s.nets) else ''
        ref = lambda i: s.comps[i] if i != 0xFFFF and i < len(s.comps) else ''
        # ---- pads
        s.pads = []
        for _, sub in split_bin(st('Pads6'), 6):
            name = sub[0][1:1 + sub[0][0]].decode('latin1')
            q, q6 = sub[4], sub[5]
            L0 = q[0]
            ni, _, ci = struct.unpack_from('<HHH', q, 3)
            x, y, tx, ty, mx, my, bx, by, hole = [v * U for v in struct.unpack_from('<9i', q, 13)]
            shp = (q[49], q[50], q[51])
            rot = struct.unpack_from('<d', q, 52)[0] % 360
            plated, mode = q[60], q[62]
            assert mode == 0, ('pad stack mode other than simple', ref(ci), name, mode)
            assert abs(rot % 90) < 1e-6 or abs(rot % 90 - 90) < 1e-6, ('pad rotation', ref(ci), name, rot)
            alt = q6[532] if len(q6) >= 596 else 0
            cr = q6[564] if len(q6) >= 596 else 0
            slot = q6[262] == 2 if len(q6) >= 596 else False
            lays = STACK[:] if L0 == 74 else [LAYID[L0]] if L0 in LAYID else []
            assert lays, ('pad layer', ref(ci), name, L0)
            sw, sh_, sk = (tx, ty, shp[0])
            assert shp[0] == shp[1] == shp[2] or L0 != 74, ('per-layer shapes', ref(ci), name)
            kind = 'rr' if (sk == 1 and alt == 9) or (sk == 2 and alt == 9) else {1: 'round', 2: 'rect'}.get(sk)
            assert kind, ('pad shape', ref(ci), name, sk, alt)
            s.pads.append(dict(ref=ref(ci), name=name, net=net(ni), x=x - s.ox, y=y - s.oy, w=sw, h=sh_, rot=rot, kind=kind, cr=cr,
                               hole=hole, plated=bool(plated), slot=slot, layers=lays, free=ci == 0xFFFF))
        # ---- tracks / arcs / fills
        s.tracks, s.keep_tracks = [], []
        for _, (q,) in split_bin(st('Tracks6'), 1):
            L = q[0]
            ni, pi, ci = struct.unpack_from('<HHH', q, 3)
            x1, y1, x2, y2, w = [v * U for v in struct.unpack_from('<5i', q, 13)]
            t = dict(net=net(ni), layer=LAYID.get(L, L), w=w, x1=x1 - s.ox, y1=y1 - s.oy, x2=x2 - s.ox, y2=y2 - s.oy, poly=pi, ref=ref(ci))
            if q[2] == 2 or L == 56:
                s.keep_tracks.append(t)
            elif L in LAYID:
                assert pi == 0xFFFF, ('polygon-owned track', t)
                s.tracks.append(t)
        s.copper_arcs = 0
        for _, (q,) in split_bin(st('Arcs6'), 1):
            if q[0] in LAYID or q[0] == 56 or q[2] == 2:
                s.copper_arcs += 1
        s.keep_fills, s.copper_fills = [], 0
        for _, (q,) in split_bin(st('Fills6'), 1):
            L = q[0]
            x1, y1, x2, y2 = [v * U for v in struct.unpack_from('<4i', q, 13)]
            rot = struct.unpack_from('<d', q, 29)[0]
            if q[2] == 2 or L == 56:
                assert abs(rot % 360) < 1e-9, ('rotated keep-out fill', rot)
                s.keep_fills.append(dict(layer=LAYID.get(L, 'Keep-Out' if L == 56 else L), x0=min(x1, x2) - s.ox, y0=min(y1, y2) - s.oy,
                                         x1=max(x1, x2) - s.ox, y1=max(y1, y2) - s.oy))
            elif L in LAYID:
                s.copper_fills += 1
        # ---- vias
        s.vias = []
        for _, (q,) in split_bin(st('Vias6'), 1):
            ni = struct.unpack_from('<H', q, 3)[0]
            x, y, dia, hole = [v * U for v in struct.unpack_from('<4i', q, 13)]
            a, z = STACK.index(LAYID[q[29]]), STACK.index(LAYID[q[30]])
            assert len(q) <= 74 or q[74] == 0, ('via stack mode', x, y)
            s.vias.append(dict(net=net(ni), x=x - s.ox, y=y - s.oy, size=dia, hole=hole, span=STACK[min(a, z):max(a, z) + 1]))
        # ---- regions (../regions.py) and polygons
        R, P, _ = RG.load(path)
        s.polys = [p['name'] for p in P]
        pname = lambda r: P[r['poly']]['name'] if r['poly'] is not None and r['poly'] < len(P) else ''
        s.regions, s.cutouts, s.keep_regions, s.reg_check = [], [], [], collections.Counter()
        for r in R:
            if r['layer'] not in STACK and not r['keepout']:
                continue
            key = (r['layer'], pname(r), r['kind'], r['keepout'])
            a = RG.area(r['pts']) - sum(map(RG.area, r['holes']))
            s.reg_check[(r['stream'],) + key] += a
            if r['stream'] != 'ShapeBasedRegions6':
                continue
            if r['keepout']:
                s.keep_regions.append(r)
            elif r['kind'] == '1':
                s.cutouts.append(r)
            elif r['kind'] == '0':
                assert not r['comp'], ('component copper region', r['comp'])
                s.regions.append(dict(r, pname=pname(r) or 'teardrop', area=a))
            else:
                raise AssertionError(('region kind', r['kind']))
        # ---- clearance rules
        d = o.openstream('Rules6/Data').read().decode('latin-1', 'replace')
        rs = [dict(x.split('=', 1) for x in r.strip('|').split('|') if '=' in x) for r in d.split(chr(0)) if 'RULEKIND=' in r]
        s.rules = sorted([dict(name=r['NAME'], prio=int(r['PRIORITY']), gap=mil(r['GAP']), s1=r['SCOPE1EXPRESSION'], s2=r['SCOPE2EXPRESSION'],
                               diff=r.get('NETSCOPE') == 'DifferentNets') for r in rs if r.get('RULEKIND') == 'Clearance' and r.get('ENABLED') == 'TRUE'],
                         key=lambda r: r['prio'])
        s.pcrules = sorted([dict(name=r['NAME'], prio=int(r['PRIORITY']), s1=r['SCOPE1EXPRESSION'], s2=r['SCOPE2EXPRESSION'], style=r.get('CONNECTSTYLE'),
                                 spokes=int(r.get('RELIEFENTRIES', '0')), width=mil(r.get('RELIEFCONDUCTORWIDTH', '0mil')), air=mil(r.get('AIRGAPWIDTH', '0mil')))
                            for r in rs if r.get('RULEKIND') == 'PolygonConnect' and r.get('ENABLED') == 'TRUE'], key=lambda r: r['prio'])
        o.close()

    def outline_dist(s, x, y):
        """distance of a point inside the board to the outline (four corner arcs, straight sides)"""
        for a in s.arcs:
            if abs(x - a['cx']) <= a['r'] + 1e-9 and abs(y - a['cy']) <= a['r'] + 1e-9:
                inx = (x < a['cx']) if a['cx'] < s.W / 2 else (x > a['cx'])
                iny = (y < a['cy']) if a['cy'] < s.H / 2 else (y > a['cy'])
                if inx and iny:
                    return a['r'] - math.hypot(x - a['cx'], y - a['cy'])
        return min(x, y, s.W - x, s.H - y)


# ============================================================================================== geometry (Fab B gl.py)
class O:
    __slots__ = ('k', 'net', 'pts', 'r', 'src', 'uid', 'lab', 'bb', 'n', 'layer', 'ref', 'pname', 'hole', 'thruvia', 'poly', 'free')

    def __init__(s, k, net, pts, r, src, uid, lab, layer, ref='', pname='', hole=0.0, thruvia=False, poly='', free=False):
        s.k, s.net, s.pts, s.r, s.src, s.uid, s.lab, s.layer = k, net, pts, r, src, uid, lab, layer
        s.ref, s.pname, s.hole, s.thruvia, s.poly, s.free = ref, pname, hole, thruvia, poly, free
        s.n = len(pts)
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        s.bb = (min(xs) - r, min(ys) - r, max(xs) + r, max(ys) + r)


def pt_seg(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    q = dx * dx + dy * dy
    t = 0.0 if q == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / q))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


def cross(ax, ay, bx, by, cx, cy):
    return (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)


def segseg(a, b, c, d):
    d1, d2 = cross(*c, *d, *a), cross(*c, *d, *b)
    d3, d4 = cross(*a, *b, *c), cross(*a, *b, *d)
    if ((d1 > 0 > d2) or (d1 < 0 < d2)) and ((d3 > 0 > d4) or (d3 < 0 < d4)):
        return 0.0
    return min(pt_seg(*a, *c, *d), pt_seg(*b, *c, *d), pt_seg(*c, *a, *b), pt_seg(*d, *a, *b))


def inside_convex(p, poly):
    sg = 0
    for i in range(len(poly)):
        c = cross(*poly[i], *poly[(i + 1) % len(poly)], *p)
        if abs(c) < 1e-15:
            continue
        if sg == 0:
            sg = 1 if c > 0 else -1
        elif (c > 0) != (sg > 0):
            return False
    return True


def edges(o):
    if o.n == 1:
        return [(o.pts[0], o.pts[0])]
    if o.n == 2:
        return [(o.pts[0], o.pts[1])]
    return [(o.pts[i], o.pts[(i + 1) % o.n]) for i in range(o.n)]


def gap(a, b):
    if a.n > 2 and any(inside_convex(p, a.pts) for p in b.pts):
        return -a.r - b.r
    if b.n > 2 and any(inside_convex(p, b.pts) for p in a.pts):
        return -a.r - b.r
    return min(segseg(*e, *f) for e in edges(a) for f in edges(b)) - a.r - b.r


def pad_geo(p):
    """skeleton + radius of a pad land (rotation a multiple of 90)"""
    w, h = (p['h'], p['w']) if round(p['rot']) % 180 == 90 else (p['w'], p['h'])
    x, y = p['x'], p['y']
    if p['kind'] == 'round':
        if abs(w - h) < 1e-6:
            return [(x, y)], w / 2
        r = min(w, h) / 2
        return ([(x - w / 2 + r, y), (x + w / 2 - r, y)] if w > h else [(x, y - h / 2 + r), (x, y + h / 2 - r)]), r
    r = p['cr'] / 100.0 * min(w, h) / 2 if p['kind'] == 'rr' else 0.0
    a, b = w / 2 - r, h / 2 - r
    if a < 1e-9 and b < 1e-9:
        return [(x, y)], r
    if a < 1e-9:
        return [(x, y - b), (x, y + b)], r
    if b < 1e-9:
        return [(x - a, y), (x + a, y)], r
    return [(x - a, y - b), (x + a, y - b), (x + a, y + b), (x - a, y + b)], r


class Shape:
    """copper region: outline + holes, edges in a 0.5 mm grid (Fab B check_saved.Shape)"""

    def __init__(s, r, uid):
        s.r, s.uid = r, uid
        s.layer, s.net, s.pname = r['layer'], r['net'], r['pname']
        s.rings = [r['pts']] + r['holes']
        s.E = [(a, b) for q in s.rings for a, b in zip(q, q[1:] + q[:1]) if a != b]
        s.g = collections.defaultdict(list)
        s.row = collections.defaultdict(list)
        for i, (a, b) in enumerate(s.E):
            for x in range(int(min(a[0], b[0]) / .5), int(max(a[0], b[0]) / .5) + 1):
                for y in range(int(min(a[1], b[1]) / .5), int(max(a[1], b[1]) / .5) + 1):
                    s.g[(x, y)].append(i)
            for y in range(int(min(a[1], b[1]) / .5), int(max(a[1], b[1]) / .5) + 1):
                s.row[y].append((a, b))
        xs = [p[0] for p in r['pts']]
        ys = [p[1] for p in r['pts']]
        s.bb = (min(xs), min(ys), max(xs), max(ys))
        s.k, s.ref, s.hole, s.thruvia, s.free = 'g', '', 0.0, False, False
        s.poly = r['pname'] if r['pname'] != 'teardrop' else ''
        s.lab = '%s %s %s %.3f mm2 at (%.3f, %.3f)' % (SH[s.layer], s.pname, s.net, r['area'], s.bb[0], s.bb[1])

    def inside(s, x, y):
        c = False
        for (x1, y1), (x2, y2) in s.row.get(int(y / .5), ()):
            if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
                c = not c
        return c

    def bdist(s, x, y, lim=2.0):
        """distance of a point to the nearest edge of the region (within lim, else lim)"""
        d = lim
        for gx in range(int((x - lim) / .5), int((x + lim) / .5) + 1):
            for gy in range(int((y - lim) / .5), int((y + lim) / .5) + 1):
                for i in s.g.get((gx, gy), ()):
                    a, b = s.E[i]
                    d = min(d, pt_seg(x, y, *a, *b))
        return d

    def dist(s, o, lim=1.0):
        """distance of a convex object (points, radius) to the copper of the region; 0 when they meet (lim: farther = 9)"""
        if o.bb[0] > s.bb[2] + lim or o.bb[2] < s.bb[0] - lim or o.bb[1] > s.bb[3] + lim or o.bb[3] < s.bb[1] - lim:
            return 9.
        if any(s.inside(*p) for p in o.pts):
            return 0.
        idx = set()
        for x in range(int((o.bb[0] - lim) / .5), int((o.bb[2] + lim) / .5) + 1):
            for y in range(int((o.bb[1] - lim) / .5), int((o.bb[3] + lim) / .5) + 1):
                idx.update(s.g.get((x, y), ()))
        d = 9.
        oe = edges(o)
        for i in idx:
            a, b = s.E[i]
            if o.n > 2 and inside_convex(a, o.pts):
                return 0.
            for c, e in oe:
                d = min(d, segseg(a, b, c, e))
        return max(0., d - o.r)

    def rdist(s, t, lim=1.0):
        """distance between two regions (0 when they meet)"""
        if s.bb[0] > t.bb[2] + lim or t.bb[0] > s.bb[2] + lim or s.bb[1] > t.bb[3] + lim or t.bb[1] > s.bb[3] + lim:
            return 9.
        a, b = (s, t) if len(s.E) < len(t.E) else (t, s)
        g = 9.
        for p, q in a.E:
            g = min(g, b.dist(O('t', '', [p, q], 0, None, -1, '', a.layer), lim))
            if g <= 0:
                break
        return g


# ============================================================================================== rule scopes (Rules6 text -> predicate)
class Scope:
    """the subset of Altium's query language the file's Clearance rules use"""
    TOK = re.compile(r"\s*(\(|\)|=|'[^']*'|[A-Za-z_][A-Za-z_0-9]*)")

    def __init__(s, text):
        s.t = [m.group(1) for m in s.TOK.finditer(text)]
        assert ''.join(s.t).replace(' ', '') == re.sub(r'\s', '', text), ('scope tokens', text)
        s.i = 0
        s.f = s.expr()
        assert s.i == len(s.t), ('scope parse', text)

    def peek(s):
        return s.t[s.i] if s.i < len(s.t) else None

    def take(s, v=None):
        x = s.t[s.i]
        assert v is None or x == v, (v, x, s.t)
        s.i += 1
        return x

    def expr(s):
        f = s.term()
        while s.peek() == 'Or':
            s.take()
            g = s.term()
            f = (lambda f, g: lambda o, L, d: f(o, L, d) or g(o, L, d))(f, g)
        return f

    def term(s):
        f = s.fac()
        while s.peek() == 'And':
            s.take()
            g = s.fac()
            f = (lambda f, g: lambda o, L, d: f(o, L, d) and g(o, L, d))(f, g)
        return f

    def fac(s):
        x = s.take()
        if x == 'Not':
            g = s.fac()
            return lambda o, L, d: not g(o, L, d)
        if x == '(':
            f = s.expr()
            s.take(')')
            return f
        if x in ('All', 'IsPad', 'IsTrack', 'IsVia', 'IsArc', 'IsThruPin', 'IsThruVia'):
            return {'All': lambda o, L, d: True, 'IsPad': lambda o, L, d: o.k == 'p', 'IsTrack': lambda o, L, d: o.k == 't',
                    'IsVia': lambda o, L, d: o.k == 'v', 'IsArc': lambda o, L, d: False,
                    'IsThruPin': lambda o, L, d: o.k == 'p' and o.hole > 0, 'IsThruVia': lambda o, L, d: o.k == 'v' and o.thruvia}[x]
        if x == 'Name':
            s.take('=')
            v = s.take()[1:-1]
            return lambda o, L, d: o.k == 'p' and (('Free-' + o.pname) if o.free else (o.ref + '-' + o.pname)) == v
        if x in ('InNet', 'InNetClass', 'InComponent', 'InNamedPolygon', 'OnLayer'):
            s.take('(')
            v = s.take()[1:-1]
            s.take(')')
            return {'InNet': lambda o, L, d: o.net == v, 'InNetClass': lambda o, L, d: v in d.classes.get(o.net, ()),
                    'InComponent': lambda o, L, d: o.ref == v, 'InNamedPolygon': lambda o, L, d: o.k == 'g' and o.poly == v,
                    'OnLayer': lambda o, L, d: L == v}[x]
        raise AssertionError(('scope word', x))


def rule_for(doc):
    rs = [dict(r, f1=Scope(r['s1']).f, f2=Scope(r['s2']).f) for r in doc.rules]
    cache = {}

    def rule(a, b, L):
        key = (id(a), id(b), L)
        if key in cache:
            return cache[key]
        for r in rs:
            if r['diff'] and a.net == b.net:
                continue
            if (r['f1'](a, L, doc) and r['f2'](b, L, doc)) or (r['f1'](b, L, doc) and r['f2'](a, L, doc)):
                cache[key] = (r['gap'], r['name'])
                return cache[key]
        cache[key] = (0.0, 'none')
        return cache[key]
    return rule


def connect_for(doc):
    """pad / via against a poured area: (style, spokes, width, air gap, rule) of the highest-priority PolygonConnect rule"""
    rs = [dict(r, f1=Scope(r['s1']).f, f2=Scope(r['s2']).f) for r in doc.pcrules]

    def style(o, s, L):
        for r in rs:
            if (r['f1'](o, L, doc) and r['f2'](s, L, doc)) or (r['f1'](s, L, doc) and r['f2'](o, L, doc)):
                return r['style'], r['spokes'], r['width'], r['air'], r['name']
        return None, 0, 0, 0, 'none'
    return style


# ============================================================================================== board -> objects
def build(doc):
    """{layer: [O]}, regions [Shape], uid -> info"""
    obs = {L: [] for L in STACK}
    uid = 0
    info = {}
    for p in doc.pads:
        pts, r = pad_geo(p)
        npth = p['hole'] > 0 and not p['plated']
        if npth:
            pts, r = [(p['x'], p['y'])], max(p['hole'], p['w'], p['h']) / 2
        lays = STACK if npth else p['layers']
        lab = '%s-%s' % ('Free' if p['free'] else p['ref'], p['name'])
        for L in lays:
            o = O('p', p['net'], pts, r, p, uid, 'pad %s (%.3f, %.3f)' % (lab, p['x'], p['y']), L, ref=p['ref'], pname=p['name'],
                  hole=p['hole'], free=p['free'])
            obs[L].append(o)
        info[uid] = ('p', p)
        uid += 1
    for t in doc.tracks:
        a, b = (t['x1'], t['y1']), (t['x2'], t['y2'])
        obs[t['layer']].append(O('t', t['net'], [a, b] if a != b else [a], t['w'] / 2, t, uid, 'track %.4f (%.4f, %.4f)-(%.4f, %.4f)' % (t['w'], *a, *b), t['layer']))
        info[uid] = ('t', t)
        uid += 1
    for v in doc.vias:
        thru = v['span'][0] == T and v['span'][-1] == B
        for L in v['span']:
            obs[L].append(O('v', v['net'], [(v['x'], v['y'])], v['size'] / 2, v, uid, 'via %s-%s %.2f (%.4f, %.4f)' % (SH[v['span'][0]], SH[v['span'][-1]], v['size'], v['x'], v['y']), L, thruvia=thru))
        info[uid] = ('v', v)
        uid += 1
    S = []
    for r in doc.regions:
        s = Shape(r, uid)
        S.append(s)
        info[uid] = ('g', s)
        uid += 1
    return obs, S, info, uid


class DSU:
    def __init__(s, n):
        s.p = list(range(n))

    def f(s, a):
        while s.p[a] != a:
            s.p[a] = s.p[s.p[a]]
            a = s.p[a]
        return a

    def u(s, a, b):
        s.p[s.f(a)] = s.f(b)


def grid_index(objs, c=1.0):
    g = collections.defaultdict(list)
    for i, o in enumerate(objs):
        for x in range(int(math.floor(o.bb[0] / c)), int(math.floor(o.bb[2] / c)) + 1):
            for y in range(int(math.floor(o.bb[1] / c)), int(math.floor(o.bb[3] / c)) + 1):
                g[(x, y)].append(i)
    return g


def near(g, objs, bb, lim, c=1.0):
    seen = set()
    for x in range(int(math.floor((bb[0] - lim) / c)), int(math.floor((bb[2] + lim) / c)) + 1):
        for y in range(int(math.floor((bb[1] - lim) / c)), int(math.floor((bb[3] + lim) / c)) + 1):
            for i in g.get((x, y), ()):
                if i not in seen:
                    seen.add(i)
                    yield objs[i]


def analyse(doc, want_clear=True):
    """contacts (same net), region clearances (foreign), connectivity"""
    obs, S, info, n = build(doc)
    rule = rule_for(doc)
    E = []                                                # (uid a, uid b, layer)
    gi = {L: grid_index(obs[L]) for L in STACK}
    # object - object contacts, same net
    for L in STACK:
        o = obs[L]
        for i, a in enumerate(o):
            for b in near(gi[L], o, a.bb, 0.001):
                if b.uid <= a.uid or a.net != b.net or not a.net:
                    continue
                if b.bb[0] > a.bb[2] or a.bb[0] > b.bb[2] or b.bb[1] > a.bb[3] or a.bb[1] > b.bb[3]:
                    continue
                if gap(a, b) <= 1e-6:
                    E.append((a.uid, b.uid, L))
    # region - object
    clear = []                                            # (region, other, layer, gap, need, rulename)
    for s in S:
        L = s.layer
        for o in near(gi[L], obs[L], s.bb, 1.0):
            if o.net == s.net and o.net:
                if s.dist(o, 0.01) <= 1e-6:
                    E.append((s.uid, o.uid, L))
                continue
            if not want_clear:
                continue
            g = s.dist(o, 1.0)
            if g >= 9:
                continue
            need, rn = rule(s, o, L)
            clear.append((s, o, L, g, need, rn))
    # region - region
    byL = collections.defaultdict(list)
    for s in S:
        byL[s.layer].append(s)
    for L, ss in byL.items():
        for i, a in enumerate(ss):
            for b in ss[:i]:
                if a.net == b.net and a.net:
                    if a.rdist(b, 0.01) <= 1e-6:
                        E.append((a.uid, b.uid, L))
                    continue
                if not want_clear:
                    continue
                g = a.rdist(b, 1.0)
                if g >= 9:
                    continue
                need, rn = rule(a, b, L)
                clear.append((a, b, L, g, need, rn))
    d = DSU(n)
    for a, b, L in E:
        d.u(a, b)
    return dict(obs=obs, S=S, info=info, n=n, E=E, d=d, clear=clear, rule=rule)


def pad_groups(A):
    """net -> list of frozensets of pad labels (one per connected group)"""
    by = collections.defaultdict(lambda: collections.defaultdict(set))
    for u, (k, x) in A['info'].items():
        if k == 'p' and x['net']:
            by[x['net']][A['d'].f(u)].add('%s-%s' % (x['ref'] or 'Free', x['name']))
    return {net: sorted((frozenset(v) for v in g.values()), key=lambda z: sorted(z)) for net, g in by.items()}


def floating(A):
    """connected groups with copper but no pad"""
    g = collections.defaultdict(list)
    for u in A['info']:
        g[A['d'].f(u)].append(u)
    out = []
    for root, us in g.items():
        if not any(A['info'][u][0] == 'p' for u in us):
            out.append(us)
    return out


def describe(A, u):
    k, x = A['info'][u]
    if k == 'g':
        return x.lab
    if k == 't':
        return '%s track %s %.4f (%.4f, %.4f)-(%.4f, %.4f)' % (SH[x['layer']], x['net'], x['w'], x['x1'], x['y1'], x['x2'], x['y2'])
    if k == 'v':
        return 'via %s %s-%s %.2f (%.4f, %.4f)' % (x['net'], SH[x['span'][0]], SH[x['span'][-1]], x['size'], x['x'], x['y'])
    return 'pad %s-%s %s (%.4f, %.4f)' % (x['ref'] or 'Free', x['name'], x['net'], x['x'], x['y'])


# ============================================================================================== raster helpers
RES = 0.01


def raster(rings, bb, res=RES, pad=0.05):
    """bool mask of a polygon with holes over bb (+pad); returns mask, x0, y0 (cell (j, i) centre = x0 + (i + .5) res, y0 + (j + .5) res)"""
    x0, y0 = bb[0] - pad, bb[1] - pad
    nx, ny = int(math.ceil((bb[2] - bb[0] + 2 * pad) / res)) + 1, int(math.ceil((bb[3] - bb[1] + 2 * pad) / res)) + 1
    im = Image.new('1', (nx, ny))
    dr = ImageDraw.Draw(im)
    P = lambda q: [((x - x0) / res - .5, (y - y0) / res - .5) for x, y in q]
    dr.polygon(P(rings[0]), fill=1)
    for h in rings[1:]:
        dr.polygon(P(h), fill=0)
    return np.array(im, bool), x0, y0


def paint(m, objs, x0, y0, res=RES):
    """add convex objects (skeleton + radius) to mask m (same cell convention as raster())"""
    im = Image.fromarray(m)
    dr = ImageDraw.Draw(im)
    P = lambda x, y: ((x - x0) / res - .5, (y - y0) / res - .5)
    for o in objs:
        q = [P(*p) for p in o.pts]
        r = o.r / res
        if o.n > 2:
            dr.polygon(q, fill=1)
        if r > 0:
            segs = [(q[0], q[0])] if o.n == 1 else [(q[0], q[1])] if o.n == 2 else list(zip(q, q[1:] + q[:1]))
            for (ax, ay), (bx, by) in segs:
                L = math.hypot(bx - ax, by - ay)
                if L > 0:
                    ux, uy = (by - ay) / L * r, -(bx - ax) / L * r
                    dr.polygon([(ax + ux, ay + uy), (bx + ux, by + uy), (bx - ux, by - uy), (ax - ux, ay - uy)], fill=1)
                for zx, zy in ((ax, ay), (bx, by)):
                    dr.ellipse([zx - r, zy - r, zx + r, zy + r], fill=1)
    return np.array(im, bool)


def lobes(m, x0, y0, r, res=RES, amin=0.02):
    """parts of mask m that keep copper deeper than r (an erosion by r), >= amin mm2: (area, cx, cy, label image, ids)"""
    D = ND.distance_transform_edt(m) * res
    core = D > r
    lab, n = ND.label(core, np.ones((3, 3)))
    out = []
    if n:
        ar = ND.sum(core, lab, np.arange(1, n + 1)) * res * res
        for i in np.nonzero(ar >= amin)[0]:
            jj, ii = np.nonzero(lab == i + 1)
            out.append((round(float(ar[i]), 3), round(x0 + (ii.mean() + .5) * res, 2), round(y0 + (jj.mean() + .5) * res, 2), int(i + 1)))
    return sorted(out, reverse=True), lab


def neck_at(m, x0, y0, res=RES):
    """the narrowest connection of mask m: smallest erosion radius that splits it into lobes >= 0.02 mm2; width ~ 2 r, place =
    midpoint of the closest pixels of the two largest lobes at that radius"""
    from scipy.spatial import cKDTree
    for k in range(2, 26):
        r = k * 0.005
        lb, lab = lobes(m, x0, y0, r, res)
        if len(lb) > 1:
            A = np.argwhere(lab == lb[0][3])
            Bq = np.argwhere(lab == lb[1][3])
            d, j = cKDTree(Bq).query(A)
            i = int(np.argmin(d))
            p, q = A[i], Bq[j[i]]
            mid = (round(x0 + ((p[1] + q[1]) / 2 + .5) * res, 3), round(y0 + ((p[0] + q[0]) / 2 + .5) * res, 3))
            return dict(width_le=round(2 * r, 3), at=mid, lobes=[x[:3] for x in lb[:4]])
    return None


def necks(s, relief=(), res=RES):
    """neck and thin-copper figures of a region piece.  relief = the same-net pads it meets through relief spokes: their spokes are cut
    (pad copper + air gap + 0.01 taken out), what is left falls into parts joined only through a pad ('pad-bridged'), and a part that
    still splits under an erosion of 0.125 has a real pour neck < 0.25"""
    m, x0, y0 = raster(s.rings, s.bb, res, 0.4)
    out = {'neck_region': neck_at(m, x0, y0, res)}
    cut = m.copy()
    if relief:
        grown = [O(o.k, o.net, o.pts, o.r + air + 0.01, None, -1, '', o.layer) for o, air in relief]
        cut &= ~paint(np.zeros_like(m), grown, x0, y0, res)
    lab, n = ND.label(cut, np.ones((3, 3)))
    parts, true = [], []
    if n:
        ar = ND.sum(cut, lab, np.arange(1, n + 1)) * res * res
        for i in np.nonzero(ar >= 0.02)[0]:
            sub = lab == i + 1
            jj, ii = np.nonzero(sub)
            parts.append((round(float(ar[i]), 3), round(x0 + (ii.mean() + .5) * res, 2), round(y0 + (jj.mean() + .5) * res, 2)))
            q = neck_at(sub, x0, y0, res)
            if q and q['width_le'] <= 0.25 + 1e-9:
                true.append(q)
    out['parts_after_spoke_cut'] = sorted(parts, reverse=True)
    out['true_necks'] = true
    D = ND.distance_transform_edt(m) * res
    for w in (0.10, 0.25):
        core = D > w / 2
        opened = (ND.distance_transform_edt(~core) * res <= w / 2) if core.any() else np.zeros_like(m)
        thin = m & ~opened
        lab, n = ND.label(thin, np.ones((3, 3)))
        blobs = []
        if n:
            ar = ND.sum(thin, lab, np.arange(1, n + 1)) * res * res
            for i in np.argsort(-ar)[:6]:
                if ar[i] < 0.002:
                    break
                jj, ii = np.nonzero(lab == i + 1)
                blobs.append((round(float(ar[i]), 4), round(x0 + (ii.mean() + .5) * res, 2), round(y0 + (jj.mean() + .5) * res, 2),
                              round(float(D[lab == i + 1].max()) * 2, 3)))
        out['thin_%.2f' % w] = (round(float(thin.sum()) * res * res, 3), blobs)
    return out


def coverage(s, x, y, r, step=0.005):
    """share of a round land (centre x, y, radius r) that lies inside the copper of region s"""
    n = k = 0
    m = int(r / step)
    for i in range(-m, m + 1):
        for j in range(-m, m + 1):
            px, py = x + i * step, y + j * step
            if (px - x) ** 2 + (py - y) ** 2 <= r * r:
                n += 1
                k += s.inside(px, py)
    return k / n


# ============================================================================================== checks
def unmatched(A, Bl, key, crd, tol=2e-4):
    """objects of A with no partner in Bl (same key, coordinates within tol; a track may run either way)"""
    g = collections.defaultdict(list)
    for b in Bl:
        g[key(b)].append(b)
    miss = []
    for a in A:
        c = g.get(key(a), [])
        hit = None
        for b in c:
            ca, cb = crd(a), crd(b)
            if all(abs(x - y) <= tol for x, y in zip(ca, cb)) or (len(ca) == 4 and all(abs(x - y) <= tol for x, y in zip(ca, cb[2:] + cb[:2]))):
                hit = b
                break
        if hit is None:
            miss.append(a)
        else:
            c.remove(hit)
    return miss


def run(after, before, out, forecast=True):
    rep = collections.OrderedDict()
    fail, warn = [], []
    D = Doc(after)
    Db = Doc(before)
    print('after  %s\nbefore %s' % (after, before))
    print('outline %.3f x %.3f, %d corner arcs r %s; origin (%.4f, %.4f)' % (D.W, D.H, len(D.arcs), sorted({round(a['r'], 3) for a in D.arcs}), D.ox, D.oy))
    # ---- the file read against KiCad's model and Regions6 against ShapeBasedRegions6
    M = json.load(open(MODEL_A))
    kt = lambda t: (t['net'], t['layer'], round(t['w'], 3))
    ct = lambda t: (t['x1'], t['y1'], t['x2'], t['y2'])
    kv_ = lambda v: (v['net'], round(v['size'], 3), round(v['hole'], 3), v['span'][0], v['span'][-1])
    cv = lambda v: (v['x'], v['y'])
    dp = [dict(p, pad=p['name']) for p in D.pads]
    kp = lambda p: (p['ref'], p['pad'], p['net'])
    X = json.load(open(FIN + '/emit/x_final.json'))
    mt = (len(unmatched(D.tracks, M['tracks'], kt, ct)), len(unmatched(M['tracks'], D.tracks, kt, ct)))
    mv = (len(unmatched(D.vias, M['vias'], kv_, cv)), len(unmatched(M['vias'], D.vias, kv_, cv)))
    mp = (len(unmatched(dp, M['pads'], kp, cv)), len(unmatched(M['pads'], dp, kp, cv)))
    xv = unmatched([dict(v, span=list(v['span'])) for v in X['vias']], D.vias, kv_, cv)
    xt = (len(unmatched(D.tracks, X['tracks'], kt, ct)), len(unmatched(X['tracks'], D.tracks, kt, ct)), len(unmatched(D.vias, X['vias'], kv_, cv)), len(xv))
    rep['model_vs_file'] = dict(tracks=(len(D.tracks), len(M['tracks'])) + mt, vias=(len(D.vias), len(M['vias'])) + mv, pads=(len(dp), len(M['pads'])) + mp,
                                copper_arcs=D.copper_arcs, copper_fills=D.copper_fills,
                                x_final=dict(tracks_file_only=xt[0], tracks_plan_only=xt[1], vias_file_only=xt[2], vias_plan_only=[(v['net'], v['x'], v['y'], v['span'][0], v['span'][-1]) for v in xv]))
    print('file vs saved_model.json (match within 0.0002 mm): tracks %s, vias %s, pads %s (file, model, file-only, model-only); copper arcs %d, copper fills %d' % (
        rep['model_vs_file']['tracks'], rep['model_vs_file']['vias'], rep['model_vs_file']['pads'], D.copper_arcs, D.copper_fills))
    print('file vs emit/x_final.json: %s' % rep['model_vs_file']['x_final'])
    if any(mt + mv + mp):
        warn.append('file and saved_model.json differ in tracks/vias/pads')
    rc = collections.defaultdict(dict)
    for (stm, L, pn, kd, ko), a in D.reg_check.items():
        rc[(L, pn or '-', kd, ko)][stm] = a
    bad = [(k, v) for k, v in rc.items() if abs(v.get('Regions6', -1) - v.get('ShapeBasedRegions6', -2)) > 0.02]
    print('Regions6 vs ShapeBasedRegions6: %d (layer, polygon, kind) groups, %d with a different area' % (len(rc), len(bad)))
    rep['regions6_vs_shapebased_mismatch'] = [str(b) for b in bad]
    # ---- rules read
    print('\nclearance rules of the file (priority, gap mm, name):')
    for r in D.rules:
        print('   %2d %.4f %s' % (r['prio'], r['gap'], r['name']))
    rep['rules'] = [(r['prio'], round(r['gap'], 4), r['name']) for r in D.rules]

    A = analyse(D)
    Bb = analyse(Db, want_clear=False)
    S = A['S']

    # ============================================================ a  clearance of every region
    print('\n== a  regions against foreign copper (gap = edge to edge; need = the rule Altium applies to the pair)')
    cls = lambda s: s.pname if s.pname != 'teardrop' else 'teardrop'
    low = collections.defaultdict(lambda: [9., None])          # (layer, class) -> smallest gap
    lowm = collections.defaultdict(lambda: [9., None])         # smallest gap - need
    viol, below_design = [], []
    by_rule = collections.defaultdict(lambda: [9., 9., None])  # (class, rule) -> min gap, min margin, example
    for s, o, L, g, need, rn in A['clear']:
        k = (SH[L], cls(s))
        if g < low[k][0]:
            low[k] = [g, (o.lab if hasattr(o, 'lab') else '', need, rn)]
        if g - need < lowm[k][0]:
            lowm[k] = [g - need, (round(g, 4), need, rn, o.lab, s.lab)]
        q = by_rule[(cls(s), rn)]
        if g < q[0]:
            q[0] = g
            q[2] = (o.lab, s.lab)
        q[1] = min(q[1], g - need)
        if g < need - TOL:
            viol.append('%s %s gap %.4f < %.4f (%s) to %s %s | %s' % (SH[L], cls(s), g, need, rn, o.net or '(no net)', o.lab, s.lab))
        if cls(s) == 'teardrop' and g < DESIGN - TOL and need < DESIGN:
            below_design.append((round(g, 4), SH[L], s.net, o.net, o.lab, s.lab))
    for k in sorted(low):
        g, (ol, need, rn) = low[k]
        m = lowm[k]
        print('   %-4s %-18s smallest gap %.4f (%s, rule %s %.3f); smallest margin to its rule %+.4f  [%s %.3f, %s]' % (
            k[0], k[1], g, ol, rn, need, m[0], m[1][2], m[1][1], m[1][3]))
    print('   by rule (region class, rule): smallest gap, smallest margin')
    for k in sorted(by_rule):
        v = by_rule[k]
        print('      %-18s %-28s %.4f  %+.4f   %s' % (k[0], k[1], v[0], v[1], v[2][0]))
    rep['a_smallest'] = {'%s %s' % k: dict(gap=round(v[0], 4), at=v[1][0], rule=v[1][2], need=v[1][1]) for k, v in low.items()}
    rep['a_margin'] = {'%s %s' % k: dict(margin=round(v[0], 4), detail=v[1]) for k, v in lowm.items()}
    rep['a_by_rule'] = {'%s | %s' % k: dict(gap=round(v[0], 4), margin=round(v[1], 4), at=v[2]) for k, v in by_rule.items()}
    rep['a_violations'] = viol
    per = collections.OrderedDict()
    for s_, o, L, g, need, rn in A['clear']:
        if s_.pname == 'teardrop':
            continue
        k = s_.uid
        if k not in per or g - need < per[k][1]:
            per[k] = (g, g - need, need, rn, o.lab if hasattr(o, 'lab') else '', s_)
    print('   per poured piece: smallest margin (gap - rule) and where (6 decimals; Altium rule values are whole 1e-4 mil, 0.2 mm = 7.874 mil = 0.1999996 mm)')
    rows = []
    for k, (g, m, need, rn, ol, s_) in sorted(per.items(), key=lambda kv: (kv[1][5].layer, kv[1][5].pname, -kv[1][5].r['area'])):
        rows.append(dict(piece=s_.lab, sub=s_.r['props'].get('SUBPOLYINDEX'), gap=round(g, 6), need=round(need, 6), margin=round(m, 6), rule=rn, at=ol))
        print('      %-4s %-18s sub %-3s %8.3f mm2  gap %.6f  rule %-28s %.6f  margin %+.6f  %s' % (
            SH[s_.layer], s_.pname, s_.r['props'].get('SUBPOLYINDEX'), s_.r['area'], g, rn, need, m, ol))
    rep['a_per_piece'] = rows
    rr = collections.defaultdict(lambda: [9., None])
    for a_, b_, L, g, need, rn in A['clear']:
        if a_.k == 'g' and getattr(b_, 'k', '') == 'g' and a_.pname != 'teardrop' and b_.pname != 'teardrop':
            k = (SH[L],) + tuple(sorted((a_.pname, b_.pname)))
            if g < rr[k][0]:
                rr[k] = [g, (rn, need)]
    for k, v in sorted(rr.items()):
        print('   poured area to poured area %-4s %s / %s: gap %.6f, rule %s %.6f' % (k[0], k[1], k[2], v[0], v[1][0], v[1][1]))
    rep['a_area_to_area'] = {'%s %s / %s' % k: dict(gap=round(v[0], 6), rule=v[1][0], need=v[1][1]) for k, v in rr.items()}
    print('   violations (gap < rule - %.3f): %d' % (TOL, len(viol)))
    for x in viol[:40]:
        print('      ', x)
    fail += ['a: ' + x for x in viol]
    below_design.sort()
    rep['a_teardrops_below_design_0.09'] = below_design
    print('   teardrops nearer than the 0.09 design clearance to foreign copper (rule allows it; information): %d' % len(below_design))
    for x in below_design[:12]:
        print('      ', x)

    # ============================================================ b  edge, NPTH, keep-outs, cut-outs
    print('\n== b  regions against the outline, NPTH walls, keep-out fills, cut-outs, cfg1 keep-out boxes')
    def edge_of(doc, regs):
        lo = collections.defaultdict(lambda: [9., None])
        for r in regs:
            for q in r['pts']:
                e = doc.outline_dist(*q)
                k = (SH[r['layer']], r['pname'])
                if e < lo[k][0]:
                    lo[k] = [e, (round(q[0], 3), round(q[1], 3))]
        return lo
    edge_low = edge_of(D, D.regions)
    edge_bef = edge_of(Db, Db.regions)
    bf = []
    for k in sorted(edge_low):
        e, at = edge_low[k]
        need = CFG['edge'] if k[1] in FILLS + ('V1_MID',) else 0.25 if k[1] in PLANES else 0.30
        same = k in edge_bef and abs(edge_bef[k][0] - e) < 1e-6 and edge_bef[k][1] == at
        print('   %-4s %-18s nearest the outline %.4f at %s (limit %.2f: %s)%s' % (k[0], k[1], e, at, need,
              'cfg1 edge' if need == .40 else 'plane pull-back, design note' if need == .25 else 'router EDGE',
              '; before-board: %.4f at %s%s' % (edge_bef[k][0], edge_bef[k][1], ' (unchanged by the pass)' if same else '') if k in edge_bef else ''))
        if e < need - TOL:
            if same:
                warn.append('edge %s %s %.4f < %.2f at %s, the same in the before-board (not made by the pass)' % (k[0], k[1], e, need, at))
            else:
                bf.append('edge %s %s %.4f < %.2f at %s' % (k[0], k[1], e, need, at))
    rep['b_edge'] = {'%s %s' % k: dict(d=round(v[0], 4), at=v[1]) for k, v in edge_low.items()}
    npth = [p for p in D.pads if p['hole'] > 0 and not p['plated']]
    print('   NPTH holes in the file: %d %s' % (len(npth), [('%s-%s' % (p['ref'], p['name']), round(p['x'], 3), round(p['y'], 3), round(p['hole'], 3)) for p in npth]))
    nl = collections.defaultdict(lambda: [9., None])
    for p in npth:
        ho = O('p', '', [(p['x'], p['y'])], p['hole'] / 2, p, -1, 'NPTH', T)
        for s in S:
            g = s.dist(ho, 3.0)
            k = (SH[s.layer], cls(s))
            if g < nl[k][0]:
                nl[k] = [g, (round(p['x'], 2), round(p['y'], 2))]
    for k in sorted(nl):
        print('   %-4s %-18s nearest NPTH wall %.4f at hole %s (limit 0.40)' % (k[0], k[1], nl[k][0], nl[k][1]))
        if k[1] != 'teardrop' and nl[k][0] < 0.40 - TOL:
            bf.append('NPTH %s %s %.4f < 0.40' % (k[0], k[1], nl[k][0]))
        if k[1] == 'teardrop' and nl[k][0] < 0.25 - TOL:
            bf.append('NPTH %s teardrop %.4f < 0.25 (Clearance_NPTH_Track)' % (k[0], nl[k][0]))
    rep['b_npth'] = {'%s %s' % k: dict(d=round(v[0], 4), at=v[1]) for k, v in nl.items()}
    # panel tab windows (tools/package_fabrication_release.py, PANEL 2026-12-11): copper keeps 1.0 mm from the edge inside them
    windows = {'bottom': ((2.6, 5.2), (45.6, 48.2)), 'top': ((2.6, 5.2), (45.6, 48.2)), 'left': ((2.6, 5.2),)}
    tw = collections.defaultdict(lambda: [9., None])
    for s in S:
        for ring in s.rings:
            for a_, b_ in zip(ring, ring[1:] + ring[:1]):
                for edge, spans_ in windows.items():
                    ax = 0 if edge in ('bottom', 'top') else 1
                    dist = (lambda p: p[1]) if edge == 'bottom' else (lambda p: D.H - p[1]) if edge == 'top' else (lambda p: p[0])
                    for lo, hi in spans_:
                        u0, u1 = a_[ax], b_[ax]
                        lo_, hi_ = lo + 1e-6, hi - 1e-6           # strictly inside the span, as the packager tests (a1 > lo and a0 < hi)
                        if max(u0, u1) <= lo_ or min(u0, u1) >= hi_:
                            continue
                        pts = []
                        for u in (lo_, hi_):              # the edge clipped to the window span: its distance is smallest at the ends
                            if min(u0, u1) <= u <= max(u0, u1) and u1 != u0:
                                t_ = (u - u0) / (u1 - u0)
                                pts.append((a_[0] + t_ * (b_[0] - a_[0]), a_[1] + t_ * (b_[1] - a_[1])))
                        pts += [p for p in (a_, b_) if lo_ < p[ax] < hi_]
                        for p in pts:
                            k = (SH[s.layer], cls(s), edge)
                            if dist(p) < tw[k][0]:
                                tw[k] = [dist(p), (round(p[0], 3), round(p[1], 3))]
    for k in sorted(tw):
        lim_ = 1.0 if k[1] in FILLS + ('V1_MID',) or k[1] == 'teardrop' else 0.25
        print('   %-4s %-18s inside the %-6s tab windows: nearest the edge %.4f at %s (limit %.2f%s)' % (
            k[0], k[1], k[2], tw[k][0], tw[k][1], lim_, '' if lim_ == 1.0 else ', planes: PANEL states the 0.25 pull-back'))
        if tw[k][0] < lim_ - TOL:
            bf.append('tab window %s %s %s %.4f < %.2f at %s' % (k[0], k[1], k[2], tw[k][0], lim_, tw[k][1]))
    if not any(k[1] in FILLS for k in tw):
        print('   no Top / Bottom GND fill copper inside any tab window span')
    rep['b_tab_windows'] = {'%s %s %s' % k: dict(d=round(v[0], 4), at=v[1]) for k, v in tw.items()}
    print('   keep-out fills in the file: %d %s; keep-out tracks %d; keep-out regions %d' % (
        len(D.keep_fills), collections.Counter(f['layer'] for f in D.keep_fills), len(D.keep_tracks), len(D.keep_regions)))
    kl = collections.defaultdict(lambda: [9., None])
    for f in D.keep_fills:
        ko = O('k', '', [(f['x0'], f['y0']), (f['x1'], f['y0']), (f['x1'], f['y1']), (f['x0'], f['y1'])], 0, f, -1, 'keep-out', f['layer'])
        for s in S:
            if f['layer'] not in (s.layer, 'Keep-Out'):
                continue
            g = s.dist(ko, 2.0)
            k = (SH[s.layer], cls(s))
            if g < kl[k][0]:
                kl[k] = [g, (round(f['x0'], 3), round(f['y0'], 3), round(f['x1'], 3), round(f['y1'], 3))]
            if g <= 1e-6:
                bf.append('keep-out fill %s overlapped by %s' % (kl[k][1], s.lab))
    for k in sorted(kl):
        need = CFG['gap'] if k[1] in FILLS + ('V1_MID',) else 0.0762
        print('   %-4s %-18s nearest keep-out fill %.4f %s (fill rule %.3f)' % (k[0], k[1], kl[k][0], kl[k][1], need))
        if 0 < kl[k][0] < need - TOL:
            warn.append('keep-out fill %s %s gap %.4f < %.3f' % (k[0], k[1], kl[k][0], need))
    rep['b_keepout_fills'] = {'%s %s' % k: dict(d=round(v[0], 4), box=v[1]) for k, v in kl.items()}
    # cut-outs and cfg1 boxes: overlap area on a raster (cut-out eroded by one cell)
    co = []
    for c in D.cutouts:
        cb = (min(p[0] for p in c['pts']), min(p[1] for p in c['pts']), max(p[0] for p in c['pts']), max(p[1] for p in c['pts']))
        co.append((c['layer'], [c['pts']], cb, 'cut-out at (%.2f, %.2f)-(%.2f, %.2f)' % cb))
    for L, boxes in CFG['keepout'].items():
        for z in boxes:
            co.append((L, [[(z[0], z[1]), (z[2], z[1]), (z[2], z[3]), (z[0], z[3])]], tuple(z[:4]), 'cfg1 %s' % z[4]))
    ov = []
    for L, rings, cb, nm in co:
        cs = Shape(dict(layer=L, net='', pname='cut', pts=rings[0], holes=[], area=RG.area(rings[0]), props={}), -1)
        for s in S:
            if s.pname == 'teardrop':                     # cut-outs and the cfg1 boxes bind the pours only; teardrops are track copper
                continue
            if s.layer != L or s.bb[0] > cb[2] or s.bb[2] < cb[0] or s.bb[1] > cb[3] or s.bb[3] < cb[1]:
                continue
            deep = 0.0                                    # how far a corner of one lies inside the other (exact, vertices)
            for p in s.r['pts'] + [q for h in s.r['holes'] for q in h]:
                if cs.inside(*p):
                    deep = max(deep, cs.bdist(*p, lim=1.0))
            for p in rings[0]:
                if s.inside(*p):
                    deep = max(deep, s.bdist(*p, lim=1.0))
            if deep > 0:
                ov.append((round(deep, 4), nm, s.lab))
    ov.sort(reverse=True)
    print('   polygon cut-outs in the file: %s; corners of a poured area inside a cut-out / cfg1 keep-out box (or the reverse), depth mm: %d %s' % (
        collections.Counter(c['layer'] for c in D.cutouts), len(ov), ov[:8]))
    rep['b_cutout_overlap'] = ov
    bf += ['overlap %s' % (x,) for x in ov if x[0] > TOL]
    rep['b_fail'] = bf
    fail += ['b: ' + x for x in bf]

    # ============================================================ c  connectivity
    print('\n== c  connectivity, regions counted as copper (before-board without regions but its two planes)')
    ga, gb = pad_groups(A), pad_groups(Bb)
    split, joined = [], []
    for net in sorted(set(ga) | set(gb)):
        na, nb = len(ga.get(net, [])), len(gb.get(net, []))
        if na > nb:
            split.append((net, nb, na, [sorted(z)[:4] for z in ga[net]][:4]))
        elif na < nb:
            joined.append((net, nb, na))
    opened = [(net, len(g)) for net, g in ga.items() if len(g) > 1]
    print('   nets with pads: before %d, after %d; nets in more than one piece after: %d %s' % (len(gb), len(ga), len(opened), opened[:10]))
    print('   nets split by the pass (more pad groups than before): %d %s' % (len(split), split[:6]))
    print('   nets joined by the pass (fewer pad groups than before): %d %s' % (len(joined), joined[:10]))
    rep['c_open_after'] = opened
    rep['c_split'] = split
    rep['c_joined'] = joined
    fail += ['c: net split %s' % (x,) for x in split]
    fa, fb = floating(A), floating(Bb)
    print('   floating copper (groups without any pad): before %d, after %d' % (len(fb), len(fa)))
    fl = []
    for us in fa:
        fl.append([describe(A, u) for u in us][:4])
    for x in fl[:12]:
        print('      ', x)
    rep['c_floating_after'] = fl
    rep['c_floating_before'] = [[describe(Bb, u) for u in us][:4] for us in fb]
    if len(fa) > len(fb):
        fail.append('c: %d floating copper groups after, %d before' % (len(fa), len(fb)))
    # GND pieces of the outer fills: joined to the L2 plane, and their direct vertical ties
    d = A['d']
    l2 = [s for s in S if s.layer == L2 and s.pname == 'L2_GND_FEATHER']
    assert len(l2) == 1, len(l2)
    l2root = d.f(l2[0].uid)
    # vertical graph: GND vias, GND through pads, GND copper of L2..L5 only (no outer-layer copper)
    inner = set(STACK[1:5])
    dv = DSU(A['n'])
    for a, b, L in A['E']:
        if L in inner:
            ka, kb = A['info'][a][0], A['info'][b][0]
            ok = lambda k, u: k in ('v', 'g') or (k == 't') or (k == 'p' and A['info'][u][1]['hole'] > 0)
            if ok(ka, a) and ok(kb, b):
                dv.u(a, b)
    vroot = dv.f(l2[0].uid)
    con = collections.defaultdict(set)
    for a, b, L in A['E']:
        con[a].add((b, L))
        con[b].add((a, L))
    pieces = []
    for s in S:
        if s.pname not in FILLS:
            continue
        ties = sorted(describe(A, u) for u, L in con[s.uid] if L == s.layer and A['info'][u][0] in 'vp' and
                      (A['info'][u][0] == 'v' or A['info'][u][1]['hole'] > 0) and dv.f(u) == vroot)
        touch = collections.Counter(A['info'][u][0] for u, L in con[s.uid] if L == s.layer)
        pieces.append(dict(layer=SH[s.layer], poly=s.pname, sub=s.r['props'].get('SUBPOLYINDEX'), area=round(s.r['area'], 3),
                           bb=[round(v, 2) for v in s.bb], joined_L2=d.f(s.uid) == l2root, ties=len(ties), tie_list=ties[:6],
                           touches=dict(touch), touch_list=sorted(describe(A, u) for u, L in con[s.uid] if L == s.layer)[:8]))
    loose = [p for p in pieces if not p['joined_L2']]
    zero = [p for p in pieces if p['joined_L2'] and p['ties'] == 0]
    one = [p for p in pieces if p['ties'] == 1]
    print('   Top/Bottom GND pieces: %d; not joined to the L2 plane: %d; joined but with no direct vertical tie: %d; one tie: %d' % (
        len(pieces), len(loose), len(zero), len(one)))
    for p in loose + zero + one:
        print('      %-3s %s sub %-3s %7.3f mm2 box %s joined_L2 %s ties %d touches %s %s' % (p['layer'], p['poly'], p['sub'], p['area'], p['bb'],
                                                                                         p['joined_L2'], p['ties'], p['touches'], p['tie_list'][:2]))
        if p['ties'] == 0:
            print('          touches:', p['touch_list'])
    if zero:
        warn.append('c: %d GND fill piece(s) joined to L2 only through outer-layer copper (no via / through pad of their own): %s' % (
            len(zero), [(p['layer'], p['sub'], p['area'], p['bb']) for p in zero]))
    ties_hist = collections.Counter(min(p['ties'], 5) for p in pieces)
    print('   direct ties per piece (5 = 5 or more): %s' % dict(sorted(ties_hist.items())))
    rep['c_gnd_pieces'] = pieces
    fail += ['c: loose GND piece %s' % p for p in loose]
    # V1_MID
    for s in S:
        if s.pname == 'V1_MID':
            t = [describe(A, u) for u, L in con[s.uid] if L == s.layer]
            vroot1 = [g for g in ga.get('VCC1V0', [])]
            same = d.f(s.uid) == d.f(next(u for u, (k, x) in A['info'].items() if k == 'p' and x['net'] == 'VCC1V0'))
            print('   V1_MID (%s, %.3f mm2): touches %d VCC1V0 objects %s; joined to the VCC1V0 pads: %s; VCC1V0 pad groups %d' % (
                s.net, s.r['area'], len(t), dict(collections.Counter(A['info'][u][0] for u, L in con[s.uid] if L == s.layer)), same, len(vroot1)))
            for x in t:
                print('      ', x)
            rep['c_v1_mid'] = dict(net=s.net, area=round(s.r['area'], 3), touches=t, joined=same)
            if s.net != 'VCC1V0' or not t or not same:
                fail.append('c: V1_MID not on VCC1V0 copper')
    # teardrops: what they touch
    td = [s for s in S if s.pname == 'teardrop']
    tk = collections.Counter()
    odd = []
    for s in td:
        ks = collections.Counter()
        for u, L in con[s.uid]:
            if L != s.layer:
                continue
            k, x = A['info'][u]
            ks['TH pad' if k == 'p' and x['hole'] > 0 else 'SMD pad' if k == 'p' else {'v': 'via', 't': 'track', 'g': 'region'}[k]] += 1
        tk[tuple(sorted(ks))] += 1
        if not (ks['via'] or ks['TH pad']) or not ks['track']:
            odd.append((s.lab, dict(ks)))
    print('   teardrops: %d; what each touches: %s; without a via/TH pad or without a track: %d %s' % (len(td), dict(tk), len(odd), odd[:4]))
    smd = []
    for s in td:
        us = [u for u, L in con[s.uid] if L == s.layer]
        pads_ = [A['info'][u][1] for u in us if A['info'][u][0] == 'p' and A['info'][u][1]['hole'] == 0]
        if not pads_:
            continue
        m, x0, y0 = raster(s.rings, s.bb, 0.005, 0.05)
        objs = [o for o in A['obs'][s.layer] if o.uid in set(us)]
        u_ = paint(np.zeros_like(m), objs, x0, y0, 0.005)
        ext = m & ~u_
        dmax = float((ND.distance_transform_edt(~u_) * 0.005)[ext].max()) if ext.any() else 0.0
        smd.append(('%s-%s' % (pads_[0]['ref'], pads_[0]['name']), s.net, round(float(ext.sum()) * 0.005 ** 2, 4), round(dmax, 3), s.lab))
    smd.sort(key=lambda z: -z[3])
    print('   teardrops that also touch an SMD pad: %d (pad, net, copper outside pad/via/track mm2, farthest mm outside): %s' % (len(smd), smd[:17]))
    rep['c_teardrops_on_smd_pads'] = smd
    rep['c_teardrops'] = dict(n=len(td), touch=str(dict(tk)), odd=odd)

    # ============================================================ d  areas and pieces
    print('\n== d  area and pieces per layer / polygon (ShapeBasedRegions6, holes subtracted)')
    ar = collections.defaultdict(lambda: [0, 0.])
    for s in S:
        k = (SH[s.layer], s.pname, s.net if s.pname != 'teardrop' else '*')
        ar[k][0] += 1
        ar[k][1] += s.r['area']
    for k in sorted(ar):
        print('   %-4s %-18s %-8s %4d pieces %8.2f mm2' % (*k, ar[k][0], ar[k][1]))
    rep['d_area'] = {'%s %s %s' % k: dict(n=v[0], mm2=round(v[1], 2)) for k, v in ar.items()}
    for L, nm, fc in ((T, 'GND_TOP', (286, 25)), (B, 'GND_BOTTOM', (250, 24))):
        n_, a_ = ar[(SH[L], nm, 'GND')]
        print('   %s: %.2f mm2 in %d pieces; forecast ~%d mm2 in ~%d (%.0f %% of the forecast area)' % (nm, a_, n_, fc[0], fc[1], 100 * a_ / fc[0]))
    small = sorted((round(s.r['area'], 3), SH[s.layer], s.pname, [round(v, 2) for v in s.bb]) for s in S if s.pname in FILLS + ('V1_MID',) and s.r['area'] < CFG['amin'])
    print('   fill / supply pieces under %.1f mm2: %d %s' % (CFG['amin'], len(small), small))
    rep['d_small'] = small
    style = connect_for(D)
    nk = []
    sty = collections.Counter()
    for s in S:
        if s.pname not in FILLS + ('V1_MID',):
            continue
        ids = {u for u, L in con[s.uid] if L == s.layer}
        rel = []
        for o in A['obs'][s.layer]:
            if o.uid in ids and o.k == 'p':
                st_ = style(o, s, s.layer)
                sty[(s.pname, st_[0], st_[1], st_[4])] += 1
                if st_[0] == 'Relief':
                    rel.append((o, st_[3]))
        q = necks(s, rel)
        nk.append(dict(piece=s.lab, sub=s.r['props'].get('SUBPOLYINDEX'), area=round(s.r['area'], 3), relief_pads=len(rel), **q))
    print('   pads met by the poured areas, by PolygonConnect rule (area, style, spokes, rule): %s' % dict(sorted(sty.items(), key=str)))
    rep['d_connect_styles'] = {str(k): v for k, v in sty.items()}
    n30 = [x for x in nk if x['neck_region'] and x['neck_region']['width_le'] <= 0.30 + 1e-9]
    print('   first split of the region copper alone (erosion, raster 0.01; width <= 2 r): %d pieces split at <= 0.30 mm, all widths %s' % (
        len(n30), sorted({x['neck_region']['width_le'] for x in n30})))
    tn = [(x['piece'], q) for x in nk for q in x['true_necks']]
    pb = [(x['piece'], x['parts_after_spoke_cut']) for x in nk if len(x['parts_after_spoke_cut']) > 1]
    print('   with the relief spokes cut: pour necks <= 0.25 mm: %d %s' % (len(tn), tn[:6]))
    print('   pieces whose copper is joined only through a relief pad (parts >= 0.02 mm2 after the spoke cut): %d' % len(pb))
    for pc, parts in pb:
        print('      %s: %s' % (pc, parts[:5]))
    rep['d_true_necks'] = tn
    rep['d_pad_bridged'] = pb
    if tn:
        warn.append('d: %d pour neck(s) <= 0.25 mm away from relief spokes: %s' % (len(tn), tn))
    th = sorted(((b_[0], x['piece'], b_) for x in nk for b_ in x['thin_0.10'][1]), reverse=True)
    print('   copper narrower than 0.10 mm: blobs >= 0.002 mm2 of an opening by 0.05: %d %s' % (len(th), th[:6]))
    print('   (total opening residue < 0.10 per piece, corners included, largest: %s)' % (sorted(((x['thin_0.10'][0], x['piece']) for x in nk), reverse=True)[:3],))
    t25 = sorted(((b_[0], x['piece'], b_) for x in nk for b_ in x['thin_0.25'][1]), reverse=True)
    print('   copper narrower than 0.25 mm (relief spokes 0.15 included): largest blobs %s' % (t25[:5],))
    rep['d_necks'] = nk

    # ============================================================ e  stitch vias
    print('\n== e  stitching vias of parts/d_stitch.json in the saved file')
    st = json.load(open(STITCH))['vias']
    ok_e = []
    for v in st:
        span = STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]
        hit = [w for w in D.vias if w['net'] == v['net'] and abs(w['x'] - v['x']) < 0.002 and abs(w['y'] - v['y']) < 0.002 and w['span'] == span]
        tag = '%s-%s (%.3f, %.3f)' % (SH[span[0]], SH[span[-1]], v['x'], v['y'])
        if not hit:
            print('   %-28s ABSENT in the saved file' % tag)
            ok_e.append(dict(via=tag, present=False))
            continue
        w = hit[0]
        o = O('v', 'GND', [(w['x'], w['y'])], w['size'] / 2, w, -1, '', T)
        row = dict(via=tag, present=True, size=w['size'])
        for L in ([T, B] if span[-1] == B else [T]):
            ins = [s for s in S if s.layer == L and s.pname in FILLS and s.inside(w['x'], w['y'])]
            if not ins:
                row[SH[L]] = 'NOT inside a GND fill piece'
                ok_e.append(row)
                fail.append('e: %s not inside a %s GND piece' % (tag, SH[L]))
                continue
            s = ins[0]
            m = s.bdist(w['x'], w['y']) - w['size'] / 2
            cov = coverage(s, w['x'], w['y'], w['size'] / 2)
            row[SH[L]] = dict(sub=s.r['props'].get('SUBPOLYINDEX'), piece_mm2=round(s.r['area'], 3), centre_inside=True,
                              land_in_piece=round(cov, 3), edge_from_centre=round(m + w['size'] / 2, 4))
            if cov < 0.5:
                fail.append('e: %s land only %.0f %% inside its %s piece' % (tag, 100 * cov, SH[L]))
        l2t = l2[0].dist(O('v', 'GND', [(w['x'], w['y'])], w['size'] / 2, w, -1, '', L2), 0.01) <= 1e-6
        row['L2_contact'] = l2t
        if not l2t:
            fail.append('e: %s does not meet the L2 plane' % tag)
        if span[-1] == B:
            l5 = [s for s in S if s.layer == L5 and s.pname == 'L5_VCC3V3_FEATHER'][0]
            row['L5_gap'] = round(l5.dist(O('v', 'GND', [(w['x'], w['y'])], w['size'] / 2, w, -1, '', L5), 1.0), 4)
        print('   %-28s %s' % (tag, {k: v for k, v in row.items() if k not in ('via',)}))
        ok_e.append(row)
    rep['e_stitch'] = ok_e

    # ============================================================ forecast against the saved fill
    if forecast:
        try:
            rep['forecast'] = forecast_diff(S, D)
        except Exception as ex:                       # the forecast is information only
            print('   forecast comparison not run:', repr(ex))
            rep['forecast'] = repr(ex)

    rep['fail'] = fail
    rep['warn'] = warn
    print('\nWARN %d' % len(warn))
    for x in warn:
        print('   ', x)
    print('FAIL %d' % len(fail))
    for x in fail[:40]:
        print('   ', x)
    print('VERDICT', 'FAIL' if fail else 'PASS')
    os.makedirs(out, exist_ok=True)
    json.dump(rep, open(out + '/fill_check.json', 'w'), indent=1, default=str)
    print('report', out + '/fill_check.json')
    return not fail


def forecast_diff(S, D):
    """fx.py's forecast of the outer GND fill (cfg1 + the four parts, grid 0.02) against the saved pieces"""
    sys.path.insert(0, FIN)
    import fx
    style = connect_for(D)
    parts = [FIN + '/parts/%s.json' % n for n in ('a_copper', 'b_supply', 'c_fid', 'd_stitch')]
    M = fx.load(parts)
    M['vias'] = [v for v in M['vias'] if not (abs(v['x'] - 37.40) < 1e-6 and abs(v['y'] - 2.55) < 1e-6 and v['span'] == [T, L2])]   # dropped laser
    print('\n== forecast (fx.py, grid %.2f) against the saved GND fill' % fx.CELL)
    out = {}
    for L, nm in ((T, 'GND_TOP'), (B, 'GND_BOTTOM')):
        g, f, lab, keep, area = fx.fill(M, L, CFG)
        sv = np.zeros_like(f)
        for s in S:
            if s.layer == L and s.pname == nm:
                m, x0, y0 = raster(s.rings, s.bb, fx.CELL, 0.04)
                i0, j0 = int(round((x0 + fx.CELL / 2) / fx.CELL)), int(round((y0 + fx.CELL / 2) / fx.CELL))
                jj, ii = np.nonzero(m)
                jj, ii = jj + j0, ii + i0
                k = (jj >= 0) & (jj < sv.shape[0]) & (ii >= 0) & (ii < sv.shape[1])
                sv[jj[k], ii[k]] = True
        c2 = fx.CELL ** 2
        miss = f & ~sv
        extra = sv & ~f
        lb, n = ND.label(miss, np.ones((3, 3)))
        blobs = []
        if n:
            a = ND.sum(miss, lb, np.arange(1, n + 1)) * c2
            for i in np.argsort(-a):
                if a[i] < 0.5:
                    break
                jj, ii = np.nonzero(lb == i + 1)
                blobs.append((round(float(a[i]), 2), [round(ii.min() * fx.CELL, 2), round(jj.min() * fx.CELL, 2), round(ii.max() * fx.CELL, 2), round(jj.max() * fx.CELL, 2)]))
        print('   %s: forecast %.1f mm2, saved %.1f mm2 (raster), forecast-only %.1f mm2, saved-only %.1f mm2; forecast-only blobs >= 0.5 mm2: %d' % (
            nm, f.sum() * c2, sv.sum() * c2, miss.sum() * c2, extra.sum() * c2, len(blobs)))
        # each forecast piece: how much of it Altium poured, and what GND copper it met in the forecast (vias / tracks join it directly,
        # pads by the file's PolygonConnect rule: direct or relief)
        kinds = {}
        for kname in ('via', 'track', 'pad_direct', 'pad_relief'):
            kinds[kname] = g.empty()
        for t in M['tracks']:
            if t['layer'] == L and t['net'] == 'GND':
                g.seg(kinds['track'], t['x1'], t['y1'], t['x2'], t['y2'], t['w'] / 2)
        for v in M['vias']:
            if L in v['span'] and v['net'] == 'GND':
                g.seg(kinds['via'], v['x'], v['y'], v['x'], v['y'], v['size'] / 2)
        dummy = O('g', 'GND', [(0, 0)], 0, None, -1, '', L, poly=nm)
        for q in M['pads']:
            if L in fx.G.pad_layers(q) and q['net'] == 'GND' and not (q['drill'] > 0 and not q['plated']):
                o = O('p', 'GND', [(q['x'], q['y'])], 0, None, -1, '', L, ref=q['ref'], pname=q['pad'], hole=q['drill'])
                g.pad(kinds['pad_direct' if style(o, dummy, L)[0] == 'Direct' else 'pad_relief'], q, 0.0)
        rows = []
        for q in range(1, len(keep)):
            if not keep[q]:
                continue
            pc = (lab == q) & f
            A_ = float(pc.sum()) * c2
            got = float((pc & sv).sum()) * c2
            ct = {k: int(((lab == q) & m_).any()) for k, m_ in kinds.items()}
            jj, ii = np.nonzero(pc)
            rows.append(dict(mm2=round(A_, 2), saved_pct=round(100 * got / A_), contacts=ct,
                             box=[round(ii.min() * fx.CELL, 2), round(jj.min() * fx.CELL, 2), round(ii.max() * fx.CELL, 2), round(jj.max() * fx.CELL, 2)]))
        rows.sort(key=lambda r: -r['mm2'])
        cat = collections.defaultdict(lambda: [0, 0., 0.])
        for r in rows:
            c = r['contacts']
            k = 'via or track' if c['via'] or c['track'] else 'direct pad only' if c['pad_direct'] else 'relief pads only' if c['pad_relief'] else 'none'
            cat[k][0] += 1
            cat[k][1] += r['mm2']
            cat[k][2] += r['mm2'] * (1 - r['saved_pct'] / 100)
        print('   forecast pieces by the GND copper they meet: %s  (count, forecast mm2, forecast mm2 not poured)' % {k: (v[0], round(v[1], 1), round(v[2], 1)) for k, v in cat.items()})
        print('   forecast pieces less than half poured:')
        for r in rows:
            if r['saved_pct'] < 50:
                print('      %6.2f mm2 poured %3d %% box %s contacts %s' % (r['mm2'], r['saved_pct'], r['box'], {k: v for k, v in r['contacts'].items() if v}))
        # the same forecast with the relief air gap of the file's PolygonConnect rules (fx.py pours over relief pads): every relief pad
        # keeps the fill at its air gap; a piece that reaches the edge of that gap is joined by spokes (kept like a touching piece)
        rel = g.empty()
        air = max(r['air'] for r in D.pcrules if r['style'] == 'Relief')
        for q in M['pads']:
            if L in fx.G.pad_layers(q) and q['net'] == 'GND' and not (q['drill'] > 0 and not q['plated']):
                o = O('p', 'GND', [(q['x'], q['y'])], 0, None, -1, '', L, ref=q['ref'], pname=q['pad'], hole=q['drill'])
                if style(o, dummy, L)[0] == 'Relief':
                    g.pad(rel, q, 0.0)
        drel = fx.edt(rel)
        a2 = fx.region(g, M, L, CFG) & ~fx.foreign(g, M, L, 'GND', CFG) & (drel > air)
        r_ = CFG['neck'] / 2 / fx.CELL
        core = ND.distance_transform_edt(np.pad(a2, 1))[1:-1, 1:-1] > r_
        a2 = ND.distance_transform_edt(~core) <= r_
        o2 = (kinds['via'] | kinds['track'] | kinds['pad_direct']) & ~rel
        spoke = (drel > air) & (drel <= air + 2 * fx.CELL)
        lab2, n2 = ND.label(a2 | o2, structure=np.ones((3, 3)))
        ar2 = ND.sum(a2, lab2, np.arange(n2 + 1)) * c2
        keep2 = np.zeros(n2 + 1, bool)
        keep2[np.unique(lab2[(o2 | (spoke & a2)) & (lab2 > 0)])] = True
        keep2 &= ar2 >= CFG['amin']
        keep2[0] = False
        f2 = a2 & keep2[lab2]
        n_k2 = int(keep2.sum())
        print('   forecast with the %.3f mm relief air gap: %.1f mm2 in %d pieces (saved %.1f mm2 raster); still forecast-only %.1f mm2, saved-only %.1f mm2' % (
            air, f2.sum() * c2, n_k2, sv.sum() * c2, (f2 & ~sv).sum() * c2, (sv & ~f2).sum() * c2))
        out[nm] = dict(forecast=round(float(f.sum() * c2), 2), saved=round(float(sv.sum() * c2), 2), forecast_only=round(float(miss.sum() * c2), 2),
                       saved_only=round(float(extra.sum() * c2), 2), blobs=blobs, pieces=rows, by_contact={k: v for k, v in cat.items()},
                       forecast_relief=dict(mm2=round(float(f2.sum() * c2), 2), pieces=n_k2, forecast_only=round(float((f2 & ~sv).sum() * c2), 2),
                                            saved_only=round(float((sv & ~f2).sum() * c2), 2)))
        np.save(OUT + '/forecast_%s.npy' % nm, f)
        np.save(OUT + '/saved_%s.npy' % nm, sv)
    return out


def main():
    a = sys.argv[1:]
    get = lambda k, d: a[a.index(k) + 1] if k in a else d
    ok = run(get('--after', AFTER), get('--before', BEFORE), get('--out', OUT), '--no-forecast' not in a)
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
