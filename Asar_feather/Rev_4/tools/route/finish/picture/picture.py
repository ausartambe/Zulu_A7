"""picture.py BOARD.PcbDoc MODEL.json Top|Bottom OUT.png [SCALE] [x0 y0 x1 y1]: one outer side of a saved board as it looks through green
solder mask: bare laminate dark, copper under mask lighter (tracks, areas with their gaps, teardrops, vias), pads gold, holes black, printing
white.  MODEL.json is the route model of the same board (tools/route_model.py; saved_model.json).  SCALE = pixels per mm (default 30).
Bottom is mirrored, as seen from below.  Read-only.

Asar Rev 4 port (2026-12-24) of Fab B Rev 7 tools/route/expert/picture.py; same colours, same drawing order.  Additions, all read from the
board file itself:
  - the board outline with its corner arcs (Board6): outside it the picture is white, as the page;
  - pad shapes and holes from Pads6 where the model only knows circle / rect and a round drill (the FPGA balls are round pads, not
    squares; the X1 shell pads have 0.5 x 1.2 mm slots, not 1.2 mm holes);
  - mask openings of free pads with a hand-set mask expansion (the fiducials FD1-FD6): bare laminate inside the opening, gold where copper is;
  - overlay texts at any rotation (Fab B handles 0 and 90 degrees), overlay arcs that are not filled dots.
Not drawn (as on Fab B): the mask expansion around ordinary pads (0.05 mm), paste, part bodies."""
import json
import math
import os
import struct
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/')
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import olefile                                    # noqa: E402
import regions                                    # noqa: E402  (tools/route/finish/regions.py, the Asar copy)
import sk                                         # noqa: E402
from PIL import Image, ImageChops, ImageDraw      # noqa: E402

BARE, CU, VIA, GOLD, INK, HOLE = (18, 52, 38), (46, 116, 74), (60, 140, 92), (222, 186, 92), (246, 246, 246), (12, 12, 12)
LAM, PAGE = (176, 168, 122), (255, 255, 255)      # laminate without mask (fiducial openings); outside the board
U = 2.54e-6
PLAY = {1: 'Top Layer', 32: 'Bottom Layer', 74: 'Multi-Layer'}


def outline(o):
    """board outline polygon in mm from Board6 (straight vertices and corner arcs), origin = board origin"""
    b = {}
    for r in regions.recs(o.openstream('Board6/Data').read()):
        for k, v in regions.props(r).items(): b.setdefault(k, v)
    mil = lambda s: float(s.replace('mil', '')) * .0254
    ox, oy = mil(b['ORIGINX']), mil(b['ORIGINY']); n = 0; pts = []
    while 'VX%d' % n in b: n += 1
    for i in range(n - 1):                                            # the last vertex repeats the first
        v = (mil(b['VX%d' % i]) - ox, mil(b['VY%d' % i]) - oy)
        if b.get('KIND%d' % i) == '1':
            c = (mil(b['CX%d' % i]) - ox, mil(b['CY%d' % i]) - oy); A = regions.arc_pts(c, mil(b['R%d' % i]), float(b['SA%d' % i]), float(b['EA%d' % i]))
            if math.dist(A[-1], v) < math.dist(A[0], v): A.reverse()
            pts += A
        else: pts.append(v)
    return pts


def comps_of(o):
    c6 = o.openstream('Components6/Data').read(); out = []; i = 0
    while i < len(c6):
        n = struct.unpack('<I', c6[i:i + 4])[0] & 0xffffff
        out.append(dict(x.split('=', 1) for x in c6[i + 4:i + 4 + n].decode('latin1').strip('\0|').split('|') if '=' in x)); i += 4 + n
    return out


def pads6(o):
    """every pad record (reader of check/fiducial_check.py): owner, name, layer, centre, per-side shape, hole, mask expansion and its manual flag"""
    d = o.openstream('Pads6/Data').read(); i = 0; comps = [c.get('SOURCEDESIGNATOR', '') for c in comps_of(o)]; out = []
    while i < len(d):
        n = struct.unpack_from('<I', d, i + 1)[0]; name = d[i + 6:i + 6 + d[i + 5]].decode('latin1'); i += 5 + n; bl = []
        for k in range(5):
            n = struct.unpack_from('<I', d, i)[0]; bl.append(d[i + 4:i + 4 + n]); i += 4 + n
        b = bl[3]; I = lambda z: struct.unpack_from('<i', b, z)[0] * U; c = struct.unpack_from('<H', b, 7)[0]
        p = dict(name=name, ref=None if c == 0xFFFF else comps[c], layer=PLAY.get(b[0], b[0]), x=I(13), y=I(17), top=(I(21), I(25), b[49]), bot=(I(37), I(41), b[51]),
                 hole=I(45), rot=struct.unpack_from('<d', b, 52)[0], mask=I(90), manual=(b[101], b[102]))
        e = bl[4] if len(bl) > 4 else b''
        p['alt'] = (e[532], e[563], e[564], e[595]) if len(e) >= 596 else None   # alternative shape and corner radius %, Top and Bottom
        p['slot'] = (struct.unpack_from('<i', e, 263)[0] * U, struct.unpack_from('<d', e, 267)[0]) if len(e) >= 596 and e[262] == 2 else None   # slot length, angle
        out.append(p)
    return out


def side_shape(p, side):
    """('circle' | 'oval' | 'rect' | 'roundrect' | 'octagon', corner radius as a fraction of the shorter side) of a pad on one side"""
    sx, sy, sh = p['top'] if side == 'Top' else p['bot']
    if p['alt']:
        alt, cr = (p['alt'][0], p['alt'][2]) if side == 'Top' else (p['alt'][1], p['alt'][3])
        if alt == 9:
            if cr >= 100 and abs(sx - sy) < 1e-4: return 'circle', .5
            return 'roundrect', min(cr, 100) / 200.
    if sh == 1: return ('circle' if abs(sx - sy) < 1e-4 else 'oval'), .5
    return {2: ('rect', 0.), 3: ('octagon', 0.)}.get(sh, ('rect', 0.))


def draw(f, mj, side, K=30., box=None):
    x0, y0, x1, y1 = box or (0, 0, sk.W, sk.H)
    SS = 3; k = K * SS; m = side == 'Bottom'; LY = side + ' Layer'; M = json.load(open(mj)); R, P, N = regions.load(f); o = olefile.OleFileIO(f)
    X = (lambda x: (x1 - x) * k) if m else (lambda x: (x - x0) * k); Y = lambda y: (y1 - y) * k; S = (round((x1 - x0) * k), round((y1 - y0) * k))
    im = Image.new('RGB', S, BARE); d = ImageDraw.Draw(im); cm = Image.new('L', S, 0); e = ImageDraw.Draw(cm)   # cm: where copper is, for the mask openings

    def cap(p, q, r, c, cu=False):
        p, q = (X(p[0]), Y(p[1])), (X(q[0]), Y(q[1])); r *= k; l = math.dist(p, q)
        for g, fill in ((d, c), (e, 255)) if cu else ((d, c),):
            if l > 0: u, v = (q[1] - p[1]) / l * r, -(q[0] - p[0]) / l * r; g.polygon([(p[0] + u, p[1] + v), (q[0] + u, q[1] + v), (q[0] - u, q[1] - v), (p[0] - u, p[1] - v)], fill=fill)
            for z in (p, q): g.ellipse([z[0] - r, z[1] - r, z[0] + r, z[1] + r], fill=fill)

    def blit(rings, colour, cu):
        """fill the first ring minus the others, through a mask the size of the shape's box"""
        px = [[(X(x), Y(y)) for x, y in g] for g in rings]
        bx0, by0 = max(0, int(min(x for x, _ in px[0])) - 1), max(0, int(min(y for _, y in px[0])) - 1)
        bx1, by1 = min(S[0], int(max(x for x, _ in px[0])) + 2), min(S[1], int(max(y for _, y in px[0])) + 2)
        if bx1 <= bx0 or by1 <= by0: return
        ma = Image.new('L', (bx1 - bx0, by1 - by0), 0); g = ImageDraw.Draw(ma)
        for i, z in enumerate(px):
            if len(z) > 2: g.polygon([(x - bx0, y - by0) for x, y in z], fill=0 if i else 255)
        im.paste(colour, (bx0, by0, bx1, by1), ma)
        if cu: cm.paste(255, (bx0, by0, bx1, by1), ma)

    for r in R:                                    # poured areas (arc-exact stream), teardrops and other free copper; no cut-outs, no keep-outs
        if r['layer'] == LY and r['net'] and not r['keepout'] and (r['poly'] is None or r['stream'] == 'ShapeBasedRegions6'): blit([r['pts']] + r['holes'], CU, True)
    for t in M['tracks']:
        if t['layer'] == LY: cap((t['x1'], t['y1']), (t['x2'], t['y2']), t['w'] / 2, CU, True)
    for v in M['vias']:
        if LY in v['span']: cap((v['x'], v['y']), (v['x'], v['y']), v['size'] / 2, VIA, True)

    PD = pads6(o); shp = {}
    for p in PD: shp.setdefault((p['ref'] or '', p['name']), []).append(p)
    for p in PD:                                   # mask openings of free pads with a hand-set expansion: the fiducials
        if p['ref'] is None and p['layer'] in (LY, 'Multi-Layer') and p['manual'][1] == 2:
            sx, sy, _ = p['top'] if side == 'Top' else p['bot']; g = p['mask']; s, _ = side_shape(p, side)
            bb = [min(X(p['x'] - sx / 2 - g), X(p['x'] + sx / 2 + g)), Y(p['y'] + sy / 2 + g), max(X(p['x'] - sx / 2 - g), X(p['x'] + sx / 2 + g)), Y(p['y'] - sy / 2 - g)]
            b = (int(bb[0]) - 1, int(bb[1]) - 1, int(bb[2]) + 2, int(bb[3]) + 2); om = Image.new('L', (b[2] - b[0], b[3] - b[1]), 0); bo = [bb[0] - b[0], bb[1] - b[1], bb[2] - b[0], bb[3] - b[1]]
            (ImageDraw.Draw(om).ellipse if s == 'circle' else ImageDraw.Draw(om).rectangle)(bo, fill=255)
            c = cm.crop(b); im.paste(LAM, b, ImageChops.multiply(om, ImageChops.invert(c))); im.paste(GOLD, b, ImageChops.multiply(om, c))
    miss = 0
    for q in M['pads']:
        if LY not in q['layers']: continue
        w, h, x, y = q['w'], q['h'], q['x'], q['y']; b = [min(X(x - w / 2), X(x + w / 2)), Y(y + h / 2), max(X(x - w / 2), X(x + w / 2)), Y(y - h / 2)]
        z = min(shp.get((q['ref'], q['pad']), []), key=lambda p: math.hypot(p['x'] - x, p['y'] - y), default=None)       # the same pad of the file
        z = z if z and math.hypot(z['x'] - x, z['y'] - y) < .01 else None
        if z: s, cr = side_shape(z, side)
        else: s, cr = q['shape'], (.5 if q['shape'] == 'circle' else 0.); miss += 1
        if s == 'circle': d.ellipse(b, fill=GOLD)
        elif s in ('oval', 'roundrect'): d.rounded_rectangle(b, min(w, h) * k * cr, fill=GOLD)
        elif s == 'octagon':
            c = min(w, h) * k / (2 + math.sqrt(2))                     # regular octagon in the shorter side
            d.polygon([(b[0] + c, b[1]), (b[2] - c, b[1]), (b[2], b[1] + c), (b[2], b[3] - c), (b[2] - c, b[3]), (b[0] + c, b[3]), (b[0], b[3] - c), (b[0], b[1] + c)], fill=GOLD)
        else: d.rectangle(b, fill=GOLD)
        if z and z['hole'] and z['slot']:                             # a slotted hole: width = hole size, length and angle from the file
            a = math.radians(z['rot'] + z['slot'][1]); l = (z['slot'][0] - z['hole']) / 2; u, v = l * math.cos(a), l * math.sin(a)
            cap((x - u, y - v), (x + u, y + v), z['hole'] / 2, HOLE)
        elif z and z['hole']: cap((x, y), (x, y), z['hole'] / 2, HOLE)
        elif q['drill']: r = float(min(q['drill']) if isinstance(q['drill'], (list, tuple)) else q['drill']) / 2; cap((x, y), (x, y), r, HOLE)
    if miss: print('picture.py: %d %s pads not found in Pads6, drawn with the model shape' % (miss, side), file=sys.stderr)

    G = json.load(open(HERE + '/glyphs.json')); G.setdefault('.', [[[1 / 3, 0], [1 / 3, 0]]]); T, L = sk.overlay(f)
    for q in [t for t in T if t['shown']] + L:
        if not q['layer'].startswith(side): continue
        if q['kind'] == 'line': cap((q['x1'], q['y1']), (q['x2'], q['y2']), q['w'] / 2, INK)
        elif q['kind'] == 'dot': cap((q['x'], q['y']), (q['x'], q['y']), q['r'], INK)
        elif q['kind'] == 'arc':
            A = regions.arc_pts((q['x'], q['y']), q['r'], q['a0'], q['a1'])
            for a, b in zip(A, A[1:]): cap(a, b, q['w'] / 2, INK)
        else:
            if q['tt']: print('picture.py: TrueType text %r drawn with the stroke font' % q['text'], file=sys.stderr)
            o_ = 0; h = q['h']; s = -1 if q['mirror'] else 1; ca, sa = math.cos(math.radians(q['rot'])), math.sin(math.radians(q['rot']))
            for ch in q['text']:
                if ch not in G and ch != ' ': print('picture.py: no stroke glyph for %r in %r' % (ch, q['text']), file=sys.stderr)
                for A, B in G.get(ch, []):
                    z = [((o_ + p[0] * h) * s, p[1] * h) for p in (A, B)]
                    cap(*[(q['x'] + u * ca - v * sa, q['y'] + u * sa + v * ca) for u, v in z], q['w'] / 2, INK)
                o_ += sk.adv(ch, h)

    ou = Image.new('L', S, 255); ImageDraw.Draw(ou).polygon([(X(x), Y(y)) for x, y in outline(o)], fill=0); im.paste(PAGE, (0, 0), ou)   # off the board
    return im.resize((round((x1 - x0) * K), round((y1 - y0) * K)), Image.LANCZOS)


if __name__ == '__main__':
    f, mj, side, out = sys.argv[1:5]; a = list(map(float, sys.argv[5:]))
    draw(f, mj, side, a[0] if a else 30., tuple(a[1:5]) if len(a) > 1 else None).save(out)
