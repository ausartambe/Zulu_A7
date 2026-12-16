"""Silk of the MOLEX-503398-1892 footprint: the geometry the library script draws, and its check at the planned position.

    python -B silk_mx.py PLANDIR [--control]      (exit 0 = PASS; --control seeds three bad strokes: must FAIL)

Rules measured (Bottom Overlay, stroke edges): 0.254 mm to every mask opening on the Bottom (own pads, neighbours, plated
and unplated holes; openings as tools/pad_gate.py grows them from the board's own SolderMaskExpansion rules, X3 = 0.04),
0.254 mm to every other Bottom silk primitive that stays, 0.25 mm to the routed edge, and nothing under the body at its
largest size (standoff 0). The method is ../../x3_rot/work/silk_x3.py's (sampled segment to box; its seg_box and
seg_seg are used through a local copy, because that file reads its own job's parts at import).
The outline is trimmed for the PLANNED position: the footprint is drawn once and used once, on X3.
"""
import math
import os
import sys

import common_mx as C
import pattern as P

sys.path.insert(0, C.TOOLS)
import pad_gate as PG  # noqa: E402
import silk_decode as SD  # noqa: E402

LIM, EDGE = 0.254, 0.25
SILK_W, MASK_X3 = 0.15, 0.04
MARGIN = 0.006                     # kept on top of every limit, so rounding and Altium's own unit never eat into it
MIN_LEN = 0.80
DOT_R, DOT_W = 0.10, 0.20          # 0.40 mm dot: radius = diameter / 4, line = diameter / 2 (docs/pin1_silk_dots.md)
DOT_AT = (7.33, -6.325)            # footprint frame, outside the body beside G1, the pin-1 end


def seg_box(a, b, cx, cy, hx, hy):
    best, n = 1e9, max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 0.005))
    for k in range(n + 1):
        x, y = a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n
        best = min(best, math.hypot(max(abs(x - cx) - hx, 0.0), max(abs(y - cy) - hy, 0.0)))
    return best


def pt_seg(p, q, r):
    qx, qy = r[0] - q[0], r[1] - q[1]
    L2 = qx * qx + qy * qy
    t = 0 if L2 == 0 else max(0, min(1, ((p[0] - q[0]) * qx + (p[1] - q[1]) * qy) / L2))
    return math.hypot(p[0] - q[0] - t * qx, p[1] - q[1] - t * qy)


def seg_seg(a, b, c, d):
    x = lambda o, p, q: (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])
    if x(a, b, c) * x(a, b, d) < 0 and x(c, d, a) * x(c, d, b) < 0:
        return 0.0
    return min(pt_seg(a, c, d), pt_seg(b, c, d), pt_seg(c, a, b), pt_seg(d, a, b))


def openings(model, pcb=C.BASE_PCB):
    """(name, cx, cy, hx, hy) of every Bottom mask opening; round lands as the box of the grown land (conservative)"""
    exp, _, _ = PG.mask_rules(PG.read_rules(pcb))
    truth = PG.load_truth(PG.TRUTH)
    out = []
    for p in model['pads']:
        if 'Bottom Layer' in p['layers']:
            q = PG.Pad(p, 'Bottom Layer', truth, exp)
            if p['ref'] == 'X3':
                assert abs(q.e - MASK_X3) < 1e-6, 'X3 mask expansion is %s in Rules6' % q.e
            hx, hy, r = q.mk
            out.append(('%s-%s' % (p['ref'], p['pad'] or 'hole'), p['x'], p['y'], hx + r, hy + r))
    return out


def other_silk(pcb=C.BASE_PCB):
    """Bottom Overlay strokes that stay (X3's own go with the old footprint): (name, a, b, width)"""
    s, out = SD.decode(pcb), []
    for t in s['tracks']:
        if t['layer'] == 'Bottom Overlay' and t['owner'] != 'X3':
            out.append(('%s line' % t['owner'], (t['x1'], t['y1']), (t['x2'], t['y2']), t['w']))
    for c in s['arcs']:
        if c['layer'] == 'Bottom Overlay' and c['owner'] != 'X3':
            out.append(('%s arc' % c['owner'], (c['x'], c['y']), (c['x'], c['y']), 2 * c['r'] + c['w']))
    vis = [t['text'] for t in s['texts'] if t['layer'] == 'Bottom Overlay' and
           (t['owner'] is None or (s['comps'][t['owner']]['NameOn'] and t['text'] == t['owner']))]
    return out, vis


def stroke_gap(o, a, b, w, ops, silk, board):
    """(worst margin over every rule, what) of one board-frame stroke; margin < 0 = violation"""
    r, rows = w / 2, []
    for n, cx, cy, hx, hy in ops:
        if abs((a[0] + b[0]) / 2 - cx) < 12 and abs((a[1] + b[1]) / 2 - cy) < 12:
            rows.append((seg_box(a, b, cx, cy, hx, hy) - r - LIM, 'mask opening of ' + n))
    for n, c, d, w2 in silk:
        rows.append((seg_seg(a, b, c, d) - r - w2 / 2 - LIM, 'silk ' + n))
    for x, y in (a, b):
        rows.append((min(x, y, board['w'] - x, board['h'] - y) - r - EDGE, 'routed edge'))
    bm = C.fp_box(P.BODY_MAX)                                                       # body at its largest, as a box
    q = C.to_board(o, (bm[0] + bm[2]) / 2, (bm[1] + bm[3]) / 2)
    rows.append((seg_box(a, b, q[0], q[1], (bm[3] - bm[1]) / 2, (bm[2] - bm[0]) / 2) - r, 'body (largest size)'))
    return min(rows)


def geometry(pl, model=None):
    """{'lines': [(x1, y1, x2, y2)], 'dot': (x, y)} in the footprint frame (width SILK_W), plus the trim notes"""
    model = model or C.load(pl.dir, 'model_parts.json')
    ops, (silk, _) = openings(model), other_silk()
    bm, h, o, board = C.fp_box(P.BODY_MAX), SILK_W / 2, pl.org, pl.base['board']
    X, Y = round(bm[2] + h + 0.01, 4), round(bm[3] + h + 0.01, 4)            # stroke edge 0.01 outside the largest body
    runs = [('+X side (pin 1 end)', (X, bm[1]), (X, Y)), ('-X side', (-X, bm[1]), (-X, Y)), ('rear', (-X, Y), (X, Y))]
    lines, notes = [], []
    for name, p, q in runs:
        n = int(round(math.hypot(q[0] - p[0], q[1] - p[1]) / 0.01))
        pts = [(p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n) for k in range(n + 1)]
        ok, why = [], {}
        for pt in pts:
            b = C.to_board(o, *pt)
            g, w = stroke_gap(o, b, b, SILK_W, ops, silk, board)
            ok.append(g >= MARGIN)
            if g < MARGIN and not w.startswith('mask opening of X3'):
                why[w] = why.get(w, 0) + 1
        for w in sorted(why):
            notes.append('%s: %.2f mm cut for the %s' % (name, why[w] * 0.01, w))
        k = 0
        while k <= n:
            if not ok[k]:
                k += 1
                continue
            m = k
            while m < n and ok[m + 1]:
                m += 1
            L = (m - k) * 0.01
            if L >= MIN_LEN:
                lines.append(tuple(round(v, 3) for v in pts[k] + pts[m]))
            elif L > 0.05:
                notes.append('%s: a %.2f mm piece dropped (shorter than %.2f)' % (name, L, MIN_LEN))
            k = m + 1
    return {'lines': lines, 'dot': DOT_AT, 'notes': notes}


def judge(pl, geo, model=None, quiet=False):
    model = model or C.load(pl.dir, 'model_placed.json')
    ops, (silk, vis) = openings(model), other_silk()
    bad, board = [], pl.base['board']
    strokes = [('line %d' % i, C.to_board(pl.org, *l[:2]), C.to_board(pl.org, *l[2:]), SILK_W)
               for i, l in enumerate(geo['lines'], 1)]
    d = C.to_board(pl.org, *geo['dot'])
    strokes.append(('pin-1 dot', d, d, 2 * DOT_R + DOT_W))
    for n, a, b, w in strokes:
        g, what = stroke_gap(pl.org, a, b, w, ops, silk, board)
        if not quiet:
            print('  %-10s %s-%s w %.2f: smallest margin over its limit %+.3f mm (%s)%s' % (
                n, C.txy(a), C.txy(b), w, g, what, '' if g >= -1e-6 else '   <<<< FAIL'))
        if g < -1e-6:
            bad.append((n, what, round(g, 4)))
    for i, s in enumerate(strokes):
        for t in strokes[i + 1:]:
            g = seg_seg(s[1], s[2], t[1], t[2]) - (s[3] + t[3]) / 2
            if g < LIM and not quiet:
                print('  note: %s to %s %.3f mm (same footprint: not a silk-to-silk pair)' % (s[0], t[0], g))
    if not quiet:
        print('  other Bottom silk %d strokes; visible Bottom texts %s' % (len(silk), vis or 'none'))
    return bad


def main():
    pl = C.Plan(sys.argv[1])
    geo = geometry(pl)
    print('silk of %s at origin %s rotation 270 Bottom, plan %s' % (C.PATTERN, C.txy(pl.org), pl.name))
    for n in geo['notes']:
        print('  trim: ' + n)
    if '--control' in sys.argv:
        geo = {'dot': (6.60, -6.325), 'lines': geo['lines'] + [(6.825, 3.0, 6.825, 4.2), (-6.0, -7.0, 6.0, -7.0)]}
        print('  CONTROL: dot moved onto G1 / the body, a line run into G3, a line under the front of the body')
    bad = judge(pl, geo)
    print('SILK: %s %s' % ('PASS' if not bad else 'FAIL', bad or ''))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
