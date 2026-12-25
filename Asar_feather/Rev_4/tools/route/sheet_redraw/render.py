"""Draw a schematic sheet as Altium prints it (one Letter or A4 landscape page), calibrated on Altium's own PDF.

    python -B render.py sheet.SchDoc [...] [out folder] [--a4] [--dpi 200] [--full]
            writes <sheet>.pdf and <sheet>.png; the PNG is cropped to the sheet (--full: the whole page)
    python -B render.py --accuracy <folder with the sheets> altium.pdf
            page n+1 of altium.pdf against sheet n: place and size of every text, ends of every line

From Python:  drawing(sheet) -> list of Mark (what is printed, in sheet units; check.py works on the same list),
render(sheet or path, 'out/name', dpi=200, page='letter'),  accuracy(sheets, altium_pdf).
Not drawn, and named in the result of render(): Altium's own title block, images, sheet symbols, ports, buses, IEEE symbols.
Altium's own border (BorderOn) is drawn from memory, not calibrated: no sheet here uses it.
"""
import glob
import math
import os
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import DIRS, F, NAMES, PAGES, Text, arc, arc_points, connect, face, layout, load, rgb, wrap  # noqa: E402

PEN = {0: .24, 1: .48, 2: 1.44, 3: 2.4}                   # pt; only 0 and 1 are measured
MEASURED = 1.0002                                         # Altium's x scale over its y scale


class Mark:
    """One printed thing.  role: wire dot port erc body pin name number text note line rect ...; pts in sheet units."""
    __slots__ = ('shape', 'role', 'pts', 'color', 'fill', 'pen', 'rec', 'part', 'text', 'box', 'cut', 'pin')

    def __init__(self, shape, role, pts, color, rec, part=None, fill=None, pen=.48, text=None, box=None, cut=False, pin=None):
        self.shape, self.role, self.pts, self.color, self.fill, self.pen = shape, role, pts, color, fill, pen
        self.rec, self.part, self.text, self.box, self.cut, self.pin = rec, part, text, box, cut, pin

    def where(self):
        return self.box.cell if self.box else (min(p[0] for p in self.pts), min(p[1] for p in self.pts),
                                               max(p[0] for p in self.pts), max(p[1] for p in self.pts))


def xy(r, key='Location'):
    return r.num(key + '.X'), r.num(key + '.Y')


def oval(x, y, a, b=None):
    return [(x - a, y - (b or a)), (x + a, y + (b or a))]


def drawing(s, notes=None):
    px, out = s.px(), []
    notes = notes if notes is not None else []

    def text(role, string, font, x, y, rot, just, color, rec, part=None, cut=False, pin=None):
        if string.strip():
            out.append(Mark('text', role, None, rgb(color), rec, part, text=string, cut=cut, pin=pin,
                            box=layout(string, s.font_of(font) if not isinstance(font, tuple) else font, x, y, rot, just, px)))

    def line(role, pts, color, rec, part=None, pen=.48, pin=None):
        out.append(Mark('line', role, pts, rgb(color), rec, part, pen=pen, pin=pin))
    for x, y in connect(s).joints():
        out.append(Mark('oval', 'autodot', oval(x / F, y / F, 2), rgb(0x800000), None, fill=rgb(0x800000), pen=.24))
    if s.sheet.flag('BorderOn'):
        notes.append('sheet border drawn from memory')
        m = s.sheet.num('CustomMarginWidth') or 20
        for a in (0, m):
            line('border', [(a, a), (s.w - a, a), (s.w - a, s.h - a), (a, s.h - a), (a, a)], 0, s.sheet)
        if s.sheet.flag('ReferenceZonesOn'):
            for n, w, h, side in ((int(s.sheet.get('CustomXZones') or 4), s.w, s.h, 0), (int(s.sheet.get('CustomYZones') or 4), s.h, s.w, 1)):
                for i in range(n):
                    for e0, e1 in ((0, m), (h, h - m)):
                        if i:
                            q = [(w * i / n, e0), (w * i / n, e1)]
                            line('border', [p[::-1] for p in q] if side else q, 0, s.sheet)
                        c = (w * (i + .5) / n, (e0 + e1) / 2)
                        c = c[::-1] if side else c
                        text('border', chr(64 + n - i) if side else str(i + 1), 1, *c, 0, 4, 0, s.sheet)
    if s.sheet.flag('TitleBlockOn'):
        notes.append('Altium title block not drawn')

    def graphics(r, part):
        k, role = r.kind, 'body' if part else NAMES.get(r.kind, '?')
        pen = PEN[int(r.get('LineWidth') or 0)]
        fill = rgb(r.get('AreaColor')) if r.flag('IsSolid') else None
        if k == 6:
            q = [(x / F, y / F) for x, y in r.points()]
            if int(r.get('LineStyle') or 0) == 1:         # Altium prints dashes of 3.1 with gaps of 1.9
                for a, b in zip(q, q[1:]):
                    n = math.dist(a, b)
                    u, v = (b[0] - a[0]) / n, (b[1] - a[1]) / n
                    for i in range(math.ceil((n - .01) / 5)):
                        e = min(5 * i + 3.12, n)
                        line(role, [(a[0] + u * 5 * i, a[1] + v * 5 * i), (a[0] + u * e, a[1] + v * e)], r.get('Color'), r, part, pen)
            else:
                line(role, q, r.get('Color'), r, part, pen)
        elif k == 13:
            line(role, [xy(r), xy(r, 'Corner')], r.get('Color'), r, part, pen)
        elif k == 7:
            out.append(Mark('area', role, [(x / F, y / F) for x, y in r.points()], rgb(r.get('Color')), r, part, fill, pen))
        elif k in (10, 14):
            (x0, y0), (x1, y1) = xy(r), xy(r, 'Corner')
            out.append(Mark('area', role, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], rgb(r.get('Color')), r, part, fill, pen))
        elif k == 8:
            out.append(Mark('oval', role, oval(*xy(r), r.num('Radius'), r.num('SecondaryRadius')), rgb(r.get('Color')), r, part, fill, pen))
        elif k in (11, 12):
            out.append(Mark('arc', role, arc_points(r), rgb(r.get('Color')), r, part, pen=pen))
        elif k == 28:
            (x0, y0), (x1, y1) = xy(r), xy(r, 'Corner')
            if fill or r.flag('ShowBorder'):
                out.append(Mark('area', 'notebox', [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], rgb(r.get('Color')) if r.flag('ShowBorder') else None, r, part, fill, pen))
            m, f = r.num('TextMargin') if r.num('TextMargin') > .01 else 0, s.font_of(r.get('FontID'))
            t = r.get('Text') or ''
            lines = wrap(t, f, x1 - x0 - 2 * m, px) if r.flag('WordWrap') else t.replace('~~', '\x01').replace('~1', '\n').replace('\x01', '~').split('\n')
            j = {'1': 0, '2': 2}.get(r.get('Alignment'), 1)
            for i, t in enumerate(lines):
                y = y1 - m - (i + 1) * f.size
                x = (x0 + m, (x0 + x1) / 2, x1 - m)[j]
                cut = r.flag('ClipToRect') and y < y0 + m - .5
                if cut and t.strip():
                    out.append(Mark('text', 'cut', None, None, r, text=t, cut=True, box=layout(t.strip(), f, x, y, 0, j, px)))
                else:
                    text('note', t if j == 0 else t.strip(), f, x, y, 0, j, r.get('TextColor'), r)
        elif k == 4:
            t = Text(s, r)
            text('text', t.text, r.get('FontID'), t.x, t.y, t.rot, t.just, r.get('Color'), r, part)
        elif k not in (1, 2, 34, 41, 44, 45, 46, 47, 48):
            notes.append('record type %d is not drawn' % k)

    def pin(p):
        r, part = p.rec, p.part
        if p.hidden:
            return
        (x, y), d = (p.base[0] / F, p.base[1] / F), p.dir
        (ux, uy), (vx, vy) = DIRS[d], DIRS[(d + 1) % 4]
        if p.hot != p.base:
            line('pin', [(x, y), p.xy], r.get('Color'), r, part, pin=p)
        e, o = r.get('Electrical') or '0', 0
        if r.get('SymBol_OuterEdge') == '1':
            out.append(Mark('oval', 'pin', oval(x + 3 * ux, y + 3 * uy, 3), rgb(r.get('Color')), r, part, rgb(s.sheet.get('AreaColor')), .24, pin=p))
            o = 6
        elif r.get('SymBol_OuterEdge') or r.get('SymBol_InnerEdge') or r.get('SymBol_Inner') or r.get('SymBol_Outer'):
            notes.append('pin symbol of %s.%s is not drawn' % (part.name, p.number))
        for base, tip in {'0': [(6, 0)], '1': [(6, 0), (7, 13)], '2': [(0, 6)]}.get(e, ()):
            q = [(base, -2), (tip, 0), (base, 2)]
            out.append(Mark('area', 'pin', [(x + (a + o) * ux + b * vx, y + (a + o) * uy + b * vy) for a, b in q],
                            rgb(r.get('Color')), r, part, (.97, .99, 1), .24, pin=p))
        for shown, string, pre, gap, inside in ((p.show_name, p.name, 'Name_', 5, True), (p.show_number, p.number, 'Designator_', 8, False)):
            if shown:
                c = int(r.get('Pin%sPositionConglomerate' % pre) or 0)
                gap = r.num(pre + 'CustomPosition_Margin') if c & 1 else gap
                font = r.get(pre + 'CustomFontID') if c & 16 else 1
                color = r.get(pre + 'CustomColor') if c & 16 else 0
                if inside:                                # two units more than the stored margin, measured
                    text('name', string, font, x - ux * (gap + 2), y - uy * (gap + 2), d % 2, 5 if d < 2 else 3, color, r, part, pin=p)
                else:
                    text('number', string, font, x + ux * gap, y + uy * gap, d % 2, 0 if d < 2 else 2, color, r, part, pin=p)

    def port(r):
        (x, y), d, style, c = xy(r), int(r.get('Orientation') or 0), int(r.get('Style') or 0), r.get('Color')
        (ux, uy), (vx, vy) = DIRS[d], DIRS[(d + 1) % 4]

        def at(a, b):
            return x + a * ux + b * vx, y + a * uy + b * vy
        far = {2: 10, 4: 20}.get(style)
        if far is None:
            notes.append('power port style %d is not drawn' % style)
            far = 10
        for a, b in {2: [(10, 5)], 4: [(10, 10), (13, 7), (16, 4), (19, 1)]}.get(style, ()):
            line('port', [at(a, -b), at(a, b)], c, r)
        line('port', [at(0, 0), at(10, 0)], c, r)
        if r.flag('ShowNetName'):
            gap = far + (2 if d % 2 == 0 else 0)
            text('port', r.get('Text') or '', r.get('FontID'), *at(gap, 0), 0, {0: 3, 1: 1, 2: 5, 3: 7}[d], c, r)
    parts = {id(p.rec): p for p in s.list}
    for r in s.recs[2:]:
        if r.parent is not None:
            continue
        k = r.kind
        if k == 1:
            p, pins = parts[id(r)], {}
            pins = {id(q.rec): q for q in p.pins.values()}
            shown = {id(q) for q in p.shapes}
            for c in r.kids:
                if c.kind == 2:
                    if id(c) in pins:
                        pin(pins[id(c)])
                elif c.kind in (34, 41):
                    if b'|IsHidden=T' not in c.body and b'|Location.' in c.body and c.get('OwnerPartId') in (None, '-1', str(p.gate)):
                        t = Text(s, c)
                        text('ref' if c.kind == 34 else 'value', t.printed, c.get('FontID'), t.x, t.y, t.rot, t.just, c.get('Color'), c, p)
                elif id(c) in shown:
                    graphics(c, p)
        elif k == 41:
            if b'|IsHidden=T' not in r.body and b'|Location.' in r.body:
                t = Text(s, r)
                text('text', t.printed, r.get('FontID'), t.x, t.y, t.rot, t.just, r.get('Color'), r)
        elif k == 27:
            line('wire', [(a / F, b / F) for a, b in r.points()], r.get('Color'), r)
        elif k == 29:
            out.append(Mark('oval', 'dot', oval(*xy(r), 2), rgb(r.get('Color')), r, fill=rgb(r.get('Color')), pen=.24))
        elif k == 25:
            t = Text(s, r)
            text('net', t.text, r.get('FontID'), t.x, t.y, t.rot, t.just, r.get('Color'), r)
        elif k == 17:
            port(r)
        elif k == 22:
            x, y = xy(r)
            for q in (1, -1):
                line('erc', [(x - 4, y - 4 * q), (x + 4, y + 4 * q)], r.get('Color'), r, pen=.24)
        else:
            graphics(r, None)
    return out


# ---------------------------------------------------------------- PDF and PNG
class Page:
    """Sheet units to points on the printed page (y down), as Altium centres the sheet."""

    def __init__(self, s, page='letter'):
        self.pw, self.ph = PAGES[page]
        self.sy = s.scale(page)
        self.sx = self.sy * MEASURED
        self.x0 = self.pw / 2 - .28 - self.sx * s.w / 2
        self.y0 = self.ph / 2 - .22 + self.sy * s.h / 2
        self.w, self.h = s.w, s.h

    def __call__(self, p):
        return self.x0 + p[0] * self.sx, self.y0 - p[1] * self.sy

    def rect(self):
        (x0, y1), (x1, y0) = self((0, 0)), self((self.w, self.h))
        return x0, y0, x1, y1


def render(s, out=None, dpi=200, page='letter', full=False, png=True):
    """Write out.pdf and out.png; returns the list of things that could not be drawn."""
    import pymupdf
    s = load(s) if isinstance(s, str) else s
    notes = []
    marks, tf = drawing(s, notes), Page(s, page)
    doc = pymupdf.open()
    pg = doc.new_page(width=tf.pw, height=tf.ph)
    ops, fonts = ['1 J 1 j'], {}

    def pt(p):
        x, y = tf(p)
        return '%.3f %.3f' % (x, tf.ph - y)

    def col(c, op):
        return '%.3f %.3f %.3f %s' % (*c, op)

    def paint(m):
        return (col(m.color, 'RG') + ' %.2f w ' % m.pen if m.color else '') + (col(m.fill, 'rg') if m.fill else ''), \
            ('B' if m.color else 'f') if m.fill else 'S'
    x0, y0, x1, y1 = tf.rect()
    ops.append('%s %.3f %.3f %.3f %.3f re f' % (col(rgb(s.sheet.get('AreaColor')), 'rg'), x0, tf.ph - y1, x1 - x0, y1 - y0))
    for m in marks:
        if m.role == 'cut':
            continue
        if m.shape == 'text':
            b = m.box
            fc = face(b.font.name, b.font.style)
            if fc.path not in fonts:
                fonts[fc.path] = 'F%d' % len(fonts)
                pg.insert_font(fontname=fonts[fc.path], fontfile=fc.path)
            em = b.font.size / (fc.asc + fc.desc)
            size = round(em * tf.sy / .24) * .24          # whole printer dots, like Altium
            run = ''.join('<%04X> %.1f ' % (fc.font.has_glyph(ord(c)), 1000 * (fc.adv(c) - a * tf.sy / size)) for c, a in zip(m.text, b.adv))
            (ux, uy), (x, y) = DIRS[b.rot], tf((b.x, b.y))
            ops.append('BT %s /%s %.3f Tf %d %d %d %d %.3f %.3f Tm [%s] TJ ET' % (col(m.color, 'rg'), fonts[fc.path], size, ux, uy, -uy, ux, x, tf.ph - y, run))
            if 'u' in b.font.style:
                ops.append('%s .24 w %s m %s l S' % (col(m.color, 'RG'), pt((b.x + uy, b.y - ux)), pt((b.x + b.width * ux + uy, b.y + b.width * uy - ux))))
        elif m.shape == 'oval':
            (ax, ay), (bx, by) = m.pts
            cx, cy, rx, ry = (ax + bx) / 2, (ay + by) / 2, (bx - ax) / 2, (by - ay) / 2
            k = .5523
            q = [[(cx + rx * a, cy + ry * b) for a, b in arc] for arc in (((1, k), (k, 1), (0, 1)), ((-k, 1), (-1, k), (-1, 0)),
                                                                          ((-1, -k), (-k, -1), (0, -1)), ((k, -1), (1, -k), (1, 0)))]
            pre, op = paint(m)
            ops.append(pre + ' %s m ' % pt((bx, cy)) + ' '.join(' '.join(map(pt, a)) + ' c' for a in q) + ' h ' + op)
        elif m.shape == 'arc':
            x, y, a, b, a0, a1 = arc(m.rec)
            n = math.ceil((a1 - a0) / 90 - 1e-6)
            t = [math.radians(a0 + (a1 - a0) * i / n) for i in range(n + 1)]
            k = 4 / 3 * math.tan((t[1] - t[0]) / 4)
            run = [pt((x + a * math.cos(t[0]), y + b * math.sin(t[0]))) + ' m']
            for u, v in zip(t, t[1:]):
                run.append(' '.join(pt((x + a * c, y + b * d)) for c, d in (
                    (math.cos(u) - k * math.sin(u), math.sin(u) + k * math.cos(u)), (math.cos(v) + k * math.sin(v), math.sin(v) - k * math.cos(v)),
                    (math.cos(v), math.sin(v)))) + ' c')
            ops.append(paint(m)[0] + ' '.join(run) + ' S')
        else:
            pre, op = paint(m)
            ops.append(pre + ' %s m ' % pt(m.pts[0]) + ' '.join(pt(p) + ' l' for p in m.pts[1:]) + (' h ' if m.shape == 'area' else ' ') + op)
    xref = doc.get_new_xref()
    doc.update_object(xref, '<<>>')
    doc.update_stream(xref, '\n'.join(ops).encode())
    pg.set_contents(xref)
    if out:
        doc.ez_save(out + '.pdf')
        if png:
            clip = None if full else pymupdf.Rect(*tf.rect())
            pg.get_pixmap(dpi=dpi, clip=clip).save(out + '.png')
    notes = sorted(set(notes)) + ['%d lines cut off in a text frame' % n for n in [sum(m.role == 'cut' for m in marks)] if n]
    return notes if out else (doc, notes)


# ---------------------------------------------------------------- accuracy against Altium's PDF
def read_page(pg, w, h):
    """Texts [(string, centre x, y, width, height, upright)], strokes [(ends)], other shapes [(kind, box)] in sheet units.  The first path is the paper."""
    paths = pg.get_drawings()
    r = paths[0]['rect']
    fx, fy = w / r.width, h / r.height

    def at(p):
        return (p[0] - r.x0) * fx, (r.y1 - p[1]) * fy
    texts, strokes, shapes = [], [], []
    for t in pg.get_texttrace():
        if t['type'] != 0:                                # 3 = Altium's invisible search text
            continue
        s = unicodedata.normalize('NFKC', ''.join(chr(c[0]) for c in t['chars']).replace('\xad', '-'))   # glyphs with two codes
        if not s.strip():
            continue
        s, first = s.rstrip(), len(s) - len(s.lstrip())
        a, b = at(t['chars'][first][2]), at(t['chars'][len(s) - 1][2])
        dx, dy = t['dir']
        size = t['size'] * fy
        last = t['chars'][len(s) - 1]
        end = (last[3][2] - last[2][0]) * fx if abs(dx) > .5 else (last[2][1] - last[3][1]) * fy
        n = math.dist(a, b) + end
        ux, uy = round(dx), round(-dy)
        c = (a[0] + ux * n / 2 - uy * size * .27, a[1] + uy * n / 2 + ux * size * .27)
        texts.append((s.strip(), *c, n if ux else size, size if ux else n, (ux, uy)))
    for g in paths[1:]:
        kinds = ''.join(i[0] for i in g['items'])
        if set(kinds) == {'l'} and g['type'] == 's' and not (len(kinds) > 2 and g.get('closePath')):
            strokes += [(at(i[1]), at(i[2])) for i in g['items'] if i[1] != i[2]]
        else:
            q = g['rect']
            b = ('c' if 'c' in kinds else 'p', *at((q.x0, q.y1)), *at((q.x1, q.y0)))
            if not any(b[0] == a[0] and max(abs(p - q) for p, q in zip(a[1:], b[1:])) < .1 for a in shapes) and b[3] - b[1] < .99 * w:
                shapes.append(b)                          # Altium paints fill and outline, or two dots, on one another
    return texts, strokes, shapes


def pairs(A, B, gap, limit):
    """Greedy nearest matching; returns [(distance, a, b)], left over A, left over B."""
    c = sorted((d, i, j) for i, a in enumerate(A) for j, b in enumerate(B) for d in [gap(a, b)] if d is not None and d <= limit)
    ua, ub, out = set(), set(), []
    for d, i, j in c:
        if i not in ua and j not in ub:
            ua.add(i)
            ub.add(j)
            out.append((d, A[i], B[j]))
    return out, [a for i, a in enumerate(A) if i not in ua], [b for j, b in enumerate(B) if j not in ub]


def accuracy(sheets, altium_pdf):
    import pymupdf
    ref, rows = pymupdf.open(altium_pdf), []
    for n, path in enumerate(sheets):
        s = load(path)
        doc, notes = render(s)
        doc = pymupdf.open('pdf', doc.tobytes())
        (ta, la, ga), (tb, lb, gb) = read_page(ref[n], s.w, s.h), read_page(doc[0], s.w, s.h)
        tm, tl, tx = pairs(ta, tb, lambda a, b: math.dist(a[1:3], b[1:3]) if a[0] == b[0] and a[5] == b[5] else None, 20)
        lm, ll, lx = pairs(la, lb, lambda a, b: min(max(math.dist(a[0], b[0]), math.dist(a[1], b[1])), max(math.dist(a[0], b[1]), math.dist(a[1], b[0]))), 3)
        gm, gl, gx = pairs(ga, gb, lambda a, b: max(map(abs, (p - q for p, q in zip(a[1:], b[1:])))) if a[0] == b[0] else None, 3)
        rows.append(dict(sheet=os.path.basename(path), texts=len(ta), centre=sorted(d for d, _, _ in tm),
                         size=sorted(max(abs(a[3] - b[3]), abs(a[4] - b[4])) for _, a, b in tm), missing=tl, invented=tx,
                         lines=len(la), ends=sorted(d for d, _, _ in lm), lines_missing=ll, lines_invented=lx,
                         shapes=len(ga), shape=sorted(d for d, _, _ in gm), shapes_missing=gl, shapes_invented=gx, notes=notes))
    return rows


def pct(v, q):
    return v[min(len(v) - 1, int(q * len(v)))] if v else 0


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if '--accuracy' in sys.argv:
        ok = True
        for r in accuracy(sorted(glob.glob(os.path.join(args[0], '*.SchDoc'))), args[1]):
            good = sum(d <= 1.5 for d in r['centre'])
            ok &= good >= .95 * r['texts'] and not (r['missing'] or r['invented'] or r['lines_missing'] or r['lines_invented'])
            print('%-18s texts %4d, within 1.5: %5.1f %%, centre 50/95/max %.2f %.2f %.2f, size 95/max %.2f %.2f, missing %d, invented %d | lines %4d, ends 95/max '
                  '%.2f %.2f, missing %d, invented %d | shapes %4d, max %.2f, missing %d, invented %d' % (
                      r['sheet'], r['texts'], 100 * good / max(1, r['texts']), pct(r['centre'], .5), pct(r['centre'], .95), pct(r['centre'], 1), pct(r['size'], .95),
                      pct(r['size'], 1), len(r['missing']), len(r['invented']), r['lines'], pct(r['ends'], .95), pct(r['ends'], 1), len(r['lines_missing']),
                      len(r['lines_invented']), r['shapes'], pct(r['shape'], 1), len(r['shapes_missing']), len(r['shapes_invented'])))
            for k in ('missing', 'invented', 'lines_missing', 'lines_invented', 'shapes_missing', 'shapes_invented', 'notes'):
                for x in r[k][:8]:
                    print('      %s: %s' % (k, x if isinstance(x, str) else ' '.join(str(tuple(round(q, 1) for q in v)) if isinstance(v, tuple) else str(v) if isinstance(v, str) else '%.1f' % v for v in x)))
        return 0 if ok else 1
    dpi = int(sys.argv[sys.argv.index('--dpi') + 1]) if '--dpi' in sys.argv else 200
    args = [a for a in args if not a.isdigit()]
    folder = args.pop() if len(args) > 1 and not args[-1].lower().endswith('.schdoc') else '.'
    os.makedirs(folder, exist_ok=True)
    for path in args:
        out = os.path.join(folder, os.path.splitext(os.path.basename(path))[0])
        notes = render(path, out, dpi, 'a4' if '--a4' in sys.argv else 'letter', '--full' in sys.argv)
        print(out + '.pdf, .png', '; '.join(notes))
    return 0


if __name__ == '__main__':
    sys.exit(main())
