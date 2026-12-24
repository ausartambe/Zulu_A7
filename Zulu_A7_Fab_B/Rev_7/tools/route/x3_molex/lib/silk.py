"""silk.py -- silkscreen rules (Silk To Solder Mask 0.254, Silk To Silk 0.254, 0.254 to the edge) on the overlay of board_facts.json.

Ink-box model and gap functions of Rev 5's silkgeo.py (stroke font: advance h, '1' / 'I' 5/6 h, last glyph 2/3 h or 1/3 h, plus half a
stroke; Bottom texts are mirrored).  Two metrics: 'copper' (what Altium's rule measures, pad copper) and 'opening' (stricter).
X3's own ink is replaced by the Molex footprint's, moved parts carry theirs (none of C148, C167, R34, R35 shows any).
"""
import math

import mask as MK

SS = 0.254
TOP, BOT = 33, 34


def ink_w(s, h):
    return 0.0 if not s else sum((5 / 6 if c in '1I' else 1.0) * h for c in s[:-1]) + (1 / 3 if s[-1] in '1I' else 2 / 3) * h


def box_of(t):
    h, e, x, y = t['h'], t['stroke'] / 2, t['x'], t['y']
    w, r = ink_w(t['text'], h), round(t['rot']) % 360
    if t['layer'] == BOT:
        if r:
            raise ValueError('mirrored text at %d deg not modelled: %r' % (r, t['text']))
        return (x - w - e, y - e, x + e, y + h + e)
    return [(x - e, y - e, x + w + e, y + h + e), (x - h - e, y - e, x + e, y + w + e), (x - w - e, y - h - e, x + e, y + e),
            (x - e, y - w - e, x + h + e, y + e)][{0: 0, 90: 1, 180: 2, 270: 3}[r]]


def bgap(a, b):
    dx, dy = max(a[0] - b[2], b[0] - a[2]), max(a[1] - b[3], b[1] - a[3])
    return max(dx, dy) if dx < 0 and dy < 0 else math.hypot(max(dx, 0), max(dy, 0))


def seg_box(s, b):
    if (b[0] <= s[0] <= b[2] and b[1] <= s[1] <= b[3]) or (b[0] <= s[2] <= b[2] and b[1] <= s[3] <= b[3]):
        return 0.0
    c = [(b[0], b[1]), (b[2], b[1]), (b[2], b[3]), (b[0], b[3])]
    return min(MK.seg_seg((s[0], s[1]), (s[2], s[3]), c[i], c[(i + 1) % 4]) for i in range(4))


def pad_boxes(F, M, recs):
    """per side: pad copper box / disc and the mask expansion"""
    out = {TOP: [], BOT: []}
    for p in M['pads']:
        rec = recs['%s|%s' % (p['ref'], p['pad'])]
        et, eb, _ = MK.expansion(F, p['ref'])
        if rec['mode'] == 2:
            et = eb = rec['manual']
        c, s = abs(math.cos(math.radians(rec['rot']))), abs(math.sin(math.radians(rec['rot'])))
        for lay, side, e in ((TOP, 'Top', et), (BOT, 'Bottom', eb)):
            if side in rec['on']:
                sx, sy, sh = rec['per'][side]
                w, h = sx * c + sy * s, sx * s + sy * c
                out[lay].append({'name': '%s-%s' % (p['ref'], p['pad']), 'x': p['x'], 'y': p['y'], 'e': e,
                                 'round': sh == 1 and abs(sx - sy) < 1e-9 and rec['alt'] != 9,
                                 'box': (p['x'] - w / 2, p['y'] - h / 2, p['x'] + w / 2, p['y'] + h / 2)})
    return out


def build(F, xf=None, yc=None, moved=(), silk_moves=()):
    """overlay of the result board: X3 ink swapped when xf / yc are given -> (overlay, problems)"""
    O = {k: [dict(o) for o in v] for k, v in F['overlay'].items()}
    probs = []
    if xf is not None:
        for k in O:
            O[k] = [o for o in O[k] if o['ref'] != 'X3']
        ox, oy = xf + 7.025, yc
        w = lambda q: (round(ox + q[1], 4), round(oy - q[0], 4))            # Top, rotation 270
        for t in F['molex']['ink']['tracks']:
            a, b = w(t['a']), w(t['b'])
            O['tracks'].append({'layer': TOP, 'ref': 'X3', 'x1': a[0], 'y1': a[1], 'x2': b[0], 'y2': b[1], 'w': t['w']})
        for c in F['molex']['ink']['arcs']:
            a = w(c['c'])
            O['arcs'].append({'layer': TOP, 'ref': 'X3', 'cx': a[0], 'cy': a[1], 'r': c['r'], 'w': c['w']})
    for ref in moved:
        if any(o['ref'] == ref for k in O for o in O[k]):
            probs.append('%s shows ink of its own: a move with ink is not modelled' % ref)
    for m in silk_moves or ():
        hit = [t for t in O['texts'] if t['kind'] == 'free' and t['text'] == m['text'] and
               math.hypot(t['x'] - m['from'][0], t['y'] - m['from'][1]) < 0.02]
        if len(hit) != 1:
            probs.append('silk_moves %s: %d matching free texts' % (m, len(hit)))
        else:
            hit[0]['x'], hit[0]['y'] = float(m['to'][0]), float(m['to'][1])
    return O, probs


def check(F, M, recs, O):
    """every finding under 0.254 -> {'copper': {text: gap}, 'opening': {text: gap}}"""
    W, H = M['board']['w'], M['board']['h']
    res = {'copper': {}, 'opening': {}}
    pads = pad_boxes(F, M, recs)

    def add(metrics, what, g):
        for m in metrics:
            res[m][what] = round(min(g, res[m].get(what, 9)), 4)
    both = ('copper', 'opening')
    T = [(t['layer'], 'text %r@(%.3f,%.3f)' % (t['text'], t['x'], t['y']), box_of(t)) for t in O['texts']]
    S = [(s['layer'], s['ref'], 'line %s (%.3f,%.3f)-(%.3f,%.3f)' % (s['ref'], s['x1'], s['y1'], s['x2'], s['y2']),
          (s['x1'], s['y1'], s['x2'], s['y2']), s['w'] / 2) for s in O['tracks']] + \
        [(a['layer'], a['ref'], 'dot %s (%.3f,%.3f)' % (a['ref'], a['cx'], a['cy']), (a['cx'], a['cy'], a['cx'], a['cy']),
          a['r'] + a['w'] / 2) for a in O['arcs']]
    for i, (lay, nm, b) in enumerate(T):
        e = min(b[0], b[1], W - b[2], H - b[3])
        if e < SS - 1e-4:
            add(both, nm + ' | board edge', e)
        for lay2, nm2, b2 in T[i + 1:]:
            if lay2 == lay and bgap(b, b2) < SS - 1e-4:
                add(both, nm + ' | ' + nm2, bgap(b, b2))
        for lay2, ref, nm2, s, hw in S:
            if lay2 == lay and seg_box(s, b) - hw < SS - 1e-4:
                add(both, nm + ' | ' + nm2, seg_box(s, b) - hw)
        for p in pads[lay]:
            if p['x'] < b[0] - 5 or p['x'] > b[2] + 5 or p['y'] < b[1] - 5 or p['y'] > b[3] + 5:
                continue
            g = seg_box((p['x'], p['y'], p['x'], p['y']), b) - (p['box'][2] - p['box'][0]) / 2 if p['round'] else bgap(p['box'], b)
            for m, gg in (('copper', g), ('opening', g - p['e'] if p['round'] else bgap([p['box'][0] - p['e'], p['box'][1] - p['e'],
                                                                                       p['box'][2] + p['e'], p['box'][3] + p['e']], b))):
                if gg < SS - 1e-4:
                    add((m,), nm + ' | pad ' + p['name'], gg)
    for i, (lay, ref, nm, s, hw) in enumerate(S):
        e = min(min(s[0], s[2]), min(s[1], s[3]), W - max(s[0], s[2]), H - max(s[1], s[3])) - hw
        if e < SS - 1e-4:
            add(both, nm + ' | board edge', e)
        for p in pads[lay]:
            for m, ex in (('copper', 0.0), ('opening', p['e'])):
                if p['round']:
                    g = MK.pt_seg((p['x'], p['y']), (s[0], s[1]), (s[2], s[3])) - (p['box'][2] - p['box'][0]) / 2 - ex - hw
                else:
                    g = seg_box(s, (p['box'][0] - ex, p['box'][1] - ex, p['box'][2] + ex, p['box'][3] + ex)) - hw
                if g < SS - 1e-4:
                    add((m,), nm + ' | pad ' + p['name'], g)
        for lay2, ref2, nm2, s2, hw2 in S[i + 1:]:
            if lay2 == lay and ref2 != ref:
                g = MK.seg_seg((s[0], s[1]), (s[2], s[3]), (s2[0], s2[1]), (s2[2], s2[3])) - hw - hw2
                if g < SS - 1e-4:
                    add(both, nm + ' | ' + nm2, g)
    return res
