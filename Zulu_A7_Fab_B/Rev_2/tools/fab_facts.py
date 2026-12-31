# -*- coding: utf-8 -*-
"""fab_facts.py: measure the fabrication facts of the Fab B Rev 7 board from the saved PcbDoc and the exported plots.

    python -B tools/fab_facts.py       # the released board and its export: prints a summary, writes tools/fab_facts.json
    python -B tools/fab_facts.py --pcb OTHER.PcbDoc --outputs "OTHER/Project Outputs for zulu_a7_fab_b"
                                       # another pair of files: prints the whole report, writes nothing

READ-ONLY on the board and the export. tools/fab_facts.json is written only for the pinned board (release_constants.check_board)
with its own output folder, and only after release_constants.check_facts() has accepted the report. The schema is frozen; it
stands in the docstring of release_constants.py. Keys added to it here:
    outline                    the box of the GM plot (x0, y0, x1, y1)
    gap_between_nets           {gap, where, by_layer}: all copper of the PcbDoc, pours and teardrops included
    hole_wall_to_plane         {laser, through_via, pin: {gap, where}}: smallest distance from a hole wall to a plane of another net
    plane_webs                 {layer: {min, where, under_limit, cut_off}}: copper webs between the clearances on the G1 and G4 plots.
                               under_limit counts the webs that may be removed (PLANE_WEB_MAY_OPEN), cut_off lists the plane's own
                               vias and pins that would lose the plane with all of them gone: it must stay empty
    mask_bridges               {side: {min, at_min, where, touching}}: mask left between the openings of two pads; touching lists the
                               pairs whose openings meet, min is the smallest bridge apart from them
    mask_expansion             {side: {"REF or *": mm}}: opening minus pad, per side of the pad
    stacked.depth_sites        {number of drills in one column: sites}
    buried_aspect, laser_aspect   depth over drill, from the pinned stack

Gerber and drill readers: gerber() and excellon() are strict. A command, header or word they do not know raises ValueError, so a
plot that this module would misread stops the release. tools/package_fabrication_release.py uses the same readers.

Record offsets in the PcbDoc (units 1/10000 mil = 2.54e-6 mm, origin at the lower left board corner, y up):
  Pads6   body: layer@0 net@3 comp@7 x@13 y@17 sx@21 sy@25 hole@45 shape@49..51 rot(double)@52; last block: corner radius % @564..595
  Vias6   body: net@3 x@13 y@17 size@21 hole@25 start-layer@29 end-layer@30
  Tracks6 body: layer@0 net@3 polygon@5 comp@7 x1@13 y1@17 x2@21 y2@25 width@29
  Arcs6   body: layer@0 net@3 polygon@5 x@13 y@17 r@21 a0(double)@25 a1@33 width@41
"""
import json
import math
import os
import re
import struct
import sys
from collections import Counter, defaultdict, namedtuple

import olefile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import release_constants as rc  # noqa: E402

ROOT, PROJECT, PCB, OUTPUTS, BASE = rc.ROOT, rc.PROJECT, rc.PCB, rc.OUTPUTS, rc.BASE
U = 2.54e-6
LAYER = {1: "Top", 4: "L2-GND", 2: "L3-SIG", 3: "L4-SIG", 5: "L5-VCC3V3", 32: "Bottom", 74: "Multi"}
STACK = list(rc.LAYERS)
COPPER_IDS = (1, 4, 2, 3, 5, 32)
SPAN_SHORT = {(s[0], s[1]): k for k, s in rc.SPANS.items()}
THRU, BURIED = ("Top", "Bottom"), ("L3-SIG", "L4-SIG")
LASERS = [(s[0], s[1]) for s in rc.SPANS.values() if s[6] == "laser"]
PLANES = {"L2-GND": ("G1", "GND"), "L5-VCC3V3": ("G4", "VCC3V3")}   # layer: plot, net of the plane
AREA_LAYER = {"Top": "Top Layer", "Bottom": "Bottom Layer"}         # names regions.py gives the outer layers
CENTRE_TOL = 0.005   # mm: a via this close to a pad centre is centred


# ---- the PcbDoc ----------------------------------------------------------------------------------------------------------
def i32(b, o):
    return struct.unpack("<i", b[o:o + 4])[0]


def kvs(f, stream, key):
    d = f.openstream(stream).read().decode("latin-1", "replace")
    out = []
    for r in (x for x in d.split(chr(0)) if key in x):
        kv = {}
        for item in r.strip("|").split("|"):
            if "=" in item:
                k, v = item.split("=", 1)
                kv[k] = v
        out.append(kv)
    return out


def simple_records(data, kind):
    i = 0
    while i + 5 <= len(data):
        t = data[i]
        ln = struct.unpack("<I", data[i + 1:i + 5])[0]
        b = data[i + 5:i + 5 + ln]
        i += 5 + ln
        if t == kind:
            yield b


def read_board(path=PCB):
    f = olefile.OleFileIO(path)
    nets = {i: kv.get("NAME") for i, kv in enumerate(kvs(f, "Nets6/Data", "NAME="))}
    comps = {i: kv.get("SOURCEDESIGNATOR") for i, kv in enumerate(kvs(f, "Components6/Data", "SOURCEDESIGNATOR="))}

    d = f.openstream("Pads6/Data").read()
    pads = []
    i = 0
    while i + 5 <= len(d):
        if d[i] != 2:
            break
        ln = struct.unpack("<I", d[i + 1:i + 5])[0]
        name = d[i + 6:i + 6 + d[i + 5]].decode("latin-1")
        i += 5 + ln
        for _ in range(3):
            i += 4 + struct.unpack("<I", d[i:i + 4])[0]
        l2 = struct.unpack("<I", d[i:i + 4])[0]
        b = d[i + 4:i + 4 + l2]
        i += 4 + l2
        l3 = struct.unpack("<I", d[i:i + 4])[0]
        full = d[i + 4:i + 4 + l3]
        i += 4 + l3
        if len(b) < 60:
            continue
        net = struct.unpack("<h", b[3:5])[0]
        comp = struct.unpack("<h", b[7:9])[0]
        pads.append(dict(
            ref=comps.get(comp) if comp >= 0 else None, pad=name, layer=LAYER.get(b[0], str(b[0])),
            net=nets.get(net) if net >= 0 else None,
            x=i32(b, 13) * U, y=i32(b, 17) * U, sx=i32(b, 21) * U, sy=i32(b, 25) * U,
            size={"Top": (i32(b, 21) * U, i32(b, 25) * U, b[49]), "Mid": (i32(b, 29) * U, i32(b, 33) * U, b[50]),
                  "Bottom": (i32(b, 37) * U, i32(b, 41) * U, b[51])},
            hole=i32(b, 45) * U, shape=b[49], rot=struct.unpack("<d", b[52:60])[0],
            corner=full[564] if len(full) >= 596 and full[532] == 9 else None))   # a rounded rectangle: radius in % of half the width

    vias = []
    for b in simple_records(f.openstream("Vias6/Data").read(), 3):
        net = struct.unpack("<h", b[3:5])[0]
        lo, hi = sorted((STACK.index(LAYER[b[29]]), STACK.index(LAYER[b[30]])))
        vias.append(dict(net=nets.get(net) if net >= 0 else None, x=i32(b, 13) * U, y=i32(b, 17) * U,
                         size=i32(b, 21) * U, hole=i32(b, 25) * U, span=(STACK[lo], STACK[hi])))

    tracks = []
    for b in simple_records(f.openstream("Tracks6/Data").read(), 4):
        if b[0] not in COPPER_IDS:
            continue
        net = struct.unpack("<h", b[3:5])[0]
        poly = struct.unpack("<h", b[5:7])[0]
        tracks.append(dict(layer=LAYER[b[0]], net=nets.get(net) if net >= 0 else None, poly=poly,
                           x1=i32(b, 13) * U, y1=i32(b, 17) * U, x2=i32(b, 21) * U, y2=i32(b, 25) * U,
                           width=i32(b, 29) * U))
    arcs = []
    for b in simple_records(f.openstream("Arcs6/Data").read(), 1):
        if b[0] not in COPPER_IDS:
            continue
        net = struct.unpack("<h", b[3:5])[0]
        poly = struct.unpack("<h", b[5:7])[0]
        arcs.append(dict(layer=LAYER[b[0]], net=nets.get(net) if net >= 0 else None, poly=poly,
                         width=i32(b, 41) * U))
    rules = kvs(f, "Rules6/Data", "RULEKIND=")
    board = f.openstream("Board6/Data").read().decode("latin-1")
    f.close()
    return dict(pads=pads, vias=vias, tracks=tracks, arcs=arcs, rules=rules, board=board)


def read_areas(path=PCB):
    """Copper regions of the PcbDoc (pours, teardrops), each with 'name' (its polygon's, None for a teardrop); layers as in STACK. The
    file holds every region twice; ShapeBasedRegions6 is the one with the true arcs."""
    sys.path.insert(0, os.path.join(HERE, "route", "expert"))
    import regions
    areas, polygons, _ = regions.load(path)
    back = {v: k for k, v in AREA_LAYER.items()}
    out = []
    for a in areas:
        layer = back.get(a["layer"], a["layer"])
        if layer in STACK and not a["keepout"] and a["stream"] == "ShapeBasedRegions6":
            named = a["poly"] is not None and a["poly"] < len(polygons)
            out.append(dict(a, layer=layer, name=polygons[a["poly"]]["name"] if named else None))
    return out


def read_keepouts(path=PCB):
    """[(layer, (x0, y0, x1, y1))] of the keep-out fills on the copper layers: areas for the pour to avoid, never copper."""
    f = olefile.OleFileIO(path)
    out = []
    for b in simple_records(f.openstream("Fills6/Data").read(), 6):
        if b[0] in COPPER_IDS and b[2] == 2:   # layer, keep-out flag
            x1, y1, x2, y2 = (i32(b, o) * U for o in (13, 17, 21, 25))
            out.append((LAYER[b[0]], (min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2))))
    f.close()
    return out


# ---- geometry ------------------------------------------------------------------------------------------------------------
def pad_frame(p, x, y):
    """Point (x, y) in the pad's own frame (pad centred, unrotated)."""
    a = math.radians(-p["rot"])
    dx, dy = x - p["x"], y - p["y"]
    return dx * math.cos(a) - dy * math.sin(a), dx * math.sin(a) + dy * math.cos(a)


def pad_core(p):
    """Pad as (core half-x, core half-y, radius): a rect inflated by radius.
    Round (1) -> obround, circle or rounded rectangle; rect (2), octagon (3), others -> rect (conservative)."""
    hx, hy = p["sx"] / 2, p["sy"] / 2
    if p["shape"] == 1:
        r = min(hx, hy) * (p.get("corner") or 100) / 100
        return hx - r, hy - r, r
    return hx, hy, 0.0


def point_rect_dist(px, py, hx, hy):
    dx = max(abs(px) - hx, 0.0)
    dy = max(abs(py) - hy, 0.0)
    return math.hypot(dx, dy)


def pad_point_dist(p, x, y):
    """Signed-ish distance from a point to the pad copper (0 inside)."""
    hx, hy, r = pad_core(p)
    px, py = pad_frame(p, x, y)
    return max(point_rect_dist(px, py, hx, hy) - r, 0.0)


def pad_inner_depth(p, x, y):
    """How far inside the pad edge the point lies (<= 0 when outside)."""
    hx, hy, r = pad_core(p)
    px, py = pad_frame(p, x, y)
    if r == 0:
        return min(hx - abs(px), hy - abs(py))
    return r - point_rect_dist(px, py, hx, hy)


def seg_point_dist(ax, ay, bx, by, px, py):
    vx, vy = bx - ax, by - ay
    L2 = vx * vx + vy * vy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy) / L2))
    return math.hypot(ax + t * vx - px, ay + t * vy - py)


def seg_seg_dist(a, b):
    def ccw(p, q, r):
        return (r[1] - p[1]) * (q[0] - p[0]) - (q[1] - p[1]) * (r[0] - p[0])
    p1, p2, p3, p4 = (a[0], a[1]), (a[2], a[3]), (b[0], b[1]), (b[2], b[3])
    d1, d2, d3, d4 = ccw(p3, p4, p1), ccw(p3, p4, p2), ccw(p1, p2, p3), ccw(p1, p2, p4)
    if ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0)) and d1 and d2 and d3 and d4:
        return 0.0
    return min(seg_point_dist(*b, *p1), seg_point_dist(*b, *p2),
               seg_point_dist(*a, *p3), seg_point_dist(*a, *p4))


def seg_pad_dist(t, p):
    """Distance between a track centreline and the pad copper (convex)."""
    hx, hy, r = pad_core(p)
    ax, ay = pad_frame(p, t["x1"], t["y1"])
    bx, by = pad_frame(p, t["x2"], t["y2"])
    corners = [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]
    edges = [(*corners[k], *corners[(k + 1) % 4]) for k in range(4)]
    inside = point_rect_dist(ax, ay, hx, hy) == 0 or point_rect_dist(bx, by, hx, hy) == 0
    if inside:
        return 0.0
    d = min(seg_seg_dist((ax, ay, bx, by), e) for e in edges)
    return max(d - r, 0.0)


def pad_on_layer(p, layer):
    return p["layer"] == layer or p["layer"] == "Multi"


def pad_view(p, layer):
    """The pad as it is on one copper layer (per-layer size and shape of a Multi pad)."""
    if p["layer"] != "Multi":
        if p["layer"] == "Bottom":
            sx, sy, sh = p["size"]["Bottom"] if p["size"]["Bottom"][0] > 0 else p["size"]["Top"]
        else:
            sx, sy, sh = p["size"]["Top"]
    else:
        sx, sy, sh = p["size"][layer if layer in ("Top", "Bottom") else "Mid"]
    q = dict(p)
    q.update(sx=sx, sy=sy, shape=sh)
    return q


def span_has(span, layer):
    return STACK.index(span[0]) <= STACK.index(layer) <= STACK.index(span[1])


# A convex shape is (points, r): the hull of the points inflated by r. One point is a circle, two are a track or an oblong.
def turned(points, degrees, x=0.0, y=0.0):
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return tuple((x + px * c - py * s, y + px * s + py * c) for px, py in points)


def box_points(hx, hy):
    """Corners of a rectangle of half sizes hx, hy; a side of zero length collapses, so an oblong has two points, a circle one."""
    xs, ys = (-hx, hx) if hx > 1e-9 else (0.0,), (-hy, hy) if hy > 1e-9 else (0.0,)
    if len(xs) == 2 and len(ys) == 2:
        return (-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)
    return tuple((x, y) for x in xs for y in ys)


def pad_convex(p, layer):
    """A pad's copper on a layer as a convex shape."""
    q = pad_view(p, layer)
    hx, hy, r = pad_core(q)
    if q["shape"] == 3:   # octagon: a quarter of the size cut from each corner
        return turned([(a * hx, b * hy) for a, b in ((-.5, -1), (.5, -1), (1, -.5), (1, .5), (.5, 1), (-.5, 1), (-1, .5), (-1, -.5))],
                      q["rot"], q["x"], q["y"]), 0.0
    return turned(box_points(hx, hy), q["rot"], q["x"], q["y"]), r


def shape_edges(points):
    if len(points) < 3:
        return [(*points[0], *points[-1])]
    return [(*a, *b) for a, b in zip(points, points[1:] + points[:1])]


def in_polygon(points, x, y):
    hit = False
    for (ax, ay), (bx, by) in zip(points, points[1:] + points[:1]):
        if (ay > y) != (by > y) and x < ax + (y - ay) * (bx - ax) / (by - ay):
            hit = not hit
    return hit


def shape_gap(a, b):
    """Distance between two convex shapes; zero or less when they touch or overlap."""
    (pa, ra), (pb, rb) = a, b
    if (len(pa) > 2 and in_polygon(pa, *pb[0])) or (len(pb) > 2 and in_polygon(pb, *pa[0])):
        return -ra - rb
    return min(seg_seg_dist(e, g) for e in shape_edges(pa) for g in shape_edges(pb)) - ra - rb


def shape_box(shape, grow=0.0):
    pts, r = shape
    return (min(p[0] for p in pts) - r - grow, min(p[1] for p in pts) - r - grow,
            max(p[0] for p in pts) + r + grow, max(p[1] for p in pts) + r + grow)


class Grid:
    """Boxes in 1 mm cells: near(box) gives the items whose box touches it."""

    def __init__(self):
        self.cells, self.items = defaultdict(list), []

    @staticmethod
    def _cells(b):
        return ((x, y) for x in range(math.floor(b[0]), math.floor(b[2]) + 1) for y in range(math.floor(b[1]), math.floor(b[3]) + 1))

    def add(self, box, item):
        for c in self._cells(box):
            self.cells[c].append(len(self.items))
        self.items.append((box, item))

    def near(self, box):
        seen = {n for c in self._cells(box) for n in self.cells.get(c, ())}
        for n in sorted(seen):
            b, item = self.items[n]
            if b[0] <= box[2] and b[2] >= box[0] and b[1] <= box[3] and b[3] >= box[1]:
                yield n, item


def layer_copper(B, areas, layer):
    """[(net, what, convex shape)] of one copper layer: tracks, via lands, pads, and every edge of the pours and teardrops."""
    out = [(t["net"], "track", (((t["x1"], t["y1"]), (t["x2"], t["y2"])), t["width"] / 2)) for t in B["tracks"] if t["layer"] == layer]
    out += [(v["net"], "via", (((v["x"], v["y"]),), v["size"] / 2)) for v in B["vias"] if span_has(v["span"], layer)]
    out += [(p["net"], "pad %s-%s" % (p["ref"], p["pad"]), pad_convex(p, layer)) for p in B["pads"]
            if pad_on_layer(p, layer) and pad_view(p, layer)["sx"] > 0]
    for a in areas:
        if a["layer"] == layer:
            for ring in [a["pts"]] + a["holes"]:
                out += [(a["net"], a["name"] or "teardrop", ((p, q), 0.0)) for p, q in zip(ring, ring[1:] + ring[:1])]
    return out


# ---- Excellon ------------------------------------------------------------------------------------------------------------
def coord(s):
    neg = s.startswith("-")
    s = s.lstrip("+-")
    v = int(s.ljust(8, "0")) / 10000.0
    return -v if neg else v


def excellon_text(text, name="drill file"):
    """({tool: diameter}, {tool: hits}) of an Altium drill file, METRIC,LZ 4:4, plated; tool "T02"; a hit is (x, y), a slot
    (x1, y1, x2, y2). Any other header or word is refused."""
    lines = [line.strip() for line in text.splitlines()]
    for header in (";FILE_FORMAT=4:4", "METRIC,LZ", ";TYPE=PLATED"):
        if header not in lines:
            raise ValueError("%s lacks the header %s" % (name, header))
    tools, hits, tool, x, y, in_header = {}, {}, None, None, None, True
    for line in lines:
        if in_header:
            m = re.fullmatch(r"(T\d{2})F\d+S\d+C(\d+\.\d+)", line)
            if m:
                tools[m.group(1)] = float(m.group(2))
            elif line == "%":
                in_header = False
            elif line not in ("M48", "METRIC,LZ", "") and not line.startswith(";"):
                raise ValueError("%s: unknown header line %r" % (name, line))
            continue
        if re.fullmatch(r"T\d{2}", line):
            tool = line
            if tool not in tools:
                raise ValueError("%s selects the undefined tool %s" % (name, tool))
            hits.setdefault(tool, [])
            continue
        m = re.fullmatch(r"(?:X([-+]?\d+))?(?:Y([-+]?\d+))?(G85(?:X([-+]?\d+))?(?:Y([-+]?\d+))?)?", line)
        if m and (m.group(1) or m.group(2)):
            x = coord(m.group(1)) if m.group(1) else x
            y = coord(m.group(2)) if m.group(2) else y
            if tool is None or x is None or y is None:
                raise ValueError("%s: a hit before a tool or a full coordinate: %r" % (name, line))
            if m.group(3):
                x1, y1 = x, y
                x, y = coord(m.group(4)) if m.group(4) else x, coord(m.group(5)) if m.group(5) else y
                hits[tool].append((x1, y1, x, y))
            else:
                hits[tool].append((x, y))
        elif line not in ("G90", "G05", "M30", "") and not line.startswith(";"):
            raise ValueError("%s: unknown line %r" % (name, line))
    if in_header or "M30" not in lines or not any(hits.values()):
        raise ValueError("%s is not complete" % name)
    return tools, hits


def excellon(path):
    with open(path, encoding="ascii") as handle:
        return excellon_text(handle.read(), os.path.basename(path))


# ---- Gerber --------------------------------------------------------------------------------------------------------------
# kind 'F' flash: at (x, y); 'D' draw: at (mode, x0, y0, x1, y1, i, j); 'R' one region contour: at (segment, ...) like a draw.
# block counts the runs of one polarity: what is dark or clear is decided in that order. aperture = (template, parameters, macro body)
Prim = namedtuple("Prim", "kind block dark aperture at")
Plot = namedtuple("Plot", "name prims shapes text")   # shapes {aperture: convex shape at the origin}


def _macro_shape(info, body):
    """Convex shape of one of the two macros Altium writes; info from its AMPARAMS comment, checked against the macro body."""
    kind, xs, ys, cr, rot = info
    if kind == "RoundedRectangle":
        want = [("21", xs, ys - 2 * cr), ("21", xs - 2 * cr, ys)]
        got = [(m[0], float(m[1]), float(m[2])) for m in re.findall(r"(21),1,([-\d.]+),([-\d.]+),0,0,[-\d.]+\*", body)]
        dots = [float(d) for d in re.findall(r"\*1,1,([\d.]+),", "*" + body)]
        if len(got) != 2 or len(dots) != 4 or any(abs(g[k] - w[k]) > 0.0002 for g, w in zip(got, want) for k in (1, 2)) \
                or any(abs(d - 2 * cr) > 0.0002 for d in dots):
            raise ValueError("a rounded rectangle differs from its comment")
        return turned(box_points(xs / 2 - cr, ys / 2 - cr), rot), cr
    if kind == "Octagon":
        m = re.fullmatch(r"4,1,8,((?:[-\d.]+,){18})([-\d.]+)\*", body)
        if not m:
            raise ValueError("an octagon without its eight corners")
        v = [float(t) for t in m.group(1).rstrip(",").split(",")]
        return turned(tuple(zip(v[0:16:2], v[1:16:2])), float(m.group(2))), 0.0
    raise ValueError("unknown macro shape %s" % kind)


def gerber_text(text, name="plot"):
    """The Plot of an Altium RS-274X file (metric, 4.4, absolute, leading zeros left out). Only what Altium writes is read: every other
    command, aperture or word raises ValueError. A copper draw must use a round aperture."""
    if "%MOMM*%" not in text or "%FSLAX44Y44*%" not in text:
        raise ValueError("%s is not metric 4.4 RS-274X" % name)
    info = {int(m[0]): (m[5], float(m[1]), float(m[2]), float(m[3]), float(m[4])) for m in re.findall(
        r"G04:AMPARAMS\|DCode=(\d+)\|XSize=([\d.]+)mm\|YSize=([\d.]+)mm\|CornerRadius=([\d.]+)mm\|.*?Rotation=([\d.]+)\|.*?Shape=(\w+)\|", text)}
    macros = {m[0]: re.sub(r"\s+", "", m[1]) for m in re.findall(r"%AM([^*%]+)\*(.*?)%", text, re.S)}
    codes, shapes = {}, {}
    for d, kind, par in re.findall(r"%ADD(\d+)([^,*%]+)(?:,([^*%]*))?\*%", text):
        p = tuple(float(v) for v in par.split("X")) if par else ()
        ap = (kind if kind not in macros else "AM", p, macros.get(kind))
        try:
            if kind == "C" and len(p) == 1:
                shape = ((0.0, 0.0),), p[0] / 2
            elif kind == "R" and len(p) == 2:
                shape = box_points(p[0] / 2, p[1] / 2), 0.0
            elif kind == "O" and len(p) == 2:
                r = min(p) / 2
                shape = box_points(p[0] / 2 - r, p[1] / 2 - r), r
            elif kind in macros and int(d) in info and not p:
                shape = _macro_shape(info[int(d)], macros[kind])
            else:
                raise ValueError("it is not modelled")
        except ValueError as exc:
            raise ValueError("%s: aperture D%s (%s): %s" % (name, d, kind, exc)) from None
        codes[int(d)], shapes[ap] = ap, shape
    prims, contour = [], []
    dark, block, ap, mode, region, last, x, y, ended = True, 0, None, "G01", False, None, 0.0, 0.0, False

    def close():
        if contour:
            if contour[0][1:3] != contour[-1][3:5]:
                raise ValueError("%s: an open region contour at X%.4f Y%.4f" % ((name,) + contour[0][1:3]))
            prims.append(Prim("R", block, dark, None, tuple(contour)))
            contour.clear()

    for tok in re.findall(r"%[^%]*%|[^%*]+\*", text):
        if tok.startswith("%"):
            body = tok[1:-1].strip()
            if body in ("LPD*", "LPC*"):
                if (body == "LPD*") != dark:
                    dark, block = not dark, block + 1
            elif not body.startswith(("FSLAX44Y44*", "MOMM*", "ADD", "AM")):
                raise ValueError("%s: unknown Gerber command %%%s" % (name, body[:12]))
            continue
        w = re.sub(r"\s+", "", tok[:-1])
        if not w or w.startswith("G04"):
            continue
        m = re.fullmatch(r"(?:G54)?D(\d+)", w)
        if m and int(m.group(1)) >= 10:
            if int(m.group(1)) not in codes:
                raise ValueError("%s: undefined aperture %s" % (name, w))
            ap = codes[int(m.group(1))]
            continue
        if w in ("G36", "G37"):
            close()
            region = w == "G36"
            continue
        if w in ("G75", "G71", "G90", "M02"):
            ended = ended or w == "M02"
            continue
        m = re.fullmatch(r"(G0?[123])?(?:X(-?\d+))?(?:Y(-?\d+))?(?:I(-?\d+))?(?:J(-?\d+))?(D0?[123])?", w)
        if not m or not any(m.groups()):
            raise ValueError("%s: unknown Gerber word %r" % (name, w))
        if m.group(1):
            mode = "G0" + m.group(1)[-1]
        if not any(m.group(k) for k in (2, 3, 4, 5, 6)):
            continue   # a bare G01, G02 or G03
        last = m.group(6)[-1] if m.group(6) else last
        nx, ny = int(m.group(2)) / 1e4 if m.group(2) else x, int(m.group(3)) / 1e4 if m.group(3) else y
        ij = (int(m.group(4) or 0) / 1e4, int(m.group(5) or 0) / 1e4) if mode != "G01" else (None, None)
        if last is None or (ap is None and not region and last != "2"):
            raise ValueError("%s: a coordinate without an operation or aperture: %r" % (name, w))
        if last == "1" and region:
            contour.append((mode, x, y, nx, ny) + ij)
        elif last == "1":
            if len(shapes[ap][0]) != 1:
                raise ValueError("%s: a draw with an aperture that is not round" % name)
            prims.append(Prim("D", block, dark, ap, (mode, x, y, nx, ny) + ij))
        elif last == "2":
            close()
        elif region:
            raise ValueError("%s: a flash inside a region" % name)
        else:
            prims.append(Prim("F", block, dark, ap, (nx, ny)))
        x, y = nx, ny
    close()
    if not ended or not prims:
        raise ValueError("%s is not complete" % name)
    return Plot(name, prims, shapes, text)


def gerber(path):
    with open(path, encoding="ascii") as handle:
        return gerber_text(handle.read(), os.path.basename(path))


def segment_points(seg):
    """End points of a line, or points along an arc (chord error at most 0.5 um), the start left out."""
    mode, x0, y0, x1, y1, i, j = seg
    if mode == "G01":
        return [(x1, y1)]
    cx, cy = x0 + i, y0 + j
    r = math.hypot(i, j)
    if abs(math.hypot(x1 - cx, y1 - cy) - r) > 0.0005 or r == 0:
        raise ValueError("an arc at X%.4f Y%.4f is not circular" % (x0, y0))
    a, b = math.atan2(y0 - cy, x0 - cx), math.atan2(y1 - cy, x1 - cx)
    turn = (b - a) % (2 * math.pi) if mode == "G03" else -((a - b) % (2 * math.pi))
    if abs(turn) < 1e-9:
        turn = 2 * math.pi
    n = max(1, math.ceil(abs(turn) / (2 * math.acos(max(0.0, 1 - 0.0005 / r)))))
    return [(cx + r * math.cos(a + turn * k / n), cy + r * math.sin(a + turn * k / n)) for k in range(1, n)] + [(x1, y1)]


def contour_points(prim):
    return [p for seg in prim.at for p in segment_points(seg)]


def pieces(plot, prim):
    """The convex shapes a flash or a draw paints."""
    pts, r = plot.shapes[prim.aperture]
    if prim.kind == "F":
        return [(tuple((px + prim.at[0], py + prim.at[1]) for px, py in pts), r)]
    line = [prim.at[1:3]] + segment_points(prim.at)
    return [((a, b), r) for a, b in zip(line, line[1:])]


def dark_box(plot):
    """Bounding box of everything dark; what is cleared again only makes the copper smaller."""
    boxes = []
    for p in plot.prims:
        if p.dark:
            boxes += [shape_box((contour_points(p), 0.0))] if p.kind == "R" else [shape_box(s) for s in pieces(plot, p)]
    return min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)


def flashes(plot):
    """[(x, y, convex shape)] of a mask or paste plot, which must hold dark flashes only."""
    if any(p.kind != "F" or not p.dark for p in plot.prims):
        raise ValueError("%s has draws, regions or clear objects" % plot.name)
    return [(p.at[0], p.at[1], pieces(plot, p)[0]) for p in plot.prims]


def paint(plot, box, scale):
    """The plot inside box as a picture (numpy, True = dark, first row = lowest y), scale pixels per mm, painted in file order."""
    import numpy
    from PIL import Image, ImageDraw
    x0, y0, x1, y1 = box
    im = Image.new("1", (round((x1 - x0) * scale) + 1, round((y1 - y0) * scale) + 1), 0)
    draw = ImageDraw.Draw(im)

    def px(p):
        return (p[0] - x0) * scale, (p[1] - y0) * scale
    for p in plot.prims:
        if p.kind == "R":
            pts = contour_points(p)
            b = shape_box((pts, 0.0))
            if b[0] < x1 and b[2] > x0 and b[1] < y1 and b[3] > y0:
                draw.polygon([px(q) for q in pts], fill=p.dark)
            continue
        for pts, r in pieces(plot, p):
            b = shape_box((pts, r))
            if not (b[0] < x1 and b[2] > x0 and b[1] < y1 and b[3] > y0):
                continue
            if len(pts) > 2:
                draw.polygon([px(q) for q in pts], fill=p.dark)
            if r:
                for q in pts:
                    u, v = px(q)
                    draw.ellipse([u - r * scale, v - r * scale, u + r * scale, v + r * scale], fill=p.dark)
                for (ax, ay), (bx, by) in (((e[0], e[1]), (e[2], e[3])) for e in shape_edges(pts)):
                    n = math.hypot(bx - ax, by - ay)
                    if n > 0:
                        u, v = -(by - ay) / n * r, (bx - ax) / n * r
                        draw.polygon([px(q) for q in ((ax + u, ay + v), (bx + u, by + v), (bx - u, by - v), (ax - u, ay - v))], fill=p.dark)
    return numpy.asarray(im, dtype=bool)


# ---- measurements ----------------------------------------------------------------------------------------------------------
def tol_diff(a, b, tol=0.002):
    """Points of list a with no partner in list b within tol (one-to-one)."""
    left = list(b)
    miss = []
    for p in a:
        for k, q in enumerate(left):
            if abs(p[0] - q[0]) <= tol and abs(p[1] - q[1]) <= tol:
                del left[k]
                break
        else:
            miss.append(p)
    return miss


def site(v):
    return round(v["x"], 3), round(v["y"], 3)


def layer_names(board):
    """Copper layer names of the PcbDoc in stack order."""
    order, lid = [], 1
    while lid:
        order.append(re.search(r"\|LAYER%dNAME=([^|]*)" % lid, board).group(1))
        m = re.search(r"\|LAYER%dNEXT=(\d+)" % lid, board)
        lid = int(m.group(1)) if m else 0
    return order


def measure_vias(B, rep):
    pads, vias = B["pads"], B["vias"]
    geo = Counter((v["span"], round(v["size"], 4), round(v["hole"], 4)) for v in vias)
    rep["via_total"] = len(vias)
    rep["laser_total"] = sum(v["span"] in LASERS for v in vias)
    rep["buried_total"] = sum(v["span"] == BURIED for v in vias)
    rep["through_total"] = sum(v["span"] == THRU for v in vias)
    rep["via_geometry"] = [dict(span=SPAN_SHORT[k[0]], land=k[1], hole=k[2], count=c) for k, c in
                           sorted(geo.items(), key=lambda kv: (list(SPAN_SHORT).index(kv[0][0]), kv[0]))]
    at = defaultdict(set)
    for v in vias:
        at[v["span"]].add(site(v))
    s12, s23, s45, s56 = (at[s] for s in LASERS)
    s34 = at[BURIED]
    l2l5 = s23 & s34 & s45
    hdi = s12 | s23 | s34 | s45 | s56
    rep["stacked"] = dict(
        L2_L5_sites=len(l2l5), L2_L5_full_top_bottom=len(l2l5 & s12 & s56), top_l2_on_l2_l3=len(s12 & s23),
        l2_l3_on_buried=len(s23 & s34), l4_l5_on_buried=len(s45 & s34), l5_bot_on_l4_l5=len(s56 & s45), hdi_sites=len(hdi),
        hdi_sites_on_through=len(hdi & at[THRU]),
        depth_sites={str(k): c for k, c in sorted(Counter(sum(k in s for s in (s12, s23, s34, s45, s56)) for k in hdi).items())})
    rep["full_columns"] = []
    for k in sorted(l2l5 & s12 & s56):
        col = [v for v in vias if site(v) == k]
        rep["full_columns"].append(dict(x=k[0], y=k[1], net=col[0]["net"], holes={SPAN_SHORT[v["span"]]: round(v["hole"], 2) for v in col}))
    if any(len({v["net"] for v in vias if site(v) == (c["x"], c["y"])}) != 1 for c in rep["full_columns"]):
        raise ValueError("a via column holds two nets")
    thick = {name: t for _, name, t, _, _ in rc.STACK}
    rep["laser_aspect"] = {s: round(thick[n] / rc.SPANS[s][3], 2) for s, n in
                           (("Top-L2", "L1-L2"), ("L2-L3", "L2-L3"), ("L4-L5", "L4-L5"), ("L5-Bot", "L5-L6"))}
    rep["buried_aspect"] = round((thick["L3-L4"] + thick["L3-SIG"] + thick["L4-SIG"]) / rc.SPANS["L3-L4"][3], 1)

    vip, abut = [], []
    smd = [p for p in pads if p["hole"] == 0 and p["sx"] > 0 and p["layer"] in ("Top", "Bottom")]
    for v in vias:
        r = v["size"] / 2
        for p in smd:
            if p["layer"] not in (v["span"][0], v["span"][1]) or abs(p["x"] - v["x"]) > 3 or abs(p["y"] - v["y"]) > 3:
                continue
            q = pad_view(p, p["layer"])
            d, depth = pad_point_dist(q, v["x"], v["y"]), pad_inner_depth(q, v["x"], v["y"])
            if d < r - 1e-4:
                centred = math.hypot(p["x"] - v["x"], p["y"] - v["y"]) <= CENTRE_TOL
                vip.append(dict(
                    ref=p["ref"], pad=p["pad"], pad_net=p["net"], via_net=v["net"], side=p["layer"], span=SPAN_SHORT[v["span"]],
                    via_x=round(v["x"], 4), via_y=round(v["y"], 4), land=round(v["size"], 4), hole=round(v["hole"], 4),
                    position=("centred" if centred else "hole in pad" if depth >= v["hole"] / 2 - 1e-4
                              else "hole on pad edge" if d < v["hole"] / 2 - 1e-4 else "land only"),
                    pad_shape={1: "round", 2: "rect", 3: "octagon"}.get(q["shape"], str(q["shape"])),
                    pad_size="%.3f x %.3f" % (q["sx"], q["sy"]), overlap=round(r - d, 4)))
            if v["span"] == THRU:
                gap = (d if depth <= 0 else -depth) - r
                if gap < 0.005:
                    abut.append(dict(x=round(v["x"], 4), y=round(v["y"], 4), via_net=v["net"], pad="%s-%s" % (p["ref"], p["pad"]),
                                     pad_net=p["net"], side=p["layer"], land_to_pad_gap=round(gap, 4) + 0.0,
                                     hole_to_pad_gap=round(gap + r - v["hole"] / 2, 4)))
    vip.sort(key=lambda e: (rc.natkey(e["ref"] or ""), rc.padkey(e["pad"]), e["side"], e["span"], e["via_x"], e["via_y"]))
    rep["via_in_pad"] = [e for e in vip if e["span"] != "Top-Bot"]
    rep["through_vias_in_smd_pads"] = [dict(pad="%s-%s" % (e["ref"], e["pad"]), side=e["side"], net=e["via_net"], via_x=e["via_x"],
                                            via_y=e["via_y"]) for e in vip if e["span"] == "Top-Bot"]
    V = rep["via_in_pad"]
    rep["via_in_pad_summary"] = dict(
        entries=len(V), via_sites=len({(e["via_x"], e["via_y"], e["side"]) for e in V}),
        pads=len({(e["ref"], e["pad"], e["side"]) for e in V}), parts=len({e["ref"] for e in V}),
        by_side=dict(Counter(e["side"] for e in V)), by_span=dict(Counter(e["span"] for e in V)),
        by_position=dict(Counter(e["position"] for e in V)))
    rep["through_via_lands_abutting_smd_pads"] = sorted(abut, key=lambda e: (e["x"], e["y"], e["pad"]))


def measure_drills(B, outputs, rep):
    pads, vias = B["pads"], B["vias"]
    slot_pads = [p for p in pads if p["ref"] == "X1" and p["pad"] in rc.SLOTS]
    round_pads = [p for p in pads if p["hole"] > 0 and p not in slot_pads]
    rep["drill_hits_per_tool"], rep["drill_vs_board"], rep["plated_slots"] = {}, {}, []
    for suffix in rc.DRILL_SUFFIXES:
        tools, hits = excellon(os.path.join(outputs, "%s-%s" % (BASE, suffix)))
        rep["drill_hits_per_tool"][suffix] = {t: dict(size=tools[t], hits=len(h)) for t, h in sorted(hits.items())}
        rows = rep["drill_vs_board"][suffix] = {}
        spans = [(s[0], s[1]) for s in rc.SPANS.values() if s[5] == suffix]
        for t, h in sorted(hits.items()):
            if suffix == "SlotHoles.TXT":
                if any(len(p) != 4 for p in h):
                    raise ValueError("%s %s has a hit that is not a slot" % (suffix, t))
                got, want = [((a + c) / 2, (b + d) / 2) for a, b, c, d in h], [(p["x"], p["y"]) for p in slot_pads]
                for a, b, c, d in h:
                    p = min(slot_pads, key=lambda q: math.hypot(q["x"] - (a + c) / 2, q["y"] - (b + d) / 2))
                    route = math.hypot(c - a, d - b)
                    land = [sorted((q["sx"], q["sy"])) for q in (pad_view(p, "Top"), pad_view(p, "L3-SIG"))]
                    rep["plated_slots"].append(dict(
                        ref=p["ref"], pad=p["pad"], net=p["net"], x=round((a + c) / 2, 4), y=round((b + d) / 2, 4), tool=tools[t],
                        route=round(route, 4), length=round(route + tools[t], 4),
                        orientation="horizontal" if abs(b - d) < 1e-4 else "vertical" if abs(a - c) < 1e-4 else "oblique",
                        land_top="%.2f x %.2f" % tuple(land[0]), land_inner="%.2f x %.2f" % tuple(land[1])))
            else:
                if any(len(p) != 2 for p in h):
                    raise ValueError("%s %s has a slot among the round holes" % (suffix, t))
                got = h
                want = [(v["x"], v["y"]) for v in vias if v["span"] in spans and abs(v["hole"] - tools[t]) < 0.002]
                want += [(p["x"], p["y"]) for p in round_pads if suffix == "RoundHoles.TXT" and abs(p["hole"] - tools[t]) < 0.002]
            rows[t] = dict(size=tools[t], file=len(got), board=len(want), board_not_in_file=len(tol_diff(want, got)),
                           file_not_on_board=len(tol_diff(got, want)))
    rep["plated_slots"].sort(key=lambda s: s["pad"])
    rep["pad_holes"] = [dict(hole=k[0], ref=k[1], land=k[2], count=c) for k, c in sorted(Counter(
        (round(p["hole"], 4), p["ref"], round(min(q["sx"], q["sy"]), 3)) for p in round_pads for q in (pad_view(p, "Top"),)).items())]


def measure_copper(B, areas, rep):
    pads, vias, tracks = B["pads"], B["vias"], [t for t in B["tracks"] if t["poly"] == -1]
    if B["arcs"]:
        raise ValueError("%d copper arcs on the board: the width and spacing measurements do not read arcs" % len(B["arcs"]))
    rep["track_min_width_by_layer"] = {L: round(min((t["width"] for t in tracks if t["layer"] == L), default=0), 4) for L in STACK}
    rep["track_min_width_routed"] = round(min(t["width"] for t in tracks), 4)
    line, every, edges = {}, {}, {}   # layer: (gap, where) for tracks, lands and pads; for all copper; layer: Grid of the copper
    for L in STACK:
        grid = edges[L] = Grid()
        for item in layer_copper(B, areas, L):
            grid.add(shape_box(item[2]), item)
        line[L] = every[L] = (9.0, None)
        for n, (box, (net, what, shape)) in enumerate(grid.items):
            for m, (net2, what2, shape2) in grid.near((box[0] - 0.3, box[1] - 0.3, box[2] + 0.3, box[3] + 0.3)):
                if m <= n or net is not None and net == net2:
                    continue
                g = shape_gap(shape, shape2)
                if g < every[L][0]:
                    every[L] = (g, dict(layer=L, a=net, a_what=what, b=net2, b_what=what2, x=round(shape[0][0][0], 3), y=round(shape[0][0][1], 3)))
                poured = [w for w in (what, what2) if not (w in ("track", "via") or w.startswith("pad "))]
                if not poured and "track" in (what, what2) and g < line[L][0]:
                    line[L] = (g, dict(layer=L, a=net, a_what=what, b=net2, b_what=what2))
    for key, best in (("min_spacing_track_to_other_copper", line), ("gap_between_nets", every)):
        g, where = min(best.values(), key=lambda b: b[0])
        rep[key] = dict(gap=round(g, 4), where=where, by_layer={L: round(b[0], 4) if b[1] else None for L, b in best.items()})

    # holes: every via and round pad hole as a circle, the slots as two-point shapes
    holes = [(SPAN_SHORT[v["span"]], v["net"], v["span"], (((v["x"], v["y"]),), v["hole"] / 2)) for v in vias]
    holes += [("pad hole", p["net"], THRU, (((p["x"], p["y"]),), p["hole"] / 2)) for p in pads if p["hole"] > 0 and p["pad"] not in rc.SLOTS]
    holes += [("slot", s["net"], THRU, (tuple((s["x"], s["y"] + k * s["route"] / 2) for k in (-1, 1)), s["tool"] / 2)) for s in rep["plated_slots"]]
    grid, pair, best = Grid(), {}, (9.0, None)
    for h in holes:
        grid.add(shape_box(h[3]), h)
    projected = []
    for n, (box, (kind, net, span, shape)) in enumerate(grid.items):
        for m, (kind2, net2, span2, shape2) in grid.near((box[0] - 0.8, box[1] - 0.8, box[2] + 0.8, box[3] + 0.8)):
            if m <= n:
                continue
            g = shape_gap(shape, shape2)
            shared = any(span_has(span, L) and span_has(span2, L) for L in STACK)
            if shape[0][0] == shape2[0][0] or math.dist(shape[0][0], shape2[0][0]) < 0.001:
                continue   # one column
            if not shared:
                if g < rc.DRILL_SPACING_INTENDED:
                    projected.append((g, (net, kind, shape), (net2, kind2, shape2)))
                continue
            key = " / ".join(sorted((kind, kind2)))
            pair[key] = min(pair.get(key, 9.0), round(g, 4))
            if g < best[0]:
                best = (g, dict(a=kind, b=kind2, a_xy=[round(c, 3) for c in shape[0][0]], b_xy=[round(c, 3) for c in shape2[0][0]]))
    rep["min_hole_to_hole"] = dict(gap=round(best[0], 4), where=best[1], by_pair=dict(sorted(pair.items())))
    rep["different_net_projected_hole_overlaps"], seen = [], set()
    for g, a, b in sorted(projected, key=lambda e: (round(e[0], 6), e[1][2][0], e[2][2][0])):
        (ax, ay), (bx, by) = a[2][0][0], b[2][0][0]
        key = frozenset((round(ax, 3), round(ay, 3), round(bx, 3), round(by, 3)))
        if a[0] != b[0] and key not in seen:   # one row per place: a stack meets its neighbour with several drills
            seen.add(key)
            rep["different_net_projected_hole_overlaps"].append(dict(
                a_net=a[0], a_span=a[1], a_xy=[round(ax, 3), round(ay, 3)], b_net=b[0], b_span=b[1], b_xy=[round(bx, 3), round(by, 3)],
                centre_distance=round(math.hypot(ax - bx, ay - by), 4), hole_overlap=round(-g, 4)))

    # hole walls to other-net copper on every layer the hole passes
    wall = {k: (9.0, None) for k in ("laser", "buried", "through_via", ("plane", "laser"), ("plane", "through_via"), ("plane", "pin"))}
    for kind, net, span, shape in holes:
        group = rc.SPANS[kind][6].replace("through", "through_via") if kind in rc.SPANS else "pin"
        for L in STACK:
            if not span_has(span, L):
                continue
            for _, (net2, what2, shape2) in edges[L].near(shape_box(shape, 0.5)):
                key = group if what2 == "track" else ("plane", group) if L in PLANES and what2.endswith("_PLANE") else None
                if key not in wall or net2 == net:
                    continue
                g = shape_gap(shape, shape2)
                if g < wall[key][0]:
                    wall[key] = (g, dict(layer=L, hole=kind, hole_net=net, net=net2, x=round(shape[0][0][0], 3), y=round(shape[0][0][1], 3)))
    if any(w is None for _, w in wall.values()):
        raise ValueError("no other-net copper found near one kind of hole: %s" % wall)
    rep["hole_wall_to_other_net_track"] = {k: dict(gap=round(g, 4), where=w) for k, (g, w) in wall.items() if isinstance(k, str)}
    rep["hole_wall_to_plane"] = {k[1]: dict(gap=round(g, 4), where=w) for k, (g, w) in wall.items() if not isinstance(k, str)}

    usb = [t for t in tracks if t["net"] in rc.USB_PAIR["nets"]]
    rep["usb_widths"] = {L: sorted({round(t["width"], 4) for t in usb if t["layer"] == L}) for L in STACK if any(t["layer"] == L for t in usb)}
    rep["usb_track_length"] = {n: round(sum(math.hypot(t["x2"] - t["x1"], t["y2"] - t["y1"]) for t in usb if t["net"] == n), 3)
                               for n in rc.USB_PAIR["nets"]}
    rep["usb_vias"] = [dict(net=v["net"], span=SPAN_SHORT[v["span"]], x=round(v["x"], 3), y=round(v["y"], 3)) for v in vias
                       if v["net"] in rc.USB_PAIR["nets"]]
    along = defaultdict(float)
    for a in usb:
        for b in usb:
            if a["net"] != rc.USB_PAIR["nets"][0] or b["net"] != rc.USB_PAIR["nets"][1] or a["layer"] != b["layer"]:
                continue
            la, lb = math.hypot(a["x2"] - a["x1"], a["y2"] - a["y1"]), math.hypot(b["x2"] - b["x1"], b["y2"] - b["y1"])
            if min(la, lb) < 1e-6:
                continue
            ux, uy = (a["x2"] - a["x1"]) / la, (a["y2"] - a["y1"]) / la
            if abs(ux * (b["y2"] - b["y1"]) - uy * (b["x2"] - b["x1"])) / lb > 0.01:
                continue
            t1, t2 = (((b["x" + k] - a["x1"]) * ux + (b["y" + k] - a["y1"]) * uy) for k in "12")
            run = min(la, max(t1, t2)) - max(0.0, min(t1, t2))
            gap = abs((b["y1"] - a["y1"]) * ux - (b["x1"] - a["x1"]) * uy) - a["width"] / 2 - b["width"] / 2
            if run > 0 and gap < 1.0:
                along["%s %.4f" % (a["layer"], round(gap, 4))] += run
    rep["usb_coupled_length_by_gap"] = {k: round(v, 3) for k, v in sorted(along.items(), key=lambda kv: -kv[1])}


def measure_mask(B, areas, outputs, rep):
    rep["openings"] = {}
    rep["mask_over_through_vias"], rep["mask_bridges"], rep["mask_expansion"], cover = {}, {}, {}, []
    for ext in rc.OPENINGS:
        rep["openings"][ext] = len(flashes(gerber(os.path.join(outputs, "%s.%s" % (BASE, ext)))))
    for side, ext in (("Top", "GTS"), ("Bottom", "GBS")):
        pads = [p for p in B["pads"] if pad_on_layer(p, side) and pad_view(p, side)["sx"] > 0]
        spots = defaultdict(list)
        for p in pads:
            spots[(round(p["x"], 2), round(p["y"], 2))].append(p)
        grid, grown = Grid(), defaultdict(Counter)
        for x, y, shape in flashes(gerber(os.path.join(outputs, "%s.%s" % (BASE, ext)))):
            own = [p for i in (-1, 0, 1) for j in (-1, 0, 1)
                   for p in spots.get((round(round(x, 2) + i / 100, 2), round(round(y, 2) + j / 100, 2)), ())
                   if abs(p["x"] - x) < 0.002 and abs(p["y"] - y) < 0.002]
            if len(own) != 1:
                raise ValueError("%s: the opening at %.4f / %.4f lies on %d pads" % (ext, x, y, len(own)))
            box, pad = shape_box(shape), shape_box(pad_convex(own[0], side))
            grow = {round((box[k + 2] - box[k] - pad[k + 2] + pad[k]) / 2, 3) + 0.0 for k in (0, 1)}
            if max(grow) - min(grow) > 0.0015:
                raise ValueError("%s: the opening of %s-%s does not follow its pad: %s" % (ext, own[0]["ref"], own[0]["pad"], sorted(grow)))
            grown[own[0]["ref"] or "fiducial"][round(max(grow), 2 if max(grow) > 0.045 else 3)] += 1
            grid.add(box, (own[0], shape))
        usual = Counter(k for c in grown.values() for k in c).most_common(1)[0][0]
        rep["mask_expansion"][side] = {"*": usual, **{r: sorted(c)[0] if len(c) == 1 else sorted(c)
                                                      for r, c in sorted(grown.items()) if set(c) != {usual}}}
        gaps = []
        for n, (box, (p, shape)) in enumerate(grid.items):
            for m, (q, shape2) in grid.near((box[0] - 0.2, box[1] - 0.2, box[2] + 0.2, box[3] + 0.2)):
                if m > n:
                    gaps.append((shape_gap(shape, shape2), "%s-%s" % (p["ref"], p["pad"]), "%s-%s" % (q["ref"], q["pad"])))
        gaps.sort()
        apart = [g for g in gaps if g[0] >= 0.001]
        least = [g for g in apart if g[0] < apart[0][0] + 0.0005]
        rep["mask_bridges"][side] = dict(min=round(apart[0][0], 4), at_min=len(least), where=["%s / %s" % g[1:] for g in least],
                                         touching=["%s / %s" % g[1:] for g in gaps if g[0] < 0.001])
        reached = []
        for v in B["vias"]:
            if v["span"] == THRU:
                dot = (((v["x"], v["y"]),), v["size"] / 2)
                for _, (p, shape) in grid.near(shape_box(dot, 0.01)):
                    g = shape_gap(dot, shape)
                    if g <= 1e-4:
                        reached.append(dict(x=round(v["x"], 4), y=round(v["y"], 4), via_net=v["net"], opening_pad="%s-%s" % (p["ref"], p["pad"]),
                                            hole_margin=round(g + (v["size"] - v["hole"]) / 2, 4)))
        rep["mask_over_through_vias"][side] = dict(openings=len(grid.items), through_via_lands_reached=sorted(
            reached, key=lambda e: (e["hole_margin"], e["x"], e["opening_pad"])))
        near = {}
        for net, what, shape in layer_copper(B, areas, side):
            for n, (p, opening) in grid.near(shape_box(shape, 0.05)):
                if net is not None and net == p["net"] or what == "pad %s-%s" % (p["ref"], p["pad"]):
                    continue
                g = shape_gap(shape, opening)
                key = (net, "%s-%s" % (p["ref"], p["pad"]))
                if g < 0.05 and (key not in near or g < near[key]["cover"]):
                    near[key] = dict(side=side, track_net=net, opening_pad=key[1], opening_net=p["net"], cover=round(g, 4), what=what)
        cover += near.values()
    cover.sort(key=lambda c: (c["cover"], c["opening_pad"]))
    rep["mask_cover_different_net"] = dict(min=cover[0]["cover"], worst=cover)


def plane_webs(plot, B, layer, net):
    """Copper left between the clearances of a plane plot, and what the plane keeps when every web below the limit is removed."""
    import numpy as np
    from scipy import ndimage
    clear = []
    for p in plot.prims:
        if p.kind == "R" and not p.dark:
            pts = np.array(contour_points(p))
            clear.append((pts, np.roll(pts, -1, axis=0), (*pts.min(axis=0), *pts.max(axis=0))))

    def reach(points, a, b):
        ab = b - a
        t = np.clip(((points[:, None] - a) * ab).sum(2) / np.maximum((ab * ab).sum(1), 1e-18), 0, 1)
        return np.sqrt(((a + t[..., None] * ab - points[:, None]) ** 2).sum(2)).min()
    grid, webs = Grid(), []
    for c in clear:
        grid.add(c[2], c)
    for n, (box, (pts, nxt, _)) in enumerate(grid.items):
        for m, (pts2, nxt2, _) in grid.near((box[0] - 0.2, box[1] - 0.2, box[2] + 0.2, box[3] + 0.2)):
            if m > n:
                webs.append((float(min(reach(pts, pts2, nxt2), reach(pts2, pts, nxt))), [round(float(v), 2) for v in pts.mean(axis=0)]))
    webs = sorted(w for w in webs if w[0] > 1e-6)
    scale = 100
    copper = paint(plot, (0, 0, rc.BOARD_WIDTH, rc.BOARD_HEIGHT), scale)
    kept = ndimage.distance_transform_edt(copper) > rc.PLANE_WEB_MAY_OPEN / 2 * scale
    kept = ndimage.distance_transform_edt(~kept) <= rc.PLANE_WEB_MAY_OPEN / 2 * scale
    label, _ = ndimage.label(kept)
    main = np.bincount(label.ravel())[1:].argmax() + 1
    cut = []
    joined = [(v["x"], v["y"], v["size"] / 2) for v in B["vias"] if v["net"] == net and span_has(v["span"], layer)]
    joined += [(p["x"], p["y"], min(pad_view(p, layer)["sx"], pad_view(p, layer)["sy"]) / 2)
               for p in B["pads"] if p["net"] == net and p["layer"] == "Multi"]
    for x, y, r in joined:
        n = int((r + 0.02) * scale)
        u, v = round(x * scale), round(y * scale)
        if not (label[max(v - n, 0):v + n + 1, max(u - n, 0):u + n + 1] == main).any():
            cut.append([round(x, 3), round(y, 3)])
    return dict(min=round(webs[0][0], 4), where=webs[0][1], under_limit=sum(w[0] < rc.PLANE_WEB_MAY_OPEN for w in webs), cut_off=cut)


def measure(pcb=PCB, outputs=OUTPUTS):
    """The whole report of one board and its export; see the docstring and release_constants.py."""
    md5, sha256 = rc.digests(pcb)
    rep = {"source": dict(pcb=os.path.basename(pcb), md5=md5, sha256=sha256, size=os.path.getsize(pcb))}
    B, areas = read_board(pcb), read_areas(pcb)
    rep["layer_order"] = layer_names(B["board"])
    measure_vias(B, rep)
    measure_drills(B, outputs, rep)
    measure_copper(B, areas, rep)
    measure_mask(B, areas, outputs, rep)
    x0, y0, x1, y1 = rep["outline"] = gm_box(os.path.join(outputs, BASE + ".GM"))
    rep["copper_to_edge"], rep["plane_webs"] = {}, {}
    for ext, layer in rc.COPPER_PLOTS.items():
        plot = gerber(os.path.join(outputs, "%s.%s" % (BASE, ext)))
        b = dark_box(plot)
        rep["copper_to_edge"][layer] = dict(zip(rc.EDGES, (round(v, 4) for v in (b[0] - x0, b[1] - y0, x1 - b[2], y1 - b[3]))))
        if layer in PLANES:
            rep["plane_webs"][layer] = plane_webs(plot, B, layer, PLANES[layer][1])
    return rep


def gm_box(path):
    """The box the outline plot draws, measured on the line centres."""
    pts = [q for p in gerber(path).prims if p.kind == "D" for q in (p.at[1:3], p.at[3:5])]
    return [min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)]


def main():
    pcb = sys.argv[sys.argv.index("--pcb") + 1] if "--pcb" in sys.argv else PCB
    outputs = sys.argv[sys.argv.index("--outputs") + 1] if "--outputs" in sys.argv else OUTPUTS
    release = (os.path.abspath(pcb), os.path.abspath(outputs)) == (os.path.abspath(PCB), os.path.abspath(OUTPUTS))
    try:
        if release:
            rc.check_board(pcb)
            lost = [f for f in rc.CAM_FILES if not os.path.isfile(os.path.join(outputs, f))]
            if lost:
                raise ValueError("%d plot or drill files are missing, %s first: export the board" % (len(lost), lost[0]))
            old = [f for f in rc.CAM_FILES if os.path.getmtime(os.path.join(outputs, f)) < os.path.getmtime(pcb)]
            if old:
                raise ValueError("%d plots are older than the board, %s first: export again" % (len(old), old[0]))
        rep = measure(pcb, outputs)
        if release:
            rc.check_facts(rep)
            wrong = ["%s %s" % (s, tool) for s, tools in rep["drill_vs_board"].items() for tool, r in tools.items()
                     if r["board_not_in_file"] or r["file_not_on_board"] or r["file"] != r["board"]]
            if wrong:
                raise ValueError("drill files that do not match the board hole by hole: %s" % ", ".join(wrong))
    except (ValueError, OSError) as exc:
        print("FAB FACTS REFUSED: %s" % exc)
        return 1
    for k, v in rep.items():
        long = isinstance(v, list) and len(v) > 12 and release
        print(k, "=", "%d entries" % len(v) if long else json.dumps(v))
    if release:
        with open(rc.FACTS + ".new", "w", encoding="ascii", newline="\n") as handle:
            json.dump(rep, handle, indent=1)
            handle.write("\n")
        os.replace(rc.FACTS + ".new", rc.FACTS)
        print("FAB FACTS written: tools/%s, SHA-256 %s" % (os.path.basename(rc.FACTS), rc.digests(rc.FACTS)[1][:16]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
