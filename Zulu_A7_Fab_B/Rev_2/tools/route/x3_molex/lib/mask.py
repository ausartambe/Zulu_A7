"""mask.py -- solder-mask openings and webs, the way Altium writes GTS / GBS (the reader and geometry of Rev 5's sliver.py,
which was proven flash by flash against released Gerbers; here the pad records come from board_facts.json).

opening = copper shape grown by the SolderMaskExpansion rule of the pad's part (X3 0.04, U2 0.035, U1 0, all others 0.05 mm):
rect grows with square corners, round grows its radius, octagon keeps Altium's chamfer.  Vias are tented on this board (rule
SolderMaskExpansion_Vias), so they open nothing.  A web is the gap between two openings on one side; below 0.10 mm the
MinimumSolderMaskSliver rule flags it; openings closer than 1e-4 are one merged opening.
"""
import math
import re

SIDES = ('Top', 'Bottom')
TOUCH, EPS = 1e-4, 1e-5


def expansion(F, ref):
    for r in F['mask_rules']:
        if r['scope'] == 'IsVia':
            continue
        m = re.fullmatch(r"InComponent\('([^']*)'\)", r['scope'])
        if r['scope'] == 'All' or (m and m.group(1) == ref):
            return r['e_top'], r['e_bottom'], r['name']
        if not m:
            raise ValueError('mask rule scope not modelled: %r' % r['scope'])
    raise ValueError('no mask rule for %s' % ref)


def rot_pts(pts, a, x, y):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return [(x + px * c - py * s, y + px * s + py * c) for px, py in pts]


def opening(rec, side, x, y, e):
    sx, sy, sh = rec['per'][side]
    rc = lambda hx, hy: [(hx, hy), (-hx, hy), (-hx, -hy), (hx, -hy)]
    r = 0.0
    if sh == 1 and rec['alt'] == 9:
        q = rec['cr'] / 100.0 * min(sx, sy) / 2
        core, r = rc(sx / 2 - q, sy / 2 - q), q + e
    elif sh == 1:
        r = min(sx, sy) / 2
        core = [(0.0, 0.0)] if abs(sx - sy) < 1e-9 else [(-(sx - sy) / 2, 0.0), ((sx - sy) / 2, 0.0)] if sx > sy else \
            [(0.0, -(sy - sx) / 2), (0.0, (sy - sx) / 2)]
        r += e
    elif sh == 2:
        core = rc(sx / 2 + e, sy / 2 + e)
    elif sh == 3:
        a, b = sx / 2 + e, sy / 2 + e
        c = min(a, b) / 2
        core = [(a, b - c), (a - c, b), (-(a - c), b), (-a, b - c), (-a, -(b - c)), (-(a - c), -b), (a - c, -b), (a, -(b - c))]
    else:
        raise ValueError('pad shape %d not modelled' % sh)
    return rot_pts(core, rec['rot'], x, y), r


def pt_seg(p, a, b):
    vx, vy = b[0] - a[0], b[1] - a[1]
    L = vx * vx + vy * vy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * vx + (p[1] - a[1]) * vy) / L))
    return math.hypot(a[0] + t * vx - p[0], a[1] + t * vy - p[1])


def seg_seg(a, b, c, d):
    o = lambda p, q, r: (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    if o(c, d, a) * o(c, d, b) < 0 and o(a, b, c) * o(a, b, d) < 0:
        return 0.0
    return min(pt_seg(a, c, d), pt_seg(b, c, d), pt_seg(c, a, b), pt_seg(d, a, b))


def edges(p):
    return [(p[0], p[0])] if len(p) == 1 else [(p[0], p[1])] if len(p) == 2 else [(p[i], p[(i + 1) % len(p)]) for i in range(len(p))]


def inside(p, poly):
    if len(poly) < 3:
        return False
    sgn = 0
    for a, b in edges(poly):
        cr = (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
        if abs(cr) < 1e-12:
            continue
        s = 1 if cr > 0 else -1
        if sgn and s != sgn:
            return False
        sgn = s
    return True


def core_dist(A, B):
    if any(inside(p, B) for p in A) or any(inside(p, A) for p in B):
        return 0.0
    return min(seg_seg(a, b, c, d) for a, b in edges(A) for c, d in edges(B))


def web(a, b):
    return core_dist(a['core'], b['core']) - a['r'] - b['r']


def records(F, M, new_refs, turns):
    """mask record of every pad of model M: board_facts for the unchanged parts, the moved parts' records turned, and plain
    rectangles for X3 when it is the Molex (its footprint pads are rectangles with the rule's expansion)"""
    out, bad = {}, []
    for p in M['pads']:
        k = '%s|%s' % (p['ref'], p['pad'])
        if p['ref'] in new_refs:
            rec = {'rot': 0.0, 'on': ['Top'], 'per': {'Top': [p['w'], p['h'], 2], 'Bottom': [p['w'], p['h'], 2]}, 'alt': None,
                   'cr': None, 'tent': [False, False], 'mode': 1, 'manual': 0.0}
        else:
            rec = F['pads'][k]
            if p['ref'] in turns:
                rec = dict(rec, rot=(rec['rot'] + turns[p['ref']]) % 360.0)
        sx, sy, _ = rec['per'][rec['on'][0]]
        c, s = abs(math.cos(math.radians(rec['rot']))), abs(math.sin(math.radians(rec['rot'])))
        if abs(sx * c + sy * s - p['w']) > 2e-4 or abs(sx * s + sy * c - p['h']) > 2e-4:
            bad.append('%s model %.4f x %.4f, mask record %.4f x %.4f' % (k, p['w'], p['h'], sx * c + sy * s, sx * s + sy * c))
        out[k] = rec
    return out, bad


def openings(F, M, recs):
    out = {s: [] for s in SIDES}
    for p in M['pads']:
        rec = recs['%s|%s' % (p['ref'], p['pad'])]
        et, eb, name = expansion(F, p['ref'])
        if rec['mode'] == 2:
            et = eb = rec['manual']
        for side, e, tent in (('Top', et, rec['tent'][0]), ('Bottom', eb, rec['tent'][1])):
            if side not in rec['on'] or tent:
                continue
            core, r = opening(rec, side, p['x'], p['y'], e)
            xs, ys = [c[0] for c in core], [c[1] for c in core]
            out[side].append({'ref': p['ref'], 'pad': p['pad'], 'net': p['net'], 'x': p['x'], 'y': p['y'], 'core': core, 'r': r, 'e': e,
                              'bbox': (min(xs) - r, min(ys) - r, max(xs) + r, max(ys) + r)})
    return out


def webs(O, limit):
    """pairs of openings with 0 < gap < limit -> {(side, pads): (gap, text)}; merged pairs -> {(side, pads): text}"""
    rows, merged = {}, {}
    for side in SIDES:
        L = O[side]
        grid = {}
        for i, o in enumerate(L):
            b = o['bbox']
            for gx in range(int(math.floor(b[0] - limit)), int(math.floor(b[2] + limit)) + 1):
                for gy in range(int(math.floor(b[1] - limit)), int(math.floor(b[3] + limit)) + 1):
                    grid.setdefault((gx, gy), []).append(i)
        seen = set()
        for cell in grid.values():
            for ii, i in enumerate(cell):
                for j in cell[ii + 1:]:
                    k = (min(i, j), max(i, j))
                    if k in seen:
                        continue
                    seen.add(k)
                    a, b = L[k[0]], L[k[1]]
                    if a['bbox'][0] > b['bbox'][2] + limit or b['bbox'][0] > a['bbox'][2] + limit or \
                       a['bbox'][1] > b['bbox'][3] + limit or b['bbox'][1] > a['bbox'][3] + limit:
                        continue
                    g = web(a, b)
                    key = (side, frozenset(((a['ref'], a['pad']), (b['ref'], b['pad']))))
                    txt = '%s %s-%s(%s) / %s-%s(%s)' % (side, a['ref'], a['pad'], a['net'], b['ref'], b['pad'], b['net'])
                    if g < TOUCH:
                        if a['net'] != b['net'] or not a['net']:
                            merged[key] = txt
                    elif g < limit - EPS:
                        rows[key] = (g, txt)
    return rows, merged
