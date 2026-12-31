# -*- coding: utf-8 -*-
"""package_fabrication_release.py: check the Fab B Rev 2 export, write FAB_NOTES.txt and VIA_IN_PAD.csv, and pack the PCBWay fabrication ZIP.

    python -B tools/package_fabrication_release.py            # all checks, then the three files in fabrication/
    python -B tools/package_fabrication_release.py --check    # all checks and texts, but nothing is kept

Order of a release: save the board, design rule check, Gerbers, drills (all in Altium), paste the hashes into release_constants.py, run
check_export.py and fab_facts.py, then this script, then the assembly script (generate_jlcpcb_assembly.py), then leak_scan.py on both packages.

READ-ONLY on the board and the export. Nothing is packed unless every step passes; a refusal says what is wrong and ends with exit code 1:
    export     check_export.py: DRC, order in time, headers, layers, outline, openings, copper as pictures, drills, slots, .LDP, .DRR
    gates      component bodies, mating directions of the connectors, part data of the board against the schematics
    facts      fab_facts.measure() on this export, with its own Gerber and drill readers, equal to tools/fab_facts.json
    numbers    drills one to one, vias at pads, mask bridges and touching openings, planes, USB pair: what the notes state
    copper     every pour plotted, no copper in the keep-out areas under X3, no thermal gap at the supply and exposed pads
    legend     board marks, every text, line and polarity dot printed and nothing else, smallest text and line, no ink on a mask opening
    Rev 4      which plots differ from the released Rev 4 package, and which part explains each changed mask opening
    notes      release_constants.note_problems(), hashes, line ends
    ZIP        packed in a staging folder, read back, then moved: no order number, price or local path in any entry

Every number in the notes is measured here or by fab_facts.py, or is a limit from release_constants.py. Text that states a decision, not a
measurement, stands in build_notes()."""
import argparse
import csv
import datetime
import io
import json
import math
import os
import re
import sys
import tempfile
import zipfile
from collections import Counter, defaultdict

import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"   # for the gates, which start KiCad's Python
HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.join(HERE, "route", "expert", "silk"), os.path.join(HERE, "route", "expert"), HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import fab_facts as ff            # noqa: E402
import release_constants as rc    # noqa: E402

GERBER_EXT = [e for e, _ in rc.GERBERS]
OUTER = {"Top": ("GTL", "GTS", "GTO"), "Bottom": ("GBL", "GBS", "GBO")}   # copper, mask and legend plot of a side

# what the drawn board must give; everything else is compared with release_constants.py
KEEPOUTS = {"Top": 9}                    # keep-out fills on copper layers: all under the card socket X3
TOUCHING = {"Top": ["X1-MP1 / X1-MS1", "X1-MP4 / X1-MS2"], "Bottom": []}   # openings that meet: shell pads and slots of X1, both GND
MASK_1TO1 = "U1"                         # its openings have the size of the pads
SOLID_NETS = {"PWR_SW", "PWR_SWAB3", "PWR_SWCD3", "USB5V0", "VBATT", "VCC1V0", "VCC1V8", "VCC3V3", "VU"}
SOLID_PADS = {"U2-EP", "U8-29"}          # joined to their pour without a thermal gap: high current, heat
EARLIER_PACKAGE = "Zulu_A7_HDI_Optimized_PCBWay_Fabrication_2026-10-07"   # what PCBWay built before
BIGGER_BIT = 0.05                        # mm, by which PCBWay drilled most vias of the earlier HDI board larger than ordered
USB_TRIM = 0.005                         # mm, line width PCBWay may trim on the USB pair (it took 0.0032 mm on the earlier board)
THERMAL_GAP = 0.20                       # mm, of the relief rules
LEGEND_THIN = {"X4": (0.12, 5)}          # part: (line width, lines) under the legend minimum
MOVED_THT = {"J1"}                       # moved since Rev 4 and not on the CPL
RESIZED = "C0603"                        # pattern whose lands were cut since Rev 4

# against the released Rev 4: the same picture, or a different one. A stale or a wrong file ends up in the wrong group
SAME_AS_REV4 = {"GM", "SlotHoles.TXT", "LDP"}
NEW_SINCE_REV4 = (set(GERBER_EXT) | set(rc.DRILL_SUFFIXES)) - SAME_AS_REV4

FILL_REQUEST = "copper fill by plating, flat"
CSV_HEAD = ("ref", "pad", "net", "pad_side", "via_span", "hole_mm", "land_mm", "via_x_mm", "via_y_mm", "hole_vs_pad", "land_overlap_mm",
            "pad_shape", "pad_size_mm", "fill_request")


def out(ext):
    """Path of a file of the export: 'GTL', 'LDP' or a drill suffix such as 'RoundHoles.TXT'."""
    return os.path.join(rc.OUTPUTS, "%s%s%s" % (rc.BASE, "-" if "Holes" in ext else ".", ext))


def refuse(topic, problems):
    """ValueError with all problems of a step, if there is one."""
    if problems:
        raise ValueError("%s: %s" % (topic, "; ".join(problems)))


# ---- export, gates, facts --------------------------------------------------------------------------------------------------
def check_export_folder():
    """check_export.py on the output folder; returns the number of rules the DRC ran."""
    import check_export
    rows = check_export.check(show=lambda _: None)
    refuse("export, %d of %d checks fail (tools/check_export.py lists all)" % (sum(1 for r in rows if not r[0]), len(rows)),
           ["%s: %s" % (topic, text) for good, topic, text in rows if not good][:6])
    topics = {topic for _, topic, _ in rows}
    refuse("export", ["check_export.py ran no check on %s" % t for t in
                      ("board", "files", "order", "drc", "header", "layers", "outline", "openings", "copper", "fiducials", "drills", "slots")
                      if t not in topics])
    rules = re.search(r"\b(\d+) rules\b", next(text for _, topic, text in rows if topic == "drc"))
    if not rules:
        raise ValueError("export: check_export.py does not say how many rules the DRC ran")
    return int(rules.group(1))


def check_gates(pcb=rc.PCB):
    """Bodies, mating directions, part data. The gates' working files go to a temporary folder."""
    import mating_gate
    import param_sync_gate
    import release_body_gate
    with tempfile.TemporaryDirectory() as tmp:
        try:
            release_body_gate.gate(pcb, out=os.path.join(tmp, "bodies"), quiet=True)
            mating_gate.gate(pcb, out=os.path.join(tmp, "mating"), quiet=True)
        except RuntimeError as exc:
            raise ValueError("gates: %s" % exc) from None
    stale = param_sync_gate.refusal(os.path.dirname(pcb), pcb)
    if stale:
        raise ValueError("gates: %s" % stale)


def read_facts():
    """fab_facts.measure() on this export, after a comparison with tools/fab_facts.json, which the assembly script reads."""
    facts = json.loads(json.dumps(rc.check_facts(ff.measure())))
    if not os.path.isfile(rc.FACTS):
        raise ValueError("facts: no tools/fab_facts.json; run tools/fab_facts.py")
    with open(rc.FACTS, encoding="ascii") as handle:
        saved = json.load(handle)
    differ = sorted(k for k in set(facts) | set(saved) if facts.get(k) != saved.get(k))
    refuse("facts", ["tools/fab_facts.json is not of this board and export (differs in %s); run tools/fab_facts.py" % ", ".join(differ[:5])]
           if differ else [])
    return facts


def check_numbers(F):
    """The measured values that the notes state as facts of the drawing."""
    bad = []
    want = {(s, t): v[:2] for s, tools in rc.DRILLS.items() for t, v in tools.items()}
    got = {(s, t): r for s, tools in F["drill_vs_board"].items() for t, r in tools.items()}
    if set(got) != set(want):
        bad.append("drill tools %s, expected %s" % (sorted(got), sorted(want)))
    for k in sorted(set(got) & set(want)):
        r = got[k]
        if (r["file"], r["board"]) != (want[k][1],) * 2 or r["board_not_in_file"] or r["file_not_on_board"] or abs(r["size"] - want[k][0]) > 0.0011:
            bad.append("%s %s: %d holes in the file, %d on the board, %d missing, %d too many" % (*k, r["file"], r["board"],
                                                                                              r["board_not_in_file"], r["file_not_on_board"]))
    if F["layer_order"] != ["Top Layer", *rc.LAYERS[1:5], "Bottom Layer"]:
        bad.append("layer order %s" % F["layer_order"])
    if max(abs(a - b) for a, b in zip(F["outline"], rc.OUTLINE)) > 0.001:
        bad.append("outline %s" % F["outline"])
    pair = rc.USB_PAIR
    if F["usb_widths"] != {pair["layer"]: [pair["width"]]} or F["usb_vias"] or usb_gap(F) != pair["gap"] \
            or tuple(F["usb_track_length"][n] for n in pair["nets"]) != pair["length"]:
        bad.append("USB pair: widths %s, vias %s, gap %s, lengths %s" % (F["usb_widths"], F["usb_vias"], usb_gap(F), F["usb_track_length"]))
    at = {(v["via_net"], v["x"], v["y"], side, v["opening_pad"]) for side, m in F["mask_over_through_vias"].items()
          for v in m["through_via_lands_reached"]}
    due = {(net, x, y, side, pad) for net, x, y, side, pads in rc.TANGENT_VIAS for pad in pads}
    if at != due:
        bad.append("mask openings that reach a through via: %s, expected %s" % (sorted(at - due) or "none more", sorted(due - at) or "no other"))
    for side, m in F["mask_bridges"].items():
        if sorted(m["touching"]) != TOUCHING[side]:
            bad.append("mask openings that meet on %s: %s, expected %s" % (side, m["touching"], TOUCHING[side]))
        if m["min"] < rc.MASK_BRIDGE - 0.0005:
            bad.append("mask bridge of %.4f mm on %s (%s)" % (m["min"], side, m["where"][0]))
    if len({s["*"] for s in F["mask_expansion"].values()}) != 1:
        bad.append("the usual mask expansion differs between the sides: %s" % F["mask_expansion"])
    if F["mask_expansion"]["Top"].get(MASK_1TO1) != 0:
        bad.append("%s's openings are not 1:1" % MASK_1TO1)
    if F["mask_cover_different_net"]["min"] < rc.MASK_EXPANSION_MIN:
        bad.append("an opening %.4f mm from copper of another net" % F["mask_cover_different_net"]["min"])
    for layer, w in F["plane_webs"].items():
        if w["cut_off"]:
            bad.append("%s: without the thin webs %s would lose the plane" % (layer, w["cut_off"][:3]))
    refuse("numbers", bad)


def check_named(F, board):
    """What the notes say in words about single parts: who is nearest to the edge, and that the pads whose openings meet are GND."""
    edge = rc.copper_to_edge()
    bad = ["the copper nearest to the %s edge on %s is %s, not %s" % (e, layer, edge[layer][e][1], ref)
           for layer, e, ref in (("Top", "south", "X4-MP"), ("Bottom", "west", "C78-")) if not edge[layer][e][1].startswith("pad " + ref)]
    meet = {n for pair in F["mask_bridges"]["Top"]["touching"] for n in pair.split(" / ")}
    nets = {p["net"] for p in board["pads"] if "%s-%s" % (p["ref"], p["pad"]) in meet}
    if nets != {"GND"}:
        bad.append("the pads whose openings meet are on %s, not GND only" % sorted(map(str, nets)))
    refuse("numbers", bad)


def usb_gap(F):
    """The gap the pair keeps over most of its length."""
    return float(max(F["usb_coupled_length_by_gap"].items(), key=lambda e: e[1])[0].split()[1])


# ---- copper ----------------------------------------------------------------------------------------------------------------
def regions_only(plot):
    return ff.Plot(plot.name, [p for p in plot.prims if p.kind == "R"], plot.shapes, plot.text)


def check_pours(plots, areas, scale=25):
    """Every named pour of the two outer layers is dark on its plot. Returns {side: {polygon name: mm2}}."""
    x0, y0, x1, y1 = rc.OUTLINE
    found, bad = {}, []
    for side in OUTER:
        dark = ff.paint(regions_only(plots[OUTER[side][0]]), rc.OUTLINE, scale)
        mine = defaultdict(list)
        for a in areas:
            if a["layer"] == side and a["name"]:
                mine[a["name"]].append(a)
        found[side] = {}
        if not mine:
            bad.append("the board has no pour on %s" % side)
        for name, parts in mine.items():
            im = Image.new("1", dark.shape[::-1], 0)
            draw = ImageDraw.Draw(im)
            for a in sorted(parts, key=lambda a: -polygon_area(a["pts"])):   # an island lies in a hole of a larger part
                for ring, ink in [(a["pts"], 1)] + [(h, 0) for h in a["holes"]]:
                    draw.polygon([((x - x0) * scale, (y - y0) * scale) for x, y in ring], fill=ink)
            due = np.asarray(im, dtype=bool)
            core = due[1:-1, 1:-1] & due[2:, 1:-1] & due[:-2, 1:-1] & due[1:-1, 2:] & due[1:-1, :-2]   # without the rounded rim
            lost = core & ~dark[1:-1, 1:-1]
            if lost.sum() > 0.001 * core.sum():
                r, c = np.argwhere(lost)[0]
                bad.append("pour %s on %s is not plotted at %.2f / %.2f: repour and export again" % (name, side, x0 + c / scale, y0 + r / scale))
            found[side][name] = sum(polygon_area(a["pts"]) - sum(polygon_area(h) for h in a["holes"]) for a in parts)
    refuse("copper", bad)
    return found


def polygon_area(ring):
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:] + ring[:1]))) / 2


def check_keepouts(plots, fills):
    """No copper of any kind inside the keep-out fills: the export must not plot the fills themselves."""
    bad = []
    for side in OUTER:
        boxes = [b for layer, b in fills if layer == side]
        if len(boxes) != KEEPOUTS.get(side, 0):
            bad.append("%d keep-out areas on %s, expected %d" % (len(boxes), side, KEEPOUTS.get(side, 0)))
        for x0, y0, x1, y1 in boxes:
            dark = ff.paint(plots[OUTER[side][0]], (x0 + 0.02, y0 + 0.02, x1 - 0.02, y1 - 0.02), 100)
            if dark.any():
                bad.append(".%s has copper on %.0f %% of the keep-out area %.2f / %.2f to %.2f / %.2f" % (
                    OUTER[side][0], 100 * dark.mean(), x0, y0, x1, y1))
    refuse("copper", bad)
    return len(fills)


def _inside(ring, x, y):
    hit = np.zeros(x.shape, bool)
    for (ax, ay), (bx, by) in zip(ring, ring[1:] + ring[:1]):
        if ay != by:
            hit ^= ((ay > y) != (by > y)) & (x < (bx - ax) * (y - ay) / (by - ay) + ax)
    return hit


def _rim(shape, step=0.02):
    """Points on the rim of a convex pad (x, y, and the outward direction) every step mm."""
    pts, r = shape
    rows = []
    if len(pts) == 1:
        n = max(8, int(2 * math.pi * r / step))
        for k in range(n):
            u, v = math.cos(2 * math.pi * k / n), math.sin(2 * math.pi * k / n)
            rows.append((pts[0][0] + r * u, pts[0][1] + r * v, u, v))
        return np.array(rows)
    if len(pts) > 2 and sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1])) < 0:
        pts = pts[::-1]
    for a, b in zip(pts, pts[1:] + pts[:1]):
        size = math.hypot(b[0] - a[0], b[1] - a[1])
        n = int(size / step)
        for k in range(n):
            f, u, v = (k + 0.5) / n, (b[1] - a[1]) / size, -(b[0] - a[0]) / size
            rows.append((a[0] + (b[0] - a[0]) * f + r * u, a[1] + (b[1] - a[1]) * f + r * v, u, v))
    return np.array(rows)


def check_solid_pads(plots, board, areas, nets=frozenset(SOLID_NETS), names=frozenset(SOLID_PADS)):
    """The supply pads and the exposed pads stand in their pour without a thermal gap: first the design rules, then the plot. Where the pour of
    the pad's own net lies just outside the width of a thermal gap, the plot must also be dark within that width. Returns the pads that touch
    their pour."""
    bad = []
    rules = {r["NAME"]: r for r in board["rules"] if r["RULEKIND"] == "PolygonConnect"}
    for name, rx, want in (("PolygonConnect_PWR", r"InNet\('([^']+)'\)", SOLID_NETS), ("PolygonConnect_GND_EP", r"Name = '([^']+)'", SOLID_PADS)):
        r = rules.get(name, {})
        if r.get("CONNECTSTYLE") != "Direct" or r.get("ENABLED") != "TRUE" or set(re.findall(rx, r.get("SCOPE1EXPRESSION", ""))) != want:
            bad.append("design rule %s is missing, off, not Direct, or covers other pads than %s" % (name, ", ".join(sorted(want))))
    proven = set()
    for p in board["pads"]:
        name, side = "%s-%s" % (p["ref"], p["pad"]), p["layer"]
        if side not in OUTER or not (p["net"] in nets or name in names):
            continue
        shape = ff.pad_convex(p, side)
        rim = _rim(shape)
        far = rim[:, :2] + rim[:, 2:] * (THERMAL_GAP + 0.06)
        own = np.zeros(len(rim), bool)
        for a in areas:
            if a["layer"] == side and a["net"] == p["net"] and a["name"]:
                hit = _inside(a["pts"], far[:, 0], far[:, 1])
                for h in a["holes"] if hit.any() else ():
                    hit &= ~_inside(h, far[:, 0], far[:, 1])
                own |= hit
        if own.sum() * 0.02 < 0.12:   # the pour does not reach this pad, or only a corner of it
            continue
        box = ff.shape_box(shape, 0.3)
        dark = ff.paint(plots[OUTER[side][0]], box, 100)
        share = []   # of the rim, dark within the width of a thermal gap and right at the pad
        for off in (THERMAL_GAP - 0.05, 0.03):
            c, r = ((rim[own][:, :2] + rim[own][:, 2:] * off - box[:2]) * 100).round().astype(int).T
            share.append(dark[r, c].mean())
        if share[0] < 0.75:
            bad.append("%s (%s, %s) has a gap to its pour around %.0f %% of the rim" % (name, p["net"], side, 100 * (1 - share[0])))
        elif share[1] > 0.75:   # else the outline of the pour ends just beside the pad, and a track joins them
            proven.add(name)
    bad += ["%s does not stand in its pour" % n for n in sorted(names - proven)]
    refuse("copper", bad)
    return proven


def component_rings(board):
    """Smallest ring of the component holes: [(ring mm, 'REF-PAD', layer, land mm, hole mm)], the smallest first."""
    rows = []
    for p in board["pads"]:
        if p["hole"] > 0:
            for layer in rc.LAYERS:
                q = ff.pad_view(p, layer)
                if q["sx"] > 0:
                    rows.append((ff.pad_inner_depth(q, p["x"], p["y"]) - p["hole"] / 2, "%s-%s" % (p["ref"], p["pad"]), layer,
                                 min(q["sx"], q["sy"]), p["hole"]))
    return sorted(rows)


# ---- legend ----------------------------------------------------------------------------------------------------------------
def legend_differences(plot, layer, texts, lines, box):
    """A legend plot against the texts, lines and polarity dots that the board shows on this overlay: what is not printed, and ink that
    belongs to none of them. box(text) is the area of a text; at least one stroke per letter must lie in it."""
    ink, due, areas, bad = ff.Grid(), ff.Grid(), [], []
    strokes = [s for p in plot.prims if p.kind != "R" for s in ff.pieces(plot, p)]   # areas are refused in check_legend()
    for s in strokes:
        ink.add(ff.shape_box(s), s)

    def on(grid, x, y):
        return any(ff.shape_gap((((x, y),), 0.0), s) <= 0.01 for _, s in grid.near((x, y, x, y)))
    for q in lines:
        if q["layer"] != layer:
            continue
        if q["kind"] == "dot":   # drawn as a ring whose line is as wide as its radius: look on that line, not in the centre
            shape, look = (((q["x"], q["y"]),), q["r"]), [(q["x"] + q["r"] / 2 * u, q["y"] + q["r"] / 2 * v) for u, v in ((1, 0), (0, 1), (-1, 0), (0, -1))]
        else:
            ends = (q["x1"], q["y1"]), (q["x2"], q["y2"])
            shape, look = (ends, q["w"] / 2), [tuple(a + (b - a) * f for a, b in zip(*ends)) for f in (0, 0.25, 0.5, 0.75, 1)]
        due.add(ff.shape_box(shape, 0.02), shape)
        if not all(on(ink, *p) for p in look):
            bad.append("the %s of %s at %.2f / %.2f is not on the plot" % (q["kind"], q["ref"] or "the board", *look[0]))
    for t in texts:
        if t["layer"] == layer:
            areas.append(box(t))
            if sum(1 for _ in ink.near(areas[-1])) < len(t["text"].replace(" ", "")):
                bad.append("the text %r is not on the plot" % t["text"])
    for pts, _ in strokes:
        x, y = (sum(p[k] for p in pts) / len(pts) for k in (0, 1))
        if not any(b[0] - 0.1 <= x <= b[2] + 0.1 and b[1] - 0.1 <= y <= b[3] + 0.1 for b in areas) and not on(due, x, y):
            bad.append("ink at %.2f / %.2f that is no text, line or dot of the board" % (x, y))
    return bad


def check_legend(plots, pcb=rc.PCB):
    """Marks, smallest text and line, the plots against the board, and no ink on a mask opening. Returns (text height, text line, line)
    minimums and the thin lines."""
    import sk
    texts, lines = sk.overlay(pcb)
    shown = [t for t in texts if t["shown"] and t["text"].strip()]
    bad = []
    for side, mark in rc.BOARD_MARKS.items():
        n = sum(1 for t in shown if t["text"] == mark and t["layer"] == side + " Overlay" and not t["ref"])
        if n != 1:
            bad.append("the mark %r stands %d times on %s" % (mark, n, side))
    marks = set(rc.BOARD_MARKS.values())
    bad += ["an old mark %r" % t["text"] for t in shown if re.match(r"(ZULU|REV)\b", t["text"], re.I) and t["text"] not in marks]
    height, line = rc.LEGEND_MIN
    bad += ["text %r is %.2f mm high with %.3f mm lines" % (t["text"], t["h"], t["w"]) for t in shown
            if t["h"] < height - 0.001 or t["w"] < line - 0.001]
    thin = defaultdict(list)
    for q in lines:
        if q["kind"] == "line" and q["w"] < line - 0.001:
            thin[q["ref"]].append(round(q["w"], 3))
    if {r: (min(w), len(w)) for r, w in thin.items()} != LEGEND_THIN:
        bad.append("lines under %.2f mm: %s, expected only %s" % (line, dict(thin), LEGEND_THIN))
    least = []
    for side, (_, mask, legend) in OUTER.items():
        bad += [".%s: %s" % (legend, b) for b in legend_differences(plots[legend], side + " Overlay", shown, lines, sk.box)]
        openings = ff.Grid()
        for x, y, shape in ff.flashes(plots[mask]):
            openings.add(ff.shape_box(shape), (x, y, shape))
        for p in plots[legend].prims:
            if p.kind == "R" or not p.dark:
                bad.append(".%s holds areas or cleared objects" % legend)
                break
            for ink in ff.pieces(plots[legend], p):
                least.append(2 * ink[1] if ink[1] else 9)
                hit = [o for _, o in openings.near(ff.shape_box(ink)) if ff.shape_gap(ink, o[2]) < -0.001]
                if hit:
                    bad.append("legend on the mask opening at %.2f / %.2f on %s" % (hit[0][0], hit[0][1], side))
    if min(least) < min(w for w, _ in LEGEND_THIN.values()) - 0.001:
        bad.append("a legend line of %.3f mm on the plots" % min(least))
    refuse("legend", sorted(set(bad))[:6])
    return min(t["h"] for t in shown), min(t["w"] for t in shown), min(q["w"] for q in lines if q["kind"] == "line" and q["ref"] not in LEGEND_THIN)


# ---- against the released Rev 4 --------------------------------------------------------------------------------------------
def rev4_package():
    """{'GTL' ... 'LDP' or drill suffix: bytes} of the released fabrication ZIP."""
    with zipfile.ZipFile(rc.rev4_path("fab_zip")) as archive:
        return {k: archive.read(os.path.basename(out(k))) for k in GERBER_EXT + list(rc.DRILL_SUFFIXES) + ["LDP"]}


def rev4_board():
    """Path of the PcbDoc the Rev 4 package was made from: its SHA-256 stands in the released notes."""
    with open(rc.rev4_path("fab_notes"), encoding="ascii") as handle:
        sha = re.search(r"PCB SHA-256: ([0-9A-F]{64})", handle.read()).group(1)
    path = os.path.join(rc.FAB_B, "Rev_1_3", os.path.basename(rc.PROJECT), os.path.basename(rc.PCB))
    if not os.path.isfile(path) or rc.digests(path)[1] != sha:
        raise ValueError("Rev 4: Rev_1_3/%s/%s is missing or not the released board" % (os.path.basename(rc.PROJECT), os.path.basename(rc.PCB)))
    return path


def picture(key, data):
    """What a plot or a drill file shows, whatever the order of its objects; the .LDP as it is packed."""
    if key == "LDP":
        return re.sub(rb"^(Layer Pairs Export File for PCB: )[^\r\n]*[\\/]", rb"\1", data, count=1)
    if key in GERBER_EXT:
        return Counter(ff.gerber_text(data.decode("ascii"), "." + key).prims)
    tools, hits = ff.excellon_text(data.decode("ascii"), key)
    return Counter((round(tools[t], 3), h) for t in hits for h in hits[t])


def compare_plots(old):
    """The plots that differ from Rev 4's. ValueError if one that must be new is Rev 4's, or the other way round."""
    changed = set()
    for key, data in old.items():
        with open(out(key), "rb") as handle:
            if picture(key, data) != picture(key, handle.read()):
                changed.add(key)
    refuse("Rev 4", ["%s shows the same as in the Rev 4 package: a stale file" % k for k in sorted(NEW_SINCE_REV4 - changed)]
           + ["%s differs from the Rev 4 package, but outline, slots and layer pairs did not change" % k for k in sorted(changed - NEW_SINCE_REV4)])
    return changed


def patterns(pcb):
    import olefile
    ole = olefile.OleFileIO(pcb)
    got = {kv["SOURCEDESIGNATOR"]: kv.get("PATTERN", "") for kv in ff.kvs(ole, "Components6/Data", "SOURCEDESIGNATOR=")}
    ole.close()
    return got


def pads_by_part(board):
    """{part or free pad: {pad: (side, x, y, x size, y size as drawn)}}; a part's pads of the same name are numbered."""
    found = defaultdict(dict)
    for p in board["pads"]:
        q = ff.pad_view(p, "Bottom" if p["layer"] == "Bottom" else "Top")
        size = (round(q["sx"], 3), round(q["sy"], 3))
        name, n = p["pad"], 1
        while name in found[p["ref"] or p["pad"]]:
            n += 1
            name = "%s#%d" % (p["pad"], n)
        found[p["ref"] or p["pad"]][name] = (p["layer"], round(p["x"], 3), round(p["y"], 3)) + (size[::-1] if round(p["rot"]) % 180 else size)
    return found


def compare_parts(old, new, pattern):
    """New, moved and resized parts between two boards, checked against CPL_CHANGES: {'new', 'moved', 'resized': [refs]}, and the 0603 lands."""
    a, b = pads_by_part(old), pads_by_part(new)
    moved, resized, sizes = set(), set(), set()
    for ref in set(a) & set(b):
        pa, pb = a[ref], b[ref]
        if set(pa) != set(pb) or any(pa[n][0] != pb[n][0] or math.dist(pa[n][1:3], pb[n][1:3]) > rc.CPL_TOL for n in pa):
            moved.add(ref)
        elif any(max(abs(u - v) for u, v in zip(pa[n][3:], pb[n][3:])) > 0.002 for n in pa):
            resized.add(ref)
            sizes |= {(tuple(sorted(pa[n][3:], reverse=True)), tuple(sorted(pb[n][3:], reverse=True))) for n in pa}
    fresh = {r for r, (was, _) in rc.CPL_CHANGES.items() if was is None}
    bad = ["%s left the board" % r for r in sorted(set(a) - set(b))]
    for what, got, due in (("new", set(b) - set(a), fresh | set(rc.FIDUCIALS)), ("moved", moved, set(rc.CPL_CHANGES) - fresh | MOVED_THT)):
        if got != due:
            bad.append("%s since Rev 4: %s; expected %s" % (what, sorted(got - due) or "none more", sorted(due - got) or "no other"))
    bad += ["%s has other pads than on Rev 4 (%s)" % (r, pattern.get(r)) for r in sorted(resized) if pattern.get(r) != RESIZED]
    if len(sizes) != 1:
        bad.append("land sizes changed as %s, expected one change of %s" % (sorted(sizes), RESIZED))
    refuse("Rev 4", bad)
    order = lambda s: sorted(s, key=rc.natkey)   # noqa: E731
    return {"new": order(fresh), "moved": order(moved), "resized": order(resized), "lands": sizes.pop()}


def compare_masks(plots, old, old_board, new_board, parts):
    """Every mask opening that Rev 4 has and this board has not, or the other way round, must belong to a new, moved or resized part.
    Returns {side: (new openings, openings gone)}."""
    explained = set(parts["new"]) | set(parts["moved"]) | set(parts["resized"]) | set(rc.FIDUCIALS)
    count, bad = {}, []

    def openings(plot):
        rows = []
        for x, y, shape in ff.flashes(plot):
            b = ff.shape_box(shape)
            rows.append((round(x, 3), round(y, 3), round(b[2] - b[0], 3), round(b[3] - b[1], 3)))
        return Counter(rows)
    for side, (_, mask, _) in OUTER.items():
        now, was = openings(plots[mask]), openings(ff.gerber_text(old[mask].decode("ascii"), "Rev 4's ." + mask))
        for board, rows, what in ((new_board, now - was, "new"), (old_board, was - now, "gone")):
            at = {(round(p["x"], 3), round(p["y"], 3)): p["ref"] or p["pad"] for p in board["pads"] if ff.pad_on_layer(p, side)}
            for x, y, w, h in rows:
                owner = at.get((x, y)) or next((r for q, r in at.items() if math.dist(q, (x, y)) < 0.003), None)
                if owner not in explained:
                    bad.append(".%s: %s opening of %.2f x %.2f mm at %.3f / %.3f (%s) without a changed part" % (mask, what, w, h, x, y, owner))
        count[side] = (sum((now - was).values()), sum((was - now).values()))
    refuse("Rev 4", bad[:6])
    return count


# ---- the two texts -----------------------------------------------------------------------------------------------------------
def write_csv(F):
    """VIA_IN_PAD.csv as bytes: one row per laser via and pad."""
    text = io.StringIO(newline="")
    rows = csv.writer(text, lineterminator="\r\n")
    rows.writerow(CSV_HEAD)
    for e in sorted(F["via_in_pad"], key=lambda e: (rc.natkey(e["ref"]), rc.padkey(e["pad"]), e["side"], e["via_x"], e["via_y"])):
        rows.writerow([e["ref"], e["pad"], e["pad_net"], e["side"], e["span"], "%.2f" % e["hole"], "%.2f" % e["land"], "%.3f" % e["via_x"],
                       "%.3f" % e["via_y"], e["position"], "%.3f" % e["overlap"], e["pad_shape"], e["pad_size"].replace(" ", ""), FILL_REQUEST])
    return text.getvalue().encode("ascii")


class Notes:
    """Collects the lines of the notes, wrapped to WIDTH. A number and its unit stay on one line."""
    WIDTH = 92
    UNIT = re.compile(r"(?<=\d) (?=(?:mm|um|ohm|oz|%)(?!\w))")

    def __init__(self):
        self.lines = []

    def add(self, text, first="", rest=None):
        rest = " " * len(first) if rest is None else rest
        line, empty = first, True
        for word in (w.replace("~", " ") for w in self.UNIT.sub("~", text).split()):
            if not empty and len(line) + 1 + len(word) > self.WIDTH:
                self.lines.append(line)
                line, empty = rest, True
            line, empty = line + ("" if empty else " ") + word, False
        self.lines.append(line)

    def head(self, text):
        self.lines += ["", text]

    def item(self, *texts):
        for text in texts:
            self.add(text, "- ")

    def table(self, rows, widths):
        for row in rows:
            self.lines.append(("  " + "".join(str(c).ljust(w) for c, w in zip(row, widths))).rstrip())


def listed(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def build_notes(m):
    """The notes as a list of lines. m: everything measured (dict of main())."""
    F, N, n = m["facts"], Notes(), "{:,}".format
    pair, spans, V, bridges = rc.USB_PAIR, rc.SPANS, F["via_in_pad_summary"], F["mask_bridges"]
    bit = {k: ("%.2f" % spans[k][3], "%.2f" % spans[k][2]) for k in spans}
    ring = {k: (spans[k][2] - spans[k][3]) / 2 for k in spans}
    laser, laser_land = {bit[k] for k in spans if spans[k][6] == "laser"}.pop()
    size = "%.2f x %.2f mm" % (rc.BOARD_WIDTH, rc.BOARD_HEIGHT)
    thick = "%.2f mm +/-%.2f" % (rc.THICKNESS, rc.THICKNESS_TOL)
    usb = "%.2f mm lines, %.2f mm gap" % (F["usb_widths"][pair["layer"]][0], usb_gap(F))
    reached = {}   # through via beside a pad: (side, x, y, net): ([pads], hole edge to opening)
    for side, s in F["mask_over_through_vias"].items():
        for e in s["through_via_lands_reached"]:
            pads, gap = reached.setdefault((side, e["x"], e["y"], e["via_net"]), ([], []))
            pads.append(e["opening_pad"])
            gap.append(e["hole_margin"])
    near = [e for e in F["mask_cover_different_net"]["worst"] if e["cover"] < rc.MASK_COVER_WANTED]
    wall = F["hole_wall_to_other_net_track"]
    ep_vias, ep_pins = m["u8_pad"]

    N.lines += ["%s - PCBWAY FABRICATION NOTES" % rc.RELEASE_NAME.upper(),
                "Board marks: \"%s\" on Top, \"%s\" on Bottom. Release %s." % (rc.BOARD_MARKS["Top"], rc.BOARD_MARKS["Bottom"], rc.RELEASE_DATE),
                "Source: %s, MD5 %s" % (F["source"]["pcb"], F["source"]["md5"]), "PCB SHA-256: %s" % F["source"]["sha256"], rc.OLD_NAME, ""]
    N.add("HOLD: do not start production before we have approved your stack-up, your panel drawing and your answers to the questions below.")

    N.head("KEY POINTS")
    N.item("Six layers, two-step HDI. %s, %s, %s, %s mask." % (size, thick, rc.FINISH, rc.MASK_COLOUR),
           "Stack: as on our earlier Zulu A7 HDI board, 3313 / 1080 / core / 1080 / 3313, %s." % rc.LAMINATE.split()[1],
           "USB pair on Top: %d ohm differential +/-%d %%. Trim only the line width of this pair." % (pair["ohm"], pair["tol_percent"]),
           "Via holes are DRILL sizes, no larger bits. Component holes and slots are FINISHED sizes.",
           "%d laser vias of %s mm: all copper-filled by plating, no paste, no resin." % (F["laser_total"], laser),
           "%d of them are in or at SMD pads: flat, dimple %d um or less." % (V["via_sites"], rc.LASER_DIMPLE_MAX_UM),
           "%d buried vias of %s mm: resin-filled, copper-capped where a laser via lands on them." % (F["buried_total"], bit["L3-L4"][0]),
           "%d through vias: plug with solder-mask ink, cover both sides (IPC-4761 type IV-b)." % F["through_total"],
           "No through via is in an SMD pad. There is no L2-L5 drill: do not merge the stacked drills.",
           "Solder mask: keep the %.2f mm bridges. No global enlargement. %s stays 1:1." % (rc.MASK_BRIDGE, MASK_1TO1),
           "Copper webs under %.2f mm in L2 and L5 may be removed. Do not make antipads smaller." % rc.PLANE_WEB_MAY_OPEN,
           "All edges routed, no V-cut. One board per panel, for the bare boards too.",
           "%s, 100 %% electrical test, bow and twist %.1f %% maximum." % (rc.IPC_CLASS, rc.BOW_TWIST_PERCENT),
           "This is a new layout. Do not reuse CAM data or panels of any earlier Zulu A7 board.")

    N.head("QUESTIONS (please answer each one before production)")
    for k, text in enumerate((
            "Stack-up: can you build section 2 as listed? Please send your stack drawing with the pressed thicknesses.",
            "USB pair: please send the impedance calculation and the line width you will etch.",
            "Drill bits: on our earlier Zulu A7 HDI board you used 0.25 mm bits for most 0.20 mm through vias, 0.20 mm bits for most 0.15 mm "
            "buried vias, and larger lands. Here please use %s and %s mm bits. A bit %.2f mm larger leaves a ring of only %.3f mm (through) or "
            "%.3f mm (buried), and the hole comes within %.3f or %.3f mm of a line of another net. If you cannot do this, tell us before you "
            "prepare the CAM data." % (bit["Top-Bot"][0], bit["L3-L4"][0], BIGGER_BIT, ring["Top-Bot"] - BIGGER_BIT / 2,
                                       ring["L3-L4"] - BIGGER_BIT / 2, *(wall[k]["gap"] - BIGGER_BIT / 2 for k in ("through_via", "buried"))),
            "Through vias: do you plug them with solder-mask ink (type IV-b)? Resin (type VI) is also fine if it costs nothing extra. If you can "
            "only cover them, tell us first: see section 5.",
            "Laser vias: do you confirm copper filling by plating for all %d, with a dimple of %d um or less in the pads?"
            % (F["laser_total"], rc.LASER_DIMPLE_MAX_UM),
            "Solder mask: can you keep the %.2f mm bridges on both sides in %s mask (section 7)? If not, tell us which ones you would lose."
            % (rc.MASK_BRIDGE, rc.MASK_COLOUR),
            "Panel: please send the panel drawing (section 9).")):
        N.add(text, "Q%d  " % (k + 1))

    def what(suffix):   # layers and holes of a drill file
        ends = next((v[:2] for v in spans.values() if v[5] == suffix), ("Top", "Bottom"))
        sizes = ["%d x %s" % (hits, ("%.3f" % tool).rstrip("0").ljust(4, "0")) for tool, hits, _ in rc.DRILLS[suffix].values()]
        return "%s to %s: %s" % (*ends, "plated slots" if suffix.startswith("Slot") else ", ".join(sizes))
    N.head("1. FILES")
    N.item("Gerber RS-274X and Excellon, metric 4:4, one common origin at the lower left board corner. All coordinates here are in mm from "
           "that corner, seen from the Top, also for Bottom.",
           "The L2 and L5 Gerbers are positive plots, not negative plane files.")
    N.table([("%s.%s" % (rc.BASE, e), what) for e, what in rc.GERBERS]
            + [("%s-%s" % (rc.BASE, s), what(s)) for s in rc.DRILL_SUFFIXES]
            + [(rc.BASE + ".LDP", "layer pair of each drill file"), (rc.BASE + ".DRR", "drill report"), (rc.VIA_IN_PAD_CSV, "")]
            + [("", "the %d laser vias in or at SMD pads" % V["entries"])], (34, 0))
    N.item("Every hole in the drill files was matched one to one with the board. Altium's design rule check of this board: %d rules, "
           "no violation, none waived." % m["drc"],
           "This ZIP holds fabrication data only. Assembly files are separate.")

    N.head("2. STACK-UP AND IMPEDANCE")
    N.table([(name if kind == "copper" else "  %s %s" % (kind, name), "%s mm" % ("%.4f" % t).rstrip("0").ljust(5, "0"),
              rc.LAMINATE.split()[1].strip(",") if kind == "core" else material) for kind, name, t, material, _ in rc.STACK], (22, 14, 0))
    N.item("Material: %s. Finished thickness %s, with solder mask." % (rc.LAMINATE, thick),
           "This is your stack-up file of 2026-10-27 for our earlier Zulu A7 HDI board (data package %s), the version without an L2-L5 "
           "drill. If anything must change, ask first." % EARLIER_PACKAGE,
           "Impedance: only %s / %s, on Top over the L2 GND plane. %d ohm differential +/-%d %%." % (*pair["nets"], pair["ohm"], pair["tol_percent"]),
           "Drawn: %s. The nets are %.2f and %.2f mm long, without a via. %.1f mm run at this gap." % (
               usb, *(F["usb_track_length"][k] for k in pair["nets"]), max(F["usb_coupled_length_by_gap"].values())),
           "To reach %d ohm you may trim the lines of this pair by up to %.3f mm in width, centre lines unchanged. On our earlier board you "
           "used 5.78 mil lines with a 6.032 mil gap. Send us the values. Change no other line for impedance." % (pair["ohm"], USB_TRIM))

    N.head("3. COPPER")
    widths = [k for k, v in F["track_min_width_by_layer"].items() if v]
    edge = F["copper_to_edge"]
    lines_south = min(edge[k]["south"] for k in ("L3-SIG", "L4-SIG", "Bottom"))
    N.item("Smallest line %.4f mm, on %s. Smallest gap between nets %.2f mm."
           % (F["track_min_width_routed"], listed(widths), F["gap_between_nets"]["gap"]),
           "Top and Bottom have a GND fill and supply areas. %d teardrops at vias and pads. Keep them." % m["teardrops"],
           "Supply pads and the exposed pad of U2 are joined to their copper area without a thermal gap, on purpose. The exposed pad of U8 is not "
           "joined to the Bottom fill: its %d laser vias and U8 pins %s connect it. GND pads in the fill have spokes, as drawn. Do not add or "
           "remove thermal reliefs." % (ep_vias, listed(ep_pins)),
           "Planes L2 and L5: %.3f mm from all four board edges." % min(edge[k][e] for k in ("L2-GND", "L5-VCC3V3") for e in rc.EDGES),
           "Outer fill: %.3f mm from the edges. Nearest other copper: lands X4-MP1 and X4-MP2 %.3f mm and lines %.3f mm at the south edge, C78 "
           "%.3f mm at the west edge. This copper stays." % (edge["Bottom"]["north"], edge["Top"]["south"], lines_south, edge["Bottom"]["west"]),
           "L2 and L5: the copper webs between antipads go down to %.3f mm. CAM may remove webs under %.2f mm and the small islands this "
           "leaves. No via and no pin loses its plane (checked). Do not make antipads smaller."
           % (min(w["min"] for w in F["plane_webs"].values()), rc.PLANE_WEB_MAY_OPEN),
           "Gaps under %.2f mm between copper of the same net may be filled, in pours and between lands and lines." % rc.SAME_NET_GAP_MAY_FILL,
           "Apart from this, the USB pair (section 2) and your etch compensation: do not resize copper.")

    N.head("4. VIAS")
    N.table([("Drill file", "From - to", "Count", "Drill", "Land", "Ring", "Kind")]
            + [(s[5], "%s - %s" % s[:2], s[4], "%.2f" % s[3], "%.2f" % s[2], "%.3f" % ring[k], s[6]) for k, s in spans.items()],
            (17, 25, 8, 8, 8, 8, 0))
    st = F["stacked"]
    N.item("These are bit sizes. Do not use a larger bit, enlarge a land beyond your etch compensation, or move a via without asking. Laser vias "
           "may be drilled at 0.127 mm, as on our earlier board.",
           "Laser vias (%d): fill with copper by plating, no paste and no resin. This includes the ones that carry no other via." % F["laser_total"],
           "%d laser vias are in or at %d SMD pads of %d parts (%d Top, %d Bottom). They must be flat: dimple %d um or less. The list is in %s."
           % (V["via_sites"], V["pads"], V["parts"], V["by_side"]["Top"], V["by_side"]["Bottom"], rc.LASER_DIMPLE_MAX_UM, rc.VIA_IN_PAD_CSV),
           "Buried vias (%d): fill all with resin, not copper, and planarize. Cap them with plated copper where a laser via lands: %d on the L3 "
           "side, %d on the L4 side."
           % (F["buried_total"], st["l2_l3_on_buried"], st["l4_l5_on_buried"]),
           "Stacked: %d laser vias Top-L2 on L2-L3 and %d L5-Bottom on L4-L5." % (st["top_l2_on_l2_l3"], st["l5_bot_on_l4_l5"]),
           "At %d sites L2-L3, L3-L4 and L4-L5 stand in one column; %d of these are full columns of five drills from Top to Bottom. They are "
           "separate drills on filled vias. There is no L2-L5 drill: do not merge them." % (st["L2_L5_sites"], st["L2_L5_full_top_bottom"]),
           "At %d places drills of different laminations and nets are closer than %.2f mm in plan view, or overlap. This is intended. They "
           "share no copper layer. Do not move or merge them:" % (len(F["different_net_projected_hole_overlaps"]), rc.DRILL_SPACING_INTENDED))
    N.table([("%s %s at %.3f / %.3f" % (e["a_net"], e["a_span"], *e["a_xy"]), "%s %s at %.3f / %.3f" % (e["b_net"], e["b_span"], *e["b_xy"]))
             for e in F["different_net_projected_hole_overlaps"]], (42, 0))

    N.head("5. THROUGH VIAS")
    N.item("All %d through vias (%s mm drill, %s mm land): plug them with solder-mask ink and cover them on both sides, IPC-4761 type IV-b. No open "
           "hole may stay." % (F["through_total"], *bit["Top-Bot"]),
           "Resin filling (type VI) is also accepted. No copper cap is needed: none of these vias is in a pad.",
           "If you can only cover the vias, tell us before production. Then the mask opening of the pads below must also go back to the pad "
           "edge on the side of the via: these %d vias touch a pad of their own net, and as drawn the opening ends %.3f to %.3f mm from the hole." % (
               len(reached), min(min(g) for _, g in reached.values()), max(max(g) for _, g in reached.values())))
    N.table([("%s at %.3f / %.3f" % (net, x, y), side, "opening of %s" % listed(pads))
             for (side, x, y, net), (pads, _) in reached.items()], (30, 10, 0))

    N.head("6. COMPONENT HOLES AND SLOTS")
    slot = F["plated_slots"][0]
    small = m["rings"][0]
    bare = sorted({r[1].split("-")[0] for r in m["rings"] if r[0] < small[0] + 0.001})
    N.item("Finished sizes. All are plated; there is no non-plated hole.")
    holes = defaultdict(list)
    for h in F["pad_holes"]:
        holes[h["hole"]].append(h)
    N.table([("%s mm" % ("%.3f" % size).rstrip("0"), "%d holes" % sum(h["count"] for h in v), ", ".join("%s (%d)" % (h["ref"], h["count"]) for h in v))
             for size, v in sorted(holes.items())]
            + [("%.2f x %.2f" % rc.SLOT_SIZE, "%d slots" % len(F["plated_slots"]), "%s, %s, at %s" % (
                " and ".join("%s-%s" % (s["ref"], s["pad"]) for s in F["plated_slots"]), slot["orientation"],
                " and ".join("%.3f / %.3f" % (s["x"], s["y"]) for s in F["plated_slots"])))], (14, 12, 0))
    N.item("Slots: plated, %s, land %s mm on Top and Bottom and %s mm inside. Do not make them round or non-plated."
           % (slot["net"], slot["land_top"], slot["land_inner"]),
           "Smallest ring: %.3f mm on the %s lands of %s (%.3f mm hole, %.2f mm land). Accept as drawn, do not enlarge the land. No "
           "part is soldered there." % (small[0], small[2], listed(bare), small[4], small[3]))

    usual = {s["*"] for s in F["mask_expansion"].values()}   # the same on both sides: check_numbers()
    grow = {r: v for s in F["mask_expansion"].values() for r, v in s.items() if r not in ("*", "fiducial", MASK_1TO1)}
    N.head("7. SOLDER MASK AND FINISH")
    N.item("%s mask on both sides, finish %s. Openings as drawn: no global enlargement." % (rc.MASK_COLOUR.capitalize(), rc.FINISH),
           "%s: openings 1:1 with the %.3f mm lands. Larger than the pad per side: %s; all other parts %.3f mm." % (
               MASK_1TO1, m["ball_land"], ", ".join("%s %.3f mm" % e for e in sorted(grow.items())), usual.pop()),
           "Keep all bridges. The smallest are drawn: %d of %.3f mm on Bottom, and %.4f mm on Top between %s." % (
               bridges["Bottom"]["at_min"], bridges["Bottom"]["min"], bridges["Top"]["min"], " and ".join(bridges["Top"]["where"][0].split(" / "))),
           "Where an opening is nearer than %.3f mm to copper of another net, CAM may reduce this opening, to not less than %.2f mm per side. "
           "There are %d such places; the nearest is %s to %s, %.3f mm." % (
               rc.MASK_COVER_WANTED, rc.MASK_EXPANSION_MIN, len(near), near[0]["opening_pad"], near[0]["track_net"], near[0]["cover"]),
           "Openings that meet, both GND, as drawn: %s." % listed(p.replace(" / ", " with ") for p in bridges["Top"]["touching"]),
           "All through vias and all other laser vias on Top and Bottom are covered by mask. The %d laser vias of section 4 lie in or at the pad "
           "openings: they are copper-filled and get no mask inside the opening. No separate opening is drawn for any via." % V["via_sites"])

    N.head("8. LEGEND AND MARKS")
    thin = listed("%d lines of %.2f mm at %s" % (k, w, r) for r, (w, k) in LEGEND_THIN.items())
    N.item("%s, both sides, as drawn. Smallest text %.2f mm high, smallest line %.2f mm."
           % (rc.LEGEND_COLOUR.capitalize(), m["legend"][0], min(m["legend"][1:])),
           "Exception: %s. You may print them at %.2f mm." % (thin, rc.LEGEND_MIN[1]),
           "Clip legend at mask openings. Do not move the round polarity dots.",
           "Print no mark of your own on the board (order code, UL, date): on the rails only.",
           "The %d fiducials on the board (%.1f mm copper, %.1f mm opening) have no mask, no legend and no paste on them."
           % (len(rc.FIDUCIALS), rc.FIDUCIAL_DOT, rc.FIDUCIAL_MASK))

    N.head("9. OUTLINE AND PANEL")
    N.item("Outline %s, rectangle, +/-%.2f mm (file .GM, line centre)." % (size, rc.OUTLINE_TOL), *m["panel"])

    N.head("10. ACCEPTANCE")
    column = F["full_columns"][0]
    N.item("%s." % rc.IPC_CLASS, "100 % electrical test against the netlist from these files. Please send the test report.",
           "Bow and twist %.1f %% maximum: the card socket and the 0.5 mm BGA need a flat board." % rc.BOW_TWIST_PERCENT,
           "Please send microsection photos of a coupon with a column of five stacked drills (Top to Bottom), like the one at %.2f / %.2f, and of "
           "a plugged through via, and the impedance test report of your coupon." % (column["x"], column["y"]))

    parts, old = m["parts"], m["rev4_vias"]
    counts = [n(v) for k in ("laser", "buried", "through") for v in (old[k], F[k + "_total"])]
    (la, lb), x3 = parts["lands"], rc.BOM_CHANGES["X3"]
    N.head("11. CHANGES AGAINST THE %s" % rc.LAST_RELEASE.upper())
    N.item("Reference: %s, board mark REV 2.7, files named Rev_4. Nothing was released in between." % rc.LAST_RELEASE,
           "Same: outline, stack-up, via sizes, slots of X1.",
           "All routing is new. GND fill and supply areas on Top and Bottom are new, and so are the teardrops.",
           "Vias: laser %s -> %s, buried %s -> %s, through %s -> %s." % tuple(counts),
           "New: %s, and the fiducials %s to %s." % (listed(parts["new"]), *(sorted(rc.FIDUCIALS)[i] for i in (0, -1))),
           "X3 is another part with other lands: %s, was %s." % x3[::-1],
           "Moved: %s." % listed(r for r in parts["moved"] if r != "X3"),
           "0603 capacitors: lands %.2f x %.2f mm, were %.2f x %.2f mm." % (*lb, *la),
           "All copper, mask, paste and legend plots and all round-hole files differ from it.")
    return N.lines


def check_notes(data, panel):
    """The finished file (bytes) against the notes gate and the form of the file."""
    text = data.decode("ascii")
    bad = rc.note_problems(text, "fab", panel)
    if text.replace("\r\n", "").count("\n") or text.replace("\r\n", "").count("\r") or not text.endswith("\r\n"):
        bad.append("line ends are not CR LF throughout")
    if "PCB SHA-256: " + rc.BOARD_SHA256 not in text or rc.BOARD_MD5 not in text:
        bad.append("the notes do not state the hashes of the board")
    for k in ("%d laser vias" % rc.LASER_VIAS, "%d buried vias" % rc.BURIED_VIAS, "%d through vias" % rc.THROUGH_VIAS):
        if k not in rc.fold(text):
            bad.append("the notes do not state '%s'" % k)
    if set(re.findall(r"dimple (?:of )?(\d+)", rc.fold(text))) != {str(rc.LASER_DIMPLE_MAX_UM)}:
        bad.append("the notes state another dimple than %d um" % rc.LASER_DIMPLE_MAX_UM)
    long = [s for s in text.splitlines() if len(s) > 110]
    if long:
        bad.append("%d lines are longer than 110 characters: %s ..." % (len(long), long[0][:50]))
    refuse("notes", bad)
    return text


# ---- ZIP ---------------------------------------------------------------------------------------------------------------------
def build_zip(path, staged):
    """Pack rc.FAB_ENTRIES in that order; staged {name: path} holds the files that do not come from the output folder.
    These carry the release date as their time, so that a second build of the same export gives the same ZIP."""
    stamp = tuple(int(v) for v in rc.RELEASE_DATE.split("-")) + (0, 0, 0)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name in rc.FAB_ENTRIES:
            source = staged.get(name) or os.path.join(rc.OUTPUTS, name)
            info = zipfile.ZipInfo.from_file(source, name)
            if name in staged:
                info.date_time = stamp
            archive.writestr(info, rc.packed_bytes(source), zipfile.ZIP_DEFLATED, 9)


def check_zip(path, staged):
    """Read the ZIP back: names and order, content, and nothing in it that must not leave."""
    bad = rc.leak_problems(rc.FAB_ZIP, b"", text=False)
    with zipfile.ZipFile(path) as archive:
        if archive.testzip() is not None or tuple(archive.namelist()) != rc.FAB_ENTRIES:
            raise ValueError("ZIP: damaged, or its entries are not the %d files of the release: %s" % (len(rc.FAB_ENTRIES), archive.namelist()))
        for name in rc.FAB_ENTRIES:
            data = archive.read(name)
            if not data or data != rc.packed_bytes(staged.get(name) or os.path.join(rc.OUTPUTS, name)):
                bad.append("%s is empty or not the file on disk" % name)
            bad += rc.leak_problems(name, data)
    refuse("ZIP", bad)


# ---- main ----------------------------------------------------------------------------------------------------------------------
def measure_all(say=print):
    """Every check on board and export; returns what build_notes() needs."""
    md5, _ = rc.check_board()
    saved = datetime.datetime.fromtimestamp(os.path.getmtime(rc.PCB)).strftime("%Y-%m-%d")
    if rc.RELEASE_DATE < saved:
        raise ValueError("RELEASE_DATE %s is before the board's save on %s: set it in release_constants.py" % (rc.RELEASE_DATE, saved))
    drc = check_export_folder()
    say("export     complete, fresh and equal to the board %s" % md5)
    check_gates()
    say("gates      bodies, mating directions, part data")
    F = read_facts()
    check_numbers(F)
    say("facts      %d vias, %d laser vias in pads, drills one to one" % (F["via_total"], F["via_in_pad_summary"]["entries"]))
    board, areas = ff.read_board(), ff.read_areas()
    plots = {e: ff.gerber(out(e)) for side in OUTER.values() for e in side}
    pours = check_pours(plots, areas)
    fills = check_keepouts(plots, ff.read_keepouts())
    solid = check_solid_pads(plots, board, areas)
    u8 = (sum(1 for e in F["via_in_pad"] if (e["ref"], e["pad"]) == ("U8", "29")),
          sorted((p["pad"] for p in board["pads"] if p["ref"] == "U8" and p["net"] == "GND" and p["pad"] != "29"), key=int))
    check_named(F, board)
    say("copper     %d pours plotted, %d keep-out areas empty, %d pads without thermal gap"
        % (sum(len(v) for v in pours.values()), fills, len(solid)))
    legend = check_legend(plots)
    say("legend     as on the board, text %.2f mm, lines %.2f mm, no ink on an opening" % (legend[0], min(legend[1:])))
    old, path = rev4_package(), rev4_board()
    was = ff.read_board(path)
    changed = compare_plots(old)
    parts = compare_parts(was, board, patterns(rc.PCB))
    masks = compare_masks(plots, old, was, board, parts)
    say("Rev 4      %d plots new, %d unchanged; mask openings new / gone: Top %d / %d, Bottom %d / %d, all explained"
        % (len(changed), len(old) - len(changed), *masks["Top"], *masks["Bottom"]))
    counts = Counter()
    for s in rc.SPANS.values():
        tools, hits = ff.excellon_text(old[s[5]].decode("ascii"), s[5])
        counts[s[6]] += sum(len(hits[t]) for t in hits if abs(tools[t] - s[3]) < 0.001)
    return dict(facts=F, drc=drc, legend=legend, u8_pad=u8, parts=parts, rev4_vias=counts, rings=component_rings(board),
                teardrops=sum(1 for a in areas if not a["name"]), panel=rc.panel_lines(rc.measure_panel()),
                ball_land=min(p["sx"] for p in board["pads"] if p["ref"] == MASK_1TO1))


def main(argv=None):
    parser = argparse.ArgumentParser(description="Check the export and build the fabrication package.")
    parser.add_argument("--check", action="store_true", help="run everything, keep no file")
    args = parser.parse_args(argv)
    try:
        m = measure_all()
        if not args.check:
            os.makedirs(rc.FABRICATION, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="staging_", dir=None if args.check else rc.FABRICATION) as staging:
            staged = {name: os.path.join(staging, name) for name in (rc.FAB_NOTES, rc.VIA_IN_PAD_CSV)}
            lines = build_notes(m)
            for name, data in ((rc.FAB_NOTES, ("\r\n".join(lines) + "\r\n").encode("ascii")), (rc.VIA_IN_PAD_CSV, write_csv(m["facts"]))):
                with open(staged[name], "wb") as handle:
                    handle.write(data)
            with open(staged[rc.FAB_NOTES], "rb") as handle:
                check_notes(handle.read(), m["panel"])
            print("notes      %d lines, all gates passed" % len(lines))
            package = os.path.join(staging, rc.FAB_ZIP)
            build_zip(package, staged)
            check_zip(package, staged)
            rc.check_board()   # still the same file after all that
            names = (rc.FAB_ZIP, rc.FAB_NOTES, rc.VIA_IN_PAD_CSV)
            for name in names:
                size, sha = os.path.getsize(os.path.join(staging, name)), rc.digests(os.path.join(staging, name))[1]
                if not args.check:
                    os.replace(os.path.join(staging, name), os.path.join(rc.FABRICATION, name))
                print("%s | %d bytes | SHA-256 %s" % (name, size, sha))
    except (ValueError, OSError) as exc:
        print("FABRICATION PACKAGE REFUSED, nothing written: %s" % exc)
        return 1
    rest = [] if args.check else sorted(set(os.listdir(rc.FABRICATION)) - set(names))
    if rest:
        print("also in fabrication/, not of this package: %s" % ", ".join(rest))
    print("%s FABRICATION PACKAGE %s: %d files in the ZIP"
          % (rc.RELEASE_NAME.upper(), "CHECKED, not kept" if args.check else "PASS", len(rc.FAB_ENTRIES)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
