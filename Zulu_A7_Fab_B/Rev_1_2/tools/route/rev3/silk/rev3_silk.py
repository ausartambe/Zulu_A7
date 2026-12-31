"""rev3_silk.py -- Fab B Rev 3 silkscreen what-if and spot search (judge stage, 2026-12-10). Read-only on the board.

    python -B rev3_silk.py            (inputs and outputs beside this file; a few minutes)

Inputs (built with tools/route/x2_label_swap/geom.py, unchanged):
  geom_raw.json  PcbDoc e7c1957d overlay + pads/bodies of prep/base_new.json (every Rev 3 pad moved; X2 bottom bodies
                 regrouped 1-9 / 10-20 / 21-29 / 30-40 by body_check.build)
  geom_cur.json  the same overlay + pads/bodies of prep/base_cur.json (the released board), for the baseline
The PcbDoc overlay is still the released one, so the overlay FabB3_Place.pas moves with its parts is moved here too:
X4's 6 tracks + 1 arc by (+2.00, 0), LD6's arc (cathode dot) by (+0.3001, -0.4). X1, R136, R84, R86 own only hidden
texts.

Rules (released DRC, 32 rules, 0 violations): Silk To Solder Mask 0.254 (IsPad),(All) -- measured to EXPOSED COPPER
(docs/pin1_silk_dots.md); Silk To Silk 0.254; legend-to-edge 0.254 as check_silk.py. Two metrics are reported:
  copper  = the DRC metric (pad copper),
  opening = pad + mask expansion (geom.py EXP: 0.05, U2 0.035, U1 0, X3 0.04): stricter; every NEW spot here is chosen
            on this one with MARGIN 0.260 (0.006 over the rule), so it passes either way.
Ink model = check_silk.py (stroke font: advance h, '1'/'I' 5/6 h, last glyph 2/3 h or 1/3 h, plus half stroke).
Bottom Overlay texts are MIRRORED (Texts6 byte 35 = 1 on all 320 bottom texts, 0 on all 134 top texts); a rot-0
mirrored text's ink runs -x from the anchor (board_illustration.py): box (x - w - e, y - e, x + e, y + h + e).

Outputs: spots.json (chosen anchors, their measured gaps, the U2 corner tracks to delete) and report.txt.
"""
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SS = SM = 0.254
MARGIN = 0.260
TOP, BOT = 33, 34
SHIFT = {'X4': (2.0, 0.0), 'LD6': (0.3001, -0.4)}
NEAR = 2.0          # obstacles farther than this from a candidate box cannot decide it (prefilter only)
DOT_R = 0.2         # the 0.40 mm polarity dot: arc r 0.10, width 0.20


def load(name, shift):
    G = json.load(open(os.path.join(HERE, name)))
    if shift:
        for s in G['tracks']:
            d = SHIFT.get(s['ref'])
            if d:
                s['x1'] += d[0]; s['x2'] += d[0]; s['y1'] += d[1]; s['y2'] += d[1]
        for a in G['arcs']:
            d = SHIFT.get(a['ref'])
            if d:
                a['cx'] += d[0]; a['cy'] += d[1]
    for p in G['pads']:
        p['cu'] = [p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2]
    return G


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


def main():
    rep = []
    Gc, G3 = load('geom_cur.json', False), load('geom_raw.json', True)
    byname = {t['text']: t for t in G3['texts'] if t['shown'] and t['kind'] == 'free'}
    idx = {k: byname[k]['idx'] for k in ('C7', 'C20', 'C19', 'LD6', 'ZULU A7 2.2')}

    for metric in ('copper', 'opening'):
        fc = full_check(Gc, shown_texts(Gc, {}), metric)
        rep.append('BASELINE released board, %s metric: %d findings < 0.254' % (metric, len(fc)))
        rep += ['  %s | %s | %.4f' % f for f in fc]
    for metric in ('copper', 'opening'):
        f0 = full_check(G3, shown_texts(G3, {}), metric)
        rep.append('REV 3 parts moved, silk NOT edited, %s metric: %d findings' % (metric, len(f0)))
        rep += ['  %s | %s | %.4f' % f for f in f0]

    # ---- the U2 north-east corner L (owned by U2) now overlaps the new R136-1 land (R136 at (35.60, 19.10) rot 0):
    # no trim keeps 0.254 (the vertical stub lies beside the land over its whole length, the horizontal would keep
    # 0.02 mm), so both tracks are deleted; U2 keeps its other three corners, the pin-1 tick and the pin-1 dot.
    U2NE = []
    for s in G3['tracks']:
        if s['ref'] == 'U2' and s['layer'] == TOP and max(s['x1'], s['x2']) > 35.0 and min(s['y1'], s['y2']) > 18.0:
            s['deleted'] = True
            U2NE.append({k: round(s[k], 4) for k in ('x1', 'y1', 'x2', 'y2', 'w')})
    assert len(U2NE) == 2, U2NE
    rep.append('U2 north-east corner tracks deleted: %s' % U2NE)

    movers = set(idx.values())
    T_fixed = [t for t in shown_texts(G3, {}) if t['idx'] not in movers]
    chosen = {}

    def pick(name, base, xs, ys, pref, why, margin=MARGIN):
        cands = search(G3, T_fixed + list(chosen.values()), base, xs, ys, pref, margin)
        rep.append('%s: %d legal candidates (opening metric, margin %.3f, off bodies%s); nearest 5 to %s:'
                   % (name, len(cands), margin, why, pref))
        rep.extend(['    d %.3f  (%.3f, %.3f) rot %d  worst %.4f %s' % c for c in cands[:5]])
        assert cands, 'no %s spot' % name
        chosen[name] = dict(base, x=cands[0][1], y=cands[0][2])
        return cands

    # C7 / C20: pins 10 / 30 move -10.16 and so do their labels; the X2 row labels sit exactly 0.254 from their own
    # pin's opening on the released board (DRC 0), so these two are held to the rule, not to MARGIN.
    pick('C7', dict(byname['C7']), [26.1302], [22.189], (26.1302, 22.189), '; pin-relative, rule margin', SS)
    # C20 joins the row style: 3-character labels at pin_x - 0.94, rot 0 (C21 at 23.1902 = 24.13 - 0.94)
    pick('C20', dict(byname['C20'], rot=0.0), [25.73] + frange(25.60, 25.90, 0.01), [2.411], (25.73, 2.411),
         '; pin-relative, rule margin', SS)
    # C19 (pin 29 unchanged): released spot first; X4-MP2 moved only to 36.74
    t = dict(byname['C19'])
    gs = text_gaps(G3, t, T_fixed + list(chosen.values()))
    w = worst([g for g in gs if g[2] > 0])
    ok = all(g >= (rule - 1e-6 if rule > 0 else 0.0) for g, what, rule in gs)
    rep.append('C19 at its released spot (%.4f, %.4f): worst %.4f vs %s -> %s' % (t['x'], t['y'], w[0], w[1],
                                                                                 'KEPT (legal)' if ok else 'MUST MOVE'))
    assert ok
    chosen['C19'] = t
    # LD6 label: LD6 moved to (35.50, 20.00) rot 180 (A east at 36.30); keep it east of LD6 in its row
    pick('LD6', dict(byname['LD6']), frange(36.95, 38.40, 0.01), frange(19.30, 20.30, 0.01), (37.13, 19.60), '')
    # title 'ZULU A7' (1.3 / 0.18): same baseline band, slid east of X4's moved outline (x 37.45) and MP2 (36.74)
    # (aimed at x 38.00, 0.11 mm east of the first legal x 37.89, for 0.37 mm to MP2's opening instead of 0.26)
    pick('TITLE', dict(byname['ZULU A7 2.2'], text='ZULU A7'), frange(37.70, 40.00, 0.01), frange(3.50, 4.10, 0.01),
         (38.00, 3.77), '')
    # 'REV 2.6' Bottom Overlay, mirrored, 1.0 mm / 0.15 mm (PCBWay minimum 0.8 / 0.15): whole board, most clearance
    rb = dict(idx=100000, layer=BOT, text='REV 2.6', h=1.0, stroke=0.15, rot=0.0, kind='free', shown=True, ref=None)
    Wb, Hb = G3['board']['w'], G3['board']['h']
    c = search(G3, T_fixed + list(chosen.values()), rb, frange(7.0, Wb - 0.3, 0.1), frange(0.3, Hb - 1.3, 0.1), (Wb / 2, Hb / 2))
    c.sort(key=lambda k: (-round(k[4], 1), k[0]))
    rep.append('REV 2.6 (Bottom, mirrored, 1.0/0.15): %d legal candidates on a 0.1 grid; best 8 by worst gap (0.1 bins),'
               ' then nearest the centre:' % len(c))
    rep += ['    d %.3f  (%.3f, %.3f) rot %d  worst %.4f %s' % k for k in c[:8]]
    assert c
    chosen['REV'] = dict(rb, x=c[0][1], y=c[0][2])

    # ---- LD6 cathode dot: it moved with LD6 to (33.75, 19.425), onto U2-50. New spot near LD6-K (34.70, 20.00).
    K = [p for p in G3['pads'] if p['ref'] == 'LD6' and p['pad'] == 'K' and p['side'] == 'Top'][0]
    edits = {idx['C7']: {'x': chosen['C7']['x'], 'y': chosen['C7']['y']},
             idx['C20']: {'x': chosen['C20']['x'], 'y': chosen['C20']['y'], 'rot': 0.0},
             idx['LD6']: {'x': chosen['LD6']['x'], 'y': chosen['LD6']['y']},
             idx['ZULU A7 2.2']: {'text': 'ZULU A7', 'x': chosen['TITLE']['x'], 'y': chosen['TITLE']['y']}}
    T3 = shown_texts(G3, edits, [chosen['REV']])
    dots = []
    for x in frange(round(K['x'] - 1.6, 1), round(K['x'] + 1.6, 1), 0.025):
        for y in frange(round(K['y'] - 1.2, 1), round(K['y'] + 1.2, 1), 0.025):
            gs = dot_gaps(G3, x, y, 'LD6', T3)
            if all(g >= (rule + MARGIN - SS - 1e-6 if rule > 0 else 0.0) for g, what, rule in gs):
                cu = sorted((circ_box(x, y, DOT_R, p['cu']), p['ref'] + '-' + p['pad']) for p in G3['pads'] if p['side'] == 'Top')
                if cu[0][1] != 'LD6-K':
                    continue                       # the dot must sit nearest the cathode it marks
                w = worst([g for g in gs if g[2] > 0])
                dots.append((round(cu[0][0], 4), round(cu[1][0] - cu[0][0], 4), x, y, round(w[0], 4), w[1], cu[1][1]))
    dots.sort(key=lambda d: (d[0] > 0.30, -d[1], d[0]))   # within 0.30 of K: most unambiguous first
    rep.append('LD6 dot: %d legal centres (opening metric, margin %.3f, nearest pad = LD6-K); best 5 '
               '(gap to K, lead over next pad, x, y, worst, next pad):' % (len(dots), MARGIN))
    rep += ['    %s' % (d,) for d in dots[:5]]
    assert dots
    dot = dots[0]
    for a in G3['arcs']:
        if a['ref'] == 'LD6':
            dot_from = (round(a['cx'], 4), round(a['cy'], 4))
            a['cx'], a['cy'] = dot[2], dot[3]

    # ---- final state, both metrics
    out = {'U2_NE_corner_delete': U2NE, 'LD6_dot': {'from_after_place': dot_from, 'from_released': [33.4499, 19.825],
                                                    'to': [dot[2], dot[3]], 'gap_to_K_copper': dot[0], 'lead_over_next_pad': dot[1],
                                                    'worst_opening': dot[4], 'worst_against': dot[5]}}
    finals = {}
    for metric in ('copper', 'opening'):
        f3 = full_check(G3, T3, metric)
        finals[metric] = f3
        rep.append('REV 3 FINAL (all silk edits), %s metric: %d findings' % (metric, len(f3)))
        rep += ['  %s | %s | %.4f' % f for f in f3]
    spots = {}
    for k, t in chosen.items():
        gs = {m: [g for g in text_gaps(G3, t, T3, m) if g[2] > 0] for m in ('copper', 'opening')}
        bod = [g[1] for g in text_gaps(G3, t, T3) if g[2] == 0.0 and g[0] < 0]
        spots[k] = {'text': t['text'], 'layer': 'Top Overlay' if t['layer'] == TOP else 'Bottom Overlay',
                    'mirror': t['layer'] == BOT, 'x': t['x'], 'y': t['y'], 'rot': t['rot'], 'h': round(t['h'], 4),
                    'stroke': round(t['stroke'], 4), 'ink_box': [round(v, 4) for v in box_of(t)],
                    'worst_copper': round(worst(gs['copper'])[0], 4), 'worst_copper_vs': worst(gs['copper'])[1],
                    'worst_opening': round(worst(gs['opening'])[0], 4), 'worst_opening_vs': worst(gs['opening'])[1],
                    'over_body': bod}
        rep.append('%-6s %-10r (%.4f, %.4f) rot %d box %s worst copper %.4f (%s) opening %.4f (%s)%s' % (
            k, t['text'], t['x'], t['y'], t['rot'], spots[k]['ink_box'], spots[k]['worst_copper'], spots[k]['worst_copper_vs'],
            spots[k]['worst_opening'], spots[k]['worst_opening_vs'], ' OVER ' + str(bod) if bod else ''))
    out['texts'] = spots
    out['final_findings'] = finals
    out['margin'] = MARGIN
    json.dump(out, open(os.path.join(HERE, 'spots.json'), 'w', newline='\n'), indent=1)
    open(os.path.join(HERE, 'report.txt'), 'w', newline='\n').write('\n'.join(rep) + '\n')
    print('\n'.join(rep))


if __name__ == '__main__':
    main()
