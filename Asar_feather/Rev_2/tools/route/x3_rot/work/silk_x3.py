"""Read-only silk gate for the X3 turn (Bottom Overlay): the board's SilkToSolderMaskClearance (10 mil, silk vs pad
mask opening, exposed copper) and SilkToSilkClearance (10 mil) rules, measured on the stroke edges of overlay tracks
and arcs (arcs as 64-segment polylines), BASE (saved board, model_base pads) vs PLACED (X3-owned silk turned with the
same pad-target map as build.py, R80-owned silk 0.10 mm south, model_placed pads). Mask openings as tools/pad_gate.py
grows them (Rules6 SolderMaskExpansion per part; rect -> sharp rect). Visible free Bottom texts within 1.5 mm of an
X3/R80 pad are listed for review (text strokes are not modelled). Owned texts are hidden (X3, R80 NameOn/CommentOn
False). PASS = no pair under 0.254 that involves X3/R80 silk or pads and is not already in the base.
    python -B work/silk_x3.py"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
XR = os.path.dirname(HERE)
TOOLS = os.path.normpath(os.path.join(XR, '..', '..'))
sys.path.insert(0, TOOLS)
sys.path.insert(0, os.path.join(XR, '..', 'mount_fix'))
import pad_gate as PG                                            # noqa: E402
import silk_decode as SD                                         # noqa: E402

BOARD = os.path.normpath(os.path.join(TOOLS, '..', 'Asar_feather.PrjPcb', 'asar_feather.PcbDoc'))
LIM = 0.254
MOVED = ('X3', 'R80')
parts = {p['ref']: p for p in json.load(open(os.path.join(XR, 'parts.json')))}
x3 = parts['X3']
p1o, p1n = x3['from']['pads']['1'], x3['to']['pads']['1']
SX, SY = p1o[0] + p1n[0], p1o[1] + p1n[1]


def mv(owner, x, y):
    if owner == 'X3':
        return SX - x, SY - y
    if owner == 'R80':
        return x, y - 0.10
    return x, y


def segs(silk, placed):
    out = []
    for t in silk['tracks']:
        if t['layer'] != 'Bottom Overlay':
            continue
        a, b = (t['x1'], t['y1']), (t['x2'], t['y2'])
        if placed:
            a, b = mv(t['owner'], *a), mv(t['owner'], *b)
        out.append((t['owner'], a, b, t['w']))
    for c in silk['arcs']:
        if c['layer'] != 'Bottom Overlay':
            continue
        sa, ea = c['sa'], c['ea']
        if ea <= sa:
            ea += 360
        n = 64
        pts = [(c['x'] + c['r'] * math.cos(math.radians(sa + (ea - sa) * k / n)),
                c['y'] + c['r'] * math.sin(math.radians(sa + (ea - sa) * k / n))) for k in range(n + 1)]
        if placed:
            pts = [mv(c['owner'], *p) for p in pts]
        for k in range(n):
            out.append((c['owner'], pts[k], pts[k + 1], c['w']))
    return out


def seg_box(a, b, cx, cy, hx, hy):
    """distance from segment ab to the axis-aligned box centre (cx, cy) half-extents (hx, hy); sampled + exact ends"""
    best = 1e9
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    n = max(1, int(L / 0.005))
    for k in range(n + 1):
        x = a[0] + (b[0] - a[0]) * k / n
        y = a[1] + (b[1] - a[1]) * k / n
        dx = max(abs(x - cx) - hx, 0.0)
        dy = max(abs(y - cy) - hy, 0.0)
        best = min(best, math.hypot(dx, dy))
    return best


def seg_seg(a, b, c, d):
    def ps(p, q, r):
        qx, qy = r[0] - q[0], r[1] - q[1]
        L2 = qx * qx + qy * qy
        t = 0 if L2 == 0 else max(0, min(1, ((p[0] - q[0]) * qx + (p[1] - q[1]) * qy) / L2))
        return math.hypot(p[0] - q[0] - t * qx, p[1] - q[1] - t * qy)

    def cross(o, p, q):
        return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])
    if (cross(a, b, c) * cross(a, b, d) < 0) and (cross(c, d, a) * cross(c, d, b) < 0):
        return 0.0
    return min(ps(a, c, d), ps(b, c, d), ps(c, a, b), ps(d, a, b))


def masks(model, exp, truth):
    out = []
    for p in model['pads']:
        if 'Bottom Layer' not in p['layers']:
            continue
        P = PG.Pad(p, ['Bottom Layer'][0], truth, exp)
        hx, hy, r = P.mk
        out.append((p['ref'], p['pad'], p['x'], p['y'], hx + r, hy + r))   # round lands: box of the grown land (conservative)
    return out


def judge(tag, model, silk, placed, exp, truth):
    S = segs(silk, placed)
    M = masks(model, exp, truth)
    sm, ss = [], []
    for (own, a, b, w) in S:
        for (ref, pn, cx, cy, hx, hy) in M:
            if own not in MOVED and ref not in MOVED:
                continue
            if abs((a[0] + b[0]) / 2 - cx) > 4 or abs((a[1] + b[1]) / 2 - cy) > 4:
                continue
            g = seg_box(a, b, cx, cy, hx, hy) - w / 2
            if g < LIM:
                sm.append((round(g, 4), own, '%s-%s' % (ref, pn)))
    for i, (o1, a, b, w1) in enumerate(S):
        for (o2, c, d, w2) in S[i + 1:]:
            if o1 == o2 or (o1 not in MOVED and o2 not in MOVED):
                continue
            g = seg_seg(a, b, c, d) - (w1 + w2) / 2
            if g < LIM:
                ss.append((round(g, 4), o1, o2))
    sm = sorted(set(sm))
    ss = sorted(set(ss))
    print('  %s: silk-to-mask pairs < %.3f involving X3/R80: %d %s' % (tag, LIM, len(sm), sm[:12]))
    print('  %s: silk-to-silk pairs < %.3f involving X3/R80 silk: %d %s' % (tag, LIM, len(ss), ss[:12]))
    return sm, ss


def main():
    silk = SD.decode(BOARD)
    rules = PG.read_rules(BOARD)
    exp, _, _ = PG.mask_rules(rules)
    truth = PG.load_truth(PG.TRUTH)
    base = json.load(open(os.path.join(XR, 'model_base.json')))
    placed = json.load(open(os.path.join(XR, 'model_placed.json')))
    nown = {r: sum(1 for k in ('tracks', 'arcs') for t in silk[k] if t['owner'] == r and t['layer'] == 'Bottom Overlay')
            for r in MOVED}
    print('Bottom Overlay primitives owned: %s; X3 owned texts %s' % (
        nown, [(t['text'], t['layer']) for t in silk['texts'] if t['owner'] in MOVED]))
    for r in MOVED:
        c = silk['comps'][r]
        print('  %s Components6: layer %s rot %s NameOn %s CommentOn %s' % (r, c['layer'], c['rot'], c['NameOn'], c['CommentOn']))
    b_sm, b_ss = judge('BASE  ', base, silk, False, exp, truth)
    p_sm, p_ss = judge('PLACED', placed, silk, True, exp, truth)
    # pairs are named by owner/pad, not position: a pair present in the base is pre-existing
    new_sm = [x for x in p_sm if (x[1], x[2]) not in {(y[1], y[2]) for y in b_sm}]
    new_ss = [x for x in p_ss if (x[1], x[2]) not in {(y[1], y[2]) for y in b_ss}]
    pads = [p for p in placed['pads'] if p['ref'] in MOVED]
    near = []
    for t in silk['texts']:
        if t['layer'] != 'Bottom Overlay' or t['owner'] is not None:
            continue
        d = min(math.hypot(t['x'] - p['x'], t['y'] - p['y']) for p in pads)
        if d < 1.5:
            near.append((t['text'], t['x'], t['y'], round(d, 3)))
    print('  free Bottom texts within 1.5 mm of an X3/R80 pad (anchor distance): %s' % near)
    ok = not new_sm and not new_ss
    print('SILK X3: %s (new silk-to-mask %d, new silk-to-silk %d)' % ('PASS' if ok else 'FAIL', len(new_sm), len(new_ss)))
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
