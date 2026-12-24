"""Redraw Altium schematic sheets offline (sheets CLOSED in Altium, work on COPIES), without touching the netlist.

UNITS.  Sheet units of 10 mil, origin bottom left, Y up.  Electrical grid 5 units.  Angles: 0 right, 1 up, 2 left,
3 down (steps of 90 degrees counter-clockwise).  Justification: 'bl bc br  ml mc mr  tl tc tr' (bottom / middle / top
x left / centre / right) or Altium's 0-8 in that order; it names the point of the text that stands on (x, y).
Font: ('Arial', 9) or ('Arial', 9, 'b') with b bold, i italic, u underline; size n = a line n units high.
Colour: '#RRGGBB'.  Every function raises KitError instead of guessing.

    import kit
    s = kit.load('copy/zulu_a7_1.SchDoc')

READ      s.parts                 {name: Part}, name as printed: 'R4A', 'U1B', 'C40'
          s.w, s.h                sheet size as it stands
          s.netmap()              {('R4', '1'): 'PROG#' or None}: the net of each pin on this sheet, None = unnamed
          s.items('net')          the sheet-level drawing as Item objects (kinds: see wipe); item.kind, .text, .x, .y,
                                  .rot, .pts, .rec, .box()
PART      p.ref p.gate p.name p.uid p.lib  p.x p.y (origin)  p.orient (0-3) p.mirrored
          p.pins                  {number: Pin}; pin.name, pin.xy (hot spot, where the wire goes), pin.dir (0-3)
          p.body, p.box           (x0, y0, x1, y1) of the visible graphics, without / with the pins
          p.at(x, y, pin='1')     move so that this hot spot is on (x, y); p.at(x, y) moves the origin;
          p.at(x, y, body='mc')   moves the named point of the body box, then to the nearest place that keeps the first
                                  pin on the grid.  orient=, mirror= first turn the part
          p.shift(dx, dy)  p.rotate(1..3)  p.flip('x' | 'y')   (x: left-right mirror, y: top-bottom; keep the first pin)
          p.designator, p.value   Text of the reference and of the value (None if the value is hidden)
          p.texts                 all visible texts
          t.place(x, y, 'bl', rot=0, font=None, color=None)    rot 0 or 1.  Hidden texts are refused.
          p.annotate('right', gap=4, font=None)    designator and value beside the body: 'right' 'left' 'above'
                                  'below' 'split' (designator above, value below) 'inside'
          p.pin_text(font=None, color=None, name_gap=None, number_gap=None)     look of the pin names and numbers
          p.redraw(shapes, pins)  new symbol graphics (the old ones go) and new places of the pins, in sheet coordinates:
                                  shapes: ('line', (x, y), (x, y), ..), ('rect', x0, y0, x1, y1, fill), ('poly', fill, (x, y), ..),
                                  ('arc', x, y, r, a0, a1), ('circle', x, y, r, fill), ('text', x, y, 'text', just, rot, font);
                                  pins: {number: (x, y, dir, length, show name, show number)}, x, y = hot spot; None = as it is
          p.show_value()          print the stored value of a part that shows none today (symbols.py does it by itself)
          p.pin_type({number: 'io'})   in io out passive power: only to put a wrong type right
          Ready symbols (resistor, capacitor, IC body with pins on four sides ..) are in symbols.py.
          s.fix_origins(*others)  some parts carry a stored origin away from their symbol; puts it back (others: sheets that vote)
DRAW      s.wipe('all')           or any of: wire junction net port noerc text note line rect poly ellipse arc
                                  titleblock (the DOCFIELD frame part); box=(x0,y0,x1,y1) limits it to objects inside
          s.wire(a, b, ...)       orthogonal; points are (x, y) or Pins
          s.net(at, 'NAME', just='bl', rot=0, font=None, color=None)      at: (x, y) or Pin, must lie on a wire or pin
          s.stub(pin, 'NAME', length=30, font=None, color=None)    straight wire out of a pin with its label on it
          s.gnd(at, 'GND')        ground symbol, points down (dir=0..3 needs force=True)
          s.power(at, 'VCC3V3', dir=1)      bar, name taken as it is
          s.noerc(at)
          s.text(x, y, 'text', just='bl', rot=0, font=None, color=None)
          s.note(x0, y0, x1, y1, 'text', font=None, color=None, align='l', border=False, fill=None, margin=0)
                                  word wrap; '\\n' = new line; refuses a text that would be cut
          s.line((x, y), (x, y), ..., width=1, color=None, dash=False)   s.rect(x0, y0, x1, y1, width, color, dash, fill)
          s.block(x0, y0, x1, y1, 'HEADING', font=None, color=None, dash=False, fill=None)     functional frame + heading
          s.frame(margin=20, zones=None)    drawn border, zones=(6, 4) adds ticks, numbers and letters
          s.title_block({'title':, 'project':, 'rev':, 'date':, 'sheet':, 'of':, 'author':}, w=380, h=80, fonts=None)
          Junction dots are NOT drawn by hand: save() puts one on every joint of three or more ends, and only there.
SHEET     s.size(1500, 950) | s.size('B')   custom size, or A4..A0, A..E, Letter, Legal, Tabloid (portrait=True turns it)
          s.setup(paper='#FFFCF8', margin=20, zones=(6, 4), border=False, grid=10)   Altium's own border: border=True
          s.font('Arial', 9, 'b', rot=0)    number in the font table, added when missing (done for you by the above)
SAVE      s.save('out/zulu_a7_1.SchDoc')    places dots, renumbers owners, sets Weight, writes the copy, reads it back
                                  and runs compare(); refuses the source file itself
          kit.compare(old, new)   Report: .ok .faults .changes .added .removed ; print(report)

EXAMPLE
    s = kit.load('sch/zulu_a7_1.SchDoc');  s.wipe('all');  s.size(1500, 950)
    F = ('Arial', 9)
    r = s.parts['R107'];  r.at(300, 500, pin='1', orient=0);  r.annotate('split', font=F)
    d = s.parts['LD3'];   d.at(400, 500, pin='A');            d.annotate('above', font=F)
    s.wire((250, 500), r.pins['1']);  s.net((250, 500), 'VCC3V3', font=F)
    s.wire(r.pins['2'], d.pins['A'])
    s.block(200, 420, 560, 600, 'POWER GOOD', font=('Arial', 11, 'b'))
    s.frame(zones=(6, 4));  s.title_block({'title': 'Power supplies', 'sheet': 2, 'of': 7})
    print(s.save('out/zulu_a7_1.SchDoc'))
then   python -B render.py out/zulu_a7_1.SchDoc pic      and      python -B check.py out sch
"""
import collections
import functools
import math
import os
import random
import re
import shutil
import string
import struct
import winreg

F = 100000                                    # one sheet unit in file ticks (the _Frac parts)
GRID = 5
JUST = dict(zip('bl bc br ml mc mr tl tc tr'.split(), range(9)))
DIRS = ((1, 0), (0, 1), (-1, 0), (0, -1))
KINDS = {'wire': 27, 'junction': 29, 'net': 25, 'port': 17, 'noerc': 22, 'text': 4, 'note': 28, 'line': 6,
         'line13': 13, 'rect': 14, 'poly': 7, 'ellipse': 8, 'arc': 12}
NAMES = {v: k for k, v in KINDS.items()} | {13: 'line'}
STYLES = {'A4': (0, 1150, 760), 'A3': (1, 1550, 1110), 'A2': (2, 2230, 1570), 'A1': (3, 3150, 2230), 'A0': (4, 4460, 3150),
          'A': (5, 950, 750), 'B': (6, 1500, 950), 'C': (7, 2000, 1500), 'D': (8, 3200, 2000), 'E': (9, 4200, 3200),
          'LETTER': (10, 1100, 850), 'LEGAL': (11, 1400, 850), 'TABLOID': (12, 1700, 1100)}
PAGES = {'letter': (792, 612), 'a4': (841.89, 595.28)}
MAROON, GREEN, NAVY, BLACK, GREY = '#800000', '#008000', '#000080', '#000000', '#808080'
Font = collections.namedtuple('Font', 'name size style')      # style: any of 'biu'


class KitError(Exception):
    pass


def bad(msg):
    raise KitError(msg)


# ---------------------------------------------------------------- file level
def read_stream(path, name='FileHeader'):
    import olefile
    with olefile.OleFileIO(path) as ole:
        return ole.openstream(name).read()


def write_stream(path, data, name='FileHeader'):
    import pythoncom
    from win32com import storagecon
    mode = storagecon.STGM_READWRITE | storagecon.STGM_SHARE_EXCLUSIVE
    stg = pythoncom.StgOpenStorage(path, None, mode, None, 0)
    stm = stg.OpenStream(name, None, mode, 0)
    stm.SetSize(0)
    stm.Write(data)
    stm.Commit(0)
    stm = None
    stg.Commit(0)


@functools.lru_cache(None)
def _rx(key):
    return re.compile(rb'(\|' + re.escape(key.encode()) + rb'=)([^|\x00]*)', re.I)


_KIND = re.compile(rb'\|RECORD=(\d+)')
_OWNER = re.compile(rb'\|OwnerIndex=(\d+)', re.I)
_UID = re.compile(rb'\|UniqueID=([^|\x00]*)')
_POINT = re.compile(rb'(Location\.|Corner\.|E?)([XY])(\d*)(_Frac)?=(-?\d+)$')


class Rec:
    """One record; body keeps the exact bytes until a field is set."""
    __slots__ = ('hdr', 'body', 'kind', 'parent', 'kids', 'oi', 'new')

    def __init__(self, hdr, body, new=False):
        self.hdr, self.body, self.new = hdr, body.rstrip(b'\x00') + b'\x00', new   # some records end in two NULs: a field added after the first is lost
        m = _KIND.match(body)
        self.kind = int(m[1]) if m else 0
        self.parent, self.kids, self.oi = None, [], None

    def get(self, key, default=None):
        m = _rx('%UTF8%' + key).search(self.body)
        if m:
            return m[2].decode('utf-8')
        m = _rx(key).search(self.body)
        return m[2].decode('cp1252', 'replace') if m else default

    def flag(self, key):
        return self.get(key) == 'T'

    def tick(self, key):
        return int(self.get(key) or 0) * F + int(self.get(key + '_Frac') or 0)

    def num(self, key):
        return self.tick(key) / F

    @property
    def uid(self):
        m = _UID.search(self.body)
        return m[1].decode('latin-1') if m else None

    def put(self, key, value):
        """Set a field (None deletes it).  New fields go to the end, where Altium reads them as well."""
        value = None if value is None else str(value)
        if value is not None and re.search(r'[|\x00\r\n]', value):
            bad('%r cannot be stored in a field' % value)
        wide = value is not None and not value.isascii()
        if wide or b'|%UTF8%' + key.encode() + b'=' in self.body:
            self.body = re.sub(rb'\|%UTF8%' + re.escape(key.encode()) + rb'=[^|\x00]*(?:\|\|\|' + re.escape(key.encode())
                               + rb'=[^|\x00]*)?', b'', self.body)
        rx = _rx(key)
        if value is None:
            self.body = rx.sub(b'', self.body, 1)
            return
        raw = value.encode('cp1252', 'replace')
        if wide:
            self.body = rx.sub(b'', self.body, 1)
            self.body = self.body[:-1] + b'|%UTF8%' + key.encode() + b'=' + value.encode('utf-8') + b'|||' + key.encode() + b'=' + raw + b'\x00'
        elif rx.search(self.body):
            self.body = rx.sub(lambda m: m[1] + raw, self.body, 1)
        else:
            self.body = self.body[:-1] + b'|' + key.encode() + b'=' + raw + b'\x00'

    def put_tick(self, key, t):
        whole, frac = split_tick(t)
        self.put(key, whole if whole or self.get(key) is not None else None)
        self.put(key + '_Frac', frac or None)

    def points(self):
        """Vertices of a wire, polyline or polygon in ticks (the points after the 50th are stored as EX / EY)."""
        n, more = int(self.get('LocationCount') or 0), int(self.get('EXTRALOCATIONCOUNT') or 0)
        return [(self.tick('X%d' % i), self.tick('Y%d' % i)) for i in range(1, n + 1)] + \
               [(self.tick('EX%d' % i), self.tick('EY%d' % i)) for i in range(n + 1, n + more + 1)]


def split_tick(t):
    sign = -1 if t < 0 else 1
    return sign * (abs(t) // F), sign * (abs(t) % F)


def ticks(v):
    t = round(v * F)
    return t


def parse(data):
    recs, i = [], 0
    while i + 4 <= len(data):
        n = data[i] | data[i + 1] << 8
        recs.append(Rec(data[i + 2:i + 4], data[i + 4:i + 4 + n]))
        i += 4 + n
    if i != len(data) or not recs or not recs[0].body.startswith(b'|HEADER='):
        bad('not a schematic record stream')
    for r in recs[1:]:
        m = _OWNER.search(r.body)
        if m:
            r.oi = int(m[1])
            if r.oi:                                      # owner 0 is the sheet itself
                if r.oi + 1 >= len(recs):
                    bad('owner index %d is past the end' % r.oi)
                r.parent = recs[r.oi + 1]
                r.parent.kids.append(r)
    return recs


def serialize(recs):
    at = {id(r): i for i, r in enumerate(recs)}
    for r in recs:
        if r.parent is not None:
            want = at[id(r.parent)] - 1
            if want != r.oi:
                r.body, n = _OWNER.subn(b'|OwnerIndex=%d' % want, r.body, 1)
                assert n == 1
                r.oi = want
    if recs[0].get('Weight') != str(len(recs) - 1):
        recs[0].put('Weight', len(recs) - 1)
    for r in recs:
        if len(r.body) > 65535:
            bad('record too long')
    return b''.join(len(r.body).to_bytes(2, 'little') + r.hdr + r.body for r in recs)


def subtree(rec):
    out, todo = [], list(rec.kids)
    while todo:
        r = todo.pop()
        out.append(r)
        todo.extend(r.kids)
    return out


# ---------------------------------------------------------------- fonts and text places (calibrated on Altium's print)
class Face:
    def __init__(self, path):
        import pymupdf
        self.path, self.font = path, pymupdf.Font(fontfile=path)
        with open(path, 'rb') as fh:
            d = fh.read()
        o = struct.unpack('>I', d[12:16])[0] if d[:4] == b'ttcf' else 0
        tab = {d[o + 12 + 16 * i:o + 16 + 16 * i]: struct.unpack('>I', d[o + 20 + 16 * i:o + 24 + 16 * i])[0]
               for i in range(struct.unpack('>H', d[o + 4:o + 6])[0])}
        em = struct.unpack('>H', d[tab[b'head'] + 18:tab[b'head'] + 20])[0]
        asc, desc = struct.unpack('>HH', d[tab[b'OS/2'] + 74:tab[b'OS/2'] + 78])
        self.asc, self.desc = asc / em, desc / em         # the GDI cell: a font of size n is n units from top to bottom
        self.adv = functools.lru_cache(None)(lambda c: self.font.glyph_advance(ord(c)))
        wide = struct.unpack('>h', d[tab[b'head'] + 50:tab[b'head'] + 52])[0]

        def ink(c):
            """Real outline of a character in em (glyph_bbox of PyMuPDF gives the box of the whole font)."""
            g = self.font.has_glyph(ord(c))
            if b'glyf' not in tab:
                return 0, 0, self.adv(c), .72
            at = tab[b'loca'] + g * (4 if wide else 2)
            a, b = struct.unpack('>II', d[at:at + 8]) if wide else [2 * v for v in struct.unpack('>HH', d[at:at + 4])]
            at = tab[b'glyf'] + a
            return tuple(v / em for v in struct.unpack('>4h', d[at + 2:at + 10])) if b > a else (0, 0, 0, 0)
        self.ink = functools.lru_cache(None)(ink)


@functools.lru_cache(None)
def face(name, style=''):
    want = name + (' Bold' if 'b' in style else '') + (' Italic' if 'i' in style else '')
    folder = os.path.join(os.environ.get('WINDIR', 'C:/Windows'), 'Fonts')
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts') as k:
        for i in range(winreg.QueryInfoKey(k)[1]):
            label, file, _ = winreg.EnumValue(k, i)
            if re.sub(r' \((TrueType|OpenType)\)$', '', label).split(' & ')[0].lower() == want.lower():
                return Face(os.path.join(folder, file))
    bad('font %r is not installed for all users in %s' % (want, folder))


class Box(collections.namedtuple('Box', 'x y rot font adv width cell ink')):
    """A laid-out text: baseline start (x, y), advance of each character, cell and ink rectangles."""


def layout(text, font, x, y, rot=0, just=0, px=2.0):
    """Where Altium prints a text.  px: printer dots per sheet unit (Sheet.px); horizontal text advances in whole dots."""
    fc = face(font.name, font.style)
    em = font.size / (fc.asc + fc.desc)
    ideal = [fc.adv(c) * em for c in text]
    adv = [round(a * px) / px for a in ideal] if rot % 2 == 0 else ideal
    width = sum(adv)
    u = -math.floor(sum(ideal) + 1e-6) * (just % 3) / 2
    v = (fc.desc * em, fc.desc * em - font.size / 2, -fc.asc * em)[just // 3]
    (ux, uy), (vx, vy) = DIRS[rot], DIRS[(rot + 1) % 4]
    bx, by = x + u * ux + v * vx, y + u * uy + v * vy

    def rect(a0, b0, a1, b1):
        q = [(bx + a * ux + b * vx, by + a * uy + b * vy) for a, b in ((a0, b0), (a1, b1))]
        return (min(q[0][0], q[1][0]), min(q[0][1], q[1][1]), max(q[0][0], q[1][0]), max(q[0][1], q[1][1]))
    seen = [(i, k) for i, k in ((i, fc.ink(c)) for i, c in enumerate(text)) if k[2] > k[0]]
    if seen:
        i, j = seen[0], seen[-1]
        ink = rect(sum(adv[:i[0]]) + i[1][0] * em, min(k[1] for _, k in seen) * em,
                   sum(adv[:j[0]]) + j[1][2] * em, max(k[3] for _, k in seen) * em)
    else:
        ink = rect(0, 0, 0, 0)
    return Box(bx, by, rot, font, adv, width, rect(0, -fc.desc * em, width, fc.asc * em), ink)


def wrap(text, font, width, px):
    """Lines of a text frame: '~1' (or newline) breaks, '~~' is a tilde, words wrap on the printed width."""
    fc = face(font.name, font.style)
    em = font.size / (fc.asc + fc.desc)

    def w(t):
        return sum(round(fc.adv(c) * em * px) for c in t) / px
    out = []
    for para in text.replace('~~', '\x01').replace('~1', '\n').replace('\x01', '~').split('\n'):
        line = ''
        for word in re.findall(r' *[^ ]+ *$| *[^ ]+| +$', para):
            if line and w((line + word).rstrip()) > width:
                out.append(line)
                line = word.lstrip()
            else:
                line += word
        out.append(line)
    return out


# ---------------------------------------------------------------- moving a part
def turn_matrix(k):
    return ((1, 0, 0, 1), (0, -1, 1, 0), (-1, 0, 0, -1), (0, 1, -1, 0))[k % 4]


def map_points(body, A, t):
    """All coordinates of a record through x' = A x + t (ticks)."""
    a, b, c, d = A
    tok = body[:-1].split(b'|')
    pts = {}
    for n, s in enumerate(tok):
        m = _POINT.match(s)
        if m and (m[1] not in (b'', b'E') or m[3]):
            pts.setdefault((m[1], m[3]), {})[m[2] + (m[4] or b'')] = (n, int(m[5]))
    if not pts:
        return body
    for (pre, i), q in pts.items():
        x = q.get(b'X', (0, 0))[1] * F + q.get(b'X_Frac', (0, 0))[1]
        y = q.get(b'Y', (0, 0))[1] * F + q.get(b'Y_Frac', (0, 0))[1]
        last = max(n for n, _ in q.values())
        for ax, v in ((b'X', a * x + b * y + t[0]), (b'Y', c * x + d * y + t[1])):
            whole, frac = split_tick(v)
            key = pre + ax + i
            text = b'%s=%d' % (key, whole)
            fr = b'%s_Frac=%d' % (key, frac) if frac else None
            if ax + b'_Frac' in q:
                tok[q[ax + b'_Frac'][0]] = fr
                fr = None
            if ax in q:
                tok[q[ax][0]] = text + (b'|' + fr if fr else b'')
            elif whole or fr:
                tok[last] = (tok[last] + b'|' if tok[last] else b'') + text + (b'|' + fr if fr else b'')
    return b'|'.join(s for s in tok if s is not None) + b'\x00'


def moved(rec, A, t, comp, turn, flip, new_orient, old_orient, origin):
    """Body of a child record after its part went through A, t.  comp: a direct child of the component."""
    k = rec.kind
    if k in (34, 41) and comp and (turn or flip) and b'|Location.' in rec.body and rec.flag('IsHidden') \
            and not rec.flag('NotAutoPosition') and not rec.flag('OverrideNotAutoPosition'):
        # hidden automatic texts: Altium keeps them at a corner that depends on the orientation only (measured on R and C)
        dx, dy = rec.tick('Location.X') - origin[0], rec.tick('Location.Y') - origin[1]
        for o in (old_orient, new_orient):
            dx, dy = {1: (-dy, -dx), 3: (dy, dx)}.get(o, (dx, dy))
        x, y = A[0] * origin[0] + A[1] * origin[1] + t[0] + dx, A[2] * origin[0] + A[3] * origin[1] + t[1] + dy
        return map_points(rec.body, (1, 0, 0, 1), (x - rec.tick('Location.X'), y - rec.tick('Location.Y')))
    body = map_points(rec.body, A, t)
    if not (turn or flip):
        return body
    r = Rec(rec.hdr, body)
    if k == 2:
        c = int(r.get('PinConglomerate') or 0)
        dx, dy = DIRS[c & 3]
        r.put('PinConglomerate', c & ~3 | DIRS.index((A[0] * dx + A[1] * dy, A[2] * dx + A[3] * dy)))
    elif k in (11, 12):
        a0, a1 = float(r.get('StartAngle') or 0), float(r.get('EndAngle') or 0)
        if flip:                                          # A = mirror left-right, then a turn
            a0, a1 = 180 - a1, 180 - a0
        a0, a1 = (a0 + 90 * turn) % 360, (a1 + 90 * turn) % 360
        r.put('StartAngle', '%.3f' % a0 if a0 else None)
        r.put('EndAngle', '%.3f' % a1)
    if turn % 2 and k in (8, 10, 11):
        for p, q in (('Radius', 'SecondaryRadius'), ('CornerXRadius', 'CornerYRadius')):
            if r.get(p) is not None and r.get(q) is not None and r.tick(p) != r.tick(q):
                u, v = r.tick(p), r.tick(q)
                r.put_tick(p, v)
                r.put_tick(q, u)
    if k in (10, 14, 28, 30) and r.get('Corner.X') is not None:
        for ax in 'XY':
            u, v = r.tick('Location.' + ax), r.tick('Corner.' + ax)
            if u > v:
                r.put_tick('Location.' + ax, v)
                r.put_tick('Corner.' + ax, u)
    return r.body


# ---------------------------------------------------------------- objects
class Pin:
    def __init__(self, part, rec):
        self.part, self.rec = part, rec
        c = int(rec.get('PinConglomerate') or 0)
        self.dir, self.hidden, self.show_name, self.show_number = c & 3, bool(c & 4), bool(c & 8), bool(c & 16)
        self.number, self.name = rec.get('Designator') or '', rec.get('Name') or ''
        self.base = (rec.tick('Location.X'), rec.tick('Location.Y'))
        n = rec.tick('PinLength')
        self.hot = (self.base[0] + DIRS[self.dir][0] * n, self.base[1] + DIRS[self.dir][1] * n)

    @property
    def xy(self):
        return self.hot[0] / F, self.hot[1] / F

    def __repr__(self):
        return '<pin %s.%s %s at %g,%g dir %d>' % (self.part.name, self.number, self.name, *self.xy, self.dir)


class Text:
    """A text record of a part (designator, value, parameter)."""

    def __init__(self, sheet, rec):
        self.sheet, self.rec = sheet, rec

    text = property(lambda self: self.rec.get('Text') or '')
    name = property(lambda self: self.rec.get('Name') or '')
    hidden = property(lambda self: self.rec.flag('IsHidden'))
    x = property(lambda self: self.rec.num('Location.X'))
    y = property(lambda self: self.rec.num('Location.Y'))
    rot = property(lambda self: int(self.rec.get('Orientation') or 0))
    just = property(lambda self: int(self.rec.get('Justification') or 0))
    font = property(lambda self: self.sheet.font_of(self.rec.get('FontID')))

    @property
    def printed(self):
        if self.rec.kind == 34:
            part = self.sheet.by_rec.get(id(self.rec.parent))
            return part.name if part else self.text
        t = self.text
        if t.startswith('=') and self.rec.parent is not None:
            for r in self.rec.parent.kids + self.sheet.top(41):
                if r.kind == 41 and (r.get('Name') or '').lower() == t[1:].lower():
                    return r.get('Text') or ''
        return '%s: %s' % (self.name, t) if self.rec.flag('ShowName') else t

    def box(self):
        return layout(self.printed, self.font, self.x, self.y, self.rot, self.just, self.sheet.px())

    def place(self, x, y, just='bl', rot=0, font=None, color=None):
        if self.hidden:
            bad('text %s=%r is hidden and stays hidden' % (self.name, self.text))
        self.sheet._style(self.rec, x, y, just, rot, font, color)
        if self.rec.kind != 4:
            self.rec.put('OverrideNotAutoPosition' if self.rec.kind == 34 else 'NotAutoPosition', 'T')
        return self

    def __repr__(self):
        return '<text %s %r at %g,%g>' % (self.name, self.printed, self.x, self.y)


class Item(Text):
    """A sheet-level object."""
    kind = property(lambda self: NAMES[self.rec.kind])
    pts = property(lambda self: [(x / F, y / F) for x, y in self.rec.points()])
    printed = property(lambda self: self.text)
    place = None

    def rect(self):
        r = self.rec
        if r.kind in (13, 14, 28):
            q = [(r.num('Location.X'), r.num('Location.Y')), (r.num('Corner.X'), r.num('Corner.Y'))]
        else:
            q = self.pts or [(self.x, self.y)]
        return min(p[0] for p in q), min(p[1] for p in q), max(p[0] for p in q), max(p[1] for p in q)

    def __repr__(self):
        return '<%s %r %s>' % (self.kind, self.text, tuple(round(v, 2) for v in self.rect()))


class Part:
    def __init__(self, sheet, rec):
        self.sheet, self.rec, self.uid, self.lib = sheet, rec, rec.uid, rec.get('LibReference')
        self.gate, self.gates = int(rec.get('CurrentPartId') or 1), int(rec.get('PartCount') or 2) - 1
        self._ref = next((r for r in rec.kids if r.kind == 34), None)
        self.ref = self._ref.get('Text') if self._ref is not None else '?'
        n, s = self.gate, ''
        while n:
            n, m = divmod(n - 1, 26)
            s = chr(65 + m) + s
        self.name = self.ref + (s if self.gates > 1 else '')
        self._refresh()

    def _refresh(self):
        self.x, self.y = self.rec.num('Location.X'), self.rec.num('Location.Y')
        self.orient, self.mirrored = int(self.rec.get('Orientation') or 0), self.rec.flag('IsMirrored')
        own = (str(self.gate), '-1', None)
        self.shapes = [r for r in self.rec.kids if r.kind != 41 and r.get('OwnerPartId') in own and int(r.get('OwnerPartDisplayMode') or 0) == 0]
        self.pins = {}
        for r in self.shapes:
            if r.kind == 2:
                p = Pin(self, r)
                if p.number in self.pins:
                    bad('%s has pin %s twice' % (self.name, p.number))
                self.pins[p.number] = p

    @property
    def body(self):
        q = []
        for r in self.shapes:
            if r.kind in (5, 6, 7):
                q += r.points()
            elif r.kind in (8, 11, 12):
                x, y, a = r.tick('Location.X'), r.tick('Location.Y'), r.tick('Radius')
                b = r.tick('SecondaryRadius') if r.kind != 12 else a
                q += [(x - a, y - b), (x + a, y + b)] if r.kind == 8 else [(round(x * F), round(y * F)) for x, y in arc_points(r)]
            elif r.kind in (10, 13, 14, 28, 30):
                q += [(r.tick('Location.X'), r.tick('Location.Y')), (r.tick('Corner.X'), r.tick('Corner.Y'))]
        return self._bounds(q or [p.base for p in self.pins.values()] or [(ticks(self.x), ticks(self.y))])

    @property
    def box(self):
        b = self.body
        return self._bounds([(b[0] * F, b[1] * F), (b[2] * F, b[3] * F)] + [p.hot for p in self.pins.values()])

    @staticmethod
    def _bounds(q):
        return tuple(round(v / F, 5) for v in (min(p[0] for p in q), min(p[1] for p in q), max(p[0] for p in q), max(p[1] for p in q)))

    @property
    def designator(self):
        return Text(self.sheet, self._ref) if self._ref is not None and not self._ref.flag('IsHidden') else None

    @property
    def texts(self):
        return [Text(self.sheet, r) for r in self.rec.kids if r.kind in (4, 34, 41) and b'|Location.' in r.body and not r.flag('IsHidden')]

    @property
    def value(self):
        t = [t for t in self.texts if t.rec.kind == 41]
        return next((x for x in t if x.name == 'Comment'), t[0] if t else None)

    # ---- moves
    def _apply(self, A, t, turn=0, flip=False):
        """turn: quarter turns of A after an optional left-right mirror (flip)."""
        old_o, old_m, origin = self.orient, self.mirrored, (self.rec.tick('Location.X'), self.rec.tick('Location.Y'))
        # stored: position = origin + mirror(rotate(local)); so a turn of a mirrored part counts backwards
        m = old_m ^ flip
        o = (old_o + (-turn if m else turn)) % 4
        seen = {id(r) for r in self.rec.kids}
        shown = [(x.rec, x.box().cell, x.rot) for x in self.texts] if turn or flip else []
        for r in subtree(self.rec):
            r.body = moved(r, A, t, id(r) in seen, turn, flip, o, old_o, origin)
        self.rec.body = map_points(self.rec.body, A, t)
        if turn or flip:
            self.rec.put('Orientation', o or None)
            self.rec.put('IsMirrored', 'T' if m else None)
            if flip:
                for r in self.rec.kids:
                    if r.kind in (34, 41) and b'|Location.' in r.body:
                        r.put('IsMirrored', 'T' if m else None)
            for r, c, rot in shown:                       # visible texts: same side of the part, still readable
                x, y = (c[0] + c[2]) / 2 * F, (c[1] + c[3]) / 2 * F
                x, y = A[0] * x + A[1] * y + t[0], A[2] * x + A[3] * y + t[1]
                rot = (rot + turn) % 2
                if rot != int(r.get('Orientation') or 0):
                    self.sheet._turn_text(r, rot)
                c = Text(self.sheet, r).box().cell
                r.put_tick('Location.X', r.tick('Location.X') + round(x - (c[0] + c[2]) / 2 * F))
                r.put_tick('Location.Y', r.tick('Location.Y') + round(y - (c[1] + c[3]) / 2 * F))
        self.sheet.dirty = True
        self._refresh()

    def shift(self, dx, dy):
        if dx or dy:
            self._apply((1, 0, 0, 1), (ticks(dx), ticks(dy)))
        return self

    def _pivot(self):
        return next(iter(self.pins.values())).hot if self.pins else (self.rec.tick('Location.X'), self.rec.tick('Location.Y'))

    def _about(self, A, turn, flip):
        x, y = self._pivot()
        self._apply(A, (x - A[0] * x - A[1] * y, y - A[2] * x - A[3] * y), turn, flip)
        return self

    def rotate(self, quarter_turns):
        k = quarter_turns % 4
        return self._about(turn_matrix(k), k, False) if k else self

    def flip(self, axis='x'):
        return self._about((-1, 0, 0, 1), 0, True) if axis == 'x' else self._about((1, 0, 0, -1), 2, True) if axis == 'y' else bad(axis)

    def at(self, x, y, pin=None, body=None, orient=None, mirror=None):
        if mirror is not None and mirror != self.mirrored:
            self.flip('x')
        if orient is not None and orient != self.orient:
            k = orient - self.orient
            self.rotate(-k if self.mirrored else k)
        if pin is not None and body is not None:
            bad('give pin or body, not both')
        if pin is not None:
            if str(pin) not in self.pins:
                bad('%s has no pin %s (has %s)' % (self.name, pin, ' '.join(self.pins)))
            p = self.pins[str(pin)].xy
        elif body is not None:
            b, j = self.body, JUST[body]
            p = (b[0] + (b[2] - b[0]) * (j % 3) / 2, b[1] + (b[3] - b[1]) * (j // 3) / 2)
            if self.pins:
                h = next(iter(self.pins.values())).xy
                p = [v + a - GRID * round((a + v - q) / GRID) for a, q, v in zip(h, p, (x, y))]
        else:
            p = self.x, self.y
        return self.shift(x - p[0], y - p[1])

    # ---- texts
    def annotate(self, side='right', gap=4, font=None, color=None):
        d, v = self.designator, self.value
        x0, y0, x1, y1 = self.body
        xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
        t = [q for q in (d, v) if q is not None]
        if not t:
            return self
        for q in t:
            q.place(q.x, q.y, q.just, 0, font, color)
        h = [q.font.size for q in t]
        if side in ('right', 'left'):
            x, j = (x1 + gap, 'ml') if side == 'right' else (x0 - gap, 'mr')
            if len(t) == 1:
                t[0].place(x, ym, j)
            else:
                t[0].place(x, ym + h[0] / 2, j)
                t[1].place(x, ym - h[1] / 2, j)
        elif side == 'above':
            for q, y in zip(t, (y1 + gap + (h[1] if len(t) > 1 else 0), y1 + gap)):
                q.place(xm, y, 'bc')
        elif side == 'below':
            for q, y in zip(t, (y0 - gap, y0 - gap - h[0])):
                q.place(xm, y, 'tc')
        elif side == 'split':
            t[0].place(xm, y1 + gap, 'bc')
            if len(t) > 1:
                t[1].place(xm, y0 - gap, 'tc')
        elif side == 'inside':
            t[0].place(xm, ym, 'mc' if len(t) == 1 else 'bc')
            if len(t) > 1:
                t[1].place(xm, ym, 'tc')
        else:
            bad('side %r' % side)
        return self

    def redraw(self, shapes, pins=None, color='#000000', width=1):
        s, gate = self.sheet, str(self.gate)
        gone = {id(r) for r in self.shapes if r.kind in SYMBOL}
        self.rec.kids = [r for r in self.rec.kids if id(r) not in gone]
        s.recs = [r for r in s.recs if id(r) not in gone]
        new = []

        def child(kind, *fields):
            r = Rec(b'\x00\x00', b'|RECORD=%d|OwnerIndex=0|IsNotAccesible=T|IndexInSheet=%d|OwnerPartId=%s\x00' % (kind, len(new), gate.encode()), True)
            r.parent, r.oi = self.rec, 0
            for k, v in fields:
                if re.fullmatch(r'(Location|Corner)\.[XY]|[XY]\d+|Radius|SecondaryRadius', k):
                    r.put_tick(k, ticks(v))
                    if r.get(k) is None:
                        r.put(k, 0)
                elif v is not None:
                    r.put(k, v)
            r.put('UniqueID', s.new_id())
            new.append(r)
            return r
        look = [('LineWidth', width or None), ('Color', bgr(color))]
        for q in shapes:
            what, *a = q
            if what == 'line':
                child(6, *look, ('LocationCount', len(a)), *[(c + str(i), v) for i, p in enumerate(a, 1) for c, v in zip('XY', p)])
            elif what == 'poly':
                child(7, *look, ('AreaColor', bgr(a[0] or '#FFFFFF')), ('IsSolid', 'T' if a[0] else None), ('LocationCount', len(a) - 1),
                      *[(c + str(i), v) for i, p in enumerate(a[1:], 1) for c, v in zip('XY', p)])
            elif what == 'rect':
                x0, y0, x1, y1, fill = (*a, None)[:5]
                child(14, ('Location.X', min(x0, x1)), ('Location.Y', min(y0, y1)), ('Corner.X', max(x0, x1)), ('Corner.Y', max(y0, y1)), *look,
                      ('AreaColor', bgr(fill or '#FFFFFF')), ('IsSolid', 'T' if fill else None))
            elif what == 'arc':
                child(12, ('Location.X', a[0]), ('Location.Y', a[1]), ('Radius', a[2]), *look, ('StartAngle', '%.3f' % (a[3] % 360) if a[3] % 360 else None),
                      ('EndAngle', '%.3f' % (a[4] % 360 or 360)))
            elif what == 'circle':
                child(8, ('Location.X', a[0]), ('Location.Y', a[1]), ('Radius', a[2]), ('SecondaryRadius', a[2]), *look,
                      ('AreaColor', bgr((*a, None)[3] or '#FFFFFF')), ('IsSolid', 'T' if (*a, None)[3] else None))
            elif what == 'text':
                x, y, text, just, rot, font = (*a, *('bl', 0, ('Arial', 8))[len(a) - 3:])[:6]
                r = child(4, ('Location.X', x), ('Location.Y', y), ('Color', bgr(color)), ('FontID', 1), ('Text', text))
                s._style(r, x, y, just, rot, font, color)
            else:
                bad('no shape %r' % what)
        at = next(i for i, r in enumerate(s.recs) if r is self.rec) + 1
        s.recs[at:at] = new
        self.rec.kids[0:0] = new
        for n, (x, y, d, length, name, number) in (pins or {}).items():
            q = self.pins[str(n)]
            c = int(q.rec.get('PinConglomerate') or 0)
            show = [(q.show_name, 8, name), (q.show_number, 16, number)]
            c = c & ~27 | d | sum(b for was, b, v in show if (was if v is None else v))
            q.rec.put('PinConglomerate', c)
            q.rec.put_tick('PinLength', ticks(length))
            q.rec.put_tick('Location.X', ticks(x - DIRS[d][0] * length))
            q.rec.put_tick('Location.Y', ticks(y - DIRS[d][1] * length))
            q.rec.put('Color', bgr(color))
        s.dirty = True
        self._refresh()
        return self

    def show_value(self):
        """Print the stored value (parameter Comment) of a part that prints none.  The text itself cannot change."""
        if self.value is None:
            r = next((r for r in self.rec.kids if r.kind == 41 and r.get('Name') == 'Comment' and r.get('Text') not in (None, '', '*')), None)
            if r is None:
                bad('%s has no value to show' % self.name)
            r.put('IsHidden', None)
            r.put_tick('Location.X', ticks(self.x) or 1)
            r.put_tick('Location.Y', ticks(self.y) or 1)
            self.sheet.dirty = True
        return self.value

    def pin_type(self, types):
        for n, t in types.items():
            v = {'in': None, 'io': 1, 'out': 2, 'passive': 4, 'power': 7}[t]
            self.pins[str(n)].rec.put('Electrical', v)
        self.sheet.dirty = True
        return self

    def pin_text(self, font=None, color=None, name_gap=None, number_gap=None):
        for p in self.pins.values():
            for pre, gap in (('Name_', name_gap), ('Designator_', number_gap)):
                if p.rec.get('Pin%sPositionConglomerate' % pre) != '17':      # 1: own margin, 16: own font
                    bad('%s.%s has no text settings of its own' % (self.name, p.number))
                if font is not None:
                    p.rec.put(pre + 'CustomFontID', self.sheet.font(*font))
                if color is not None:
                    p.rec.put(pre + 'CustomColor', bgr(color))
                if gap is not None:
                    p.rec.put_tick(pre + 'CustomPosition_Margin', ticks(gap))
        self._refresh()
        return self

    def __repr__(self):
        return '<part %s %s at %g,%g orient %d%s>' % (self.name, self.lib, self.x, self.y, self.orient, ' mirrored' if self.mirrored else '')


def arc(r):
    """Centre, radii, start and end angle (degrees, end > start) of an arc record."""
    a = r.num('Radius')
    a0, a1 = float(r.get('StartAngle') or 0), float(r.get('EndAngle') or 0)
    return r.num('Location.X'), r.num('Location.Y'), a, r.num('SecondaryRadius') if r.kind == 11 else a, a0, a1 if a1 > a0 else a1 + 360


def arc_points(r, n=24):
    """An arc as a chain of points in sheet units."""
    x, y, a, b, a0, a1 = arc(r)
    return [(x + a * math.cos(math.radians(a0 + (a1 - a0) * i / n)), y + b * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def bgr(color):
    if isinstance(color, int):
        return color
    if not re.fullmatch(r'#[0-9A-Fa-f]{6}', color or ''):
        bad('colour %r is not #RRGGBB' % (color,))
    return int(color[5:7] + color[3:5] + color[1:3], 16)


def rgb(value):
    v = int(value or 0)
    return (v & 255) / 255, (v >> 8 & 255) / 255, (v >> 16 & 255) / 255


def siblings(path):
    """Unique ids of the other sheets in the folder, so that a new id is new in the whole project."""
    out, me = set(), os.path.abspath(path)
    for name in sorted(os.listdir(os.path.dirname(me))):
        other = os.path.join(os.path.dirname(me), name)
        if name.lower().endswith('.schdoc') and os.path.normcase(other) != os.path.normcase(me):
            out |= {m.decode('latin-1') for m in _UID.findall(read_stream(other))}
    return out


class Sheet:
    def __init__(self, path, recs):
        self.path, self.recs, self.dirty = path, recs, False
        self.head, self.sheet = recs[0], recs[1]
        if self.sheet.kind != 31:
            bad('record 1 is not the sheet')
        self.list = [Part(self, r) for r in recs if r.kind == 1]
        self.by_rec = {id(p.rec): p for p in self.list}
        self.parts = {}
        for p in self.list:
            self.parts[p.name if p.name not in self.parts else p.name + '~' + p.uid] = p
        self.ids = {r.uid for r in recs} | siblings(path)
        self.rng = random.Random('redraw ' + os.path.basename(path))
        self.next = max((int(r.get('IndexInSheet') or 0) for r in recs[2:] if r.parent is None), default=0) + 1

    # ---- sheet
    @property
    def w(self):
        return self._dims()[0]

    @property
    def h(self):
        return self._dims()[1]

    def _dims(self):
        s = self.sheet
        if s.flag('UseCustomSheet'):
            d = s.num('CustomX'), s.num('CustomY')
        else:
            n = int(s.get('SheetStyle') or 0)
            d = next((v[1:] for v in STYLES.values() if v[0] == n), None) or bad('sheet style %d' % n)
        return d[::-1] if s.get('WorkspaceOrientation') == '1' else d

    def scale(self, page='letter'):
        """Points per sheet unit when Altium fits the sheet on a landscape page (measured margins 4.6 and 5.1 pt)."""
        pw, ph = PAGES[page]
        return min((pw - 9.8) / self.w, (ph - 9.69) / self.h)

    def px(self, page='letter'):
        return self.scale(page) / 0.24                    # 300 dots per inch

    def size(self, w, h=None, portrait=False):
        s = self.sheet
        if h is None:
            st = STYLES.get(str(w).upper()) or bad('no standard sheet %r' % w)
            s.put('SheetStyle', st[0])
            s.put('UseCustomSheet', None)
        else:
            portrait = h > w
            s.put('UseCustomSheet', 'T')
            s.put_tick('CustomX', ticks(max(w, h)))
            s.put_tick('CustomY', ticks(min(w, h)))
        s.put('WorkspaceOrientation', '1' if portrait else None)

    def setup(self, paper=None, margin=None, zones=None, border=None, grid=None):
        s = self.sheet
        if paper is not None:
            s.put('AreaColor', bgr(paper))
        if margin is not None:
            s.put('CustomMarginWidth', int(margin))
        if zones is not None:
            s.put('CustomXZones', int(zones[0]))
            s.put('CustomYZones', int(zones[1]))
        if border is not None:
            s.put('BorderOn', 'T' if border else None)
        if grid is not None:
            s.put('SnapGridSize', int(grid))
            s.put('VisibleGridSize', int(grid))

    def font_of(self, n):
        n = int(n or 1)
        s = self.sheet
        if not 1 <= n <= int(s.get('FontIdCount') or 0):
            bad('FontID %d is not in the font table' % n)
        style = ''.join(c for c, k in (('b', 'Bold'), ('i', 'Italic'), ('u', 'Underline')) if s.flag(k + str(n)))
        return Font(s.get('FontName%d' % n), int(s.get('Size%d' % n)), style)

    def font(self, name, size, style='', rot=0):
        if int(size) != size or not 1 <= size <= 200:
            bad('font size %r must be a whole number' % size)
        face(name, style)                                 # must be installed
        s, want = self.sheet, (Font(name, int(size), ''.join(c for c in 'biu' if c in style)), 90 * rot)
        n = int(s.get('FontIdCount') or 0)
        for i in range(1, n + 1):
            if (self.font_of(i), int(s.get('Rotation%d' % i) or 0)) == want:
                return i
        n += 1
        for key, val in (('Size', int(size)), ('Rotation', 90 * rot or None), ('Bold', 'b' in style and 'T' or None),
                         ('Italic', 'i' in style and 'T' or None), ('Underline', 'u' in style and 'T' or None), ('FontName', name)):
            if val is not None:
                s.put(key + str(n), val)
        s.put('FontIdCount', n)
        return n

    def _turn_text(self, rec, rot):
        f = self.font_of(rec.get('FontID'))
        rec.put('Orientation', rot or None)
        rec.put('FontID', self.font(*f, rot=rot))

    def _style(self, rec, x, y, just, rot, font, color):
        """Place, turn and dress a text record."""
        if rot not in (0, 1):
            bad('text only at rot 0 or 1 (2 and 3 print upside down)')
        just = JUST[just] if isinstance(just, str) else just
        if just not in range(9):
            bad('justification %r' % just)
        f = Font(*font, *[''] * (3 - len(font))) if font is not None else self.font_of(rec.get('FontID'))
        rec.put_tick('Location.X', ticks(x))
        rec.put_tick('Location.Y', ticks(y))
        rec.put('Orientation', rot or None)
        rec.put('Justification', just or None)
        rec.put('FontID', self.font(*f, rot=rot))
        if color is not None:
            rec.put('Color', bgr(color))

    # ---- sheet-level drawing
    def top(self, *kinds):
        return [r for r in self.recs[2:] if r.parent is None and r.kind in kinds]

    def items(self, *names):
        want = [KINDS[n] for n in names or KINDS] + ([13] if 'line' in names else [])
        return [Item(self, r) for r in self.top(*want)]

    def wipe(self, *names, box=None):
        names = [n for n in KINDS if n != 'line13'] + ['titleblock'] if 'all' in names else names
        drop = []
        for n in names:
            if n == 'titleblock':
                drop += [p.rec for p in self.list if p.lib == 'DOCFIELD' and not p.pins]
            elif n not in KINDS:
                bad('nothing called %r' % n)
            else:
                for i in self.items(n):
                    a = i.rect()
                    if box is None or box[0] <= a[0] and box[1] <= a[1] and a[2] <= box[2] and a[3] <= box[3]:
                        drop.append(i.rec)
        gone = {id(r) for d in drop for r in [d] + subtree(d)}
        self.recs = [r for r in self.recs if id(r) not in gone]
        self.list = [p for p in self.list if id(p.rec) not in gone]
        self.parts = {k: p for k, p in self.parts.items() if id(p.rec) not in gone}
        self.dirty = True
        return len(drop)

    def new_id(self):
        uid = None
        while uid is None or uid in self.ids:
            uid = ''.join(self.rng.choice(string.ascii_uppercase) for _ in range(8))
        self.ids.add(uid)
        return uid

    def _add(self, kind, fields, behind=False):
        uid = self.new_id()
        body = b'|RECORD=%d%s|OwnerPartId=-1\x00' % (kind, b'' if behind else b'|IndexInSheet=%d' % self.next)
        r = Rec(b'\x00\x00', body, True)
        for k, v in fields:
            if k in ('X', 'Y') or re.fullmatch(r'(Location|Corner)\.[XY]|[XY]\d+', k):
                r.put_tick(k, ticks(v))
                if r.get(k) is None:
                    r.put(k, 0)
            elif v is not None:
                r.put(k, v)
        r.put('UniqueID', uid)
        if behind:
            self.recs.insert(2, r)
        else:
            self.next += 1
            self.recs.append(r)
        self.dirty = True
        return Item(self, r)

    @staticmethod
    def _xy(at):
        return at.xy if isinstance(at, Pin) else (float(at[0]), float(at[1]))

    def wire(self, *pts, color=GREEN):
        q = [self._xy(p) for p in pts]
        if not 2 <= len(q) <= 50:
            bad('a wire has 2 to 50 points')
        for a, b in zip(q, q[1:]):
            if (a[0] == b[0]) == (a[1] == b[1]):
                bad('wire %s is not orthogonal or has no length' % (q,))
        n = [i for i in range(len(q)) if 0 < i < len(q) - 1 and (q[i - 1][0] == q[i][0] == q[i + 1][0] or q[i - 1][1] == q[i][1] == q[i + 1][1])]
        if any((q[i][0] - q[i - 1][0]) * (q[i + 1][0] - q[i][0]) + (q[i][1] - q[i - 1][1]) * (q[i + 1][1] - q[i][1]) < 0 for i in n):
            bad('wire %s runs back over itself' % (q,))
        q = [p for i, p in enumerate(q) if i not in n]
        return self._add(27, [('LineWidth', 1), ('Color', bgr(color)), ('LocationCount', len(q))] +
                         [(c + str(i), v) for i, p in enumerate(q, 1) for c, v in zip('XY', p)])

    def _texted(self, kind, at, text, just, rot, font, color):
        if not text or '\n' in text or text != text.strip():
            bad('text %r' % text)
        x, y = self._xy(at)
        item = self._add(kind, [('Location.X', x), ('Location.Y', y), ('Color', bgr(color)), ('FontID', 1), ('Text', text)])
        self._style(item.rec, x, y, just, rot, font or ('Courier New', 8), color)
        return item

    def net(self, at, text, just='bl', rot=0, font=None, color=MAROON):
        return self._texted(25, at, text, just, rot, font, color)

    def stub(self, pin, text, length=30, font=None, color=MAROON):
        (x, y), (u, v) = pin.xy, DIRS[pin.dir]
        end = x + u * length, y + v * length
        self.wire(pin, end)
        return self.net(end, text, 'br' if u + v > 0 else 'bl', pin.dir % 2, font, color)

    def text(self, x, y, text, just='bl', rot=0, font=None, color=GREY):
        return self._texted(4, (x, y), text, just, rot, font, color)

    def _port(self, at, text, style, d, font, color):
        x, y = self._xy(at)
        n = self.font(*(font or ('Times New Roman', 10)))
        return self._add(17, [('Style', style), ('ShowNetName', 'T'), ('Location.X', x), ('Location.Y', y),
                              ('Orientation', d or None), ('Color', bgr(color)), ('FontID', n), ('Text', text)])

    def gnd(self, at, text='GND', dir=3, force=False, font=None, color=MAROON):
        if dir != 3 and not force:
            bad('ground symbols point down; force=True to turn this one')
        return self._port(at, text, 4, dir, font, color)

    def power(self, at, text, dir=1, font=None, color=MAROON):
        return self._port(at, text, 2, dir, font, color)

    def noerc(self, at):
        x, y = self._xy(at)
        return self._add(22, [('Location.X', x), ('Location.Y', y), ('Color', 255), ('Symbol', 'Thin Cross'), ('IsActive', 'T'), ('SuppressAll', 'T')])

    def note(self, x0, y0, x1, y1, text, font=None, color=GREY, align='l', border=False, fill=None, margin=0):
        f = Font(*(font or ('Courier New', 8)), *[''] * (3 - len(font or (0, 0))))
        coded = text.replace('~', '~~').replace('\n', '~1')
        lines = wrap(coded, f, x1 - x0 - 2 * margin, self.px())
        if len(lines) * f.size > y1 - y0 - 2 * margin + 1e-6:
            bad('note %r needs %d lines = %g units, the frame has %g' % (text[:30], len(lines), len(lines) * f.size, y1 - y0 - 2 * margin))
        wide = max(layout(t.rstrip(), f, 0, 0, px=self.px()).width for t in lines)
        if wide > x1 - x0 - 2 * margin + 1e-6:
            bad('note %r has a word wider than the frame' % text[:30])
        return self._add(28, [('Location.X', min(x0, x1)), ('Location.Y', min(y0, y1)), ('Corner.X', max(x0, x1)), ('Corner.Y', max(y0, y1)),
                              ('LineWidth', 1 if border else None), ('Color', bgr(color) if border else None), ('AreaColor', bgr(fill or '#FFFFFF')),
                              ('TextColor', bgr(color)), ('FontID', self.font(*f)), ('IsSolid', 'T' if fill else None),
                              ('ShowBorder', 'T' if border else None), ('Alignment', {'c': None, 'l': 1, 'r': 2}[align]), ('WordWrap', 'T'),
                              ('ClipToRect', 'T'), ('Text', coded), ('TextMargin', margin or None)], behind=bool(fill))

    def line(self, *pts, width=1, color=MAROON, dash=False):
        return self._add(6, [('LineWidth', width or None), ('LineStyle', 1 if dash else None), ('Color', bgr(color)), ('LocationCount', len(pts))] +
                         [(c + str(i), v) for i, p in enumerate(pts, 1) for c, v in zip('XY', p)] + [('LineStyleExt', 1 if dash else None)])

    def rect(self, x0, y0, x1, y1, width=1, color=MAROON, dash=False, fill=None):
        """A filled rectangle goes behind everything; an empty or dashed one is a closed polyline, so nothing hides under it."""
        if x0 >= x1 or y0 >= y1:
            bad('rectangle %s' % ((x0, y0, x1, y1),))
        if fill:
            r = self._add(14, [('Location.X', x0), ('Location.Y', y0), ('Corner.X', x1), ('Corner.Y', y1), ('LineWidth', width or None),
                               ('Color', bgr(fill if dash else color)), ('AreaColor', bgr(fill)), ('IsSolid', 'T')], behind=True)
            if not dash:
                return r
        return self.line((x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0), width=width, color=color, dash=dash)

    def block(self, x0, y0, x1, y1, heading, font=('Arial', 11, 'b'), color=NAVY, dash=False, fill=None, line=GREY):
        self.rect(x0, y0, x1, y1, color=line, dash=dash, fill=fill)
        return self.text(x0 + 6, y1 - 5, heading, 'tl', font=font, color=color)

    def frame(self, margin=20, zones=None, font=('Arial', 8), color=MAROON):
        w, h, m = self.w, self.h, margin
        self.rect(m, m, w - m, h - m, color=color)
        if zones:
            o = m - 12
            self.rect(o, o, w - o, h - o, color=color)
            for n, a, b, L in ((zones[0], w, h, 0), (zones[1], h, w, 1)):
                for i in range(n):
                    p, c = m + (a - 2 * m) * (i + 1) / n, m + (a - 2 * m) * (i + .5) / n
                    tag = chr(65 + n - 1 - i) if L else str(i + 1)
                    for e0, e1 in ((o, m), (b - o, b - m)):
                        if i < n - 1:
                            self.line(*[(p, e0), (p, e1)] if not L else [(e0, p), (e1, p)], color=color)
                        self.text(*((c, (e0 + e1) / 2) if not L else ((e0 + e1) / 2, c)), tag, 'mc', font=font, color=color)
        return m, m, w - m, h - m

    def title_block(self, data, w=380, h=80, margin=20, fonts=None, color=MAROON):
        """Lower right corner of the frame.  data keys: title project rev date sheet of author (missing ones stay empty)."""
        unknown = set(data) - set('title project rev date sheet of author'.split())
        if unknown:
            bad('title block has no field %s' % unknown)
        f = {'caption': ('Arial', 6), 'data': ('Arial', 10), 'title': ('Arial', 14, 'b')} | (fonts or {})
        d = {k: str(v) for k, v in data.items()}
        x1, y0 = self.w - margin, margin
        x0, y1 = x1 - w, y0 + h
        a, b = y0 + h * .3, y0 + h * .6
        c1, c2, c3 = x0 + w * .55, x0 + w * .7, x0 + w * .8
        self.rect(x0, y0, x1, y1, color=color)
        for p in ([(x0, a), (x1, a)], [(x0, b), (x1, b)], [(c3, a), (c3, b)], [(c1, y0), (c1, a)], [(c3, y0), (c3, a)]):
            self.line(*p, color=color)
        sheet = ' of '.join(d[k] for k in ('sheet', 'of') if k in d)
        for x, y, cap, key, top in ((x0, b, 'TITLE', d.get('title'), y1), (x0, a, 'PROJECT', d.get('project'), b), (c3, a, 'REV', d.get('rev'), b),
                                    (x0, y0, 'DRAWN BY', d.get('author'), a), (c1, y0, 'DATE', d.get('date'), a), (c3, y0, 'SHEET', sheet, a)):
            self.text(x + 4, top - 3, cap, 'tl', font=f['caption'], color=GREY)
            if key:
                self.text(x + 4, y + 3, key, 'bl', font=f['title' if cap == 'TITLE' else 'data'], color=color)
        return x0, y0, x1, y1

    def fix_origins(self, *others):
        """Parts whose stored origin is not where most parts with the same symbol have it (twice as many as at any other
        place; others: more loaded sheets that may vote): put it there.  Only the origin moves, not the drawing."""
        def local(p, r):
            x, y = r.tick('Location.X') - p.rec.tick('Location.X'), r.tick('Location.Y') - p.rec.tick('Location.Y')
            a, b, c, d = turn_matrix(-p.orient)
            x = -x if p.mirrored else x
            return a * x + b * y, c * x + d * y
        seen, out = collections.defaultdict(collections.Counter), {}
        for p in [p for s in (self, *others) for p in s.list]:
            for r in p.rec.kids:
                if r.kind == 2:
                    seen[p.lib, r.get('OwnerPartId'), r.get('Designator')][local(p, r)] += 1
        for p in self.list:
            for r in (q.rec for q in p.pins.values()):
                votes = seen[p.lib, r.get('OwnerPartId'), r.get('Designator')]
                (x, y), n = votes.most_common(1)[0]
                second = max([k for q, k in votes.items() if q != (x, y)], default=0)
                if (x, y) != local(p, r) and n >= max(2, 2 * second):
                    a, b, c, d = turn_matrix(p.orient)
                    x, y = a * x + b * y, c * x + d * y
                    ox, oy = r.tick('Location.X') - (-x if p.mirrored else x), r.tick('Location.Y') - y
                    out[p.name] = (ox / F - p.x, oy / F - p.y)
                    p.rec.put_tick('Location.X', ox)
                    p.rec.put_tick('Location.Y', oy)
                    p._refresh()
                break
        return out

    # ---- connections
    def netmap(self):
        return connect(self).netmap()

    def dots(self):
        """Make the junction records equal to the joints."""
        want = connect(self).joints()
        have = set()
        keep = []
        for r in self.recs:
            if r.kind == 29 and r.parent is None:
                p = (r.tick('Location.X'), r.tick('Location.Y'))
                if p not in want or p in have:
                    continue
                have.add(p)
            keep.append(r)
        self.recs = keep
        for x, y in sorted(want - have):
            self._add(29, [('Location.X', x / F), ('Location.Y', y / F), ('Color', bgr(MAROON)), ('Locked', 'T')])

    def save(self, out, check=True):
        if os.path.exists(out) and os.path.samefile(out, self.path):
            bad('%s is the source; save to another file' % out)
        if self.dirty:
            self.dots()
            low = [r for r in self.recs if r.new and re.search(rb'\|(?:Location\.|Corner\.|)[XY]\d*=-', r.body)]
            if low:
                bad('drawn outside the sheet: %s' % [Item(self, r) for r in low[:5]])
        n = int(self.sheet.get('FontIdCount'))
        for r in self.recs[2:]:
            m = re.findall(rb'FontID=(\d+)', r.body)
            if any(not 1 <= int(k) <= n for k in m):
                bad('FontID above the font table in record %s' % r.uid)
        data = serialize(self.recs)
        shutil.copyfile(self.path, out)
        write_stream(out, data)
        if read_stream(out) != data:
            bad('%s reads back differently' % out)
        rep = compare(self.path, out) if check else None
        if rep is not None and not rep.ok:
            bad('refused changes in %s:\n%s' % (out, rep))
        return rep


def load(path):
    return Sheet(path, parse(read_stream(path)))


# ---------------------------------------------------------------- connectivity (Altium's rules, one sheet)
class connect:
    """Wires join where an end of one lies on the other, or under a dot; pins, labels and ports join what they touch."""

    def __init__(self, sheet):
        self.sheet = sheet
        self.wires = [(r, r.points()) for r in sheet.top(27)]
        self.dots = [(r.tick('Location.X'), r.tick('Location.Y')) for r in sheet.top(29)]
        self.pins = [p for part in sheet.list for p in part.pins.values()]
        self.tags = [(r, r.get('Text'), (r.tick('Location.X'), r.tick('Location.Y'))) for r in sheet.top(25, 17)]
        self.row, self.col, self.skew = collections.defaultdict(list), collections.defaultdict(list), []
        for i, (r, q) in enumerate(self.wires):
            for a, b in zip(q, q[1:]):
                if a[1] == b[1]:
                    self.row[a[1]].append((min(a[0], b[0]), max(a[0], b[0]), i))
                elif a[0] == b[0]:
                    self.col[a[0]].append((min(a[1], b[1]), max(a[1], b[1]), i))
                else:
                    self.skew.append((a, b, i))
        self.up = {}
        for i, (r, q) in enumerate(self.wires):
            self.find(('w', i))
            for p in (q[0], q[-1]):
                self.join([('w', i)] + [('w', j) for j in self.on(p)])
        for p in self.dots:
            self.join([('w', j) for j in self.on(p)])
        at = collections.defaultdict(list)
        for p in self.pins:
            at[p.hot].append(('p', p.part.ref, p.number))
            self.join([('p', p.part.ref, p.number)] + [('w', j) for j in self.on(p.hot)])
        for v in at.values():
            self.join(v)
        for r, text, p in self.tags:
            self.join([('n', text)] + [('w', j) for j in self.on(p)] + at.get(p, []))
        self.pin_at = at

    def find(self, a):
        self.up.setdefault(a, a)
        while self.up[a] != a:
            self.up[a] = self.up[self.up[a]]
            a = self.up[a]
        return a

    def join(self, v):
        for a in v:
            self.up[self.find(a)] = self.find(v[0])

    def arms(self, p):
        """Directions in which wires leave p (one entry per wire, as Altium counts them), and the wires."""
        x, y = p
        d, w = [], set()
        for line, v, neg, pos in ((self.row.get(y, ()), x, 2, 0), (self.col.get(x, ()), y, 3, 1)):
            for a, b, i in line:
                if a <= v <= b:
                    w.add(i)
                    d += [k for k, far in ((neg, a), (pos, b)) if far != v]
        for a, b, i in self.skew:
            if min(a[0], b[0]) <= x <= max(a[0], b[0]) and min(a[1], b[1]) <= y <= max(a[1], b[1]) and \
                    abs((b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0])) <= F * F // 1000:
                w.add(i)
                d += [('s', a, b, k) for k, q in enumerate((a, b)) if q != p]
        return d, w

    def on(self, p):
        return self.arms(p)[1]

    def joints(self, least=3):
        """Points where three or more ends meet: wire arms, pins and ports (a plain crossing does not count)."""
        ports = collections.Counter(p for r, _, p in self.tags if r.kind == 17)
        ends = {p for _, q in self.wires for p in (q[0], q[-1])} | set(self.pin_at) | set(ports)
        return {p for p in ends if len(self.arms(p)[0]) + len(self.pin_at.get(p, ())) + ports[p] >= least and self.on(p)}

    def netmap(self):
        name = {}
        for a in list(self.up):
            if a[0] == 'n':
                name.setdefault(self.find(a), set()).add(a[1])
        return {(p.part.ref, p.number): '+'.join(sorted(name.get(self.find(('p', p.part.ref, p.number)), ()))) or None for p in self.pins}


# ---------------------------------------------------------------- proof that only the drawing changed
_PLACE = {'LOCATION.X', 'LOCATION.Y', 'LOCATION.X_FRAC', 'LOCATION.Y_FRAC'}
_LOOK = _PLACE | {'ORIENTATION', 'JUSTIFICATION', 'FONTID', 'COLOR'}
_SHEET = re.compile(r'(SIZE|FONTNAME|ROTATION|BOLD|ITALIC|UNDERLINE)\d+|FONTIDCOUNT|SHEETSTYLE|USECUSTOMSHEET|CUSTOM[XY](_FRAC)?|CUSTOM[XY]ZONES|'
                    r'CUSTOMMARGINWIDTH|WORKSPACEORIENTATION|BORDERON|REFERENCEZONESON|AREACOLOR|SNAPGRIDSIZE|VISIBLEGRIDSIZE')
_PINLOOK = {a + b for a in ('NAME_CUSTOM', 'DESIGNATOR_CUSTOM') for b in ('FONTID', 'COLOR', 'POSITION_MARGIN', 'POSITION_MARGIN_FRAC')}
SYMBOL = {4, 5, 6, 7, 8, 10, 11, 12, 13, 14}               # graphics of a symbol; p.redraw() may replace them
_PINPLACE = _PLACE | {'PINLENGTH', 'PINLENGTH_FRAC', 'PINCONGLOMERATE', 'COLOR', 'ELECTRICAL'}     # the netlist check judges the places
DRAWING = {27, 29, 25, 17, 22, 4, 28, 6, 13, 14, 7, 8, 12}


class Report:
    def __init__(self):
        self.faults, self.changes = [], collections.Counter()
        self.added, self.removed, self.moved, self.followed = collections.Counter(), collections.Counter(), 0, 0

    ok = property(lambda self: not self.faults)

    def __str__(self):
        def show(c):
            return ', '.join('%s %d' % (' '.join(map(str, k)) if isinstance(k, tuple) else k, n) for k, n in sorted(c.items(), key=str)) or 'none'
        return 'compare: %s\n  added: %s\n  removed: %s\n  parts moved: %d, with %d child records that followed exactly\n  other changed fields: %s%s' % (
            'OK' if self.ok else '%d FAULTS' % len(self.faults), show(self.added), show(self.removed), self.moved, self.followed, show(self.changes),
            ''.join('\n  FAULT ' + f for f in self.faults[:40]))


def _fields(body):
    out = {}
    for s in body[:-1].split(b'|'):
        k, e, v = s.partition(b'=')
        if e:
            out[k.decode('latin-1').upper()] = v
    return out


def compare(old_path, new_path):
    """Field by field.  Allowed: new symbol graphics and pin places (redraw), a hidden value that is now printed (show_value), new and removed sheet-level drawing, moved parts (every child must follow rigidly), the look and place
    of visible texts, sheet size and fonts.  Everything else is a fault: Text, Name, Designator, hidden flags, UniqueIDs, models."""
    A, B, rep = parse(read_stream(old_path)), parse(read_stream(new_path)), Report()
    if int(B[0].get('Weight')) != len(B) - 1:
        rep.faults.append('Weight %s, but %d records' % (B[0].get('Weight'), len(B) - 1))
    if Rec(b'', A[0].body).uid != B[0].uid or re.sub(rb'Weight=\d+', b'', A[0].body) != re.sub(rb'Weight=\d+', b'', B[0].body):
        rep.faults.append('header record changed')

    def label(r):
        top = r
        while top.parent is not None:
            top = top.parent
        d = next((k.get('Text') for k in top.kids if k.kind == 34), 'sheet level')
        return '%s: record %d %s %s' % (d, r.kind, r.get('Name') or r.get('ModelName') or r.get('Text') or '', r.uid or '')
    known = {r.uid for r in A if r.uid}
    pair, i, j, gone = {}, 1, 1, set()
    while i < len(A) or j < len(B):
        a, b = A[i] if i < len(A) else None, B[j] if j < len(B) else None
        if a is not None and a.parent is not None and id(a.parent) in gone:
            gone.add(id(a))
            i += 1
        elif b is not None and b.parent is None and b.kind in DRAWING and b.uid and b.uid not in known:
            if not re.fullmatch('[A-Z]{8}', b.uid):
                rep.faults.append('new object with UniqueID %r' % b.uid)
            rep.added[NAMES[b.kind]] += 1
            j += 1
        elif b is not None and b.parent is not None and b.parent.kind == 1 and b.kind in SYMBOL and b.uid and b.uid not in known:
            rep.added['symbol shape'] += 1
            j += 1
        elif a is not None and b is not None and a.kind == b.kind and a.uid == b.uid and (a.uid or a.kind != 29 or a.body == b.body):
            pair[id(a)] = b
            i, j = i + 1, j + 1
        elif a is not None:
            gone.add(id(a))
            block = a.kind == 1 and a.get('LibReference') == 'DOCFIELD' and not any(k.kind == 2 for k in a.kids)
            if block:
                rep.removed['titleblock'] += 1
            elif a.parent is None and a.kind in DRAWING:
                rep.removed[NAMES[a.kind]] += 1
            elif a.parent is not None and a.parent.kind == 1 and a.kind in SYMBOL:
                rep.removed['symbol shape'] += 1
            else:
                rep.faults.append('lost: ' + label(a))
            i += 1
        else:
            rep.faults.append('unexpected: ' + label(b))
            j += 1
        if len(rep.faults) > 200:
            break
    ids = collections.Counter(r.uid for r in B if r.uid)
    was = collections.Counter(r.uid for r in A if r.uid)
    rep.faults += ['UniqueID %s used %d times (was %d)' % (u, n, was[u]) for u, n in ids.items() if n > max(1, was[u])]
    nfont = int(B[1].get('FontIdCount'))
    rep.faults += ['FontID above the table: ' + label(r) for r in B[2:] if any(not 1 <= int(k) <= nfont for k in re.findall(rb'FontID=(\d+)', r.body))]
    rigid = {}
    for a in A[1:]:
        b = pair.get(id(a))
        if b is None:
            continue
        if a.parent is not None and pair.get(id(a.parent)) is not b.parent:
            rep.faults.append('changed owner: ' + label(b))
        if a.kind == 1:
            rigid[id(a)] = _motion(a, b, pair)
            rep.moved += rigid[id(a)] is not None
        top = a
        while top.parent is not None:
            top = top.parent
        motion = rigid.get(id(top)) if top is not a else None
        want = a.body
        if motion and a.kind not in (34, 41):
            want = moved(a, motion[0], motion[1], a.parent is top, *motion[2:])
        if want == b.body or _OWNER.sub(b'', want) == _OWNER.sub(b'', b.body):
            rep.followed += want != a.body
            continue
        fa, fb = _fields(a.body), _fields(b.body)
        diff = {k for k in fa.keys() | fb.keys() if fa.get(k) != fb.get(k)} - {'OWNERINDEX'}
        what = NAMES.get(a.kind, {1: 'part', 2: 'pin', 31: 'sheet', 34: 'designator', 41: 'parameter'}.get(a.kind, 'record %d' % a.kind))
        for k in diff:
            rep.changes[what, re.sub(r'\d+(?=$|_FRAC)', 'n', k)] += 1
        if a.kind == 31:
            count = int(A[1].get('FontIdCount'))
            wrong = {k for k in diff if not _SHEET.fullmatch(k) or re.fullmatch(r'(SIZE|FONTNAME|ROTATION|BOLD|ITALIC|UNDERLINE)(\d+)', k)
                     and int(re.search(r'\d+$', k)[0]) <= count}
        elif a.parent is None and a.kind == 1:
            wrong = diff - _PLACE - {'ORIENTATION', 'ISMIRRORED'}
        elif a.parent is None and a.kind in DRAWING:
            wrong = {k for k in diff if k in ('UNIQUEID', 'RECORD') or k.endswith('TEXT') and a.kind not in (4, 28)}
        elif a.kind in (34, 41):
            wrong = diff - _PLACE - {'ISMIRRORED'}
            if a.parent is top and not a.flag('IsHidden'):
                wrong -= _LOOK | {'NOTAUTOPOSITION', 'OVERRIDENOTAUTOPOSITION'}
            elif not motion:
                wrong = diff
            if a.kind == 41 and a.flag('IsHidden') and not b.flag('IsHidden') and a.get('Name') == 'Comment':
                wrong -= _LOOK | {'NOTAUTOPOSITION', 'ISHIDDEN'}      # show_value()
        else:                                             # pin or symbol graphics: exactly where the motion of the part puts it
            f = _fields(want)
            wrong = {k for k in f.keys() | fb.keys() if f.get(k) != fb.get(k)} - {'OWNERINDEX'} - (_PINLOOK | _PINPLACE if a.kind == 2 else set())
            if a.kind == 2 and (int(fa.get('PINCONGLOMERATE', 0)) ^ int(fb.get('PINCONGLOMERATE', 0))) & ~27:
                wrong.add('PINCONGLOMERATE')              # a pin was hidden or shown
        if wrong:
            due = fa if a.kind in (1, 31, 34, 41) or a.parent is None else _fields(want)
            rep.faults.append('%s: %s' % (label(b), ', '.join('%s is %s, must be %s' % (k, *((v.decode('cp1252', 'replace') if v is not None else 'absent')
                                                              for v in (fb.get(k), due.get(k)))) for k in sorted(wrong)[:4])))
    return rep


def _motion(a, b, pair):
    """The rigid motion that took part a to b, or None if it stands still: the one most of its pins and lines agree on."""
    oa, ob = int(a.get('Orientation') or 0), int(b.get('Orientation') or 0)
    ma, mb = a.flag('IsMirrored'), b.flag('IsMirrored')
    flip = ma != mb
    turn = ((oa - ob) if mb else (ob - oa)) % 4
    M = turn_matrix(turn)
    if flip:
        M = (-M[0], M[1], -M[2], M[3])
    votes = collections.Counter()
    for ga, gb in [(q, pair[id(q)]) for q in a.kids if q.kind in (2, 6, 7, 8, 12) and id(q) in pair][:60] or [(a, b)]:
        key = ('Location.X', 'Location.Y') if ga.kind not in (6, 7) else ('X1', 'Y1')
        (x, y), (u, v) = [(r.tick(key[0]), r.tick(key[1])) for r in (ga, gb)]
        votes[u - M[0] * x - M[1] * y, v - M[2] * x - M[3] * y] += 1
    t = votes.most_common(1)[0][0]
    if (turn, flip, t) == (0, False, (0, 0)):
        return None
    return M, t, turn, flip, ob, oa, (a.tick('Location.X'), a.tick('Location.Y'))
