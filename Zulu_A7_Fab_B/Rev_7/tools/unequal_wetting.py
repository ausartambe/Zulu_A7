"""unequal_wetting.py: how unequally solder wets the two ends of each two-pad part, measured on the plotted Gerbers; and the strict
Gerber reader that check_export.py uses too.

    python -B tools/unequal_wetting.py [folder of the plots]     # default: Altium's output folder. Exit 1 if the gate refuses

Molten solder wets all copper inside the mask opening of a pad: the pad, and every track, filled laser via and pour that enters the
opening. The end with more of it pulls harder, and a small part can stand up on it (tombstoning). measure() renders the copper inside
both openings at 2.5 um and gives the difference of the two ends in pad areas. From CUT on a part must be named in the assembly notes;
problem() refuses unless exactly the parts of ACCEPTED reach it.

THE READER, read_gerber(), takes RS-274X as Altium writes it: millimetres, 4:4, absolute, leading zeros omitted. Every statement is
either read or refused with a message: a statement that is skipped without a word is copper that is missing from every measurement.
Words and extended blocks (%...%) are read apart, because Altium selects an aperture right after '%LPD*%'. READ-ONLY."""
import math
import os
import re
import sys

import numpy as np

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

CUT = 0.20              # pad areas: a two-pad part from here on is named in the assembly notes
LIST_FROM = 0.15        # printed by the command line
ACCEPTED = ("C164",)    # 10 pF, the high-frequency pole of the VCC3V3 loop at U8: if it lifts, the output voltage stays right
PIXEL = 0.0025          # mm

TOKEN = re.compile(r"\s*(?:%([^%]*)%|([^*%]+)\*)")   # an extended block, or one word command
WORD = re.compile(r"(?:G0?([123]))?(?:X([+-]?\d+))?(?:Y([+-]?\d+))?(?:I([+-]?\d+))?(?:J([+-]?\d+))?(?:D0?([123]))?")
HARMLESS = {"G71", "G74", "G90"}   # millimetres, single quadrant arcs (refused at the arc itself), absolute


# ---- reader --------------------------------------------------------------------------------------------------------------
class Shape:
    """One object of a plot, in plot order: kind 'draw' | 'flash' | 'region', dark or clear, its aperture (type, values) or None, and pts:
    the centre line of a draw, the centre of a flash, the contour of a region (holes: inner contours; the reader makes none, a board
    does). box = x0, y0, x1, y1 of its image."""
    __slots__ = ("kind", "dark", "aperture", "pts", "holes", "box")

    def __init__(self, kind, dark, aperture, pts, holes=()):
        self.kind, self.dark, self.aperture, self.pts, self.holes = kind, dark, aperture, pts, holes
        hx, hy = half_size(aperture) if aperture else (0.0, 0.0)
        cx, cy = macro_centre(aperture) if aperture else (0.0, 0.0)
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        self.box = (min(xs) + cx - hx, min(ys) + cy - hy, max(xs) + cx + hx, max(ys) + cy + hy)


class Plot:
    """shapes in plot order, comments (without 'G04'), attributes (Gerber X2 blocks), apertures {code: (type, values)}, name."""

    def __init__(self, name):
        self.name, self.shapes, self.comments, self.attributes, self.apertures = name, [], [], [], {}
        self.polarity_words = 0   # %LPD% and %LPC% blocks

    def of(self, kind):
        return [s for s in self.shapes if s.kind == kind]


def macro_primitives(lines):
    """An aperture macro with literal values (Altium writes one macro per aperture) as [(dark, outline or circle)]:
    ('c', diameter, x, y) and ('p', [points]), turned as the macro says."""
    out = []
    for text in lines:
        v = text.split(",")
        if v[0] == "0" or v[0].startswith("0 "):
            continue   # a comment line of the macro
        try:
            f = [float(t) for t in v]
        except ValueError:
            raise ValueError("aperture macro with variables: %r" % text)

        def turned(points, degrees):
            c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
            return [(x * c - y * s, x * s + y * c) for x, y in points]
        if f[0] == 1 and len(f) in (5, 6):
            x, y = turned([(f[3], f[4])], f[5] if len(f) > 5 else 0.0)[0]
            out.append((f[1] == 1, ("c", f[2], x, y)))
        elif f[0] == 21 and len(f) == 7:
            w, h, x, y = f[2] / 2, f[3] / 2, f[4], f[5]
            out.append((f[1] == 1, ("p", turned([(x - w, y - h), (x + w, y - h), (x + w, y + h), (x - w, y + h)], f[6]))))
        elif f[0] == 4 and len(f) == 6 + 2 * int(f[2]):
            n = int(f[2]) + 1
            out.append((f[1] == 1, ("p", turned([(f[3 + 2 * i], f[4 + 2 * i]) for i in range(n)], f[-1]))))
        else:
            raise ValueError("aperture macro primitive not read: %r" % text)
    if not out:
        raise ValueError("aperture macro without a primitive")
    return out


def _macro_box(values):
    b = [(q[2] - q[1] / 2, q[3] - q[1] / 2, q[2] + q[1] / 2, q[3] + q[1] / 2) if q[0] == "c" else
         (min(p[0] for p in q[1]), min(p[1] for p in q[1]), max(p[0] for p in q[1]), max(p[1] for p in q[1]))
         for dark, q in values if dark]
    if not b:
        raise ValueError("aperture macro without a dark primitive")
    return min(q[0] for q in b), min(q[1] for q in b), max(q[2] for q in b), max(q[3] for q in b)


def half_size(aperture):
    kind, v = aperture
    if kind == "M":
        b = _macro_box(v)
        return (b[2] - b[0]) / 2, (b[3] - b[1]) / 2
    return (v[0] / 2, v[0] / 2) if kind == "C" else (v[0] / 2, v[1] / 2)


def macro_centre(aperture):
    if aperture[0] != "M":
        return 0.0, 0.0
    b = _macro_box(aperture[1])
    return (b[0] + b[2]) / 2, (b[1] + b[3]) / 2


def arc_points(a, b, i, j, clockwise):
    """Points of an arc from a to b round a + (i, j), chords at most 1 um off; a full circle if a = b (multi-quadrant mode)."""
    cx, cy = a[0] + i, a[1] + j
    r = math.hypot(i, j)
    if r < 1e-6 or abs(math.hypot(b[0] - cx, b[1] - cy) - r) > 0.005:
        raise ValueError("arc from %s to %s round (%.4f, %.4f) does not close" % (a, b, cx, cy))
    t0, t1 = math.atan2(a[1] - cy, a[0] - cx), math.atan2(b[1] - cy, b[0] - cx)
    turn = (t0 - t1 if clockwise else t1 - t0) % (2 * math.pi)
    if a == b:
        turn = 2 * math.pi
    n = max(2, int(math.ceil(turn / (2 * math.acos(max(0.0, 1 - 0.001 / r))))) if r > 0.001 else 8)
    s = -1 if clockwise else 1
    return [(cx + r * math.cos(t0 + s * turn * k / n), cy + r * math.sin(t0 + s * turn * k / n)) for k in range(1, n)] + [b]


def read_gerber(source, name=None):
    """A Plot from a path or from bytes. ValueError names the file and the first statement that is not understood."""
    if isinstance(source, (bytes, bytearray)):
        data, name = bytes(source), name or "Gerber"
    else:
        name = name or os.path.basename(source)
        with open(source, "rb") as handle:
            data = handle.read()
    try:
        return _read(data.decode("ascii"), name)
    except ValueError as exc:   # UnicodeDecodeError is one
        raise ValueError("%s: %s" % (name, exc if not isinstance(exc, UnicodeDecodeError) else "not plain ASCII")) from None


def _read(text, name):
    plot, macros = Plot(name), {}
    dark, code, region, mode, multi = True, None, None, 1, False
    x = y = 0.0
    fs = mo = None
    ended, at = False, 0
    text = text.rstrip()
    while at < len(text):
        m = TOKEN.match(text, at)
        if not m:
            raise ValueError("text that is no Gerber statement: %r" % text[at:at + 40])
        at = m.end()
        if ended:
            raise ValueError("a statement after M02: %r" % m.group(0).strip()[:40])
        if m.group(1) is not None:                         # ---- extended block
            part = [c.replace("\r", "").replace("\n", "").strip() for c in m.group(1).split("*")]
            if part.pop() or not part:
                raise ValueError("extended block without its '*': %r" % m.group(1)[:40])
            head = part[0]
            if head.startswith("AM"):
                if head[2:] in macros:
                    raise ValueError("aperture macro %s defined twice" % head[2:])
                macros[head[2:]] = macro_primitives(part[1:])
                continue
            for c in part:                                  # Altium writes one command per block; more are allowed
                a = re.fullmatch(r"ADD(\d+)([A-Za-z_.$][\w.$]*)(?:,([\d.X]+))?", c)
                if a:
                    number, kind, v = int(a.group(1)), a.group(2), [float(t) for t in (a.group(3) or "").split("X") if t]
                    if number in plot.apertures:
                        raise ValueError("aperture D%d defined twice" % number)
                    if kind in ("C", "R", "O"):
                        if len(v) != (1 if kind == "C" else 2):
                            raise ValueError("aperture not read (a hole in it?): %r" % c)
                        plot.apertures[number] = (kind, v)
                    elif kind in macros and not v:
                        plot.apertures[number] = ("M", macros[kind])
                    else:
                        raise ValueError("aperture not read: %r" % c)
                elif c in ("LPD", "LPC"):
                    dark, plot.polarity_words = c == "LPD", plot.polarity_words + 1
                elif c.startswith("FS"):
                    fs = c
                elif c.startswith("MO"):
                    mo = c
                elif re.match(r"T[FAOD]", c):
                    plot.attributes.append(c)
                else:
                    raise ValueError("extended command not read: %r" % c[:40])
            continue
        word = m.group(2).replace("\r", "").replace("\n", "").strip()   # ---- word command
        if word.startswith("G04"):
            plot.comments.append(word[3:].strip())
            continue
        if word in HARMLESS:
            multi = multi and word != "G74"
            continue
        if word == "G75":
            multi = True
            continue
        if word == "M02":
            if region is not None:
                raise ValueError("M02 inside a region")
            ended = True
            continue
        if word == "G36":
            if region is not None:
                raise ValueError("G36 inside a region")
            region = [(x, y)]
            continue
        if word == "G37":
            if region is None:
                raise ValueError("G37 without G36")
            if len(region) > 1:
                plot.shapes.append(Shape("region", dark, None, region))
            region = None
            continue
        select = re.fullmatch(r"(?:G54)?D(\d+)", word)
        if select and int(select.group(1)) >= 10:
            code = int(select.group(1))
            if code not in plot.apertures:
                raise ValueError("aperture D%d is not defined" % code)
            continue
        c = WORD.fullmatch(word)
        if not c or not word:
            raise ValueError("statement not read: %r" % word[:60])
        if c.group(1):
            mode = int(c.group(1))
        if not any(c.group(k) for k in range(2, 7)):
            continue                                        # G01, G02 or G03 alone
        if c.group(6) is None:
            raise ValueError("coordinates without an operation (D01, D02, D03): %r" % word)
        if fs != "FSLAX44Y44" or mo != "MOMM":
            raise ValueError("format %s, unit %s: this reader needs FSLAX44Y44 and MOMM" % (fs, mo))
        new = (int(c.group(2)) / 1e4 if c.group(2) else x, int(c.group(3)) / 1e4 if c.group(3) else y)
        op = int(c.group(6))
        if (c.group(4) or c.group(5)) and (op != 1 or mode == 1):
            raise ValueError("I or J outside an arc: %r" % word)
        if op == 1 and mode != 1:
            if not multi:
                raise ValueError("arc without G75: %r" % word)
            path = arc_points((x, y), new, int(c.group(4) or 0) / 1e4, int(c.group(5) or 0) / 1e4, mode == 2)
        else:
            path = [new]
        if region is not None:
            if op == 3:
                raise ValueError("flash inside a region: %r" % word)
            if op == 1:
                region += path
            else:                                           # D02 closes the contour and starts the next one
                if len(region) > 1:
                    plot.shapes.append(Shape("region", dark, None, region))
                region = [new]
        elif op != 2:
            if code is None:
                raise ValueError("draw or flash before an aperture is selected: %r" % word)
            aperture = plot.apertures[code]
            if op == 1:
                if aperture[0] not in ("C", "R") or aperture[0] == "R" and len(path) > 1:
                    raise ValueError("draw with aperture D%d %r is not read" % (code, aperture[0]))
                plot.shapes.append(Shape("draw", dark, aperture, [(x, y)] + path))
            else:
                plot.shapes.append(Shape("flash", dark, aperture, [new]))
        x, y = new
    if not ended:
        raise ValueError("no M02 at the end: the file is cut off")
    return plot


# ---- picture -------------------------------------------------------------------------------------------------------------
def fill(rings, xs, ys):
    """Even-odd inside test of closed rings at the pixel centres xs (columns) and ys (rows), both ascending."""
    count = np.zeros((len(ys), len(xs) + 1), np.int32)
    for ring in rings:
        a = np.asarray(ring, float)
        b = np.roll(a, -1, axis=0)
        r0 = np.searchsorted(ys, np.minimum(a[:, 1], b[:, 1]), "left")
        n = np.searchsorted(ys, np.maximum(a[:, 1], b[:, 1]), "left") - r0
        k = np.repeat(np.arange(len(a)), n)
        row = np.arange(len(k)) - np.repeat(np.cumsum(n) - n, n) + r0[k]
        x = a[k, 0] + (b[k, 0] - a[k, 0]) * (ys[row] - a[k, 1]) / (b[k, 1] - a[k, 1])
        np.add.at(count, (row, np.searchsorted(xs, x, "left")), 1)
    return np.cumsum(count, axis=1)[:, :len(xs)] % 2 == 1


def _line(a, b, r, X, Y):
    dx, dy = b[0] - a[0], b[1] - a[1]
    size = dx * dx + dy * dy
    t = np.clip(((X - a[0]) * dx + (Y - a[1]) * dy) / size, 0, 1) if size else 0.0
    return (X - a[0] - t * dx) ** 2 + (Y - a[1] - t * dy) ** 2 <= r * r


def image(shape, xs, ys):
    """The dark or clear image of one Shape at the pixel centres (its polarity is not applied)."""
    if shape.kind == "region":
        return fill([shape.pts, *shape.holes], xs, ys)
    X, Y = xs[None, :], ys[:, None]
    kind, v = shape.aperture
    if shape.kind == "draw":
        out = np.zeros((len(ys), len(xs)), bool)
        for a, b in zip(shape.pts, shape.pts[1:]):
            if kind == "C":
                out |= _line(a, b, v[0] / 2, X, Y)
            else:   # a rectangle moved along a straight line: the hull of its two end places
                w, h = v[0] / 2, v[1] / 2
                p = [(q[0] + sx * w, q[1] + sy * h) for q in (a, b) for sx in (-1, 1) for sy in (-1, 1)]
                out |= fill([_hull(p)], xs, ys)
        return out
    cx, cy = shape.pts[0]
    if kind == "C":
        return (X - cx) ** 2 + (Y - cy) ** 2 <= (v[0] / 2) ** 2
    if kind == "R":
        return (abs(X - cx) <= v[0] / 2) & (abs(Y - cy) <= v[1] / 2)
    if kind == "O":
        r = min(v) / 2
        return _line((cx - v[0] / 2 + r, cy - v[1] / 2 + r), (cx + v[0] / 2 - r, cy + v[1] / 2 - r), r, X, Y)
    out = np.zeros((len(ys), len(xs)), bool)
    for dark, q in v:
        one = (X - cx - q[2]) ** 2 + (Y - cy - q[3]) ** 2 <= (q[1] / 2) ** 2 if q[0] == "c" else \
            fill([[(cx + px, cy + py) for px, py in q[1]]], xs, ys)
        out = out | one if dark else out & ~one
    return out


def _hull(points):
    p = sorted(set(points))

    def half(seq):
        h = []
        for q in seq:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (q[1] - h[-2][1]) <= (h[-1][1] - h[-2][1]) * (q[0] - h[-2][0]):
                h.pop()
            h.append(q)
        return h[:-1]
    return half(p) + half(p[::-1])


def render(shapes, box, pixel=PIXEL):
    """(picture, xs, ys): the shapes painted in their order over box (x0, y0, x1, y1); picture[row, column], row 0 at y0."""
    nx, ny = (int(round((box[k + 2] - box[k]) / pixel)) for k in (0, 1))
    xs, ys = box[0] + (np.arange(nx) + 0.5) * pixel, box[1] + (np.arange(ny) + 0.5) * pixel
    out = np.zeros((ny, nx), bool)
    for s in shapes:
        c0, c1 = np.searchsorted(xs, (s.box[0] - pixel, s.box[2] + pixel))
        r0, r1 = np.searchsorted(ys, (s.box[1] - pixel, s.box[3] + pixel))
        if c0 < c1 and r0 < r1:
            one = image(s, xs[c0:c1], ys[r0:r1])
            if s.dark:
                out[r0:r1, c0:c1] |= one
            else:
                out[r0:r1, c0:c1] &= ~one
    return out, xs, ys


# ---- wetting -------------------------------------------------------------------------------------------------------------
def two_pad_parts(board):
    """{ref: (side, [pad, pad])} of the parts with exactly two pads, both without a hole and on the same side."""
    parts = {}
    for p in board["pads"]:
        if p["ref"]:
            parts.setdefault(p["ref"], []).append(p)
    return {r: (v[0]["layer"], sorted(v, key=lambda p: p["pad"])) for r, v in parts.items()
            if len(v) == 2 and all(p["hole"] == 0 and p["layer"] in ("Top", "Bottom") for p in v) and v[0]["layer"] == v[1]["layer"]}


def wetting(gtl, gbl, gts, gbs, board):
    """{ref: (side, wetted copper of pad 1, of pad 2)} in pad areas, for every two-pad part. The plots are paths or bytes, board is the
    result of fab_facts.read_board() or a PcbDoc path. ValueError if a pad has not exactly one mask flash at its centre (old plots)."""
    if isinstance(board, str):
        import fab_facts
        board = fab_facts.read_board(board)
    out = {}
    for side, cu, mk in (("Top", gtl, gts), ("Bottom", gbl, gbs)):
        copper, mask = read_gerber(cu, "%s copper" % side), read_gerber(mk, "%s mask" % side)
        if len(mask.of("flash")) != len(mask.shapes):
            raise ValueError("%s mask: %d objects are no flashes" % (side, len(mask.shapes) - len(mask.of("flash"))))
        boxes = np.array([s.box for s in copper.shapes])
        centre = np.array([s.pts[0] for s in mask.shapes])
        for ref, (where, pads) in two_pad_parts(board).items():
            if where != side:
                continue
            ends = []
            for p in pads:
                at = np.nonzero(np.max(np.abs(centre - (p["x"], p["y"])), axis=1) < 0.005)[0]
                if len(at) != 1:
                    raise ValueError("%s-%s: %d mask openings at its centre on the %s mask, expected 1: the plots are not of this board"
                                     % (ref, p["pad"], len(at), side))
                if p["shape"] != 2 or min(p["sx"], p["sy"]) <= 0:
                    raise ValueError("%s-%s: the pad is no rectangle; its area is not known here" % (ref, p["pad"]))
                opening = mask.shapes[at[0]]
                b = opening.box
                near = np.nonzero((boxes[:, 0] < b[2]) & (boxes[:, 2] > b[0]) & (boxes[:, 1] < b[3]) & (boxes[:, 3] > b[1]))[0]
                picture, xs, ys = render([copper.shapes[k] for k in near], b)
                wet = picture & image(opening, xs, ys)
                ends.append(float(wet.mean()) * (b[2] - b[0]) * (b[3] - b[1]) / (p["sx"] * p["sy"]))
            if min(ends) < 0.9:
                raise ValueError("%s: its pads carry only %.2f and %.2f pad areas of copper: the plots are not of this board"
                                 % (ref, *ends))
            out[ref] = (side, *ends)
    return out


def measure(gtl, gbl, gts, gbs, board):
    """{ref: (difference of the two ends in pad areas, side)} of every two-pad part; see wetting()."""
    return {ref: (abs(a - b), side) for ref, (side, a, b) in wetting(gtl, gbl, gts, gbs, board).items()}


def unequal(measured, cut=CUT):
    """The parts from cut on, the most unequal one first."""
    return [r for _, r in sorted(((-d, r) for r, (d, _) in measured.items() if d >= cut))]


def problem(measured):
    """None if exactly the parts of ACCEPTED reach CUT, else the refusal text."""
    got = unequal(measured)
    if set(got) == set(ACCEPTED):
        return None
    return "two-pad parts whose ends differ by %.2f pad areas or more: %s; accepted: %s. Move a via or a track, or judge the part " \
        "and change ACCEPTED in unequal_wetting.py and the assembly notes" \
        % (CUT, ", ".join("%s %.2f" % (r, measured[r][0]) for r in got) or "none", ", ".join(ACCEPTED))


def main(argv):
    import release_constants as RC
    if len(argv) > 1 or argv and not os.path.isdir(argv[0]):
        print(__doc__.split("\n\n")[1])
        return 2
    folder = argv[0] if argv else RC.OUTPUTS
    try:
        RC.check_board()
        import fab_facts
        plots = [os.path.join(folder, "%s.%s" % (RC.BASE, e)) for e in ("GTL", "GBL", "GTS", "GBS")]
        missing = [os.path.basename(p) for p in plots if not os.path.isfile(p)]
        if missing:
            raise ValueError("no plot %s: export the Gerbers first" % ", ".join(missing))
        ends = wetting(*plots, fab_facts.read_board(RC.PCB))
    except ValueError as exc:
        print("FAIL %s" % exc)
        return 1
    got = {ref: (abs(a - b), side) for ref, (side, a, b) in ends.items()}
    for ref in unequal(got, LIST_FROM):
        print("     %-5s %-6s %.3f pad areas between its ends (pad 1 %.2f, pad 2 %.2f)" % (ref, got[ref][1], got[ref][0], *ends[ref][1:]))
    bad = problem(got)
    print("FAIL %s" % bad if bad else "ok   %d two-pad parts measured; from %.2f pad areas on: %s" % (len(got), CUT, ", ".join(unequal(got))))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
