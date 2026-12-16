"""Geometry of the X3 area of asar_a7_3.SchDoc from its records: text ink boxes, wires, pins, ports; overlaps; picture.

Sheet units are 10 mil, y up. The text model (advance, baseline, pin-name offsets, GND port graphics) was measured on
Altium's own PDF of this sheet (asar_feather_schematic.pdf, page 4, Rev 2 state); calibrate() compares every text the
model places in the area with that PDF and returns the largest difference, so the model is checked and not assumed.
Used by x3_sch_molex.py; nothing here writes a SchDoc.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, TOOLS)
from schdoc import field, owner  # noqa: E402
from sch_netlist import num  # noqa: E402

AREA = (60, 545, 545, 945)                  # x0, y0, x1, y1 of the drawn part of the sheet: R34, X3, C12/C13, notes
FONT = {'1': ('times', 10), '2': ('cour', 11), '3': ('cour', 8), '4': ('cour', 8), '5': ('cour', 6)}
ADV = 4.2726 / 8                            # Courier New advance per point of font size, sheet units (PDF)
EM = 6.956 / 8                              # em per point of font size
DESC, ASC = 2.2 / 8, 5.65 / 8               # anchor to baseline: bottom- and top-justified text (PDF)
INK = (-0.24, 0.64)                         # ink of Courier New above the baseline, em ('_' and '/' .. digits)
PIN_NAME, PIN_DES = 8.65, 6.2               # pin line end to name start, and to designator (PDF)
DIRS = {0: (1, 0), 1: (0, 1), 2: (-1, 0), 3: (0, -1)}
BARS = ((10, 10), (12.9, 7), (15.9, 4), (18.9, 1))      # GND port: distance from the hot spot, half length (PDF)
PDF_X, PDF_Y, PDF_S = (70, 188.76), (807, 245.11), 0.44856


def text(objs, tag, s, x, y, size=8, rot=0, w=None, col=(.5, .5, .5), face='cour'):
    """x, y = start of the baseline; rot 0 or 90"""
    w = len(s) * ADV * size if w is None else w
    lo, hi = INK[0] * EM * size, INK[1] * EM * size
    if face == 'times':
        lo = 0
    box = (x, y + lo, x + w, y + hi) if rot == 0 else (x - hi, y, x - lo, y + w)
    objs.append({'k': 'text', 'tag': tag, 's': s, 'box': box, 'at': (x, y), 'rot': rot, 'size': size, 'col': col,
                 'face': face})


def seg(objs, tag, a, b, col=(.5, 0, 0)):
    objs.append({'k': 'seg', 'tag': tag, 'a': a, 'b': b, 'col': col})


def anchored(objs, tag, s, x, y, just, size, rot, col=(.5, .5, .5)):
    """Altium justification 0-8: left/centre/right + 3 * bottom/middle/top"""
    w = len(s) * ADV * size
    along = -w * (just % 3) / 2
    across = {0: DESC, 1: (DESC - ASC) / 2, 2: -ASC}[just // 3] * size
    if rot:
        text(objs, tag, s, x - across, y + along, size, 90, col=col)
    else:
        text(objs, tag, s, x + along, y + across, size, 0, col=col)


def objects(recs):
    """Everything drawn in AREA: [{'k': 'text', ...} | {'k': 'seg', ...}]"""
    objs, refs, part = [], {}, {}
    for i, (h, b) in enumerate(recs):
        if field(b, 'RECORD') == '34':
            refs[owner(b)] = field(b, 'Text')
        elif field(b, 'RECORD') == '1':
            part[i] = field(b, 'CurrentPartId') or '1'
    for i, (h, b) in enumerate(recs):
        r, o = field(b, 'RECORD'), owner(b)
        ref = refs.get(o)
        if o in part and field(b, 'OwnerPartId') not in (part[o], '-1', None):
            continue
        x, y = num(b, 'Location.X'), num(b, 'Location.Y')
        size = FONT.get(field(b, 'FontID') or '1', ('cour', 8))[1]
        rot = 90 if field(b, 'FontID') == '4' or (field(b, 'Orientation') or '0') in ('1', '3') else 0
        if r == '2':
            c = int(field(b, 'PinConglomerate') or 0)
            (dx, dy), ln = DIRS[c & 3], num(b, 'PinLength')
            d, nm = field(b, 'Designator'), field(b, 'Name')
            seg(objs, 'pin %s-%s' % (ref, d), (x, y), (x + dx * ln, y + dy * ln))
            nw, dw = len(nm or '') * ADV * 8, len(d) * ADV * 8
            base = -1.9
            if c & 8 and nm:
                if dx:
                    text(objs, 'name %s-%s' % (ref, d), nm, x + PIN_NAME if dx < 0 else x - PIN_NAME - nw, y + base)
                else:
                    text(objs, 'name %s-%s' % (ref, d), nm, x - base, y + PIN_NAME if dy < 0 else y - PIN_NAME - nw,
                         rot=90)
            if c & 16:
                if dx:
                    text(objs, 'des %s-%s' % (ref, d), d, x - PIN_DES - dw if dx < 0 else x + PIN_DES, y + 1.9)
                else:
                    text(objs, 'des %s-%s' % (ref, d), d, x - 2.2, y - PIN_DES - dw if dy < 0 else y + PIN_DES, rot=90)
        elif r in ('6', '7', '27'):
            n = int(field(b, 'LocationCount'))
            p = [(num(b, 'X%d' % k), num(b, 'Y%d' % k)) for k in range(1, n + 1)]
            if r == '7':
                p.append(p[0])
            tag = ('wire %s' % field(b, 'UniqueID')) if r == '27' else 'symbol %s' % ref
            for a, z in zip(p, p[1:]):
                seg(objs, tag, a, z, (0, .5, 0) if r == '27' else (.5, 0, 0))
        elif r == '14':
            x2, y2 = num(b, 'Corner.X'), num(b, 'Corner.Y')
            for a, z in (((x, y), (x2, y)), ((x2, y), (x2, y2)), ((x2, y2), (x, y2)), ((x, y2), (x, y))):
                seg(objs, 'symbol %s' % ref, a, z)
        elif r == '12':
            rad, t0, t1 = num(b, 'Radius'), float(field(b, 'StartAngle') or 0), float(field(b, 'EndAngle') or 360)
            pts = [(x + rad * math.cos(math.radians(t0 + (t1 - t0) * k / 16)),
                    y + rad * math.sin(math.radians(t0 + (t1 - t0) * k / 16))) for k in range(17)]
            for a, z in zip(pts, pts[1:]):
                seg(objs, 'symbol %s' % ref, a, z)
        elif r == '4':
            anchored(objs, 'note (%g,%g)' % (x, y), field(b, 'Text') or '', x, y, int(field(b, 'Justification') or 0),
                     size, rot)
        elif r == '25':
            anchored(objs, 'label (%g,%g)' % (x, y), field(b, 'Text'), x, y, int(field(b, 'Justification') or 0),
                     size, rot, (.5, 0, 0))
        elif r in ('34', '41') and o in part and field(b, 'IsHidden') != 'T' and field(b, 'Text') and \
                field(b, 'Location.X'):
            anchored(objs, '%s %s' % (ref, field(b, 'Name')), field(b, 'Text'), x, y,
                     int(field(b, 'Justification') or 0), size, rot)
        elif r == '28':
            top = num(b, 'Corner.Y')
            for k, line in enumerate((field(b, 'Text') or '').split('~1')):
                text(objs, 'frame (%g,%g) line %d' % (x, y, k + 1), line.rstrip(), x, top - ASC * size - 8.0 * k, size)
        elif r == '22':
            for s in (1, -1):
                seg(objs, 'No-ERC (%g,%g)' % (x, y), (x - 4, y - 4 * s), (x + 4, y + 4 * s), (1, 0, 0))
        elif r == '17':
            dx, dy = DIRS[int(field(b, 'Orientation') or 0) & 3]
            tag, s = 'port %s (%g,%g)' % (field(b, 'Text'), x, y), field(b, 'Text')
            w = 19.4 if s == 'GND' else 6.5 * len(s)
            if field(b, 'Style') == '4':
                seg(objs, tag, (x, y), (x + 10 * dx, y + 10 * dy))
                for d, half in BARS:
                    seg(objs, tag, (x + d * dx - half * dy, y + d * dy - half * dx),
                        (x + d * dx + half * dy, y + d * dy + half * dx))
                end = 21.7
            else:
                seg(objs, tag, (x, y), (x + 10 * dx, y + 10 * dy))
                seg(objs, tag, (x + 10 * dx - 5 * dy, y + 10 * dy - 5 * dx),
                    (x + 10 * dx + 5 * dy, y + 10 * dy + 5 * dx))
                end = 12
            if dx:
                text(objs, tag + ' text', s, x + end if dx > 0 else x - end - w, y - 3.2, 10, w=w, col=(.5, 0, 0),
                     face='times')
            else:
                text(objs, tag + ' text', s, x - w / 2, y + end if dy > 0 else y - end - 6.4, 10, w=w, col=(.5, 0, 0),
                     face='times')
    x0, y0, x1, y1 = AREA

    def inside(q):
        bx = q['box'] if q['k'] == 'text' else (min(q['a'][0], q['b'][0]), min(q['a'][1], q['b'][1]),
                                                max(q['a'][0], q['b'][0]), max(q['a'][1], q['b'][1]))
        return bx[2] >= x0 and bx[0] <= x1 and bx[3] >= y0 and bx[1] <= y1
    return [q for q in objs if inside(q)]


def calibrate(objs, pdf, page=3):
    """(texts compared, texts not found in the PDF, largest |dx|, largest |dy|): model text starts vs Altium's PDF"""
    import pymupdf
    with pymupdf.open(pdf) as doc:
        spans = [(s['text'].strip(), s['origin'], ln['dir']) for bl in doc[page].get_text('dict')['blocks']
                 if 'lines' in bl for ln in bl['lines'] for s in ln['spans'] if s['font'] != 'Courier']
    n, miss, mx, my = 0, [], 0.0, 0.0
    for q in objs:
        if q['k'] != 'text' or not q['s'].strip():
            continue
        best = None
        for s, (u, v), d in spans:
            if s != q['s'].strip() or (abs(d[0]) > .5) != (q['rot'] == 0):
                continue
            px, py = PDF_X[0] + (u - PDF_X[1]) / PDF_S, PDF_Y[0] - (v - PDF_Y[1]) / PDF_S
            e = (abs(px - q['at'][0]), abs(py - q['at'][1]))
            if best is None or max(e) < max(best):
                best = e
        if best is None or max(best) > 12:
            miss.append(q['tag'])
            continue
        n, mx, my = n + 1, max(mx, best[0]), max(my, best[1])
    return n, miss, mx, my


def seg_box(a, b, box):
    """distance from segment a-b to a box (0 = touches or crosses)"""
    x0, y0, x1, y1 = box
    best, steps = 1e9, max(2, int(max(abs(a[0] - b[0]), abs(a[1] - b[1])) * 4) + 1)
    for k in range(steps + 1):
        x, y = a[0] + (b[0] - a[0]) * k / steps, a[1] + (b[1] - a[1]) * k / steps
        dx, dy = max(x0 - x, 0, x - x1), max(y0 - y, 0, y - y1)
        best = min(best, (dx * dx + dy * dy) ** .5)
    return best


def dist(p, q):
    """distance between two objects (text ink box or segment); 0 = overlap"""
    if p['k'] == 'text' and q['k'] == 'text':
        a, b = p['box'], q['box']
        dx, dy = max(a[0] - b[2], b[0] - a[2], 0), max(a[1] - b[3], b[1] - a[3], 0)
        return (dx * dx + dy * dy) ** .5
    if p['k'] == 'text':
        return seg_box(q['a'], q['b'], p['box'])
    if q['k'] == 'text':
        return seg_box(p['a'], p['b'], q['box'])
    n = 40
    pts = [(p['a'][0] + (p['b'][0] - p['a'][0]) * k / n, p['a'][1] + (p['b'][1] - p['a'][1]) * k / n)
           for k in range(n + 1)]
    return min(seg_box(q['a'], q['b'], (x, y, x, y)) for x, y in pts)


def picture(objs, path, clip, scale=6):
    """PNG of the model (Courier New / Times New Roman from the Windows font folder)"""
    import pymupdf
    x0, y0, x1, y1 = clip
    fonts = os.path.join(os.environ.get('WINDIR', 'C:/Windows'), 'Fonts')
    doc = pymupdf.open()
    pg = doc.new_page(width=(x1 - x0), height=(y1 - y0))
    pg.draw_rect(pg.rect, color=None, fill=(1, .99, .97))
    for q in objs:
        if q['k'] == 'seg':
            pg.draw_line((q['a'][0] - x0, y1 - q['a'][1]), (q['b'][0] - x0, y1 - q['b'][1]), color=q['col'], width=.8)
        else:
            f = 'cour' if q['face'] == 'cour' else 'times'
            p = pymupdf.Point(q['at'][0] - x0, y1 - q['at'][1])
            pg.insert_text(p, q['s'], fontsize=ADV * q['size'] / .6 if f == 'cour' else 8.9, fontname='F' + f,
                           fontfile=os.path.join(fonts, f + '.ttf'), color=q['col'], rotate=q['rot'])
    pg.get_pixmap(matrix=pymupdf.Matrix(scale, scale)).save(path)
    doc.close()
