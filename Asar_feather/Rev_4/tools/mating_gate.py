"""Release gate: connector mating direction and card/plug envelope (Asar Feather, 2026-12-06). READ-ONLY on the board.

    python tools/mating_gate.py [--pcb PcbDoc] [--table tools/mating.json] [--out DIR] [--json RESULT.json]

Ported 2026-12-06 from Zulu_A7_Fab_B/Rev_2/tools/mating_gate.py (2026-12-03; its docs/x3_3m.md "Mating gate"). The
code is Rev-independent: every board fact is in tools/mating.json. Rev 1 and Rev 2 run the 2026-12-06 file; Rev 3 adds
the pad-edge rounding tolerance below (2026-12-16), which changes no Rev 1 / Rev 2 verdict.

Why: the Hirose DM3D-SF at X3 was placed on the Asar bottom side with its card mouth facing WEST, into the board,
while the 2026-12-02 assembly notes TYPED "per our placement record the card opening faces the right board edge"; the
Zulu boards shipped with the same reversal (docs/x3_rotation.md). This gate computes the mating direction from the
saved PcbDoc. Every release runs it right after the body gate: tools/generate_pcbway_assembly.py and
tools/package_fabrication_release.py call gate() before writing anything, and the assembly notes take their
connector-opening sentences from its result.

Changes from the Fab B file (2026-12-06):
  * EXEMPT connectors (mating.json 'exempt', owner decision 2026-12-04: X1, X2 and X5 until their entries are drawn
    from manufacturer drawings). An exemption names the designator, the footprint, the side and the rotation it was
    granted for, a date and a one-line reason. The gate prints every exemption as EXEMPT; it FAILs if the part on the
    board is no longer that footprint at that side and rotation, if the designator is not on the board, if the date or
    reason is missing, or if the footprint also has a mating model. An exempt part still counts as an obstacle for
    the other connectors' cards and plugs, with the body the body gate gives it (tools/body_check.py: the outline in
    tools/body_mech.json, X2's bottom-side header housings). opening_edge() refuses an exempt part: no opening word
    is ever computed for it.
  * The edge words come from the table's 'edge_words' (this board's notes say left / right / top / bottom).
  * board.json and result.json name the PcbDoc relative to the Rev folder, never by its absolute local path.
  * Review of 2026-12-06 (Rev 2 first; ported to Rev 1 the same evening): the fit used to pick the land
    pattern's handedness (mirror or not) by residual alone, and the side came from that choice, never from the board.
    A mirror-image library footprint (X4 pins 1 and 2 swapped = battery polarity reversed) was accepted as a perfect
    fit and moved to the other side, and an anchor set that cannot tell the two handednesses apart decided the mating
    direction by a floating-point tie. Now fit() / placed() also return the other handedness's best residual; the
    entry FAILs when that is within HAND_SEP of the best (the anchors do not fix the handedness) or when the fitted
    side (mirrored = Bottom) is not the board layer of the part (pin order reversed, or the part on the wrong side).
  * Review of 2026-12-06 (Rev 1 first; ported to Rev 2 the same night): the face_out windows ended at 0.00
    (face flush with the edge), so an edge connector whose own pad copper reached or crossed the routed outline
    passed, and the Asar DRC has no board-outline clearance rule. Now every pad of a gated edge connector must lie at
    least mating.json 'pad_edge_min' inside the outline (pad_edge_gap(); result 'pad_edge'), and mating.json closes the
    X3 / X4 windows at -0.90 / -0.50. The printed lines are unchanged.
  * Rev 3, 2026-12-16: PAD_EDGE_TOL. X3 is now the Molex 503398-1892, whose front shell pads are by design exactly
    0.30 mm inside the edge, the pad_edge_min itself. This reader rounds coordinates to 0.0001 mm, so the saved board
    can read 0.2999; the pad check now allows 0.0005 mm for that and nothing more (a pad 0.001 mm too far out still
    FAILs), and its FAIL line prints three decimals so that such a case is readable.

Reading: KiCad's Altium reader, the one tools/release_body_gate.py uses (route_model.py / comps_from_board.py); this
file re-runs itself under KiCad's python (--read) and dumps the board outline polygon, every footprint (designator,
footprint, side, rotation) and every pad. Board frame: mm, y up, origin at the outline's lower-left corner (the frame
of the CPL and of every docs/ coordinate on this board).

The table, tools/mating.json, describes each connector FOOTPRINT in its own frame from its datasheet: the mating face
(a segment on the body), the direction the card/plug is withdrawn along, the body, and the envelope the mating
card/plug, its travel and the user's fingers need. Each placed connector is fitted to its pads (least squares on the
table's anchor pads, rotation or rotation + mirror), so rotation and the bottom-side mirror come from the copper, not
from a typed angle; a residual over FIT_TOL means the footprint is not the one the table describes.

FAIL (exit 1; the release scripts stop):
  * a connector designator (mating.json connector_refs) whose footprint has no mating.json entry and no exemption,
    or a table footprint whose anchor pads do not fit the board, fit its mirror image nearly as well (HAND_SEP), or
    fit it only for the other side than the part's board layer (2026-12-06 review);
  * an exemption that no longer describes the board (see above);
  * EDGE connectors (cards, USB, side-entry plugs): the mating face is not at the board outline -- every point of
    the face, measured along the mating direction to where that ray leaves (or enters) the outline, must lie in the
    entry's face_out window (e.g. the 3M lock-housing face at most 1.0 mm inside, the Molex front interface 0.45-0.95
    mm past the PCB edge line) -- or the outline edge it reaches does not face the same way (the direction must
    point out of the board); and the grip point (an ejected/inserted card end, a plug's wire end) must stand at
    least grip.min_out past the edge; and every pad of the connector must lie at least pad_edge_min inside the
    outline (2026-12-06 review), less PAD_EDGE_TOL for the reader's rounding;
  * the connector's body or its mating envelope (clipped to the outline's box) overlaps another part's pad or body
    on the side it mates on (3D: a body counts where its height reaches the envelope's z range; a pad is 0.10 mm
    high, so pads only count for envelopes that start at the board surface);
  * VERTICAL connectors: one that mates toward the side a breadboard connector (X2) plugs into.
Pin-1 consistency is not checked here: the physical direction is.
Other parts' bodies: tools/body_check.py BODY sizes (as the body gate), the table's own bodies for connectors, the
body gate's bodies for exempt connectors, no body for release_body_gate.EXEMPT footprints (artwork, DNS JTAG pads),
else the part's pad extent; heights from tools/body_heights.json (height_max_mm); a footprint without a height counts
as tall (reported).
"""
import argparse
import json
import math
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PCB = os.path.join(ROOT, 'Asar_feather.PrjPcb', 'asar_feather.PcbDoc')
TABLE = os.path.join(HERE, 'mating.json')
HEIGHTS = os.path.join(HERE, 'body_heights.json')
MECH = os.path.join(HERE, 'body_mech.json')       # the body gate's connector outlines (exempt parts' bodies)
KICAD_PY = os.environ.get('KICAD_PYTHON', r'C:\Program Files\KiCad\10.0\bin\python.exe')
OUT = os.path.join(HERE, 'route', 'mating_gate')
FIT_TOL = 0.02        # mm, anchor-pad fit residual
HAND_SEP = 10 * FIT_TOL   # mm, the mirror-image fit must be at least this much worse (2026-12-06 review)
EPS = 0.001           # mm, overlap depth that counts
PAD_EDGE_TOL = 0.0005 # mm, coordinate rounding allowed on pad_edge_min (Rev 3, 2026-12-16: X3's pads sit on the limit)
PAD_H = 0.10          # mm, height a pad (copper + solder) stands
TALL = 100.0          # mm, height used for a part whose footprint has no height
SAMPLES = 9           # points along a mating face
COMPASS = {'W': 'west', 'E': 'east', 'N': 'north', 'S': 'south'}
EDGE_WORD = {'W': 'left', 'E': 'right', 'N': 'upper', 'S': 'bottom'}   # default; the table's 'edge_words' override it
DATE = re.compile(r'^\d{4}-\d{2}-\d{2}$')


def rel_path(path):
    """The PcbDoc as written into board.json / result.json: relative to the Rev folder (never a local absolute path)."""
    p = os.path.abspath(path)
    try:
        if os.path.commonpath([p, ROOT]) == ROOT:
            return os.path.relpath(p, ROOT).replace(os.sep, '/')
    except ValueError:      # another drive
        pass
    return os.path.basename(p)


# ------------------------------------------------------------------ reader (runs under KiCad's python: --read)
def read_board(pcb, out):
    import pcbnew
    import wx
    app = wx.App(False)  # noqa: F841
    wx.Log.SetActiveTarget(wx.LogStderr())
    b = pcbnew.PCB_IO_MGR.FindPlugin(pcbnew.PCB_IO_MGR.ALTIUM_DESIGNER).LoadBoard(pcb, None)
    mm = pcbnew.ToMM
    ps = pcbnew.SHAPE_POLY_SET()
    b.GetBoardPolygonOutlines(ps, False)
    polys = []
    for i in range(ps.OutlineCount()):
        o = ps.Outline(i)
        polys.append([(mm(o.CPoint(j).x), -mm(o.CPoint(j).y)) for j in range(o.PointCount())])
    if not polys or not polys[0]:
        raise SystemExit('no board outline in %s' % pcb)
    X0 = min(x for p in polys for x, _ in p)
    Y0 = min(y for p in polys for _, y in p)

    def rel(x, y):
        return [round(mm(x) - X0, 4), round(-mm(y) - Y0, 4)]
    fps = []
    for fp in b.GetFootprints():
        # KiCad wraps each free pad in a nameless footprint. The fiducials FD1 to FD6 (finishing pass, 2026-12-24) are such pads:
        # flat copper, not parts. Same test as Fab B Rev 7.
        if not fp.GetReference() and not str(fp.GetFPID().GetLibItemName()) and all(p.GetNumber()[:2] == 'FD' for p in fp.Pads()):
            continue
        pads = []
        for p in fp.Pads():
            top, bot = p.IsOnLayer(pcbnew.F_Cu), p.IsOnLayer(pcbnew.B_Cu)
            if not (top or bot):
                continue
            bb = p.GetBoundingBox()
            (x0, y1), (x1, y0) = rel(bb.GetLeft(), bb.GetTop()), rel(bb.GetRight(), bb.GetBottom())
            pads.append({'pad': p.GetNumber(), 'xy': rel(p.GetPosition().x, p.GetPosition().y),
                         'box': [x0, y0, x1, y1], 'top': bool(top), 'bottom': bool(bot),
                         'drill': round(mm(max(p.GetDrillSizeX(), p.GetDrillSizeY())), 4)})
        fps.append({'ref': fp.GetReference(), 'pattern': str(fp.GetFPID().GetLibItemName()),
                    'side': 'Bottom' if fp.GetLayer() == pcbnew.B_Cu else 'Top',
                    'rot': round(fp.GetOrientationDegrees() % 360, 3),
                    'pos': rel(fp.GetPosition().x, fp.GetPosition().y), 'pads': pads})
    outline = max(([[round(x - X0, 4), round(y - Y0, 4)] for x, y in p] for p in polys), key=len)
    json.dump({'pcb': rel_path(pcb), 'outline': outline, 'outlines': len(polys), 'fps': fps}, open(out, 'w'))
    print('%d footprints, outline %d points, from %s' % (len(fps), len(outline), rel_path(pcb)))


# ------------------------------------------------------------------ geometry
def cross(a, b):
    return a[0] * b[1] - a[1] * b[0]


def segments(poly):
    return [(poly[i], poly[(i + 1) % len(poly)]) for i in range(len(poly))]


def ray_hits(segs, p, d):
    """[(t, i)] for every crossing of the ray p + t*d (t > 0) with the outline segments, nearest first."""
    out = []
    for i, (a, b) in enumerate(segs):
        e = (b[0] - a[0], b[1] - a[1])
        den = cross(d, e)
        if abs(den) < 1e-12:
            continue
        ap = (a[0] - p[0], a[1] - p[1])
        t, u = cross(ap, e) / den, cross(ap, d) / den
        if t > 1e-9 and -1e-9 <= u <= 1 + 1e-9:
            out.append((t, i))
    return sorted(out)


def inside(segs, p):
    return len(ray_hits(segs, p, (1.0, 0.000123457))) % 2 == 1


def signed_out(segs, p, d):
    """Distance from the outline to p measured along d: <0 = p inside (|value| to the exit), >0 = p outside
    (value back to the outline); (value, index of the outline segment reached) -- None if the ray misses the board."""
    if inside(segs, p):
        h = ray_hits(segs, p, d)
        return (-h[0][0], h[0][1]) if h else (None, None)
    h = ray_hits(segs, p, (-d[0], -d[1]))
    return (h[0][0], h[0][1]) if h else (None, None)


def outward_normal(poly, i):
    area = sum(cross(a, b) for a, b in segments(poly)) / 2
    a, b = segments(poly)[i]
    ex, ey = b[0] - a[0], b[1] - a[1]
    n = math.hypot(ex, ey) or 1.0
    return (ey / n, -ex / n) if area > 0 else (-ey / n, ex / n)


def compass(v):
    x, y = v
    if abs(x) >= abs(y):
        return 'E' if x > 0 else 'W'
    return 'N' if y > 0 else 'S'


def dist_point_seg(p, a, b):
    ex, ey = b[0] - a[0], b[1] - a[1]
    L = ex * ex + ey * ey
    u = 0.0 if L == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * ex + (p[1] - a[1]) * ey) / L))
    return math.hypot(p[0] - a[0] - u * ex, p[1] - a[1] - u * ey)


def pad_edge_gap(segs, pad):
    """Distance from a pad's copper box to the board outline: > 0 = the whole box that far inside, <= 0 = the box
    reaches or crosses the outline by that much (2026-12-06 review). Sampled on the box's corners and edge midpoints:
    exact against straight outline edges parallel to the box, and the Feather outline is convex (its corner arcs are
    straight-segment chains in the dump), so no outline vertex can poke into a box whose samples are all inside."""
    b = pad['box']
    xm, ym = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    pts = [(b[0], b[1]), (b[2], b[1]), (b[0], b[3]), (b[2], b[3]), (xm, b[1]), (xm, b[3]), (b[0], ym), (b[2], ym)]
    return min(min(dist_point_seg(q, *s) for s in segs) * (1 if inside(segs, q) else -1) for q in pts)


def fit(anchors, pads):
    """Best rotation (det +1) or rotation+mirror (det -1) mapping the table's anchor pads onto the board's.
    Returns (A, t, residual, mirrored, other) with board = A @ local + t; residual None if an anchor pad is missing;
    other = the best residual of the other handedness (2026-12-06 review: judge() needs it far above residual)."""
    by = {}
    for p in pads:
        by.setdefault(p['pad'], p['xy'])
    pairs = [(tuple(v), tuple(by[k])) for k, v in anchors.items() if k in by]
    if len(pairs) < 3 or len(pairs) < len(anchors):
        return None, None, None, None, None
    best = None
    hand = {}
    for mirror in (False, True):
        L = [(x, -y) if mirror else (x, y) for (x, y), _ in pairs]
        B = [b for _, b in pairs]
        lc = (sum(x for x, _ in L) / len(L), sum(y for _, y in L) / len(L))
        bc = (sum(x for x, _ in B) / len(B), sum(y for _, y in B) / len(B))
        s_dot = s_cross = 0.0
        for (lx, ly), (bx, by_) in zip(L, B):
            lx, ly, bx, by_ = lx - lc[0], ly - lc[1], bx - bc[0], by_ - bc[1]
            s_dot += lx * bx + ly * by_
            s_cross += lx * by_ - ly * bx
        th = math.atan2(s_cross, s_dot)
        c, s = math.cos(th), math.sin(th)
        t = (bc[0] - (c * lc[0] - s * lc[1]), bc[1] - (s * lc[0] + c * lc[1]))   # lc: centroid of the (mirrored) L
        A = ((c, s), (s, -c)) if mirror else ((c, -s), (s, c))                  # R, or R @ diag(1, -1)
        res = max(math.hypot(A[0][0] * x + A[0][1] * y + t[0] - bx, A[1][0] * x + A[1][1] * y + t[1] - by_)
                  for (x, y), (bx, by_) in pairs)
        hand[mirror] = res
        if best is None or res < best[2]:
            best = (A, t, res, mirror)
    return best + (hand[not best[3]],)


def tp(A, t, p):
    return (A[0][0] * p[0] + A[0][1] * p[1] + t[0], A[1][0] * p[0] + A[1][1] * p[1] + t[1])


def tv(A, v):
    return (A[0][0] * v[0] + A[0][1] * v[1], A[1][0] * v[0] + A[1][1] * v[1])


def tbox(A, t, b):
    """A local box [x0, y0, x1, y1, z0, z1] on the board: the bounding box of its four corners (exact at 90 deg)."""
    pts = [tp(A, t, (x, y)) for x in (b[0], b[2]) for y in (b[1], b[3])]
    return [min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts),
            b[4], b[5]]


def overlap(a, b):
    """Overlap depth of two 3D boxes (the smaller of the x/y depths), or None if they do not overlap."""
    dx = min(a[2], b[2]) - max(a[0], b[0])
    dy = min(a[3], b[3]) - max(a[1], b[1])
    dz = min(a[5], b[5]) - max(a[4], b[4])
    if dx > EPS and dy > EPS and dz > EPS:
        return min(dx, dy)
    return None


def clip(b, box):
    c = [max(b[0], box[0]), max(b[1], box[1]), min(b[2], box[2]), min(b[3], box[3]), b[4], b[5]]
    return c if c[2] - c[0] > EPS and c[3] - c[1] > EPS else None


def fmt_box(b):
    return 'x %.2f..%.2f y %.2f..%.2f' % (b[0], b[2], b[1], b[3])


# ------------------------------------------------------------------ the gate
def load_table(path=TABLE):
    T = json.load(open(path))
    return T


def heights_table(path=HEIGHTS):
    try:
        return json.load(open(path)).get('height_max_mm', {})
    except OSError:
        return {}


def _nobody():
    sys.path.insert(0, HERE)
    import release_body_gate
    return set(release_body_gate.EXEMPT)


def _body_sizes():
    sys.path.insert(0, HERE)
    import body_check
    return body_check.BODY


def exempt_bodies(fp, heights, mech_path=MECH):
    """([(side, what, box3d)], problems, counted_tall) for an EXEMPT connector: its body as the body gate builds it
    (tools/body_check.py build(): the outline in tools/body_mech.json on the part's pad extent, or X2's bottom-side
    header housings), so that an exempt part still blocks another connector's card or plug (2026-12-06)."""
    sys.path.insert(0, HERE)
    import body_check
    mech = json.load(open(mech_path))
    mech = mech.get('mech', mech)
    M = {'pads': [{'ref': fp['ref'], 'pad': p['pad'], 'x': (p['box'][0] + p['box'][2]) / 2,
                   'y': (p['box'][1] + p['box'][3]) / 2, 'w': p['box'][2] - p['box'][0], 'h': p['box'][3] - p['box'][1],
                   'layers': (['Top Layer'] if p['top'] else []) + (['Bottom Layer'] if p['bottom'] else [])}
                  for p in fp['pads']]}
    D = {'comps': [{'ref': fp['ref'], 'layer': fp['side'].upper(), 'rot': fp['rot'], 'pattern': fp['pattern']}],
         'mech': {k: v for k, v in mech.items() if k == fp['ref']}}
    problems = body_check.mech_mismatch(D)
    h = heights.get(fp['pattern'])
    out = []
    for side, P in body_check.build(M, D).items():
        for name, part in sorted(P.items()):
            for b in part['body']:
                out.append((side, '%s body (tools/body_check.py)' % name, list(b) + [0.0, TALL if h is None else h]))
    return out, problems, h is None


def placed(fp, entry):
    """Fit a table connector: (A, t, residual, mirrored, other), the best over 'anchors' and any 'anchors_alt' (the
    same land pattern with other pad names, e.g. the two JST solder tabs MP1/MP2 named the other way round); other =
    the best residual of the other handedness over every anchor set (2026-12-06 review)."""
    best = (None, None, None, None, None)
    hand = {}
    for anchors in [entry['anchors']] + entry.get('anchors_alt', []):
        f = fit(anchors, fp['pads'])
        if f[2] is None:
            continue
        for mirror, res in ((f[3], f[2]), (not f[3], f[4])):
            hand[mirror] = min(res, hand.get(mirror, res))
        if best[2] is None or f[2] < best[2]:
            best = f
    if best[2] is not None:
        best = best[:4] + (hand[not best[3]],)
    return best


def hand_problems(fp, entry, res, mirror, other):
    """2026-12-06 review: why a fit within FIT_TOL still cannot be trusted ([] if it can). The table's anchors must fix
    the handedness (the mirror-image fit at least HAND_SEP worse), and the fitted side (mirrored = Bottom) must be the
    part's board layer; else a mirror-image land pattern (pin order reversed) would pass, moved to the other side."""
    out = []
    if other is None or other - res < HAND_SEP:
        out.append('anchor pads %s fit the land pattern and its mirror image alike (residual %.4f mm, mirror image %s; '
                   'need %.2f mm between them): add an anchor to tools/mating.json that fixes the handedness' % (
                       ', '.join(entry['anchors']), res, 'missing' if other is None else '%.4f mm' % other, HAND_SEP))
    fitted = 'Bottom' if mirror else 'Top'
    if fitted != fp['side']:
        out.append('its pads fit the mating.json footprint %s, as a %s-side part, but the board has it on the %s side: '
                   'the land pattern is the mirror image of the one tools/mating.json describes (pin order reversed) '
                   'or the part is on the wrong side' % ('mirrored' if mirror else 'unmirrored', fitted, fp['side']))
    return out


def connector_bodies(fp, entry, A, t):
    if 'body_rows' in entry:
        r = entry['body_rows']
        rows = {}
        for p in fp['pads']:
            try:
                k = (int(p['pad']) - 1) // r['pads_per_row']
            except ValueError:
                continue
            rows.setdefault(k, []).append(p['xy'])
        m = r['margin']
        n = r['pads_per_row']
        return [('housing pads %d-%d' % (k * n + 1, k * n + n),
                 [min(x for x, _ in v) - m, min(y for _, y in v) - m, max(x for x, _ in v) + m,
                  max(y for _, y in v) + m, r['z'][0], r['z'][1]]) for k, v in sorted(rows.items())]
    names = entry.get('body_what') or ['body'] * len(entry['body'])
    return [(w, tbox(A, t, b)) for w, b in zip(names, entry['body'])]


def obstacles(board, table, fits, heights):
    """{side: [(ref, what, box3d)]} for every part: pads (both sides for through-hole) and bodies."""
    BODY, nobody = _body_sizes(), _nobody()
    conn_re = re.compile(table.get('connector_refs', r'^(X|J)[0-9]+$'))
    obs = {'Top': [], 'Bottom': []}
    tall = set()
    exempt = table.get('exempt', {})
    for fp in board['fps']:
        ref, pat = fp['ref'], fp['pattern']
        for p in fp['pads']:
            for s, on in (('Top', p['top']), ('Bottom', p['bottom'])):
                if on:
                    obs[s].append((ref, 'pad ' + p['pad'], p['box'] + [0.0, PAD_H]))
        if ref in exempt:     # 2026-12-06: an exempt connector keeps the body the body gate gives it
            bodies, _, no_height = exempt_bodies(fp, heights)
            if no_height:
                tall.add(pat)
            for s, w, b in bodies:
                obs[s].append((ref, w + (' (no height: counted tall)' if no_height else ''), b))
            continue
        entry = table['footprints'].get(pat)
        if entry is not None:
            A, t, res, mirror, other = fits.get(ref, (None, None, None, None, None))
            if res is None or res > FIT_TOL or hand_problems(fp, entry, res, mirror, other):
                continue      # not placed as the table describes: failed on its own, no body to trust
            own = 'Bottom' if mirror else 'Top'
            side = own if entry.get('side', 'component') == 'component' else ('Top' if own == 'Bottom' else 'Bottom')
            for w, b in connector_bodies(fp, entry, A, t):
                obs[side].append((ref, w, b))
            continue
        if pat in nobody or not fp['pads'] or conn_re.match(ref):
            continue      # no body: exempt artwork/DNS holes, or an unmodelled connector (failed on its own)
        own = [p for p in fp['pads'] if p['top' if fp['side'] == 'Top' else 'bottom']] or fp['pads']
        e = [min(p['box'][0] for p in own), min(p['box'][1] for p in own),
             max(p['box'][2] for p in own), max(p['box'][3] for p in own)]
        h, bw = heights.get(pat), 'body'
        if h is None:
            h, bw = TALL, 'body (no height: counted tall)'
            tall.add(pat)
        if pat in BODY:
            L, W = BODY[pat][0], BODY[pat][1]
            if round(fp['rot']) % 180 == 90:
                L, W = W, L
            cx, cy = (e[0] + e[2]) / 2, (e[1] + e[3]) / 2
            obs[fp['side']].append((ref, bw, [cx - L / 2, cy - W / 2, cx + L / 2, cy + W / 2, 0.0, h]))
        else:
            obs[fp['side']].append((ref, bw + ' (pad extent)', e + [0.0, h]))
    return obs, tall


def judge(board, table, heights, name='board', quiet=False):
    """Returns (results, fails, warns); results[ref] describes each connector (see the module docstring)."""
    poly = [tuple(p) for p in board['outline']]
    segs = segments(poly)
    obox = [min(x for x, _ in poly), min(y for _, y in poly), max(x for x, _ in poly), max(y for _, y in poly)]
    W, H = obox[2] - obox[0], obox[3] - obox[1]
    pat_re = re.compile(table.get('connector_refs', r'^(X|J)[0-9]+$'))
    edge_word = dict(EDGE_WORD, **table.get('edge_words', {}))
    exempt = table.get('exempt', {})
    fails, warns, results = [], [], {}
    fits = {}
    for fp in board['fps']:
        e = table['footprints'].get(fp['pattern'])
        if fp['ref'] in exempt:
            # 2026-12-06: a dated owner exemption, checked against the part it was granted for; never fitted
            x = exempt[fp['ref']]
            R = {'ref': fp['ref'], 'pattern': fp['pattern'], 'part': x.get('part', ''), 'kind': 'exempt',
                 'exempt': True, 'date': x.get('date'), 'reason': x.get('reason'), 'side': fp['side'],
                 'rot': fp['rot'], 'problems': [], 'hits': []}
            results[fp['ref']] = R
            want = (x.get('pattern'), x.get('side'), x.get('rot'))
            have = (fp['pattern'], fp['side'], round(fp['rot']) % 360)
            if None in want or have != want:
                R['problems'].append('the exemption of %s was granted for %s %s side rot %s; the board has %s %s side '
                                     'rot %s: re-decide the exemption or model the part from its drawing'
                                     % (x.get('date'), want[0], want[1], want[2], have[0], have[1], have[2]))
            if not (isinstance(x.get('date'), str) and DATE.match(x['date'])) or not str(x.get('reason', '')).strip():
                R['problems'].append('the exemption has no date (YYYY-MM-DD) or no reason')
            if e is not None:
                R['problems'].append('footprint %s has a mating model AND an exemption: drop one' % fp['pattern'])
            _, bad, _ = exempt_bodies(fp, heights)
            R['problems'] += ['no body gate outline to block other connectors with: %s' % b for b in bad]
        elif e is not None:
            fits[fp['ref']] = placed(fp, e)
        elif pat_re.match(fp['ref']):
            fails.append('%s: footprint %s has no mating model (add it to tools/mating.json from its datasheet)'
                         % (fp['ref'], fp['pattern']))
    for ref in sorted(set(exempt) - {fp['ref'] for fp in board['fps']}):
        fails.append('%s: mating.json exempts it, but the board has no %s: remove the exemption' % (ref, ref))
    obs, tall = obstacles(board, table, fits, heights)
    if tall:
        warns.append('no height in tools/body_heights.json for %s: counted as tall' % ', '.join(sorted(tall)))
    breadboard_sides = set()
    order = sorted(fits, key=lambda r: (re.sub(r'\d', '', r), int(re.sub(r'\D', '', r) or 0)))
    for ref in order:
        fp = next(f for f in board['fps'] if f['ref'] == ref)
        entry = table['footprints'][fp['pattern']]
        A, t, res, mirror, other = fits[ref]
        R = {'ref': ref, 'pattern': fp['pattern'], 'part': entry['part'], 'kind': entry['kind'],
             'what': entry.get('what', ''), 'opening': entry.get('opening', 'opening'), 'problems': [], 'hits': []}
        results[ref] = R
        if res is None or res > FIT_TOL:
            R['problems'].append('anchor pads %s do not fit the board (%s): the footprint on the board is not the '
                                 'land pattern tools/mating.json describes' % (
                                     ', '.join(entry['anchors']),
                                     'missing' if res is None else 'residual %.3f mm' % res))
            R['ok'] = False
            continue
        R['fit_residual'] = round(res, 4)
        R['mirror_residual'] = None if other is None else round(other, 4)   # 2026-12-06 review: the other handedness
        R['board_side'] = fp['side']
        bad_hand = hand_problems(fp, entry, res, mirror, other)
        if bad_hand:          # 2026-12-06 review: no direction is computed from a fit that cannot be trusted
            R['problems'] += bad_hand
            R['ok'] = False
            continue
        own = 'Bottom' if mirror else 'Top'
        R['side'] = own
        R['angle'] = round(math.degrees(math.atan2(A[1][0], A[0][0])) % 360, 2)
        if entry['kind'] == 'edge':
            d = tv(A, entry['dir'])
            n = math.hypot(*d)
            d = (d[0] / n, d[1] / n)
            R['dir'] = [round(d[0], 4), round(d[1], 4)]
            R['dir_compass'] = COMPASS[compass(d)]
            (fa, fb) = [tp(A, t, q) for q in entry['face']]
            outs, segi = [], None
            for k in range(SAMPLES):
                u = k / (SAMPLES - 1)
                q = (fa[0] + u * (fb[0] - fa[0]), fa[1] + u * (fb[1] - fa[1]))
                o, i = signed_out(segs, q, d)
                outs.append(o)
                if k == SAMPLES // 2:
                    segi = i
            lo, hi = entry['face_out']
            R['face'] = [[round(fa[0], 3), round(fa[1], 3)], [round(fb[0], 3), round(fb[1], 3)]]
            if any(o is None for o in outs) or segi is None:
                R['problems'].append('mating face %s..%s does not face the board outline at all' % (R['face'][0],
                                                                                                      R['face'][1]))
            else:
                R['face_out'] = [round(min(outs), 3), round(max(outs), 3)]
                nrm = outward_normal(poly, segi)
                edge = compass(nrm)
                R['edge'] = edge
                R['edge_compass'] = COMPASS[edge]
                R['edge_word'] = edge_word[edge]
                span = W if edge in 'NS' else H
                R['edge_span'] = 'long' if span >= max(W, H) - 1e-6 else 'short'
                aligned = nrm[0] * d[0] + nrm[1] * d[1]
                # the edge nearest the connector body, to say which way a wrong part should have faced
                body = connector_bodies(fp, entry, A, t)[0][1]
                near = min(range(len(segs)), key=lambda i: min(dist_point_seg((x, y), *segs[i])
                                                               for x in (body[0], body[2]) for y in (body[1], body[3])))
                near_c = compass(outward_normal(poly, near))
                near_d = min(dist_point_seg((x, y), *segs[near]) for x in (body[0], body[2]) for y in (body[1], body[3]))
                R['nearest_edge'] = COMPASS[near_c]
                face_ok = False
                if min(outs) < lo - 1e-6 or max(outs) > hi + 1e-6:
                    if min(outs) < -5.0:
                        R['problems'].append(
                            'the %s faces %s, INTO the board: its mating face is %.2f mm inside the outline along '
                            'that direction (the %s path crosses the board to the %s edge); the part sits %.2f mm '
                            'from the %s edge with its back to it' % (
                                entry.get('opening', 'opening'), R['dir_compass'], -min(outs),
                                entry.get('what', 'plug'), COMPASS[edge], near_d, COMPASS[near_c]))
                    else:
                        R['problems'].append('mating face %.2f..%.2f mm from the %s edge (allowed %.2f..%.2f; '
                                             '<0 = inside the board)' % (min(outs), max(outs), COMPASS[edge], lo, hi))
                elif aligned < math.cos(math.radians(20)):
                    R['problems'].append('mating direction %s is not square to the %s edge it reaches' % (
                        R['dir_compass'], COMPASS[edge]))
                else:
                    face_ok = True
                if 'grip' in entry:
                    g = tp(A, t, entry['grip']['point'])
                    go, _ = signed_out(segs, g, d)
                    R['grip_out'] = None if go is None else round(go, 3)
                    R['grip_what'] = entry['grip'].get('what', 'grip point')
                    if face_ok and (go is None or go < entry['grip']['min_out'] - 1e-6):   # else implied above
                        R['problems'].append('%s stands %s past the board edge (needs >= %.2f mm)' % (
                            R['grip_what'], 'nowhere' if go is None else '%.2f mm' % go, entry['grip']['min_out']))
            # 2026-12-06 review: the connector's own pad copper at least pad_edge_min inside the routed outline (the
            # face_out window alone passed pads at or past the edge)
            gaps = sorted((pad_edge_gap(segs, p), p['pad']) for p in fp['pads'])
            R['pad_edge'] = [round(gaps[0][0], 3), gaps[0][1]] if gaps else None
            pmin = table.get('pad_edge_min')
            if pmin is None:
                R['problems'].append('tools/mating.json has no pad_edge_min: the pads of an edge connector cannot be '
                                     'checked against the routed outline')
            elif not gaps or gaps[0][0] < pmin - PAD_EDGE_TOL:
                R['problems'].append('pad %s copper is %.3f mm %s the board outline (needs >= %.2f mm inside, '
                                     'tools/mating.json pad_edge_min)' % (
                                         gaps[0][1] if gaps else '?', abs(gaps[0][0]) if gaps else 0.0,
                                         'inside' if gaps and gaps[0][0] > 0 else 'past', pmin))
            env_side = own
        else:
            env_side = own if entry.get('side', 'component') == 'component' else ('Top' if own == 'Bottom' else 'Bottom')
            R['mates'] = 'up (+Z, out of the top side)' if env_side == 'Top' else 'down (-Z, out of the bottom side)'
            R['mate_side'] = env_side
            if entry.get('breadboard'):
                breadboard_sides.add((env_side, ref))
        R['env_side'] = env_side
        # (2) the connector's own body and its mating envelope against every other part on that side
        tests = connector_bodies(fp, entry, A, t)
        tests += [(e['what'], tbox(A, t, e['box'])) for e in entry.get('envelope', [])]
        R['clearance'] = []
        for what, b in tests:
            c = clip(b, obox)
            if c is None:
                continue
            tallest = (0.0, None)
            for oref, owhat, ob in obs[env_side]:
                if oref == ref:
                    continue
                dep = overlap(c, ob)
                if dep is not None:
                    R['hits'].append((what, oref, owhat, round(dep, 3), fmt_box(c)))
                if c[4] > 0 and overlap(c[:4] + [0.0, TALL * 2], ob) is not None and ob[5] > tallest[0]:
                    tallest = (ob[5], oref)
            if c[4] > 0:      # an envelope that starts above the board: how much room the tallest part under it leaves
                R['clearance'].append({'what': what, 'z0': c[4], 'tallest': tallest[1], 'height': tallest[0],
                                       'margin': round(c[4] - tallest[0], 3)})
        for what, b in tests:      # one line per body/envelope piece: the parts it hits, deepest first
            per = {}
            for w, oref, owhat, dep, box in R['hits']:
                if w == what:
                    per.setdefault(oref, {})
                    per[oref][owhat] = max(dep, per[oref].get(owhat, 0.0))
            if not per:
                continue
            ranked = sorted(per.items(), key=lambda kv: (-max(kv[1].values()), kv[0]))
            box = next(h[4] for h in R['hits'] if h[0] == what)
            own_piece = any(what == w for w, _ in connector_bodies(fp, entry, A, t))
            R['problems'].append('%s side: %s (%s) overlaps %d part(s): %s' % (
                env_side, ('its ' if own_piece else 'the ') + what, box, len(ranked),
                '; '.join('%s %s' % (oref, ', '.join('%s %.2f' % (k, v) for k, v in
                                                     sorted(d.items(), key=lambda kv: -kv[1])[:3]))
                          for oref, d in ranked)))
    for side, bref in breadboard_sides:
        for ref, R in results.items():
            if ref != bref and R.get('kind') == 'vertical' and R.get('mate_side') == side:
                R['problems'].append('mates %s, into the breadboard %s plugs into' % (R['mates'], bref))
    for ref, R in results.items():
        R['ok'] = not R['problems']
        for p in R['problems']:
            fails.append('%s (%s): %s' % (ref, R['pattern'], p))
    if not quiet:
        for ref in sorted(results, key=lambda r: (re.sub(r'\d', '', r), int(re.sub(r'\D', '', r) or 0))):
            R = results[ref]
            if R['kind'] == 'exempt':      # 2026-12-06: printed every run, never a silent pass
                print('MATING GATE %-4s %-24s %-6s granted %s for %s side rot %s: %s' % (
                    ref, R['pattern'], 'EXEMPT' if R['ok'] else 'FAIL', R['date'], R['side'],
                    round(R['rot']) % 360, R['reason']))
                continue
            if 'side' not in R:
                line = 'not placed as described'
            elif R['kind'] == 'edge':
                line = '%s side, mates %s' % (R['side'], R.get('dir_compass', '?'))
                if 'edge' in R:
                    line += ', face %.2f..%.2f mm from the %s edge' % (R['face_out'][0], R['face_out'][1],
                                                                       R['edge_compass'])
                if R.get('grip_out') is not None and R['ok']:
                    line += ', %s %.2f mm past it' % (R['grip_what'], R['grip_out'])
            else:
                line = '%s part, mates %s' % (R['side'], R['mates'])
                for c in R.get('clearance', []):
                    line += '; tallest %s part under the %s: %s' % (
                        R['env_side'].lower(), c['what'].split(',')[0].split(' (')[0],
                        'none' if c['tallest'] is None else
                        '%s (no height: counted tall)' % c['tallest'] if c['height'] >= TALL else
                        '%s %.2f mm (%.2f mm below its %.2f mm)' % (c['tallest'], c['height'], c['margin'], c['z0']))
            print('MATING GATE %-4s %-24s %-6s %s' % (ref, R['pattern'], 'ok' if R['ok'] else 'FAIL', line))
        for f in fails:
            print('MATING GATE FAIL', f)
        for w in warns:
            print('MATING GATE warn', w)
        print('MATING GATE: %d fail, %d warn, %d exempt on %s' % (
            len(fails), len(warns), sum(1 for R in results.values() if R['kind'] == 'exempt' and R['ok']), name))
    return results, fails, warns


def read(pcb=PCB, out=OUT):
    os.makedirs(out, exist_ok=True)
    dump = os.path.join(out, 'board.json')
    r = subprocess.run([KICAD_PY, os.path.abspath(__file__), '--read', pcb, dump], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError('mating_gate --read failed:\n%s' % r.stderr[-2000:])
    return json.load(open(dump))


def gate(pcb=PCB, table=TABLE, out=OUT, quiet=False, heights=HEIGHTS):
    """Returns the per-connector results (dict by designator); raises RuntimeError if anything FAILs."""
    board = read(pcb, out)
    results, fails, warns = judge(board, load_table(table), heights_table(heights), os.path.basename(pcb), quiet)
    json.dump({'pcb': rel_path(pcb), 'results': results, 'fails': fails, 'warns': warns},
              open(os.path.join(out, 'result.json'), 'w'), indent=1)
    if fails:
        raise RuntimeError('connector mating gate failed: %d problem(s); see the MATING GATE FAIL lines' % len(fails))
    return results


def opening_edge(results, ref):
    """(edge word, result) for an edge connector whose mating face the gate found at a board edge, pointing out of
    the board. The assembly notes take their 'faces the ... board edge' words from here; refuses otherwise."""
    R = (results or {}).get(ref)
    if R is None:
        raise RuntimeError('%s: no mating-gate result (tools/mating_gate.py did not run on this PcbDoc, or does not '
                           'model the part)' % ref)
    if R.get('kind') == 'exempt':
        raise RuntimeError('%s: %s is EXEMPT from the mating gate (granted %s: %s): no opening word can be computed '
                           'for it' % (ref, R.get('pattern'), R.get('date'), R.get('reason')))
    if R.get('kind') != 'edge':
        raise RuntimeError('%s: %s is not an edge connector (it mates %s)' % (ref, R.get('pattern'), R.get('mates')))
    if not R.get('ok') or R.get('edge') not in EDGE_WORD:
        raise RuntimeError('%s: the mating gate did not find its mating face at a board edge pointing out of the '
                           'board (%s)' % (ref, '; '.join(R.get('problems', []))[:300]))
    return R['edge_word'], R


def exempt_part(results, ref):
    """The gate's result for an EXEMPT connector that it found on the board as the exemption describes it (footprint,
    side, rotation): text about such a part stays typed, tied to the exempted placement. Refuses otherwise."""
    R = (results or {}).get(ref)
    if R is None or R.get('kind') != 'exempt' or not R.get('ok'):
        raise RuntimeError('%s: not an exempt connector that the mating gate found as exempted (%s)' % (
            ref, '; '.join((R or {}).get('problems', []))[:300] or (R or {}).get('kind')))
    return R


def main():
    if len(sys.argv) == 4 and sys.argv[1] == '--read':
        read_board(sys.argv[2], sys.argv[3])
        return 0
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--pcb', default=PCB)
    ap.add_argument('--table', default=TABLE)
    ap.add_argument('--heights', default=HEIGHTS)
    ap.add_argument('--out', default=OUT, help='working directory for the board dump and result.json')
    ap.add_argument('--json', help='also write the result here')
    a = ap.parse_args()
    try:
        gate(a.pcb, a.table, a.out, heights=a.heights)
        code = 0
    except RuntimeError as e:
        print(e)
        code = 1
    if a.json:
        with open(os.path.join(a.out, 'result.json')) as src, open(a.json, 'w') as dst:
            dst.write(src.read())
    print('MATING_GATE PASS' if code == 0 else 'MATING_GATE FAIL')
    return code


if __name__ == '__main__':
    sys.exit(main())
