"""Release gate: connector mating direction and card/plug envelope (Fab B Rev 3; written for Rev 2 on 2026-12-03).
READ-ONLY on the board.

    python tools/mating_gate.py [--pcb PcbDoc] [--table tools/mating.json] [--out DIR] [--json RESULT.json]

Why: the Hirose DM3D-SF at X3 shipped with its card mouth facing EAST into the board (over BTN, the LEDs and U2)
because no gate knew which way a connector mates, and the assembly notes TYPED "the card opening faces the left board
edge" instead of computing it (docs/x3_3m.md). This gate computes it from the saved PcbDoc. Every release runs it next
to the body gate: tools/generate_jlcpcb_assembly.py and tools/package_fabrication_release.py call gate() before
writing anything, and the assembly notes take their connector-opening sentences from its result.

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
  * a connector designator (mating.json connector_refs) whose footprint has no mating.json entry, or a table
    footprint whose anchor pads do not fit the board, or fit only mirrored against the footprint's own layer (a
    Top part whose pads need the mirror: its pin order is the mirror image of the table's, as J1 was before
    2026-12-07);
  * EDGE connectors (cards, USB, side-entry plugs): the mating face is not at the board outline -- every point of
    the face, measured along the mating direction to where that ray leaves (or enters) the outline, must lie in the
    entry's face_out window (e.g. the 3M lock-housing face at most 1.0 mm inside, the Molex front interface 0.45-0.95
    mm past the PCB edge line) -- or the outline edge it reaches does not face the same way (the direction must
    point out of the board); and the grip point (an ejected/inserted card end, a plug's wire end) must stand at
    least grip.min_out past the edge;
  * the connector's body or its mating envelope (clipped to the outline's box) overlaps another part's pad or body
    on the side it mates on (3D: a body counts where its height reaches the envelope's z range; a pad is 0.10 mm
    high, so pads only count for envelopes that start at the board surface);
  * VERTICAL connectors: one that mates toward the side a breadboard connector (X2) plugs into.
Pin-1 consistency is checked only as chirality (the mirror test above): the physical direction is the point.
Other parts' bodies: tools/body_check.py BODY sizes (as the body gate), the table's own bodies for connectors, no body
for release_body_gate.EXEMPT footprints (artwork, DNS JTAG holes), else the part's pad extent; heights from
tools/body_heights.json (height_max_mm); a footprint without a height counts as tall (reported).

FAB B REV 3 (2026-12-09): a 'body_rows' entry (X2, ZULU-DIP37) gets one housing per RUN of pads on its pitch, cut
where a landing interrupts a row (body_runs(), in the footprint's own frame), instead of fixed blocks of
'pads_per_row' pads. Rev 3's rows are 1-9 + 10-20 and 21-29 + 30-40; the fixed blocks of ten built 'housing pads
1-10' from x 25.40 to 60.96 over X1's slots MS1/MS2 (a false FAIL). Rev 2's 10 + 10 rows give the same four housings
under both rules.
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
PCB = os.path.join(ROOT, 'Imported zulu_a7.PrjPcb', 'zulu_a7_fab_b.PcbDoc')
TABLE = os.path.join(HERE, 'mating.json')
HEIGHTS = os.path.join(HERE, 'body_heights.json')
KICAD_PY = os.environ.get('KICAD_PYTHON', r'C:\Program Files\KiCad\10.0\bin\python.exe')
OUT = os.path.join(HERE, 'route', 'mating_gate')
FIT_TOL = 0.02        # mm, anchor-pad fit residual
EPS = 0.001           # mm, overlap depth that counts
PAD_H = 0.10          # mm, height a pad (copper + solder) stands
TALL = 100.0          # mm, height used for a part whose footprint has no height
SAMPLES = 9           # points along a mating face
COMPASS = {'W': 'west', 'E': 'east', 'N': 'north', 'S': 'south'}
EDGE_WORD = {'W': 'left', 'E': 'right', 'N': 'upper', 'S': 'bottom'}   # the words the assembly notes use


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
    json.dump({'pcb': pcb, 'outline': outline, 'outlines': len(polys), 'fps': fps}, open(out, 'w'))
    print('%d footprints, outline %d points, from %s' % (len(fps), len(outline), pcb))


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


def fit(anchors, pads):
    """Best rotation (det +1) or rotation+mirror (det -1) mapping the table's anchor pads onto the board's.
    Returns (A, t, residual, mirrored) with board = A @ local + t; residual None if an anchor pad is missing."""
    by = {}
    for p in pads:
        by.setdefault(p['pad'], p['xy'])
    pairs = [(tuple(v), tuple(by[k])) for k, v in anchors.items() if k in by]
    if len(pairs) < 3 or len(pairs) < len(anchors):
        return None, None, None, None
    best = None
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
        if best is None or res < best[2]:
            best = (A, t, res, mirror)
    return best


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


def placed(fp, entry):
    """Fit a table connector: (A, t, residual, mirrored), the best over 'anchors' and any 'anchors_alt' (the same land
    pattern with other pad names, e.g. the two JST solder tabs MP1/MP2 named the other way round)."""
    best = (None, None, None, None)
    for anchors in [entry['anchors']] + entry.get('anchors_alt', []):
        f = fit(anchors, fp['pads'])
        if f[2] is not None and (best[2] is None or f[2] < best[2]):
            best = f
    return best


def body_runs(fp, A, t, pitch, split):
    """Fab B Rev 3 (2026-12-09): a 'body_rows' connector's numbered pads in the table's own frame, grouped into rows
    (local y within 0.5 mm) and each row cut where the step along it is more than split x pitch (a landing), as
    tools/body_check.py x2_runs() and generate_jlcpcb_assembly.x2_pin_runs() cut them. A is orthogonal (a rotation, or
    a rotation and a mirror), so its inverse is its transpose. Returns [(first pin, last pin, [(lx, ly), ...])]."""
    pts = []
    for p in fp['pads']:
        try:
            n = int(p['pad'])
        except ValueError:
            continue
        dx, dy = p['xy'][0] - t[0], p['xy'][1] - t[1]
        pts.append((A[0][0] * dx + A[1][0] * dy, A[0][1] * dx + A[1][1] * dy, n))
    rows = []
    for q in sorted(pts, key=lambda q: q[1]):
        if rows and q[1] - rows[-1][-1][1] <= 0.5:
            rows[-1].append(q)
        else:
            rows.append([q])
    out = []
    for row in rows:
        row.sort()
        runs = [[row[0]]]
        for q in row[1:]:
            if q[0] - runs[-1][-1][0] > split * pitch:
                runs.append([q])
            else:
                runs[-1].append(q)
        for run in runs:
            pins = sorted(q[2] for q in run)
            out.append((pins[0], pins[-1], [(q[0], q[1]) for q in run]))
    return sorted(out)


def connector_bodies(fp, entry, A, t):
    if 'body_rows' in entry:
        # one housing per run of pads on the pitch (Fab B Rev 3, 2026-12-09); the fixed blocks of 'pads_per_row' that
        # Rev 2 used built Rev 3's 9 + 11 rows as one housing from pin 1 to pin 10, across X1's slots
        r = entry['body_rows']
        m = r['margin']
        return [('housing pads %d-%d' % (a, b),
                 tbox(A, t, [min(x for x, _ in v) - m, min(y for _, y in v) - m, max(x for x, _ in v) + m,
                             max(y for _, y in v) + m, r['z'][0], r['z'][1]]))
                for a, b, v in body_runs(fp, A, t, r.get('pitch', 2.54), r.get('split', 1.5))]
    names = entry.get('body_what') or ['body'] * len(entry['body'])
    return [(w, tbox(A, t, b)) for w, b in zip(names, entry['body'])]


def obstacles(board, table, fits, heights):
    """{side: [(ref, what, box3d)]} for every part: pads (both sides for through-hole) and bodies."""
    BODY, nobody = _body_sizes(), _nobody()
    conn_re = re.compile(table.get('connector_refs', r'^(X|J)[0-9]+$'))
    obs = {'Top': [], 'Bottom': []}
    tall = set()
    for fp in board['fps']:
        ref, pat = fp['ref'], fp['pattern']
        for p in fp['pads']:
            for s, on in (('Top', p['top']), ('Bottom', p['bottom'])):
                if on:
                    obs[s].append((ref, 'pad ' + p['pad'], p['box'] + [0.0, PAD_H]))
        entry = table['footprints'].get(pat)
        if entry is not None:
            A, t, res, mirror = fits.get(ref, (None, None, None, None))
            if res is None or res > FIT_TOL:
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
    fails, warns, results = [], [], {}
    fits = {}
    for fp in board['fps']:
        e = table['footprints'].get(fp['pattern'])
        if e is not None:
            fits[fp['ref']] = placed(fp, e)
        elif pat_re.match(fp['ref']):
            fails.append('%s: footprint %s has no mating model (add it to tools/mating.json from its datasheet)'
                         % (fp['ref'], fp['pattern']))
    obs, tall = obstacles(board, table, fits, heights)
    if tall:
        warns.append('no height in tools/body_heights.json for %s: counted as tall' % ', '.join(sorted(tall)))
    breadboard_sides = set()
    order = sorted(fits, key=lambda r: (re.sub(r'\d', '', r), int(re.sub(r'\D', '', r) or 0)))
    for ref in order:
        fp = next(f for f in board['fps'] if f['ref'] == ref)
        entry = table['footprints'][fp['pattern']]
        A, t, res, mirror = fits[ref]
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
        own = 'Bottom' if mirror else 'Top'
        R['side'] = own
        R['fit_residual'] = round(res, 4)
        if own != fp['side']:
            # 2026-12-07 (Pmod order review): a land pattern mirrored against the table fits only as the other
            # side's part; without this check it surfaced indirectly (X2's breadboard rule) and with a wrong name.
            R['problems'].append(
                'pin order mirrored vs tools/mating.json: the anchor pads %s fit only as a %s part, but the footprint '
                'is on %s (the land pattern is the mirror image of the one the table describes, or the anchors are '
                'wrong)' % (', '.join(entry['anchors']), own, fp['side']))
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
                R['edge_word'] = EDGE_WORD[edge]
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
        for ref in order:
            R = results[ref]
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
            print('MATING GATE %-4s %-20s %-4s %s' % (ref, R['pattern'], 'ok' if R['ok'] else 'FAIL', line))
        for f in fails:
            print('MATING GATE FAIL', f)
        for w in warns:
            print('MATING GATE warn', w)
        print('MATING GATE: %d fail, %d warn on %s' % (len(fails), len(warns), name))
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
    json.dump({'pcb': pcb, 'results': results, 'fails': fails, 'warns': warns},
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
    if R.get('kind') != 'edge':
        raise RuntimeError('%s: %s is not an edge connector (it mates %s)' % (ref, R.get('pattern'), R.get('mates')))
    if not R.get('ok') or R.get('edge') not in EDGE_WORD:
        raise RuntimeError('%s: the mating gate did not find its mating face at a board edge pointing out of the '
                           'board (%s)' % (ref, '; '.join(R.get('problems', []))[:300]))
    return R['edge_word'], R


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
