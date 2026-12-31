"""silkgeo.py -- silkscreen ink-box model and gap functions, Fab B Rev 4 JTAG harness (2026-12-10).

Copied unchanged (functions and constants) from Rev_3/tools/route/rev3/silk/rev3_silk.py, which is read-only; left out:
its Rev 3 loader (load(), which read files beside it and shifted Rev 3's moved parts) and its main() spot search.
Rules (released DRC, 0 violations): Silk To Solder Mask 0.254 (IsPad),(All) measured to exposed copper; Silk To Silk
0.254 (text boxes); legend-to-edge 0.254.  Two metrics: copper (pad copper) and opening (pad + mask expansion; stricter).
Ink model = check_silk.py (stroke font: advance h, '1'/'I' 5/6 h, last glyph 2/3 h or 1/3 h, plus half stroke).
Bottom Overlay texts are MIRRORED (a rot-0 mirrored text's ink runs -x from the anchor).
"""
# NE study copy (2026-12-16): paths relative.  Was: Rev 5 STEMMA harness copy (2026-12-15) of the Rev 4 file of the same name: paths re-pointed to Rev_5 / scratch copies.
import math

SS = SM = 0.254
MARGIN = 0.260
TOP, BOT = 33, 34
NEAR = 2.0          # obstacles farther than this from a candidate box cannot decide it (prefilter only)
DOT_R = 0.2         # the 0.40 mm polarity dot: arc r 0.10, width 0.20


def ink_w(s, h):
    if not s:
        return 0.0
    return sum((5 / 6 if c in '1I' else 1.0) * h for c in s[:-1]) + (1 / 3 if s[-1] in '1I' else 2 / 3) * h


def box_of(t):
    h, e, x, y = t['h'], t['stroke'] / 2, t['x'], t['y']
    w = ink_w(t['text'], h)
    r = round(t['rot']) % 360
    if t['layer'] == BOT:
        assert r == 0, ('mirrored text at %d deg not modelled' % r, t['text'])
        return (x - w - e, y - e, x + e, y + h + e)
    return [(x - e, y - e, x + w + e, y + h + e), (x - h - e, y - e, x + e, y + w + e),
            (x - w - e, y - h - e, x + e, y + e), (x - e, y - w - e, x + h + e, y + e)][{0: 0, 90: 1, 180: 2, 270: 3}[r]]


def bgap(a, b):
    dx = max(a[0] - b[2], b[0] - a[2]); dy = max(a[1] - b[3], b[1] - a[3])
    return max(dx, dy) if dx < 0 and dy < 0 else math.hypot(max(dx, 0), max(dy, 0))


def pt_seg(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    L = dx * dx + dy * dy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / L))
    return math.hypot(px - x1 - t * dx, py - y1 - t * dy)


def seg_box(x1, y1, x2, y2, b):
    """exact distance segment <-> axis box (0 when they touch or cross)"""
    if (b[0] <= x1 <= b[2] and b[1] <= y1 <= b[3]) or (b[0] <= x2 <= b[2] and b[1] <= y2 <= b[3]):
        return 0.0
    corners = [(b[0], b[1]), (b[2], b[1]), (b[2], b[3]), (b[0], b[3])]

    def o(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    for i in range(4):
        p3, p4 = corners[i], corners[(i + 1) % 4]
        if o((x1, y1), (x2, y2), p3) * o((x1, y1), (x2, y2), p4) < 0 and o(p3, p4, (x1, y1)) * o(p3, p4, (x2, y2)) < 0:
            return 0.0
    d = min(bgap((x1, y1, x1, y1), b), bgap((x2, y2, x2, y2), b))
    return min([d] + [pt_seg(cx, cy, x1, y1, x2, y2) for cx, cy in corners])


def circ_box(cx, cy, r, b):
    dx = max(b[0] - cx, 0, cx - b[2]); dy = max(b[1] - cy, 0, cy - b[3])
    return math.hypot(dx, dy) - r


def seg_seg(a, b):
    return min(pt_seg(a[0], a[1], *b), pt_seg(a[2], a[3], *b), pt_seg(b[0], b[1], *a), pt_seg(b[2], b[3], *a))


def pad_box_gap(p, b, metric):
    m = p['mask'] if metric == 'opening' else p['cu']
    if p['shape'] == 'circle':
        return circ_box(p['x'], p['y'], (m[2] - m[0]) / 2, b)
    return bgap(b, m)


def pad_seg_gap(p, seg, hw, metric):
    m = p['mask'] if metric == 'opening' else p['cu']
    if p['shape'] == 'circle':
        return pt_seg(p['x'], p['y'], *seg) - (m[2] - m[0]) / 2 - hw
    return seg_box(*seg, m) - hw


def grow(b, d):
    return (b[0] - d, b[1] - d, b[2] + d, b[3] + d)


def hit(a, b):
    return a[0] <= b[2] and b[0] <= a[2] and a[1] <= b[3] and b[1] <= a[3]


def text_gaps(G, t, texts, metric='opening', near=None):
    """every gap of text t -> list of (gap, what, rule); rule 0.0 = same-side body (must not overlap)"""
    side = 'Top' if t['layer'] == TOP else 'Bottom'
    b = box_of(t)
    nb = grow(b, near) if near else None
    W, H = G['board']['w'], G['board']['h']
    out = [(min(b[0], b[1], W - b[2], H - b[3]), 'board edge', SS)]
    for u in texts:
        if u['layer'] == t['layer'] and u['idx'] != t.get('idx'):
            ub = box_of(u)
            if nb is None or hit(nb, ub):
                out.append((bgap(b, ub), 'text %r@(%.3f,%.3f)' % (u['text'], u['x'], u['y']), SS))
    for s in G['tracks']:
        if s['layer'] == t['layer'] and not s.get('deleted'):
            if nb is None or hit(nb, (min(s['x1'], s['x2']), min(s['y1'], s['y2']), max(s['x1'], s['x2']), max(s['y1'], s['y2']))):
                out.append((seg_box(s['x1'], s['y1'], s['x2'], s['y2'], b) - s['w'] / 2, 'track %s' % s['ref'], SS))
    for a in G['arcs']:
        if a['layer'] == t['layer']:
            out.append((circ_box(a['cx'], a['cy'], a['r'] + a['w'] / 2, b), 'arc %s' % a['ref'], SS))
    for p in G['pads']:
        if p['side'] == side and (nb is None or hit(nb, p['mask'])):
            out.append((pad_box_gap(p, b, metric), '%s %s-%s' % (metric, p['ref'], p['pad']), SM))
    for r, bs in G['bodies'].get(side, {}).items():
        for bb in bs:
            if nb is None or hit(nb, bb):
                out.append((bgap(b, bb), 'body %s' % r, 0.0))
    return out


def dot_gaps(G, cx, cy, owner, texts, metric='opening'):
    """the 0.40 mm dot (disc r 0.2) at (cx, cy) owned by `owner` -> (gap, what, rule)"""
    W, H = G['board']['w'], G['board']['h']
    out = [(min(cx, cy, W - cx, H - cy) - DOT_R, 'board edge', SS)]
    for u in texts:
        if u['layer'] == TOP:
            out.append((circ_box(cx, cy, DOT_R, box_of(u)), 'text %r' % u['text'], SS))
    for s in G['tracks']:
        if s['layer'] == TOP and not s.get('deleted') and s['ref'] != owner:
            out.append((pt_seg(cx, cy, s['x1'], s['y1'], s['x2'], s['y2']) - DOT_R - s['w'] / 2, 'track %s' % s['ref'], SS))
    for a in G['arcs']:
        if a['layer'] == TOP and a['ref'] != owner:
            out.append((math.hypot(cx - a['cx'], cy - a['cy']) - DOT_R - a['r'] - a['w'] / 2, 'arc %s' % a['ref'], SS))
    for p in G['pads']:
        if p['side'] == 'Top':
            m = p['mask'] if metric == 'opening' else p['cu']
            g = (math.hypot(cx - p['x'], cy - p['y']) - (m[2] - m[0]) / 2 if p['shape'] == 'circle'
                 else circ_box(cx, cy, 0.0, m)) - DOT_R
            out.append((g, '%s %s-%s' % (metric, p['ref'], p['pad']), SM))
    for r, bs in G['bodies'].get('Top', {}).items():
        if r != owner:
            for bb in bs:
                out.append((circ_box(cx, cy, DOT_R, bb), 'body %s' % r, 0.0))
    return out


def worst(gaps):
    return min(gaps, key=lambda g: g[0] - g[2])


def shown_texts(G, edits, add=()):
    T = []
    for t in G['texts']:
        if t['shown']:
            t = dict(t)
            t.update(edits.get(t['idx'], {}))
            T.append(t)
    return T + list(add)


def full_check(G, T, metric):
    """every shown text, every overlay track/arc: rule failures (< 0.254) in `metric`"""
    fails = []
    for t in T:
        later = [u for u in T if u['idx'] > t['idx']]
        for g, what, rule in text_gaps(G, t, later, metric):
            if rule > 0 and g < rule - 1e-4:
                fails.append(('text %r@(%.3f,%.3f)' % (t['text'], t['x'], t['y']), what, round(g, 4)))
    prims = [('track', s['layer'], s['ref'], (s['x1'], s['y1'], s['x2'], s['y2']), s['w'] / 2) for s in G['tracks']
             if not s.get('deleted')] + \
            [('arc', a['layer'], a['ref'], (a['cx'], a['cy'], a['cx'], a['cy']), a['r'] + a['w'] / 2) for a in G['arcs']]
    for kind, lay, ref, seg, hw in prims:
        side = 'Top' if lay == TOP else 'Bottom'
        for p in G['pads']:
            if p['side'] == side:
                g = pad_seg_gap(p, seg, hw, metric)
                if g < SM - 1e-4:
                    fails.append(('%s %s %s' % (kind, ref, tuple(round(v, 3) for v in seg)), '%s %s-%s' % (metric, p['ref'], p['pad']),
                                  round(g, 4)))
    for i, (k1, l1, r1, s1, w1) in enumerate(prims):
        for k2, l2, r2, s2, w2 in prims[i + 1:]:
            if l1 == l2 and r1 != r2:
                g = seg_seg(s1, s2) - w1 - w2
                if g < SS - 1e-4:
                    fails.append(('%s %s %s' % (k1, r1, tuple(round(v, 3) for v in s1)),
                                  '%s %s %s' % (k2, r2, tuple(round(v, 3) for v in s2)), round(g, 4)))
    return fails


def search(G, T, base, xs, ys, pref, margin=MARGIN):
    best = []
    for x in xs:
        for y in ys:
            t = dict(base, x=round(x, 4), y=round(y, 4))
            gs = text_gaps(G, t, T, 'opening', near=NEAR)
            if all(g >= (rule + margin - SS - 1e-6 if rule > 0 else 0.0) for g, what, rule in gs):
                w = worst([g for g in gs if g[2] > 0])
                best.append((round(math.hypot(t['x'] - pref[0], t['y'] - pref[1]), 4), t['x'], t['y'], t['rot'], round(w[0], 4), w[1]))
    best.sort()
    return best


def frange(a, b, s):
    return [round(a + i * s, 4) for i in range(int(round((b - a) / s)) + 1)]
