"""check_export.py: is Altium's output folder a complete, fresh and correct export of the released board? Run it first after every export.

    python -B tools/check_export.py [folder]     # default: the project's output folder

Prints one line per check, PASS or FAIL, and exits 1 on any FAIL. READ-ONLY. The expected values stand in release_constants.py and in
the PcbDoc; none is typed here. The checks:
    board      the PcbDoc is the pinned one (without that nothing else is looked at)
    files      the 22 CAM files, and nothing else that a fab could take for one of them (split -Plated / -NonPlated drills, GKO, GM1, ...)
    order      board saved, then design rule check, then Gerbers, then drills; the DRC is of this board, complete and without a finding
    header     format, unit, origin, layer order 1 to 6, polarity, one export (SameCoordinates) for all 13 plots, M02 at the end
    layers     the .REP: each plot holds its own layer and what belongs on it, nothing else
    outline    one closed rectangle of the board's size
    openings   mask and paste: flashes only, one for every pad of the board that has an opening, at its place and with its size
    fiducials  copper dot, mask opening, no paste
    copper     planes positive with clear antipads, pours plotted, distance to the board edge, and each copper plot compared with the
               copper of the PcbDoc as a picture: nothing missing, nothing extra (a plotted keep-out area, a pour not repoured)
    drills     tools, sizes, counts and every single hole against the PcbDoc; the two slots; .LDP and .DRR
The Gerber reader is in unequal_wetting.py. It refuses a statement it does not know; so do the readers here."""
import collections
import datetime
import math
import os
import re
import struct
import sys

import numpy as np

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.join(HERE, "route", "expert"), HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import release_constants as RC   # noqa: E402
import unequal_wetting as W      # noqa: E402

# extension: Altium's name of the plotted layer, and what may be added to it (the .REP file)
PLOTTED = {"GTL": ("Top Layer", {"Multi-Layer"}), "G1": ("L2-GND", {"Multi-Layer"}), "G2": ("L3-SIG", {"Multi-Layer"}),
           "G3": ("L4-SIG", {"Multi-Layer"}), "G4": ("L5-VCC3V3", {"Multi-Layer"}), "GBL": ("Bottom Layer", {"Multi-Layer"}),
           "GTS": ("Top Solder", {"Top Layer", "Multi-Layer"}), "GBS": ("Bottom Solder", {"Bottom Layer", "Multi-Layer"}),
           "GTP": ("Top Paste", {"Top Layer", "Multi-Layer"}), "GBP": ("Bottom Paste", {"Bottom Layer", "Multi-Layer"}),
           "GTO": ("Top Overlay", set()), "GBO": ("Bottom Overlay", set()), "GM": ("Profile", set())}
PLANES = ("G1", "G4")
SIDE_OF = {"GTL": "Top", "GTS": "Top", "GTP": "Top", "GBL": "Bottom", "GBS": "Bottom", "GBP": "Bottom"}
FULL_NAME = {"Top": "Top Layer", "Bottom": "Bottom Layer"}
PASTE_LAYER = {35: "Top", 36: "Bottom"}   # Altium's layer numbers in the PcbDoc
COPPER_LAYER = {1: "Top", 4: "L2-GND", 2: "L3-SIG", 3: "L4-SIG", 5: "L5-VCC3V3", 32: "Bottom"}
KEEPOUT = 2                               # byte 2 of a track, arc or fill record

# rules the design rule check must have run on the whole board, as its report names them
DRC_RULES = (
    ("clearance", r"Clearance Constraint \(Gap=[\d.]+mm\) \(All\),\(All\)"),
    ("short circuit", r"Short-Circuit Constraint \(Allowed=No\) \(All\),\(All\)"),
    ("unrouted net", r"Un-Routed Net Constraint \( \(All\) \)"),
    ("modified polygon", r"Modified Polygon \(Allow modified: No\), \(Allow shelved: No\)"),
    ("width", r"Width Constraint .*\(All\)$"), ("annular ring", r"Minimum Annular Ring "),
    ("hole to hole", r"Hole To Hole Clearance .*\(All\),\(All\)"), ("mask sliver", r"Minimum Solder Mask Sliver .*\(All\),\(All\)"),
    ("component clearance", r"Component Clearance Constraint .*\(All\),\(All\)"))

# besides the CAM files Altium may leave these; everything else that looks like a plot or a drill file is refused
BESIDE = re.compile(r"Status Report\.Txt|Design Rule Check - .*\.(drc|html)|%s(\.(REP|EXTREP|RUL|apr|NET)|-macro\.APR_LIB)" % RC.BASE, re.I)
CAM_LIKE = re.compile(r"plated|\.(G[A-Z0-9]{1,3}|GBRX?|ART|PHO|TX[T0-9]+|DR[LRI]|NC|XLN|LDP|EXC|TAP)$", re.I)

PLACE, SIZE = 0.001, 0.003        # mm: a flash or hole against its pad; the sizes, which Altium rounds twice
PIXEL = 0.005                     # mm: the pictures of the copper. A difference 3 pixels wide and long counts; on two released exports
                                  # none is even 2 pixels wide
CELL, STRIP = 0.1, 10.0           # mm: grid of the reported places, width of one picture


# ---- files of the export -------------------------------------------------------------------------------------------------
def read_text(folder, name):
    with open(os.path.join(folder, name), "rb") as handle:
        data = handle.read()
    try:
        return data.decode("ascii")
    except UnicodeDecodeError:
        raise ValueError("%s is not plain ASCII" % name) from None


def read_excellon(text, name):
    """dict(tools {T: size}, hits [(tool, x, y)], slots [(tool, x1, y1, x2, y2)], comments) of an Altium drill file: metric, 4:4, leading
    zeros kept, plated. ValueError at the first line that is not understood: a hole must not be lost without a word."""
    lines = [s.strip() for s in text.replace("\r\n", "\n").rstrip("\n").split("\n")]
    out = dict(tools={}, hits=[], slots=[], comments=[])
    if not lines or lines[0] != "M48" or lines[-1] != "M30" or lines.count("%") != 1:
        raise ValueError("%s: no complete drill file (M48, one %%, M30 at the end)" % name)
    top = lines[1:lines.index("%")]
    for s in top:
        m = re.fullmatch(r"T(\d+)F00S00C([\d.]+)", s)
        if m:
            tool = "T%02d" % int(m.group(1))
            if tool in out["tools"]:
                raise ValueError("%s: tool %s defined twice" % (name, tool))
            out["tools"][tool] = float(m.group(2))
        elif s.startswith(";"):
            out["comments"].append(s[1:])
        elif s != "METRIC,LZ":
            raise ValueError("%s: header line not read: %r" % (name, s[:40]))
    for want in ("FILE_FORMAT=4:4", "TYPE=PLATED"):
        if [c for c in out["comments"] if c.startswith(want.split("=")[0])] != [want]:
            raise ValueError("%s: its header must say %s, once" % (name, want))
    if top.count("METRIC,LZ") != 1:
        raise ValueError("%s: its header must say METRIC,LZ, once" % name)

    def mm(digits):   # leading zeros kept, trailing ones dropped: 4 + 4 digits when filled up
        if len(digits.lstrip("+-")) > 8:
            raise ValueError("%s: coordinate with more than 4:4 digits: %s" % (name, digits))
        sign = -1 if digits[0] == "-" else 1
        return sign * int(digits.lstrip("+-").ljust(8, "0")) / 1e4
    tool, x, y = None, None, None
    for s in lines[lines.index("%") + 1:-1]:
        if s in ("G90", "G05"):
            continue
        m = re.fullmatch(r"T(\d+)", s)
        if m:
            tool = "T%02d" % int(m.group(1))
            if tool not in out["tools"]:
                raise ValueError("%s: tool %s is not in the header" % (name, tool))
            continue
        m = re.fullmatch(r"(?=[XY])(?:X([+-]?\d+))?(?:Y([+-]?\d+))?(G85(?=[XY])(?:X([+-]?\d+))?(?:Y([+-]?\d+))?)?", s)
        if not m or tool is None:
            raise ValueError("%s: line not read: %r" % (name, s[:40]))
        x, y = mm(m.group(1)) if m.group(1) else x, mm(m.group(2)) if m.group(2) else y
        if x is None or y is None:
            raise ValueError("%s: the first hole lacks a coordinate: %r" % (name, s))
        if m.group(3):
            x2, y2 = mm(m.group(4)) if m.group(4) else x, mm(m.group(5)) if m.group(5) else y
            out["slots"].append((tool, x, y, x2, y2))
            x, y = x2, y2
        else:
            out["hits"].append((tool, x, y))
    return out


def read_drr(text, name):
    """dict(files {suffix: {T: (size, count, shape, plated)}}, through, grand, micro) of the drill report; its three totals."""
    out, now, totals = dict(files={}, micro=None), [], []
    for s in (q.strip() for q in text.replace("\r\n", "\n").split("\n")):
        if not s or set(s) == {"-"} or s.startswith(("NCDrill File Report For:", "Tool ", "Total Processing Time")):
            continue
        row = re.fullmatch(r"T(\d+)\s+([\d.]+)mm \([\d.]+mil\)\s+(Round|Slot)\s+(\d+)\s+(\w+)\s+[\d.]+mm \([\d.]+inch\)", s)
        if re.match(r"(Layer Pair|MicroVia) : ", s):
            now = []
        elif re.match(r"ASCII (Round|Slot)Holes File : ", s):
            now.append(s.split(" : ")[1].split("-", 1)[-1])
            out["files"][now[-1]] = {}
        elif row and now:
            at = [f for f in now if f.startswith("SlotHoles") == (row.group(3) == "Slot")]
            if len(at) != 1:
                raise ValueError("%s: a %s tool without its file: %r" % (name, row.group(3), s[:60]))
            out["files"][at[0]]["T%02d" % int(row.group(1))] = (float(row.group(2)), int(row.group(4)), row.group(3), row.group(5))
        elif re.fullmatch(r"Totals\s+\d+", s):
            totals.append(int(s.split()[1]))
        elif re.fullmatch(r"MicroVia Totals\s+\d+", s):
            out["micro"] = int(s.split()[2])
        else:
            raise ValueError("%s: line not read: %r" % (name, s[:60]))
    out["totals"] = totals
    return out


def read_rep(text, name):
    """{plot file: (layer generated, [layers added])} of the Gerber report."""
    out = {}
    for part in re.split(r"(?m)^Generating : ", text.replace("\r\n", "\n"))[1:]:
        layer = part.split("\n", 1)[0].strip()
        plot = re.search(r"(?m)^\s*File : (.+?)\s*$", part)
        if not plot or plot.group(1) in out:
            raise ValueError("%s: no file, or the same one twice, for %s" % (name, layer))
        out[plot.group(1)] = (layer, re.findall(r"(?m)^\s*Adding Layer\s*: (.+?)\s*$", part))
    return out


# ---- the board, for the comparison -----------------------------------------------------------------------------------------
def _turned(points, x, y, degrees):
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return [(x + u * c - v * s, y + u * s + v * c) for u, v in points]


class Board:
    """What the plots must show, read from the PcbDoc: pads, vias, copper {layer: [Shape]}, windows of paste, keep-out fills."""

    def __init__(self, pcb):
        import fab_facts as ff
        import fiducial_check
        import olefile
        import regions
        ole = olefile.OleFileIO(pcb)
        self.ox, self.oy = fiducial_check.org(ole)
        at = lambda x, y: (x - self.ox, y - self.oy)   # noqa: E731
        self.pads = list(fiducial_check.pads(ole))
        for p in self.pads:
            p["x"], p["y"] = at(p["x"], p["y"])
            p["name"] = "%s-%s" % (p["ref"], p["name"]) if p["ref"] else p["name"]
            p["rot"] = struct.unpack_from("<d", p["raw"], 52)[0]
            if p["rot"] % 90:
                raise ValueError("%s is turned by %s degrees; only right angles are compared here" % (p["name"], p["rot"]))
        data = ff.read_board(pcb)
        self.vias = [dict(v, x=v["x"] - self.ox, y=v["y"] - self.oy) for v in data["vias"]]
        areas = regions.load(pcb)[0]
        self.areas = {n: [a for a in areas if a["layer"] == FULL_NAME.get(n, n) and a["stream"] == "ShapeBasedRegions6" and not a["keepout"]
                          and a["kind"] == "0"] for n in RC.LAYERS}   # kind 0 = copper; 1 = a cutout of a pour
        self.copper = {n: [W.Shape("region", True, None, a["pts"], a["holes"]) for a in v] for n, v in self.areas.items()}
        self.windows, self.keepout = [], []
        for b in ff.simple_records(ole.openstream("Fills6/Data").read(), 6):
            x1, y1, x2, y2 = (v * ff.U for v in struct.unpack_from("<4i", b, 13))
            if struct.unpack_from("<d", b, 29)[0] % 180:
                raise ValueError("a turned fill on layer %d is not compared here" % b[0])
            box = at(x1, y1) + at(x2, y2)
            if b[0] in COPPER_LAYER and b[2] == KEEPOUT:
                self.keepout.append((COPPER_LAYER[b[0]], box))
            elif b[0] in COPPER_LAYER:
                self.copper[COPPER_LAYER[b[0]]].append(W.Shape("region", True, None, _corners(box)))
            elif b[0] in PASTE_LAYER:
                self.windows.append((PASTE_LAYER[b[0]], box))
        if [b for b in ff.simple_records(ole.openstream("Arcs6/Data").read(), 1) if b[0] in COPPER_LAYER and b[2] != KEEPOUT]:
            raise ValueError("an arc on a copper layer: the comparison with the board does not read arcs yet")
        for b in ff.simple_records(ole.openstream("Tracks6/Data").read(), 4):
            if b[0] in COPPER_LAYER and b[2] != KEEPOUT:
                x1, y1, x2, y2, w = (v * ff.U for v in struct.unpack_from("<5i", b, 13))
                self.copper[COPPER_LAYER[b[0]]].append(W.Shape("draw", True, ("C", [w]), [at(x1, y1), at(x2, y2)]))
        for v in self.vias:
            for n in RC.LAYERS[RC.LAYERS.index(v["span"][0]):RC.LAYERS.index(v["span"][1]) + 1]:
                self.copper[n].append(W.Shape("flash", True, ("C", [v["size"]]), [(v["x"], v["y"])]))
        for p in self.pads:
            for n in RC.LAYERS if p["layer"] == "Multi" else [p["layer"]] if p["layer"] in ("Top", "Bottom") else []:
                self.copper[n].append(pad_shape(p, n))
        ole.close()


def _corners(b):
    return [(b[0], b[1]), (b[2], b[1]), (b[2], b[3]), (b[0], b[3])]


def pad_size(p, layer):
    """(x size, y size, shape) of a pad on Top, an inner layer or Bottom, before it is turned. Shape 1 round or oblong, 2 rectangle, 3 octagon,
    9 rounded rectangle."""
    r = p["raw"]
    where = 0 if layer == "Top" or p["layer"] != "Multi" else 2 if layer == "Bottom" else 1
    sx, sy = (v * 2.54e-6 for v in struct.unpack_from("<2i", r, 21 + 8 * where))
    shape = r[49 + where]
    if len(p["tail"]) >= 596 and p["tail"][532 + (0 if where == 0 else 31 if where == 2 else 1)] == 9:
        shape = 9
    return sx, sy, shape


def pad_shape(p, layer):
    """The copper of a pad on a layer as a Shape."""
    sx, sy, shape = pad_size(p, layer)
    c, u, v = (p["x"], p["y"]), sx / 2, sy / 2
    if shape == 1:
        r = min(u, v)
        return W.Shape("draw", True, ("C", [2 * r]), _turned([(r - u, r - v), (u - r, v - r)], *c, p["rot"]))
    if shape == 2:
        ring = _corners((-u, -v, u, v))
    elif shape in (3, 9):
        k = min(u, v) / 2 if shape == 3 else min(u, v) * p["tail"][564] / 100.0   # cut corner; corner radius in percent
        ring = []
        for a, (px, py) in zip((180, 270, 0, 90), ((k - u, k - v), (u - k, k - v), (u - k, v - k), (k - u, v - k))):
            for t in (0, 90) if shape == 3 else range(0, 91, 5):
                ring.append((px + k * math.cos(math.radians(a + t)), py + k * math.sin(math.radians(a + t))))
    else:
        raise ValueError("%s has shape %d, which is not compared here" % (p["name"], shape))
    return W.Shape("region", True, None, _turned(ring, *c, p["rot"]))


def pair_up(want, got, reach):
    """Match two lists of (x, y, ...) one to one by place. -> [(want, got)], the wants left over, the gots left over."""
    grid = collections.defaultdict(list)
    for g in got:
        grid[int(round(g[0] * 100)), int(round(g[1] * 100))].append(g)
    pairs, lost = [], []
    for w in want:
        i, j = int(round(w[0] * 100)), int(round(w[1] * 100))
        near = [(max(abs(g[0] - w[0]), abs(g[1] - w[1])), k, n) for k in ((a, b) for a in (i - 1, i, i + 1) for b in (j - 1, j, j + 1))
                for n, g in enumerate(grid.get(k, ()))]
        d, k, n = min(near, default=(9, None, None))
        if d <= reach:
            pairs.append((w, grid[k].pop(n)))
        else:
            lost.append(w)
    return pairs, lost, [g for v in grid.values() for g in v]


def places(items, n=3):
    """The first few of a list of (x, y, name...) as text."""
    return ", ".join("%s%.3f / %.3f" % ("%s at " % e[2] if len(e) > 2 and isinstance(e[2], str) else "", e[0], e[1]) for e in items[:n]) \
        + (" and %d more" % (len(items) - n) if len(items) > n else "")


def differences(plot, want, box):
    """Where two pictures of a layer differ: [(area mm2, x, y, 'missing' | 'extra', x size, y size)], the largest first; places and sizes on
    a grid of CELL. A difference that is nowhere 3 pixels wide in both directions does not count. Drawn in upright strips to save memory."""
    x0, y0, x1, y1 = box
    n = int(math.ceil((x1 - x0) / STRIP))
    per = int(round(CELL / PIXEL))
    size = [int(math.ceil((v - u) / CELL)) + 1 for u, v in ((y0, y1), (x0, x1))]
    core, area = np.zeros([2] + size, np.int64), np.zeros([2] + size, np.int64)
    for k in range(n):
        left, right = x0 + k * STRIP, min(x0 + (k + 1) * STRIP, x1)
        strip = (left - PIXEL, y0 - PIXEL, right + PIXEL, y1 + PIXEL)   # one pixel more all round, for the test of 3 x 3 pixels
        a, b = (W.render(v, strip, PIXEL)[0] for v in (plot, want))
        for m, d in enumerate((b & ~a, a & ~b)):
            inner = d[1:-1, 1:-1].copy()
            for i in (0, 1, 2):
                for j in (0, 1, 2):
                    inner &= d[i:d.shape[0] - 2 + i, j:d.shape[1] - 2 + j]
            for out, picture in ((core, inner), (area, d[1:-1, 1:-1])):
                r, c = np.nonzero(picture)
                np.add.at(out[m], (r // per, c // per + k * int(round(STRIP / CELL))), 1)
    spots = []
    for m, text in enumerate(("missing", "extra")):
        left = set(zip(*(v.tolist() for v in np.nonzero(core[m]))))
        while left:                                                    # one group of touching cells after the other
            todo = [left.pop()]
            spot = list(todo)
            while todo:
                r, c = todo.pop()
                for q in ((r + i, c + j) for i in (-1, 0, 1) for j in (-1, 0, 1)):
                    if q in left:
                        left.remove(q)
                        todo.append(q)
                        spot.append(q)
            r, c = np.array(spot).T
            spots.append((float(area[m][r, c].sum()) * PIXEL ** 2, x0 + (c.min() + c.max() + 1) * CELL / 2, y0 + (r.min() + r.max() + 1) * CELL / 2,
                          text, (np.ptp(c) + 1) * CELL, (np.ptp(r) + 1) * CELL))
    return sorted(spots, reverse=True)


# ---- checks --------------------------------------------------------------------------------------------------------------
class Table:
    """Collects and prints the lines PASS / FAIL."""

    def __init__(self, show=print):
        self.rows, self.show = [], show

    def add(self, good, topic, text):
        self.rows.append((bool(good), topic, text))
        self.show("%-5s %-10s %s" % ("PASS" if good else "FAIL", topic, text))

    def run(self, topic, call, *args):
        """Run one check; a refusal inside it is a FAIL line, and the next check still runs."""
        try:
            return call(self, *args)
        except (ValueError, OSError) as exc:
            self.add(False, topic, exc.strerror + ": " + os.path.basename(exc.filename or "") if isinstance(exc, OSError) and exc.strerror
                     else str(exc))
        except Exception as exc:   # a file so wrong that the check itself stumbles
            self.add(False, topic, "the check could not read the export (%s: %s)" % (type(exc).__name__, exc))
        return None


def check_files(t, folder, want):
    there = {n for n in os.listdir(folder) if os.path.isfile(os.path.join(folder, n))}
    lost = [n for n in want.CAM_FILES if n not in there]
    empty = [n for n in want.CAM_FILES if n in there and not os.path.getsize(os.path.join(folder, n))]
    rest = sorted(there - set(want.CAM_FILES))
    odd = [n for n in rest if not BESIDE.fullmatch(n) and CAM_LIKE.search(n)]
    t.add(not lost, "files", "the %d CAM files are there" % len(want.CAM_FILES) if not lost else "missing: %s" % ", ".join(lost))
    if empty:
        t.add(False, "files", "empty: %s" % ", ".join(empty))
    split = [n for n in odd if "plated" in n.lower()]
    t.add(not odd, "files", "no other plot or drill file (%d other files beside, not packed)" % len(rest) if not odd else
          "not of this release, delete and export again: %s%s" % (", ".join(odd), "; the drill files are split into plated and non-plated: "
                                                                 "clear that box in the NC Drill Setup" if split else ""))
    return not lost and not empty


def check_order(t, folder, want):
    import olefile
    clock = lambda name: datetime.datetime.fromtimestamp(os.path.getmtime(os.path.join(folder, name)))   # noqa: E731
    ole = olefile.OleFileIO(want.PCB)
    inside = ole.root.getmtime()   # UTC, or None
    ole.close()
    saved = datetime.datetime.fromtimestamp(os.path.getmtime(want.PCB))
    if inside:
        saved = max(saved, inside.replace(tzinfo=datetime.timezone.utc).astimezone().replace(tzinfo=None))
    drc = check_drc(t, folder, want)
    ext = lambda n: n.rsplit(".", 1)[1]   # noqa: E731
    plots = [clock("%s.%s" % (want.BASE, e)) for e, _ in want.GERBERS]
    drills = [clock(n) for n in want.CAM_FILES if ext(n) not in dict(want.GERBERS)]
    second = datetime.timedelta(seconds=1)   # the DRC report states whole seconds
    faults = [text for bad, text in (
        (drc is None, "no design rule check to compare with"),
        (drc and drc < saved - second, "the design rule check is older than the board"),
        (min(plots) < saved, "Gerbers are older than the board"), (drc and min(plots) < drc, "Gerbers are older than the design rule check"),
        (min(drills) < max(plots), "drill files are older than the Gerbers"),
        (max(plots) - min(plots) > datetime.timedelta(minutes=10), "the Gerbers are not from one export")) if bad]
    show = lambda d: d.strftime("%Y-%m-%d %H:%M:%S") if d else "none"   # noqa: E731
    t.add(not faults, "order", "%sboard %s, DRC %s, Gerbers %s, drills %s"
          % ("; ".join(faults) + ": " if faults else "", show(saved), show(drc), show(min(plots)), show(min(drills))))


def check_drc(t, folder, want):
    """The design rule check report; returns its time."""
    name = os.path.basename(want.DRC)
    if not os.path.isfile(os.path.join(folder, name)):
        t.add(False, "drc", "no %s" % name)
        return None
    with open(os.path.join(folder, name), encoding="latin-1") as handle:
        text = handle.read().replace("\r\n", "\n")
    of = lambda rx: (re.search(rx, text, re.M) or [None, None])[1]   # noqa: E731
    path, date, time = of(r"^PCB File : (.+?)\s*$"), of(r"^Date\s*: (\S+)"), of(r"^Time\s*: (\d+:\d+:\d+ [AP]M)")
    found, waived = of(r"^Violations Detected : (\d+)"), of(r"^Waived Violations : (\d+)")
    if None in (path, date, time, found, waived):
        raise ValueError("%s is not complete: it needs file, date, time, violations and waived violations" % name)
    same = lambda p: os.path.normcase(os.path.normpath(p))   # noqa: E731
    rules = re.findall(r"^Processing Rule : (.+?)\s*\nRule Violations :(\d+)", text, re.M)
    page = os.path.join(folder, name[:-4] + ".html")
    warned = None
    if os.path.isfile(page):
        with open(page, encoding="utf-8", errors="replace") as handle:
            flat = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", handle.read()))
        warned = (re.search(r"Warnings: ?(\d+)", flat) or [None, None])[1]
    faults = [f for bad, f in (
        (same(path) != same(want.PCB), "it was run on another copy of the board file, not on the one of this project"),
        (int(found) or [r for r, n in rules if int(n)], "%s violations: %s" % (found, "; ".join(r[:60] for r, n in rules if int(n))[:200])),
        (int(waived), "%s waived violations" % waived),
        (warned is None, "its .html page with the number of warnings is missing"), (warned and int(warned), "%s warnings" % warned),
        (len(rules) != text.count("Processing Rule :"), "a rule without its result: the report is cut off")) if bad]
    lack = [n for n, rx in DRC_RULES if not any(re.match(rx, r) for r, _ in rules)]
    if lack:
        faults.append("not run on the whole board: %s; tick them for the batch check" % ", ".join(lack))
    t.add(not faults, "drc", "; ".join(faults) or "0 violations, 0 waived, 0 warnings, %d rules, on this board file" % len(rules))
    return datetime.datetime.strptime("%s %s" % (date, time), "%m/%d/%Y %I:%M:%S %p")


def read_plots(t, folder, want):
    """{extension: Plot}; every plot that cannot be read is a FAIL line."""
    plots, faults, marks = {}, [], collections.defaultdict(list)
    order = {e: str(n + 1) for n, e in enumerate(want.COPPER_PLOTS)}
    for e, what in want.GERBERS:
        name = "%s.%s" % (want.BASE, e)
        p = t.run("header", lambda _, q=os.path.join(folder, name): W.read_gerber(q))
        if p is None:
            continue
        plots[e] = p
        state = {k: [c.split(j, 1)[1].strip() for c in p.comments if c.startswith(k)] for k, j in
                 (("Board_Origin=", "="), ("Layer_Physical_Order=", "="), ("#@! TF.SameCoordinates,", ","), ("#@! TF.FilePolarity,", ","))}
        origin, layer, one, polarity = state.values()
        marks[tuple(one)].append(e)
        good = "Negative" if e in ("GTS", "GBS") else "Positive"
        faults += [".%s %s" % (e, f) for bad, f in (
            (origin != ["0|0"], "has Board_Origin %s, not 0|0" % origin), (layer != ([order[e]] if e in order else []),
             "states layer order %s, expected %s" % (layer, order.get(e, "none"))),
            (polarity != [good], "states polarity %s, expected %s" % (polarity, good)),
            (p.attributes, "holds Gerber X2 attributes: export as RS-274X"), (not p.shapes, "is empty")) if bad]
    if len(marks) != 1 or not next(iter(marks))[:1]:
        faults.append("the plots are not from one export: SameCoordinates differs between %s"
                      % " and ".join("." + ", .".join(v) for v in marks.values()))
    if len(plots) == len(want.GERBERS):
        t.add(not faults, "header", "; ".join(faults[:6]) or "%d plots: 4:4 mm, origin 0, layers 1 to 6, polarity, one export, complete" % len(plots))
    elif faults:
        t.add(False, "header", "; ".join(faults[:6]))
    return plots


def check_layers(t, folder, want):
    name = want.BASE + ".REP"
    got = read_rep(read_text(folder, name), name)
    faults = []
    for e, _ in want.GERBERS:
        own, more = PLOTTED[e]
        layer, added = got.pop("%s.%s" % (want.BASE, e), (None, []))
        if layer != own:
            faults.append(".%s is %s, expected %s" % (e, layer, own))
        elif set(added) - more - {own} or (more and not {own, "Multi-Layer"} <= set(added)):
            faults.append(".%s was plotted from %s; allowed: %s" % (e, ", ".join(added) or "nothing", ", ".join([own, *sorted(more)])))
    faults += ["%s was plotted too (%s)" % (n, v[0]) for n, v in got.items()]
    t.add(not faults, "layers", "; ".join(faults) or "%d plots, each from its own layer%s" % (len(want.GERBERS), " (and the pads on it)"))


def check_outline(t, plots, want):
    p, (x0, y0, x1, y1) = plots["GM"], want.OUTLINE
    ends = [tuple(round(v, 3) for v in q) for s in p.of("draw") for q in s.pts]
    chain = [ends[i:i + 2] for i in range(0, len(ends), 2)]
    good = len(p.shapes) == len(chain) == 4 and all(len(s.pts) == 2 and s.dark for s in p.shapes) \
        and all(a[1] == b[0] for a, b in zip(chain, chain[1:] + chain[:1])) and all((a[0] == b[0]) != (a[1] == b[1]) for a, b in chain) \
        and {a for a, _ in chain} == {(x, y) for x in (round(x0, 3), round(x1, 3)) for y in (round(y0, 3), round(y1, 3))}
    t.add(good, "outline", "%s %.2f x %.2f mm" % ("one closed rectangle" if good else "%d lines through %s: expected one closed rectangle"
                                                   % (len(p.shapes), sorted(set(ends))[:8]), x1 - x0, y1 - y0))


def check_openings(t, e, plots, board, want):
    """One mask or paste plot against the pads: a flash of the pad's size plus the expansion for every pad that has an opening."""
    p, side, mask = plots[e], SIDE_OF[e], e in ("GTS", "GBS")
    if len(p.of("flash")) != len(p.shapes) or p.polarity_words:
        raise ValueError(".%s holds %d areas or lines and %d polarity changes: only flashes belong on it"
                         % (e, len(p.shapes) - len(p.of("flash")), p.polarity_words))
    due = []
    for q in board.pads:
        if q["layer"] == side or q["layer"] == "Multi" and mask:
            sx, sy, _ = pad_size(q, side)
            grow = 2 * q["mask" if mask else "paste"]
            if min(sx, sy) + grow > 1e-4:
                sx, sy = sx + grow, sy + grow
                due.append((q["x"], q["y"], q["name"]) + ((sy, sx) if q["rot"] % 180 else (sx, sy)))
    if not mask:
        due += [((b[0] + b[2]) / 2, (b[1] + b[3]) / 2, "a paste window", b[2] - b[0], b[3] - b[1]) for s, b in board.windows if s == side]
    got = [((s.box[0] + s.box[2]) / 2, (s.box[1] + s.box[3]) / 2, s.box[2] - s.box[0], s.box[3] - s.box[1]) for s in p.shapes]
    pairs, lost, extra = pair_up(due, got, PLACE)
    wrong = [(w[0], w[1], "%s %.3f x %.3f instead of %.3f x %.3f" % (w[2], g[2], g[3], w[3], w[4])) for w, g in pairs
             if max(abs(w[3] - g[2]), abs(w[4] - g[3])) > SIZE]
    faults = [f for bad, f in (
        (len(got) != want.OPENINGS[e], "%d openings, expected %d" % (len(got), want.OPENINGS[e])),
        (lost, "no opening for %s" % places(lost)), (extra, "an opening without a pad at %s" % places([g[:2] for g in extra])),
        (wrong, "wrong size: %s" % places(wrong))) if bad]
    t.add(not faults, "openings", ".%s %s" % (e, "; ".join(faults) or "%d flashes, one for each pad with an opening, place and size right"
                                              % len(got)))


def check_fiducials(t, plots, want):
    faults = []
    for name, (side, x, y) in want.FIDUCIALS.items():
        for e, size in (("GTL", want.FIDUCIAL_DOT), ("GTS", want.FIDUCIAL_MASK), ("GTP", None)) if side == "Top" else \
                (("GBL", want.FIDUCIAL_DOT), ("GBS", want.FIDUCIAL_MASK), ("GBP", None)):
            at = [s.aperture for s in plots[e].of("flash") if max(abs(s.pts[0][0] - x), abs(s.pts[0][1] - y)) < PLACE]
            if size is None and [s for s in plots[e].shapes if s.box[0] < x + 1 and s.box[2] > x - 1 and s.box[1] < y + 1 and s.box[3] > y - 1]:
                faults.append("%s has paste on .%s" % (name, e))
            elif size and (len(at) != 1 or at[0][0] != "C" or abs(at[0][1][0] - size) > SIZE):
                faults.append("%s: no round flash of %.1f mm at %.2f / %.2f on .%s" % (name, size, x, y, e))
    t.add(not faults, "fiducials", "; ".join(faults) or "%d: %.1f mm dot, %.1f mm mask opening, no paste"
          % (len(want.FIDUCIALS), want.FIDUCIAL_DOT, want.FIDUCIAL_MASK))


def check_copper(t, plots, board, want):
    """Areas and polarity of the six copper plots, and their distance to the board edge."""
    faults, count = [], {}
    x0, y0, x1, y1 = want.OUTLINE
    edge = {}
    for e, layer in want.COPPER_PLOTS.items():
        p, due = plots[e], len(board.areas[layer])
        dark, clear = (sum(1 for s in p.of("region") if s.dark == d) for d in (True, False))
        count[e] = dark
        # Altium leaves out a teardrop that lies inside other copper, so the number may be a little lower; check_picture() is exact
        if dark > due or dark < 0.9 * due:
            faults.append(".%s has %d copper areas, the board %d: pour the polygons and export again" % (e, dark, due))
        if [s for s in p.shapes if not s.dark and s.kind != "region"]:
            faults.append(".%s clears copper with a line or a flash" % e)
        if e in PLANES and (dark != 1 or not clear):
            faults.append(".%s is no positive plane: %d dark and %d clear areas" % (e, dark, clear))
        b = np.array([s.box for s in p.shapes if s.dark])
        edge[layer] = {"west": b[:, 0].min() - x0, "south": b[:, 1].min() - y0, "east": x1 - b[:, 2].max(), "north": y1 - b[:, 3].max()}
    t.add(not faults, "copper", "; ".join(faults) or "pours, planes and teardrops plotted (areas %s); .%s positive planes"
          % (", ".join(".%s %d" % c for c in count.items()), " and .".join(PLANES)))
    faults = want.edge_problems(edge)
    t.add(not faults, "copper", "; ".join(faults) or "distance to the four board edges as expected on six layers, smallest %.3f mm"
          % min(min(v.values()) for v in edge.values()))


def check_picture(t, e, plots, board, want):
    layer = want.COPPER_PLOTS[e]
    x0, y0, x1, y1 = want.OUTLINE
    shapes = plots[e].shapes
    out = [s for s in shapes if s.box[0] < x0 or s.box[1] < y0 or s.box[2] > x1 or s.box[3] > y1]
    spots = differences(shapes, board.copper[layer], (x0, y0, x1, y1))
    keep = [(b[0], b[1]) for n, b in board.keepout if n == layer and
            [s for s in spots if s[3] == "extra" and s[1] - s[4] / 2 < b[2] and s[1] + s[4] / 2 > b[0]
             and s[2] - s[5] / 2 < b[3] and s[2] + s[5] / 2 > b[1]]]
    faults = [f for bad, f in (
        (out, "%d objects reach past the board edge" % len(out)),
        (keep, "copper in keep-out areas (are they plotted?), the first at %s" % places(keep)),
        (spots, "%d differences from the board, the largest: %s" % (len(spots), ", ".join(
            "%s copper, %.3f mm2 within %.1f x %.1f mm at %.2f / %.2f" % (s[3], s[0], s[4], s[5], s[1], s[2]) for s in spots[:3])))) if bad]
    here = sum(1 for n, _ in board.keepout if n == layer)
    t.add(not faults, "copper", ".%s %s" % (e, "; ".join(faults) or "same picture as the board, %d objects%s"
                                            % (len(shapes), ", %d keep-out areas not plotted" % here if here else "")))


def check_drills(t, folder, board, want):
    """Tools, counts and every hole. Returns {suffix: drill file} for the report's check."""
    files = {}
    for suffix, tools in want.DRILLS.items():
        name = "%s-%s" % (want.BASE, suffix)
        d = t.run("drills", lambda _: read_excellon(read_text(folder, name), name))
        if d is None:
            continue
        files[suffix] = d
        due = []
        for v in board.vias:
            span = next((s for s in want.SPANS.values() if s[:2] == v["span"]), None)
            if span is None:
                raise ValueError("the board has a via from %s to %s, which is no span of this release" % v["span"])
            if span[5] == suffix:
                due.append((v["x"], v["y"], "via %s" % v["net"], v["hole"]))
        slotted = suffix.startswith("SlotHoles")
        if suffix == "RoundHoles.TXT":
            due += [(p["x"], p["y"], p["name"], p["hole"]) for p in board.pads if p["hole"] and not slot_length(p)]
        if slotted:
            due += [(p["x"], p["y"], p["name"], p["hole"]) for p in board.pads if slot_length(p)]
        got = [(x, y, d["tools"][n]) for n, x, y in d["hits"]] + [((a + c) / 2, (b + e) / 2, d["tools"][n]) for n, a, b, c, e in d["slots"]]
        count = collections.Counter([h[0] for h in d["hits"]] + [s[0] for s in d["slots"]])
        pairs, lost, extra = pair_up(due, got, PLACE)
        wrong = [(w[0], w[1], "%s %.3f instead of %.3f" % (w[2], g[2], w[3])) for w, g in pairs if abs(g[2] - w[3]) > PLACE]
        table = {n: (round(s, 4), count[n]) for n, s in d["tools"].items()}
        faults = [f for bad, f in (
            (table != {n: v[:2] for n, v in tools.items()}, "tools %s, expected %s" % (table, {n: v[:2] for n, v in tools.items()})),
            (bool(d["hits"]) == slotted or bool(d["slots"]) != slotted, "round holes and slots are mixed"),
            (lost, "no hole for %s" % places(lost)), (extra, "a hole that the board has not, at %s" % places([g[:2] for g in extra])),
            (wrong, "wrong size: %s" % places(wrong))) if bad]
        t.add(not faults, "drills", "%s %s" % (suffix, "; ".join(faults) or "%s; every hole at its place" % ", ".join(
            "%s %.4f x %d" % (n, *v) for n, v in table.items())))
    return files


def slot_length(p):
    """Length of a slotted hole, 0 for a round one."""
    tail = p["tail"]
    return struct.unpack_from("<i", tail, 263)[0] * 2.54e-6 if p["hole"] and len(tail) > 275 and tail[262] == 2 else 0.0


def check_slots(t, files, board, want):
    if "SlotHoles.TXT" not in files:
        raise ValueError("no slot file to check")
    d = files["SlotHoles.TXT"]
    got = sorted((round(a, 4), round(min(b, e), 4), round(max(b, e), 4)) for _, a, b, c, e in d["slots"] if a == c)
    due = sorted(want.SLOTS.values())
    size = {(round(p["hole"], 2), round(slot_length(p), 2)) for p in board.pads if slot_length(p)}
    ends = [round(b[2] - b[1] + tool, 2) for b, tool in zip(got, [d["tools"][s[0]] for s in d["slots"]])]
    good = len(d["slots"]) == len(got) == len(due) and all(max(abs(p - q) for p, q in zip(a, b)) < 2e-4 for a, b in zip(got, due)) \
        and size == {want.SLOT_SIZE} == {(round(d["tools"][s[0]], 2), n) for s, n in zip(d["slots"], ends)}
    t.add(good, "slots", "%d G85 slots of %.2f x %.2f mm: %s%s" % (
        len(d["slots"]), *want.SLOT_SIZE, ", ".join("X%.4f Y%.4f to %.4f" % s for s in got), "" if good else "; expected %s" % due))


def check_ldp(t, folder, want):
    name = want.BASE + ".LDP"
    lines = read_text(folder, name).replace("\r\n", "\n").strip().split("\n")
    head = re.fullmatch(r"Layer Pairs Export File for PCB: (?:.*[\\/])?(.+)", lines[0])
    got = [re.fullmatch(r"LayersSetName=[^|]+\|DrillFile=([^|]+)\|DrillLayers=([^|]+)", s.strip()) for s in lines[1:]]
    if not head or head.group(1) != want.BASE + ".PcbDoc" or None in got:
        raise ValueError("%s: a line that is no layer pair of this board" % name)
    pairs = collections.Counter((m.group(1), m.group(2)) for m in got)
    due = collections.Counter((("%s-%s" % (want.BASE, s)).lower(), v) for s, v in want.LDP_LAYERS.items())
    t.add(pairs == due, "drills", ".LDP: %s" % ("%d drill files with their layer pairs" % len(got) if pairs == due else
                                               "wrong or missing: %s" % sorted((pairs - due) + (due - pairs))))


def check_drr(t, folder, want):
    name = want.BASE + ".DRR"
    d = read_drr(read_text(folder, name), name)
    faults = []
    for suffix, tools in want.DRILLS.items():
        got = d["files"].pop(suffix, None)
        if got is None:
            faults.append("%s is not in the report" % suffix)
        elif {n: v[1] for n, v in got.items()} != {n: v[1] for n, v in tools.items()} or \
                any(abs(got[n][0] - v[0]) > 0.0011 for n, v in tools.items()):
            faults.append("%s: %s, expected %s" % (suffix, {n: v[:2] for n, v in got.items()}, {n: v[:2] for n, v in tools.items()}))
        elif {v[3] for v in got.values()} != {"PTH"}:
            faults.append("%s holds non-plated holes" % suffix)
    faults += ["%s is in the report, not in the release" % n for n in d["files"]]
    through = {"RoundHoles.TXT", "SlotHoles.TXT"}
    each = [want.DRR_THROUGH_FILE_TOTAL] + [sum(v[1] for v in q.values()) for s, q in want.DRILLS.items() if s not in through]
    buried = sum(s[4] for s in want.SPANS.values() if s[6] == "buried")
    if sorted(d["totals"]) != sorted(each + [want.DRR_THROUGH_FILE_TOTAL + buried]) or d["micro"] != want.LASER_VIAS:
        faults.append("totals %s and MicroVia %s, expected %s and %d" % (sorted(d["totals"]), d["micro"],
                                                                      sorted(each + [want.DRR_THROUGH_FILE_TOTAL + buried]), want.LASER_VIAS))
    t.add(not faults, "drills", ".DRR: %s" % ("; ".join(faults) or "same tools and counts, %d in the through files, %d laser vias, all plated"
                                             % (want.DRR_THROUGH_FILE_TOTAL, want.LASER_VIAS)))


def check(folder=None, want=RC, show=print):
    """Run all checks on a folder; want is release_constants.py or a table like it. Returns the rows (good, topic, text)."""
    t = Table(show)
    folder = folder or want.OUTPUTS
    try:
        md5, _ = want.check_board(want.PCB)
    except ValueError as exc:
        t.add(False, "board", str(exc))
        return t.rows
    t.add(True, "board", "%s is the pinned file, MD5 %s" % (os.path.basename(want.PCB), md5))
    if not os.path.isdir(folder):
        t.add(False, "files", "no output folder: export the Gerbers and the drills in Altium first")
        return t.rows
    if not t.run("files", check_files, folder, want):
        t.add(False, "files", "the export is not complete: the other checks did not run")
        return t.rows
    t.run("order", check_order, folder, want)
    plots = read_plots(t, folder, want)
    t.run("layers", check_layers, folder, want)
    board = t.run("board", lambda _: Board(want.PCB))
    if len(plots) == len(want.GERBERS):
        t.run("outline", check_outline, plots, want)
        if board:
            for e in want.OPENINGS:
                t.run("openings", lambda q, e=e: check_openings(q, e, plots, board, want))
            t.run("copper", check_copper, plots, board, want)
            for e in want.COPPER_PLOTS:
                t.run("copper", lambda q, e=e: check_picture(q, e, plots, board, want))
        t.run("fiducials", check_fiducials, plots, want)
    if board:
        files = t.run("drills", check_drills, folder, board, want) or {}
        t.run("slots", check_slots, files, board, want)
    t.run("drills", check_ldp, folder, want)
    t.run("drills", check_drr, folder, want)
    return t.rows


def main(argv):
    if len(argv) > 1 or argv and not os.path.isdir(argv[0]):
        print(__doc__.split("\n\n")[1])
        return 2
    rows = check(argv[0] if argv else None)
    bad = sum(1 for r in rows if not r[0])
    print("FAIL: %d of %d checks. Do not pack this export." % (bad, len(rows)) if bad else "PASS: all %d checks" % len(rows))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
