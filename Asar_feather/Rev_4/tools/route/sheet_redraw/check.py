"""Check redrawn sheets against the originals: same netlist, sound connections, clean drawing.

    python -B check.py <folder with the redrawn sheets> <folder with the originals> [--notes] [--max 40]
    python -B check.py --baseline <folder> [out.txt]       nets, pins and the parts of each sheet, as text (diff two of them)

The first folder may hold only the sheets that were redrawn (same file names); the others are taken from the originals for the
project netlist and are not judged.  A HARD line is a failure, a note is information (--notes lists every note, otherwise only
their number).  The owner's drawing rules are HARD too: a ground symbol not pointing down, two ground symbols on one wire
net, a text not in Arial.  Exit code 1 when anything is HARD.  Amount = the smallest shift, in sheet units, that would clear the overlap.
From Python:  check(folder, baseline) -> Result with .hard and .notes, lists of (sheet, rule, text);  netlist({name: Sheet}).
"""
import collections
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import F, GRID, Item, compare, connect, face, load  # noqa: E402
from render import drawing  # noqa: E402

SLACK = .5                                                # overlaps up to this are only notes (half a line width)
WORD = {'ref': 'designator', 'value': 'value', 'name': 'pin name', 'number': 'pin number', 'net': 'net label', 'port': 'port name',
        'note': 'note', 'text': 'text', 'border': 'border text'}


def netlist(sheets):
    """({name: pins}, {pins of each unnamed net}) of the whole project: labels and ports of one name are one net on all sheets."""
    up, pins = {}, set()

    def find(a):
        up.setdefault(a, a)
        while up[a] != a:
            up[a] = up[up[a]]
            a = up[a]
        return a
    for n, s in sheets.items():
        c = connect(s)
        for a in list(c.up):
            r = c.find(a)
            up[find((n,) + a if a[0] == 'w' else a)] = find((n,) + r if r[0] == 'w' else r)
            if a[0] == 'p':
                pins.add(a)
    names, member = collections.defaultdict(set), collections.defaultdict(set)
    for a in list(up):
        if a[0] == 'n':
            names[find(a)].add(a[1])
        elif a in pins:
            member[find(a)].add(a[1:])
    named = {'+'.join(sorted(names[r])): frozenset(m) for r, m in member.items() if r in names}
    return named, {frozenset(m) for r, m in member.items() if r not in names}


def spell(pins, most=8):
    v = sorted('%s.%s' % p for p in pins)
    return ' '.join(v[:most]) + (' and %d more' % (len(v) - most) if len(v) > most else '')


def shift(a, b):
    """Smallest move that separates two boxes; negative or zero: they do not overlap."""
    return min(a[2] - b[0], b[2] - a[0], a[3] - b[1], b[3] - a[1])


def box2(p, q):
    return min(p[0], q[0]), min(p[1], q[1]), max(p[0], q[0]), max(p[1], q[1])


def pieces(pts):
    """Strokes as boxes; slanted ones are cut into short pieces."""
    for p, q in zip(pts, pts[1:]):
        if p[0] == q[0] or p[1] == q[1]:
            yield box2(p, q)
        else:
            n = int(max(abs(q[0] - p[0]), abs(q[1] - p[1])) / 1.5) + 1
            for i in range(n):
                yield box2(*[(p[0] + (q[0] - p[0]) * j / n, p[1] + (q[1] - p[1]) * j / n) for j in (i, i + 1)])


def outline(m):
    if m.shape == 'oval':
        (x0, y0), (x1, y1) = m.pts
        xm, ym, u, v = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) * .354, (y1 - y0) * .354
        return [(x1, ym), (xm + u, ym + v), (xm, y1), (xm - u, ym + v), (x0, ym), (xm - u, ym - v), (xm, y0), (xm + u, ym - v), (x1, ym)]
    return m.pts + m.pts[:1] if m.shape == 'area' else m.pts


class Grid:
    """Boxes by place, so that every object meets only its neighbours."""

    def __init__(self, step=50):
        self.step, self.cell = step, collections.defaultdict(list)

    def _cells(self, b):
        n = self.step
        return [(i, j) for i in range(int(b[0] // n), int(b[2] // n) + 1) for j in range(int(b[1] // n), int(b[3] // n) + 1)]

    def add(self, b, what):
        entry = b, what
        for c in self._cells(b):
            self.cell[c].append(entry)

    def near(self, b):
        seen = set()
        for c in self._cells(b):
            for q in self.cell.get(c, ()):
                if id(q) not in seen:
                    seen.add(id(q))
                    yield q


def frame_of(s, marks):
    """(inner frame, title block) from the long lines near the sheet edge and the lines in the lower right corner; None if absent."""
    flat = [box2(p, q) for m in marks if m.shape in ('line', 'area') and m.role in ('line', 'rect', 'border', 'poly') or m.part and m.part.lib == 'DOCFIELD' and m.shape != 'text'
            for o in [outline(m)] for p, q in zip(o, o[1:])]
    for a, b in ((0, 1), (1, 0)):                         # join lines that continue one another
        line = collections.defaultdict(list)
        for q in flat:
            if q[a] == q[a + 2]:
                line[round(q[a], 2)].append((q[b], q[b + 2]))
        for k, v in line.items():
            v.sort()
            lo, hi = v[0]
            for p, q in v[1:] + [(1e9, 1e9)]:
                if p > hi + .1:
                    flat.append((k, lo, k, hi) if a == 0 else (lo, k, hi, k))
                    lo, hi = p, q
                hi = max(hi, q)
    v = [b[0] for b in flat if b[0] == b[2] and b[3] - b[1] > .6 * s.h]
    x0, x1 = max((x for x in v if x < .1 * s.w), default=None), min((x for x in v if x > .9 * s.w), default=None)
    if x0 is None or x1 is None:
        return None, None
    h = [b[1] for b in flat if b[1] == b[3] and b[0] <= x0 + .1 and b[2] >= x1 - .1]
    side = x0, max((y for y in h if y < .1 * s.h), default=None), x1, min((y for y in h if y > .9 * s.h), default=None)
    if None in side:
        return None, None
    left = [b for b in flat if b[0] == b[2] and abs(b[1] - side[1]) < .1 and side[0] + 1 < b[0] < side[2] - 1 and 20 < b[3] - b[1] < .3 * s.h
            and any(abs(t[1] - b[3]) < .1 and t[0] - .1 <= b[0] and t[2] >= side[2] - .1 for t in flat if t[1] == t[3])]
    t = min(left, key=lambda b: (-b[3], b[0]), default=None)
    return side, (t[0], side[1], side[2], t[3]) if t else None


class Result:
    def __init__(self):
        self.hard, self.notes, self.info = [], [], []

    ok = property(lambda self: not self.hard)

    def text(self, notes=False, most=40):
        out = list(self.info)
        for title, v, cap in (('HARD', self.hard, most), ('note', self.notes, most if notes else 0)):
            by = collections.defaultdict(list)
            for sheet, rule, what in v:
                by[sheet, rule].append(what)
            for (sheet, rule), w in by.items():
                out.append('%s  %s  %s: %d' % (title, sheet, rule, len(w)))
                out += ['        ' + x for x in w[:cap]] + (['        ... %d more' % (len(w) - cap)] if len(w) > cap > 0 else [])
        return '\n'.join(out + ['RESULT: %s, %d hard, %d notes' % ('PASS' if self.ok else 'FAIL', len(self.hard), len(self.notes))])


def judge(name, s, res):
    def hard(rule, text, *a):
        res.hard.append((name, rule, text % a if a else text))

    def note(rule, text, *a):
        res.notes.append((name, rule, text % a if a else text))

    def at(p):
        return '(%g, %g)' % (round(p[0] / F, 3), round(p[1] / F, 3))
    c, extra = connect(s), []
    wires, dots, joints = [q for _, q in c.wires], set(c.dots), c.joints()
    ports = {p for r, _, p in c.tags if r.kind == 17}
    labels = [(t, p) for r, t, p in c.tags if r.kind == 25]

    # ---- records
    if int(s.head.get('Weight')) != len(s.recs) - 1:
        hard('Weight', 'header says %s records, the file has %d', s.head.get('Weight'), len(s.recs) - 1)
    for r in s.recs:
        if re.search(rb'\x00+\|', r.body) and b'PinUniqueId' not in r.body:
            hard('field behind a NUL', 'record %d %s', r.kind, r.uid)
    n = int(s.sheet.get('FontIdCount') or 0)
    for r in s.recs[2:]:
        for m in {int(r.get(k)) for k in ('FontID', 'Name_CustomFontID', 'Designator_CustomFontID') if b'FontID=' in r.body and r.get(k)}:
            if not 1 <= m <= n:
                hard('FontID outside the font table', 'FontID %d (table 1-%d) in record %d %s %r', m, n, r.kind, r.uid, r.get('Text') or r.get('Name'))
    if any(h[0] == name and h[1].startswith('FontID') for h in res.hard):
        return                                            # nothing can be laid out

    marks = drawing(s, extra)
    for t in sorted(set(extra)):
        note('not drawn by the renderer', t.replace('%', '%%'))

    # ---- connections
    for r, text, p in c.tags:
        if not c.on(p) and p not in c.pin_at:
            hard('label or port on nothing', '%s %r at %s', 'port' if r.kind == 17 else 'label', text, at(p))
    for r in s.top(22):
        p = r.tick('Location.X'), r.tick('Location.Y')
        if p not in c.pin_at and not c.on(p):
            hard('No-ERC on nothing', 'at %s', at(p))
    for i, q in enumerate(wires):
        tagged = [t for t, p in labels if i in c.on(p)]
        loose = [p for p in (q[0], q[-1]) if len(c.on(p)) < 2 and p not in c.pin_at and p not in ports and p not in {p for _, p in labels}]
        for p in loose:
            if not tagged or len(loose) == 2:
                hard('dangling wire end', 'at %s, wire %s to %s', at(p), at(q[0]), at(q[-1]))
            else:
                note('open wire end that carries a label', 'at %s, label %s', at(p), tagged[0])
    for p in sorted(joints - dots):
        hard('joint without a dot', 'at %s', at(p))
    for p in sorted(dots - joints):
        hard('dot without a joint', 'at %s', at(p))
    if len(c.dots) != len(dots):
        note('dot drawn twice', '%d', len(c.dots) - len(dots))
    for p in sorted(joints):
        if len(set(c.arms(p)[0])) == 4:
            note('four-way joint (two T joints read better)', 'at %s', at(p))
    for a, b, i in c.skew:
        hard('wire not orthogonal', '%s to %s', at(a), at(b))
    for table, axis in ((c.row, 0), (c.col, 1)):
        for k, line in table.items():
            line = sorted(line)
            for (a0, a1, i), (b0, b1, j) in ((u, v) for m, u in enumerate(line) for v in line[m + 1:]):
                if min(a1, b1) > max(a0, b0):
                    p, q = [(v, k) if axis == 0 else (k, v) for v in (max(a0, b0), min(a1, b1))]
                    hard('wire drawn over a wire', '%s to %s', at(p), at(q))

    # ---- grid
    g, off = GRID * F, collections.defaultdict(list)
    for p in c.pins:
        if p.hot[0] % g or p.hot[1] % g:
            off[p.part.name].append(p)
    told = set()
    loose_x, loose_y = {p.hot[0] for v in off.values() for p in v}, {p.hot[1] for v in off.values() for p in v}

    def grid(rule, p, what):
        if (p[0] % g or p[1] % g) and (rule, p) not in told:
            told.add((rule, p))
            forced = (not p[0] % g or p[0] in loose_x) and (not p[1] % g or p[1] in loose_y)
            (note if forced else hard)(rule + (' (forced by an off-grid pin)' if forced else ''), '%s at %s', what, at(p))
    for part, v in off.items():
        note('off-grid pins', '%s: %d pins, first %s at %s', part, len(v), v[0].number, at(v[0].hot))
    for q in wires:
        for p in q:
            grid('wire off the grid', p, 'corner')
    for r, text, p in c.tags:
        grid('label or port off the grid', p, repr(text))

    # ---- wires over parts, pins and port symbols
    segs = [(i, a, b) for i, q in enumerate(wires) for a, b in zip(q, q[1:])]
    shapes = [r for r in marks if r.role == 'body' and r.shape != 'text']
    solid = []                                            # closed outlines: text or wire inside them is a fault
    for m in shapes:
        if m.shape in ('area', 'oval') or m.shape == 'line' and len(m.pts) > 3 and m.pts[0] == m.pts[-1]:
            solid.append((m.where(), m.part))
    for p in s.list:
        b = p.body
        if p.lib == 'DOCFIELD' or b[2] - b[0] < 3 or b[3] - b[1] < 3:
            continue
        for i, a, e in segs:
            w = box2((a[0] / F, a[1] / F), (e[0] / F, e[1] / F))
            d = shift(w, b)
            if d > 1:
                hard('wire through a part', '%s, wire %s to %s, %.1f deep', p.name, at(a), at(e), d)
        for q in s.list:
            if p.uid < q.uid and q.lib != 'DOCFIELD' and min(q.body[2] - q.body[0], q.body[3] - q.body[1]) >= 3 and shift(b, q.body) > SLACK:
                hard('part over a part', '%s and %s by %.1f', p.name, q.name, shift(b, q.body))

    def runs_over(a, e, p, q):
        """Common points of an upright wire and an upright stroke p-q, except p itself."""
        w, v = box2(a, e), box2(p, q)
        t = max(w[0], v[0]), max(w[1], v[1]), min(w[2], v[2]), min(w[3], v[3])
        return t[0] <= t[2] and t[1] <= t[3] and t != (p[0], p[1], p[0], p[1])
    for p in c.pins:
        if not p.hidden and p.hot != p.base:
            for i, a, e in segs:
                if runs_over(a, e, p.hot, p.base):
                    hard('wire over a pin', '%s.%s, wire %s to %s', p.part.name, p.number, at(a), at(e))
    for m in marks:
        if m.role == 'port' and m.shape == 'line':
            x, y = m.rec.tick('Location.X'), m.rec.tick('Location.Y')
            p, q = sorted(((round(u * F), round(v * F)) for u, v in m.pts), key=lambda t: t != (x, y))
            for i, a, e in segs:
                if runs_over(a, e, p, q) if p == (x, y) else shift(box2(a, e), box2(p, q)) >= 0:
                    hard('wire over a port symbol', '%s at %s, wire %s to %s', m.rec.get('Text'), at((x, y)), at(a), at(e))

    for m in marks:                                       # bodies of U3 and U4 are loose sheet lines, so only a hint
        if m.role in ('line', 'rect') and m.shape in ('line', 'area'):
            o = [(round(x * F), round(y * F)) for x, y in outline(m)]
            hit = [(a, e) for i, a, e in segs for p, q in zip(o, o[1:]) if shift(box2(a, e), box2(p, q)) >= 0]
            if hit:
                note('wire touches a drawn line', 'line at (%.0f, %.0f), %d wires, first %s to %s', *m.where()[:2], len(hit), at(hit[0][0]), at(hit[0][1]))

    # ---- texts
    def say(m):
        w = m.where()
        own = '' if m.part is None or m.role == 'ref' else ' of ' + m.part.name
        return '%s %r%s at (%.0f, %.0f)' % (WORD.get(m.role, m.role), m.text[:40], own, w[0], w[1])
    texts, strokes, seen = [m for m in marks if m.shape == 'text' and m.role != 'cut'], Grid(), Grid()
    for m in marks:
        if m.role == 'cut':
            hard('text cut off in its frame', '%r', m.text.strip()[:60])
        elif m.shape != 'text' and m.role not in ('autodot', 'dot'):
            for b in pieces(outline(m)):
                strokes.add(b, m)
    noted, kinds = set(), {'wire': 'text over a wire', 'body': 'text over a part', 'pin': 'text over a pin', 'port': 'text over a port symbol', 'erc': 'text over a No-ERC cross'}
    for m in texts:
        ink, worst = m.box.ink, {}
        for b, o in strokes.near(ink):
            d = shift(ink, b)
            if d <= 0 or m.rec is o.rec and m.role in ('note', 'port'):
                continue
            own = m.part is not None and m.part is o.part
            if own and o.role == 'body' and m.role in ('name', 'text'):
                continue                                  # the symbol itself is drawn that way
            if d > worst.get(id(o), (0,))[0]:
                worst[id(o)] = d, o, own and o.role == 'pin' and m.role in ('number', 'name')
        done = set()
        for d, o, symbol in sorted(worst.values(), key=lambda v: -v[0]):
            key = o.role, id(o.part or o.rec)
            if key in done or (id(m.rec), key) in noted:
                continue
            done.add(key)
            if m.role == 'note':
                noted.add((id(m.rec), key))               # one line of a note speaks for the others
            w = o.where()
            what = '%s, %.1f over %s%s at (%.0f, %.0f)' % (say(m), d, 'line' if o.role in ('line', 'rect', 'border') else o.role, ' of ' + o.part.name if o.part else '', w[0], w[1])
            if symbol:
                note('pin text over its own pin symbol (pin_text(number_gap=...))', what.replace('%', '%%'))
            else:
                (hard if d > SLACK else note)(kinds.get(o.role, 'text over a line'), what.replace('%', '%%'))
        for b, p in solid:
            if p is not m.part and p.ref != getattr(m.part, 'ref', None) and p.lib != 'DOCFIELD' and b[0] < ink[0] and b[1] < ink[1] and ink[2] < b[2] and ink[3] < b[3]:
                hard('text inside a part', '%s in %s', say(m), p.name)
        for b, o in seen.near(ink):
            d = shift(ink, b)
            if d > 0 and not (m.role == o.role == 'note' and m.rec is o.rec):
                same = m.role == o.role == 'name' and m.part is o.part
                (hard if d > SLACK and not same else note)('pin names of one part over each other' if same else 'text over text', '%s, %.1f over %s', say(m), d, say(o))
        seen.add(ink, m)

    # ---- frame and title block
    frame, block = frame_of(s, marks)
    if frame is None:
        hard('no frame', 'no border lines near the edge of the sheet')
        frame = 0, 0, s.w, s.h
    if block is None:
        hard('no title block', 'nothing drawn in the lower right corner of the frame')
    done = set()
    for m in marks:
        if m.rec is None or id(m.part.rec if m.part else m.rec) in done or m.part and m.part.lib == 'DOCFIELD':
            continue
        b = m.box.ink if m.box else m.where()
        out = max(frame[0] - b[0], frame[1] - b[1], b[2] - frame[2], b[3] - frame[3])
        zone = m.role in ('line', 'rect', 'border') or m.role == 'text' and len(m.text) < 3
        inside = min(b[2], block[2]) - max(b[0], block[0]) > .01 and min(b[3], block[3]) - max(b[1], block[1]) > .01 if block else False
        what = say(m) if m.shape == 'text' else '%s at (%.0f, %.0f)' % ((m.role + ' of ' + m.part.name) if m.part else m.role, b[0], b[1])
        if out > .01 and not zone:
            hard('outside the frame', '%s by %.1f', what, out)
            done.add(id(m.part.rec if m.part else m.rec))
        elif inside and m.role not in ('line', 'rect', 'border', 'text', 'poly'):
            hard('in the title block', '%s', what)
            done.add(id(m.part.rec if m.part else m.rec))

    # ---- drafting habits; the owner's rules (ground symbols point down, one per bus, Arial only) are HARD
    for r in s.top(17):
        if r.get('Style') == '4' and (r.get('Orientation') or '0') != '3':
            hard('ground symbol not pointing down', '%s at (%g, %g)', r.get('Text'), r.num('Location.X'), r.num('Location.Y'))
    island = {}                                           # wires joined by wires, dots or a common pin, not by names

    def top(a):
        island.setdefault(a, a)
        while island[a] != a:
            island[a] = island[island[a]]
            a = island[a]
        return a
    for i, q in enumerate(wires):
        for e in (q[0], q[-1]):
            for j in c.on(e):
                island[top(i)] = top(j)
    for e in list(dots) + list(c.pin_at):
        v = sorted(c.on(e))
        for j in v[1:]:
            island[top(v[0])] = top(j)
    grounds = collections.defaultdict(list)
    for r, text, p in c.tags:
        if r.kind == 17 and r.get('Style') == '4':
            on = c.on(p)
            grounds[('w', top(min(on))) if on else ('p', p), text].append(p)
    for (k, text), v in grounds.items():
        if len(v) > 1:
            hard('redundant ground symbol (one per bus)', '%d %s symbols on one wire net: %s', len(v), text, ', '.join(at(p) for p in sorted(v)[:4]))
    for m in marks:
        if m.shape == 'text' and m.role != 'cut' and m.box.font.name != 'Arial' and not (m.part and m.part.lib == 'DOCFIELD'):
            hard('not Arial', '%s in %s %d', say(m), m.box.font.name, m.box.font.size)
    for p in s.list:                                      # a pinless title gate (U3A, U1D ...) may carry its texts anywhere
        if p.lib == 'DOCFIELD' or not p.pins:
            continue
        b = p.box
        for t in p.texts:
            k = t.box().ink
            gap = max(b[0] - k[2], k[0] - b[2], b[1] - k[3], k[1] - b[3], 0)
            if gap > 200:
                note('part text far from its part (left behind?)', '%s %r of %s, %.0f from the part', t.name or 'designator', t.printed[:30], p.name, gap)
    many = collections.defaultdict(list)
    for r, text, p in c.tags:
        for i in list(c.on(p))[:1]:
            many[c.find(('w', i)), text, r.kind].append(p)
    group = collections.defaultdict(set)
    for (r, text, kind), v in many.items():
        # the joined name makes all wires of one net a group: look only at wires that really touch
        for a, p in enumerate(v):
            for q in v[a + 1:]:
                if c.on(p) & c.on(q):
                    group[text, kind].add((p, q))
    for (text, kind), v in group.items():
        note('same %s twice on one wire' % ('port' if kind == 17 else 'label'), '%s at %s', text, ', '.join('%s and %s' % (at(p), at(q)) for p, q in sorted(v)[:3]))

    # ---- how small it prints
    if texts:
        def points(m, page):
            fc = face(m.box.font.name, m.box.font.style)
            return m.box.font.size / (fc.asc + fc.desc) * s.scale(page)
        m = min(texts, key=lambda m: points(m, 'letter'))
        small = collections.Counter('%s %d%s = %.1f pt' % (*m.box.font, points(m, 'letter')) for m in texts)
        res.info.append('%s  %g x %g, %d parts, %d wires, %d dots; smallest text %s: %s %d prints at %.1f pt on Letter, %.1f pt on A4' % (
            name, s.w, s.h, len(s.list), len(wires), len(dots), repr(m.text[:20]), m.box.font.name, m.box.font.size, points(m, 'letter'), points(m, 'a4')))
        res.info.append('        text sizes on Letter: ' + ', '.join('%s (%d)' % k for k in small.most_common()))


def check(folder, baseline):
    def sheets(d):
        return {os.path.basename(p): p for p in sorted(glob.glob(os.path.join(d, '*.SchDoc')))}
    res, new, old = Result(), sheets(folder), sheets(baseline)
    if not new or not old or set(new) - set(old):
        res.hard.append(('project', 'sheets', 'no sheets, or unknown ones: %s' % (sorted(set(new) - set(old)) or [folder, baseline])))
        return res
    was = {n: load(p) for n, p in old.items()}
    now = {n: load(new[n]) if n in new else was[n] for n in old}
    (an, au), (bn, bu) = netlist(was), netlist(now)
    count = [(len(n) + len(u), sum(map(len, n.values())) + sum(map(len, u))) for n, u in ((an, au), (bn, bu))]
    res.info.append('netlist: %d nets, %d pins (originals %d nets, %d pins); %d nets without a name (originals %d); sheets redrawn: %s' % (
        *count[1], *count[0], len(bu), len(au), ' '.join(os.path.splitext(n)[0] for n in new)))

    def net(text):
        res.hard.append(('project', 'netlist changed', text))
    for n in sorted(an.keys() | bn.keys()):
        a, b = an.get(n, frozenset()), bn.get(n, frozenset())
        if a != b:
            net('%s: %s%s' % (n, 'lost ' + spell(a - b) + '  ' if a - b else '', 'gained ' + spell(b - a) if b - a else ''))
    for u in sorted(au - bu, key=sorted):
        net('unnamed net is gone or changed: ' + spell(u))
    for u in sorted(bu - au, key=sorted):
        net('new unnamed net: ' + spell(u))
    for n in new:
        rep = compare(old[n], new[n])
        res.hard += [(n, 'record comparison', f) for f in rep.faults]

        def quiet(s):
            c = connect(s)
            return {(p.part.ref, p.number) for r in s.top(22) for i in [c.on((r.tick('Location.X'), r.tick('Location.Y')))] for p in c.pins
                    if p.hot == (r.tick('Location.X'), r.tick('Location.Y')) or i & c.on(p.hot)}
        a, b = quiet(was[n]), quiet(now[n])
        res.hard += [(n, 'No-ERC mark lost', '%s.%s' % p) for p in sorted(a - b)]
        res.notes += [(n, 'No-ERC mark added', '%s.%s' % p) for p in sorted(b - a)]
        judge(n, now[n], res)
    return res


def footprint(p):
    """Current PCB model of a part (record 45 with ModelType=PCBLIB, IsCurrent=T), else the first PCB model, else ''."""
    v = [r for k in p.rec.kids if k.kind == 44 for r in k.kids if r.kind == 45 and r.get('ModelType') == 'PCBLIB']
    best = next((r for r in v if r.flag('IsCurrent')), v[0] if v else None)
    return best.get('ModelName') if best is not None else ''


def baseline(folder):
    """Text of the project as it stands: counts, every net with its pins, every part of every sheet.  Two runs on folders
    that hold the same circuit give the same text, so `diff` of two baselines is a netlist and parts comparison."""
    paths = {os.path.basename(p): p for p in sorted(glob.glob(os.path.join(folder, '*.SchDoc')))}
    sheets = {n: load(p) for n, p in paths.items()}
    named, unnamed = netlist(sheets)
    pins = sum(map(len, named.values())) + sum(map(len, unnamed))
    single = [m for m in unnamed if len(m) == 1]
    out = ['netlist: %d nets, %d pins; %d named, %d unnamed (%d of them single pins: open pins)' % (
        len(named) + len(unnamed), pins, len(named), len(unnamed), len(single))]
    refs = {}
    for n, s in sheets.items():
        for p in s.list:
            refs.setdefault(p.ref, set()).add(n)
    out.append('designators: %d (on more than one sheet: %s)' % (len(refs), ' '.join('%s %s' % (r, '+'.join(sorted(v))) for r, v in sorted(refs.items()) if len(v) > 1) or 'none'))
    out.append('')
    out.append('== parts per sheet: name | library ref | value (Comment) | footprint | pins (number=net, - = unnamed net)')
    for n, s in sheets.items():
        c = connect(s)
        local = c.netmap()
        out.append('-- %s: %d part records, %d designators, %d pins' % (n, len(s.list), len({p.ref for p in s.list}), sum(len(p.pins) for p in s.list)))
        for p in sorted(s.list, key=lambda p: (re.sub(r'\d+', lambda m: m[0].zfill(6), p.name), p.uid)):
            com = next((r.get('Text') for r in p.rec.kids if r.kind == 41 and r.get('Name') == 'Comment'), '')
            pin = ' '.join('%s=%s' % (k, local[p.ref, k] or '-') for k in sorted(p.pins, key=lambda k: re.sub(r'\d+', lambda m: m[0].zfill(6), k)))
            out.append('   %s | %s | %s | %s | %s' % (p.name, p.lib, com, footprint(p), pin or 'no pins'))
    out.append('')
    out.append('== named nets (name: pins)')
    for k in sorted(named):
        out.append('%s: %s' % (k, ' '.join(sorted('%s.%s' % q for q in named[k]))))
    out.append('')
    out.append('== unnamed nets of two or more pins')
    for m in sorted((sorted('%s.%s' % q for q in m) for m in unnamed if len(m) > 1)):
        out.append(' '.join(m))
    out.append('')
    out.append('== open pins (single-pin unnamed nets)')
    out.append(' '.join(sorted('%s.%s' % next(iter(m)) for m in single)))
    return '\n'.join(out) + '\n'


def main():
    if '--baseline' in sys.argv:
        a = [x for x in sys.argv[1:] if not x.startswith('--')]
        if len(a) not in (1, 2):
            print(__doc__)
            return 2
        text = baseline(a[0])
        if len(a) == 2:
            with open(a[1], 'w', newline='\n') as fh:
                fh.write(text)
            print(text.split('\n', 1)[0])
        else:
            print(text, end='')
        return 0
    a = [x for x in sys.argv[1:] if not x.startswith('--') and not x.isdigit()]
    if len(a) != 2:
        print(__doc__)
        return 2
    res = check(*a)
    print(res.text('--notes' in sys.argv, int(sys.argv[sys.argv.index('--max') + 1]) if '--max' in sys.argv else 40))
    return 0 if res.ok else 1


if __name__ == '__main__':
    sys.exit(main())
