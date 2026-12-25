"""House style of the seven sheets and one set of symbols, on top of kit.py.  Electrical grid 10 units.

All parts keep their pins, numbers, names, values and references; only the drawing of the symbol changes, so that a
resistor looks like a resistor on every sheet.  Two-pin parts are placed by the hot spot of the pin named first, by its
number or by the net it is on ('VCC3V3', 'GND'); the net is the safe way, the two ends cannot be mixed up:

    from symbols import *
    s = open_sheet(src, 1)                             loads asar_a7_1.SchDoc from the originals folder, empties it, sets the page;
                                                       close_sheet(s, out) (done by run()) draws frame and title block and saves
    res(s, 'R107', 300, 500, 'h', 'VCC3V3')            that end at (300, 500), the other at (330, 500): 30 long, zigzag
    cap(s, 'C80', 400, 500, first='VCC3V3')            vertical, upper pin at (400, 500), lower at (400, 470): 30 long
    ind(s, 'L3', 300, 500, 'h', '1')                   40 long;   led(s, 'LD3', 300, 500, 'v', 'A')   30 long, A to K
        direction 'h' = second pin to the right, 'v' = second pin below, 'H' = to the left, 'V' = above
    ic(s, 'U8', x0, y0, x1, y1, left={'25': 480, ..}, right=.., top={'5': 320}, bottom=..)
                                                       body box and pins: left/right give y of the pin, top/bottom give x
    outline(s, 'U3A', x0, y0, x1, y1)                  body for the parts that are drawn as one-pin gates, and
    gate(s, 'U3C', x, y, dir, label='DQ0')             one of these gates: hot spot at (x, y), pin points to dir
    rail(s, at, 'VCC3V3')   gnd(s, at)                 upright supply bar, ground pointing down
    lab(s, pin or (x, y), 'NET', length=40)            wire out of a pin with the net name on it
    block(s, x0, y0, x1, y1, 'HEADING')                functional frame     para(s, x0, y0, x1, y1, 'text')   note text
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402
from kit import DIRS, KitError  # noqa: E402

INK, WIRE, NET, POWER, FRAME, BODY, PAPER = '#000000', '#000080', '#000080', '#800000', '#A0A0A0', '#FFFFE1', '#FFFFFF'
TEXT, SMALL, HEAD, TITLE = ('Arial', 10), ('Arial', 9), ('Arial', 12, 'b'), ('Arial', 18, 'b')
PIN = ('Arial', 9)                                        # pin names and numbers
E, N, W, S = 0, 1, 2, 3
TURN = {'h': 0, 'V': 1, 'H': 2, 'v': 3}                   # direction from the first to the second pin


def _two(s, name, x, y, way, first):
    """Second pin and a function from (along, across) to the sheet, for a two-pin part."""
    p = s.parts[name]
    if len(p.pins) != 2:
        raise KitError('%s has %d pins' % (name, len(p.pins)))
    a = str(first) if first is not None else sorted(p.pins)[0]
    if a not in p.pins:
        hit = [q for q in p.pins if s.before[p.ref, q] == a]
        if len(hit) != 1:
            raise KitError('%s has no pin %s and %d pins on a net of that name (%s)' % (
                name, a, len(hit), ', '.join('%s: %s' % (q, s.before[p.ref, q]) for q in p.pins)))
        a = hit[0]
    b = next(q for q in p.pins if q != a)
    d = TURN[way]
    (ux, uy), (vx, vy) = DIRS[d], DIRS[(d + 1) % 4]
    p.at(x, y, pin=a)
    return p, a, b, d, lambda t, w=0: (x + t * ux + w * vx, y + t * uy + w * vy)


def _names(s, p, x0, y0, x1, y1, side, font):
    """Reference and value beside the symbol: 'ab' above and below, 'r' / 'l' both at the right / left, 'a' / 'b' both above / below."""
    if p.value is None:
        p.show_value()
    d, v = p.designator, p.value
    for t in (d, v):
        if t is not None:
            t.place(x0, y0, 'bl', font=font, color=INK)
    h, xm, ym = font[1], (x0 + x1) / 2, (y0 + y1) / 2
    if side == 'ab':
        put = [(xm, y1 + 2, 'bc'), (xm, y0 - 2, 'tc')]
    elif side in 'rl':
        x, j = (x1 + 3, 'l') if side == 'r' else (x0 - 3, 'r')
        put = [(x, ym, 'b' + j), (x, ym, 't' + j)] if d is not None and v is not None else [(x, ym, 'm' + j)] * 2
    elif side == 'a':
        put = [(xm, y1 + 2 + h * (v is not None), 'bc'), (xm, y1 + 2, 'bc')]
    elif side == 'b':
        put = [(xm, y0 - 2, 'tc'), (xm, y0 - 2 - h * (d is not None), 'tc')]
    else:
        raise KitError('side %r' % side)
    for t, q in zip((d, v), put):
        if t is not None:
            t.place(*q, font=font, color=INK)
    return p


def res(s, name, x, y, way='h', first=None, side=None, length=30, numbers=False, font=TEXT):
    p, a, b, d, f = _two(s, name, x, y, way, first)
    m, h = length / 2, 3.5
    q = [f(m - 10)] + [f(m - 10 + 20 * (2 * i + 1) / 12, h if i % 2 == 0 else -h) for i in range(6)] + [f(m + 10)]
    p.redraw([('line', *q)], {a: (*f(0), (d + 2) % 4, m - 10, False, numbers), b: (*f(length), d, m - 10, False, numbers)}, color=INK)
    if numbers:
        p.pin_text(font=PIN, color=INK, number_gap=1)
    flat = d % 2 == 0
    (x0, y0), (x1, y1) = f(m - 10, -h), f(m + 10, h)
    return _names(s, p, min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1), side or ('ab' if flat else 'r'), font)


def cap(s, name, x, y, way='v', first=None, side=None, length=30, font=TEXT):
    p, a, b, d, f = _two(s, name, x, y, way, first)
    m, g, h = length / 2, 2, 7
    p.redraw([('line', f(m - g, -h), f(m - g, h)), ('line', f(m + g, -h), f(m + g, h))],
             {a: (*f(0), (d + 2) % 4, m - g, False, False), b: (*f(length), d, m - g, False, False)}, color=INK)
    flat = d % 2 == 0
    (x0, y0), (x1, y1) = f(m - g, -h), f(m + g, h)
    return _names(s, p, min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1), side or ('ab' if flat else 'r'), font)


def ind(s, name, x, y, way='h', first=None, side=None, length=40, font=TEXT):
    p, a, b, d, f = _two(s, name, x, y, way, first)
    r, m = 4, length / 2
    up = 1 if way in 'hV' else -1                         # humps above a horizontal coil, at the left of a vertical one
    a0 = {0: 0, 1: 90, 2: 180, 3: 270}[d] + (0 if up == 1 else 180)
    arcs = [('arc', *f(m - 4 * r + r + 2 * r * i), r, a0, a0 + 180) for i in range(4)]
    p.redraw(arcs, {a: (*f(0), (d + 2) % 4, m - 4 * r, False, False), b: (*f(length), d, m - 4 * r, False, False)}, color=INK)
    flat = d % 2 == 0
    (x0, y0), (x1, y1) = f(m - 16, 0), f(m + 16, up * r)
    return _names(s, p, min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1), side or ('ab' if flat else 'r'), font)


def led(s, name, x, y, way='h', first='A', side=None, length=30, font=TEXT):
    """Arrows of the light: above a horizontal LED, at the right of a vertical one (so give vertical ones side='l')."""
    p, a, b, d, f = _two(s, name, x, y, way, first)
    m, h = length / 2, 5
    ka, kb = (m - 5, m + 5) if a == 'A' else (m + 5, m - 5)
    k = 1 if way in 'hv' else -1
    k = k if d % 2 == 0 else (1 if d == 3 else -1)
    shapes = [('poly', None, f(ka, -h), f(ka, h), f(kb, 0)), ('line', f(kb, -h), f(kb, h))]
    for t in (-2, 4):
        p0, p1 = f(m + t - 1, k * 7), f(m + t + 4, k * 12)
        shapes += [('line', p0, p1), ('line', f(m + t + 1, k * 12), p1, f(m + t + 4, k * 9))]
    p.redraw(shapes, {a: (*f(0), (d + 2) % 4, m - 5, False, False), b: (*f(length), d, m - 5, False, False)}, color=INK)
    (x0, y0), (x1, y1) = f(m - 5, -5 * k), f(m + 5, 12 * k)
    return _names(s, p, min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1), side or ('b' if d % 2 == 0 else 'l'), font)


def _gap(pin):
    """Room for the direction mark that Altium draws at the body: the number stands outside it."""
    return {None: 8, '0': 8, '1': 15, '2': 8}.get(pin.rec.get('Electrical'), 4)


def ic(s, name, x0, y0, x1, y1, left=None, right=None, top=None, bottom=None, length=30, names=True, fill=BODY, extra=(), font=PIN, hide=()):
    """All pins of the part must be given once.  extra: more shapes.  hide: pins whose name is not printed."""
    p, pins = s.parts[name], {}
    for side, d in ((left, W), (right, E), (top, N), (bottom, S)):
        for n, v in (side or {}).items():
            n = str(n)
            if n in pins:
                raise KitError('%s: pin %s given twice' % (name, n))
            q = {W: (x0 - length, v), E: (x1 + length, v), N: (v, y1 + length), S: (v, y0 - length)}[d]
            pins[n] = (*q, d, length, names and n not in hide, True)
    if set(pins) != set(p.pins):
        raise KitError('%s: missing %s, unknown %s' % (name, sorted(set(p.pins) - set(pins)), sorted(set(pins) - set(p.pins))))
    first = next(iter(pins))
    p.at(*pins[first][:2], pin=first)
    p.redraw([('rect', x0, y0, x1, y1, fill), *extra], pins, color=INK)
    p.pin_text(font=font, color=INK, name_gap=3)
    for q in p.pins.values():
        q.rec.put_tick('Designator_CustomPosition_Margin', kit.ticks(_gap(q)))
    return p


def title_of(p, x, y, just='bc', font=TEXT, gap=0):
    """Reference in bold with the value under it; (x, y) = lower text edge, so y = upper edge of the body + 2."""
    d, v = p.designator, p.value
    if v is not None:
        v.place(x, y, just, font=font, color=INK)
    if d is not None:
        d.place(x, y + (font[1] + gap if v is not None else 0), just, font=(font[0], font[1], 'b'), color=INK)
    return p


def outline(s, name, x0, y0, x1, y1, fill=BODY, extra=()):
    p = s.parts[name]
    p.at(x0, y0)
    p.redraw([('rect', x0, y0, x1, y1, fill), *extra], {}, color=INK)
    return p


def gate(s, name, x, y, d, label=None, length=30, font=PIN, number_gap=None):
    p = s.parts[name]
    (n, q), = p.pins.items()
    p.at(x, y, pin=n)
    bx, by = x - DIRS[d][0] * length, y - DIRS[d][1] * length
    shapes = []
    if label:
        g = 5
        shapes = [('text', bx - DIRS[d][0] * g, by - DIRS[d][1] * g, label, {E: 'mr', W: 'ml', N: 'mr', S: 'ml'}[d], d % 2, font)]
    p.redraw(shapes, {n: (x, y, d, length, False, True)}, color=INK)
    p.pin_text(font=font, color=INK, number_gap=_gap(p.pins[n]) if number_gap is None else number_gap)
    return p


def rail(s, at, net, font=TEXT):
    return s.power(at, net, font=font, color=POWER)


def gnd(s, at, net='GND', font=TEXT):
    return s.gnd(at, net, font=font, color=POWER)


def wire(s, *pts):
    return s.wire(*pts, color=WIRE)


def lab(s, at, net, length=40, d=None, font=TEXT):
    """Net name on a wire of the given length that starts at a pin (direction of the pin) or at a point (d needed)."""
    if isinstance(at, kit.Pin):
        d = at.dir if d is None else d
        at = at.xy
    x, y = at
    u, v = DIRS[d]
    wire(s, (x, y), (x + u * length, y + v * length))
    q = {E: (x + 5, y, 'bl', 0), W: (x - length, y, 'bl', 0), N: (x, y + 5, 'bl', 1), S: (x, y - length, 'bl', 1)}[d]
    return s.net(q[:2], net, q[2], q[3], font=font, color=NET)


def name(s, at, net, just='bl', rot=0, font=TEXT):
    return s.net(at, net, just, rot, font=font, color=NET)


def block(s, x0, y0, x1, y1, heading, sub=None):
    s.rect(x0, y0, x1, y1, color=FRAME)
    s.text(x0 + 10, y1 - 8, heading, 'tl', font=HEAD, color=INK)
    if sub:
        s.text(x0 + 10, y1 - 8 - HEAD[1] - 2, sub, 'tl', font=TEXT, color=INK)


def para(s, x0, y0, x1, y1, text, font=TEXT):
    return s.note(x0, y0, x1, y1, text, font=font, color=INK)


# ---------------------------------------------------------------- the page
SIZE = 1500, 950                                          # ANSI B, landscape
MARGIN = 20
SHEETS = ('BLOCK DIAGRAM', 'POWER SUPPLIES', 'FEATHER HEADER AND USER I/O', 'MEMORY', 'USB, JTAG AND CLOCK', 'FPGA SIGNALS AND CONFIGURATION',
          'FPGA POWER')
BOARD, SUBTITLE, REV, DATE = 'ASAR A7', 'Feather Artix-7 FPGA board', '4', '2026-12-24'   # the board silk says REV4
AUTHOR = 'Christian Tambe'                                # as the AUTHOR of the old title-block parts FRAME1 to FRAME7
FILE = 'asar_a7_%d'                                       # sheet file n (0-6) is page n + 1 of 7


def open_sheet(folder, n, keep=()):
    """Sheet file n (0-6) emptied, with the page set up.  Read s.netmap() of kit.load() for the nets as they were."""
    s = kit.load(os.path.join(folder, FILE % n + '.SchDoc'))
    s.number = n
    s.before = s.netmap()
    s.wipe('all')
    s.size(*SIZE)
    s.setup(paper=PAPER, margin=MARGIN, zones=(6, 4), grid=10)
    return s


def close_sheet(s, out):
    """Frame, title block, save.  Returns the comparison with the original."""
    s.frame(margin=MARGIN, zones=(6, 4), font=('Arial', 9), color=INK)
    x1, y0, w, h = s.w - MARGIN, MARGIN, 420, 80
    x0, y1 = x1 - w, y0 + h
    a, b = y0 + 25, y0 + 50
    s.rect(x0, y0, x1, y1, color=INK, fill=PAPER)
    c = [x0 + 150, x0 + 255, x0 + 330]
    for q in ([(x0, a), (x1, a)], [(x0, b), (x1, b)], [(c[2], a), (c[2], b)], [(c[0], y0), (c[0], a)], [(c[1], y0), (c[1], a)], [(c[2], y0), (c[2], a)]):
        s.line(*q, color=INK)
    small, plain, bold = ('Arial', 7), ('Arial', 11), ('Arial', 11, 'b')
    for x, y, cap, text, font in (
            (x0, y1, 'TITLE', SHEETS[s.number], ('Arial', 15, 'b')), (x0, b, 'BOARD', BOARD + ' ' + SUBTITLE, plain), (c[2], b, 'REVISION', REV, bold),
            (x0, a, 'DRAWN BY', AUTHOR, plain), (c[0], a, 'DATE', DATE, plain), (c[1], a, 'FILE', FILE % s.number, plain),
            (c[2], a, 'SHEET', '%d of 7' % (s.number + 1), bold)):
        s.text(x + 4, y - 2, cap, 'tl', font=small, color=INK)
        s.text(x + 4, y - (29 if cap == 'TITLE' else 24), text, 'bl', font=font, color=INK)
    return s.save(out)


def heading(s, x0, x1, y, text, sub=None):
    """Heading over a thin rule: for groups round one IC, where a closed frame would cut the wires."""
    s.line((x0, y), (x1, y), color=FRAME)
    s.text(x0, y + 2, text, 'bl', font=HEAD, color=INK)
    if sub:
        s.text(x1, y + 2, sub, 'br', font=TEXT, color=INK)


def table(s, x0, y1, widths, rows, pitch=14, font=TEXT):
    """Ruled table with a bold first row; x0, y1 = upper left corner.  Returns its lower edge."""
    x1, y0 = x0 + sum(widths), y1 - pitch * len(rows)
    s.rect(x0, y0, x1, y1, color=FRAME)
    for i in range(1, len(rows)):
        s.line((x0, y1 - pitch * i), (x1, y1 - pitch * i), color=FRAME)
    for i, row in enumerate(rows):
        x = x0
        for w, t in zip(widths, row):
            if t:
                s.text(x + 4, y1 - pitch * (i + .5), t, 'ml', font=(*font, 'b') if i == 0 else font, color=INK)
            x += w
    return y0


def run(draw):
    """python sheetN.py <folder with the originals> <output folder>"""
    if len(sys.argv) != 3:
        sys.exit(run.__doc__)
    src, out = sys.argv[1:]
    os.makedirs(out, exist_ok=True)
    s = draw(src)
    rep = close_sheet(s, os.path.join(out, os.path.basename(s.path)))
    print(rep)
