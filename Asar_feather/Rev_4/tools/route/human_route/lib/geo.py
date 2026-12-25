"""geo.py -- exact copper geometry, object keys and the whole-board design-rule check, Asar Feather Rev 4.

Port (2026-12-23) of Zulu_A7_Fab_B/Rev_7/tools/route/x3_molex/lib/geo.py onto Asar's own tools/route_conn.py and tools/router.py
(clearances 0.09 / SDRAM 0.10 / SDRAM-CLK 0.20 on L3-L4, hole-to-hole 0.24, edge 0.30).  Every board constant comes from
lib/asar_facts.json (python -B lib/facts.py reads it out of the PcbDoc, rules.txt and model_base.json).  What differs from Fab B:
  via types   lasers Top-L2, L2-L3, L4-L5, L5-Bottom at 0.30/0.15 AND 0.25/0.10 (RoutingVias_uVia min), buried L3-L4 0.27/0.15,
              through 0.35/0.20; the four buried 0.30/0.15 vias of the base are legal at their own place only (BASE_ONLY)
  slots       X1 MH1 / MH2 plated slots 0.50 x 1.20 along x (Pads6 hole shape 2), not Fab B's 0.60 x 1.30 along y
  outline     50.80 x 22.86 with four 2.54 mm corner arcs (Board6): edge_gap() measures to the arcs, not to the box corner
"""
import json
import math
import os
import sys
from collections import Counter, defaultdict

sys.dont_write_bytecode = True
LIB = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/')
HR = os.path.dirname(LIB)
TOOLS = os.path.dirname(os.path.dirname(HR))
REV = os.path.dirname(TOOLS)
for _p in (TOOLS, LIB):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import route_conn as C  # noqa: E402
import router as R  # noqa: E402

FACTS = json.load(open(LIB + '/asar_facts.json'))
STACK = R.STACK
OUTER = ('Top Layer', 'Bottom Layer')
ROUTE = ('Top Layer', 'L3-SIG', 'L4-SIG', 'Bottom Layer')
VIA_TYPES = {(k.split('|')[0], k.split('|')[1], float(k.split('|')[2]), float(k.split('|')[3])): n for k, n in FACTS['via_types'].items()}
SLOTS = {(s['ref'], s['pad']): s for s in FACTS['slots']}         # plated slots: width, length, axis
ARCS = FACTS['outline']['arcs']                                   # corner arcs of the outline: cx, cy, r


def span(v):
    """the layers the via really occupies.  Altium (altium/diff_plan.py -> emit_rev4.py) draws a via from its first to its last layer,
    so a given span is rebuilt as the whole stack between its two end layers (2026-12-23 review F01: a through via written as
    [Top, Bottom] was checked on two layers only).  Either order of the end layers is accepted; the result runs top down."""
    s = v['span'] if 'span' in v else (v['from'], v['to'])
    a, b = sorted((STACK.index(s[0]), STACK.index(s[-1])))
    return list(STACK[a:b + 1])


def span_ok(v):
    """the via's own span list is already the contiguous top-down stack (False = a file that leaves inner layers out)"""
    return 'span' not in v or list(v['span']) == span(v)


def tk(t):
    a, b = (round(t['x1'], 4), round(t['y1'], 4)), (round(t['x2'], 4), round(t['y2'], 4))
    return (t['net'], t['layer'], round(t['w'], 4), tuple(sorted((a, b))))


def vk(v):
    s = span(v)
    return (v['net'], round(v['x'], 4), round(v['y'], 4), round(v['size'], 4), round(v['hole'], 4), s[0], s[-1])


BASE_ONLY = {vk(v) for v in FACTS['base_only_vias']}             # buried 0.30/0.15 of the base: legal where they are


# ------------------------------------------------------------------------------------------------ obround lands (review F11)
# X1 MH1 / MH2 are OBROUND 1.71 x 1.01 in the PcbDoc (Pads6 shape round, unequal sides; lib/facts.py 'obround_pads'), but 'rect' in
# model_base.json, and route_conn.ROUND covers only U1 / U3.  The model rect's corners are not copper: a track ending there is a
# dangling end in Altium (UnRoutedNet + NetAntennae).  route_conn.py belongs to tools/ and is not changed; instead its pad_point and
# pad_seg are wrapped here, once, so every user in this process (route_conn.islands, prune_stubs, judge, drc) measures the capsule:
# an axis segment of length |w - h| along the long side, radius min(w, h) / 2.  pad_round() is NOT changed (callers use it to treat a
# pad as a circle of radius min(w, h) / 2, which an obround is not), so box-based callers (obj_box, edge_gap, planes) keep the
# larger, conservative rect.
OBROUND = {(p['ref'], p['pad']) for p in FACTS.get('obround_pads', [])}


def capsule(p):
    """(x1, y1, x2, y2, r) of an obround land, or None"""
    if (p.get('ref'), p.get('pad')) not in OBROUND:
        return None
    a, r = abs(p['w'] - p['h']) / 2, min(p['w'], p['h']) / 2
    return (p['x'] - a, p['y'], p['x'] + a, p['y'], r) if p['w'] >= p['h'] else (p['x'], p['y'] - a, p['x'], p['y'] + a, r)


if not getattr(C, '_obround_wrapped', False):
    _pad_point_rc, _pad_seg_rc = C.pad_point, C.pad_seg

    def _pad_point(p, x, y):
        c = capsule(p)
        return _pad_point_rc(p, x, y) if c is None else max(0.0, C.seg_dist(c[0], c[1], c[2], c[3], x, y) - c[4])

    def _pad_seg(p, s):
        c = capsule(p)
        return _pad_seg_rc(p, s) if c is None else max(0.0, C.seg_seg(c[:4], s) - c[4])
    C.pad_point, C.pad_seg, C._obround_wrapped = _pad_point, _pad_seg, True


def pk(p):
    return (p['ref'], p['pad'], round(p['x'], 4), round(p['y'], 4))


def key(k, o):
    return (k,) + (pk(o) if k == 'p' else tk(o) if k == 't' else vk(o))


def vtype(v):
    s = span(v)
    t = VIA_TYPES.get((s[0], s[-1], round(v['size'], 2), round(v['hole'], 2)))
    if t and abs(v['size'] - round(v['size'], 2)) < 1e-4 and abs(v['hole'] - round(v['hole'], 2)) < 1e-4:
        return t
    return 'buried L3-L4 0.30/0.15 (base only)' if vk(v) in BASE_ONLY else None


def tlen(t):
    return math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1'])


def pad_layers(p):
    return p['layers'] or (STACK if p['drill'] > 0 else [])


def layers_of(k, o):
    return set(pad_layers(o)) if k == 'p' else {o['layer']} if k == 't' else set(o['span'])


def objs(M):
    return [('p', p) for p in M['pads']] + [('t', t) for t in M['tracks']] + [('v', v) for v in M['vias']]


def desc(k, o):
    if k == 'p':
        return '%s-%s(%s)@%.3f,%.3f' % (o['ref'], o['pad'], o['net'], o['x'], o['y'])
    if k == 't':
        return '%s %s w%.3f (%.3f,%.3f)-(%.3f,%.3f)' % (o['net'], o['layer'], o['w'], o['x1'], o['y1'], o['x2'], o['y2'])
    s = span(o)
    return '%s via %.3f,%.3f %s>%s %.2f/%.2f' % (o['net'], o['x'], o['y'], s[0][:3], s[-1][:3], o['size'], o['hole'])


# ------------------------------------------------------------------------------------------------ boxes
def pbox(p):
    return (p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2)


def seg(t):
    return (t['x1'], t['y1'], t['x2'], t['y2'])


def box_pad(b):
    return {'ref': '', 'shape': 'rect', 'x': (b[0] + b[2]) / 2, 'y': (b[1] + b[3]) / 2, 'w': b[2] - b[0], 'h': b[3] - b[1]}


def pt_box(x, y, b):
    return math.hypot(max(b[0] - x, 0, x - b[2]), max(b[1] - y, 0, y - b[3]))


def box_box(a, b):
    return math.hypot(max(a[0] - b[2], b[0] - a[2], 0), max(a[1] - b[3], b[1] - a[3], 0))


def obj_box(k, o, b):
    """copper distance from an object to an axis box (0 = touches or overlaps)"""
    if k == 't':
        return max(0.0, C.pad_seg(box_pad(b), seg(o)) - o['w'] / 2)
    if k == 'v':
        return max(0.0, pt_box(o['x'], o['y'], b) - o['size'] / 2)
    if C.pad_round(o):
        return max(0.0, pt_box(o['x'], o['y'], b) - min(o['w'], o['h']) / 2)
    return box_box(pbox(o), b)


def bbox(k, o):
    if k == 'p':
        return pbox(o)
    if k == 't':
        r = o['w'] / 2
        return min(o['x1'], o['x2']) - r, min(o['y1'], o['y2']) - r, max(o['x1'], o['x2']) + r, max(o['y1'], o['y2']) + r
    r = o['size'] / 2
    return o['x'] - r, o['y'] - r, o['x'] + r, o['y'] + r


def pad_pad(a, b):
    ra, rb = C.pad_round(a), C.pad_round(b)
    if ra and rb:
        return max(0.0, math.hypot(a['x'] - b['x'], a['y'] - b['y']) - min(a['w'], a['h']) / 2 - min(b['w'], b['h']) / 2)
    if ra:
        return max(0.0, C.pad_point(b, a['x'], a['y']) - min(a['w'], a['h']) / 2)
    if rb:
        return max(0.0, C.pad_point(a, b['x'], b['y']) - min(b['w'], b['h']) / 2)
    return box_box(pbox(a), pbox(b))


def gap(ka, a, kb, b):
    if ka > kb:
        ka, a, kb, b = kb, b, ka, a
    if ka == 'p':
        return pad_pad(a, b) if kb == 'p' else C.pad_seg(a, seg(b)) - b['w'] / 2 if kb == 't' else \
            C.pad_point(a, b['x'], b['y']) - b['size'] / 2
    if ka == 't':
        return C.seg_seg(seg(a), seg(b)) - a['w'] / 2 - b['w'] / 2 if kb == 't' else \
            C.seg_dist(*seg(a), b['x'], b['y']) - a['w'] / 2 - b['size'] / 2
    return math.hypot(a['x'] - b['x'], a['y'] - b['y']) - a['size'] / 2 - b['size'] / 2


# ------------------------------------------------------------------------------------------------ outline with round corners
def _clip(x1, y1, x2, y2, b):
    """the part of segment (x1,y1)-(x2,y2) inside box b (Liang-Barsky) or None"""
    t0, t1, dx, dy = 0.0, 1.0, x2 - x1, y2 - y1
    for p, q in ((-dx, x1 - b[0]), (dx, b[2] - x1), (-dy, y1 - b[1]), (dy, b[3] - y1)):
        if abs(p) < 1e-15:
            if q < 0:
                return None
            continue
        r = q / p
        if p < 0:
            t0 = max(t0, r)
        else:
            t1 = min(t1, r)
        if t0 > t1:
            return None
    return (x1 + t0 * dx, y1 + t0 * dy, x1 + t1 * dx, y1 + t1 * dy)


def _corner_box(a, W, H):
    """the quadrant of the board where the arc, not a straight edge, is the nearest outline"""
    return (0.0 if a['cx'] < W / 2 else a['cx'], 0.0 if a['cy'] < H / 2 else a['cy'],
            a['cx'] if a['cx'] < W / 2 else W, a['cy'] if a['cy'] < H / 2 else H)


def edge_gap(M, k, o):
    """copper distance to the board outline: the box edges, and inside each corner quadrant the 2.54 mm arc"""
    W, H = M['board']['w'], M['board']['h']
    b = bbox(k, o)
    g = min(b[0], b[1], W - b[2], H - b[3])
    for a in ARCS:
        q = _corner_box(a, W, H)
        if k == 't':
            r = o['w'] / 2
            c = _clip(o['x1'], o['y1'], o['x2'], o['y2'], (q[0] - r, q[1] - r, q[2] + r, q[3] + r))
            pts = [] if c is None else [(c[0], c[1]), (c[2], c[3])]
        elif k == 'v':
            r = o['size'] / 2
            pts = [(o['x'], o['y'])] if pt_box(o['x'], o['y'], q) <= r else []
        else:
            r = 0.0
            pb = pbox(o)
            cb = (max(pb[0], q[0]), max(pb[1], q[1]), min(pb[2], q[2]), min(pb[3], q[3]))
            pts = [] if cb[0] > cb[2] or cb[1] > cb[3] else [(x, y) for x in (cb[0], cb[2]) for y in (cb[1], cb[3])]
            if pts and C.pad_round(o):
                r, pts = min(o['w'], o['h']) / 2, [(o['x'], o['y'])]
        for x, y in pts:
            g = min(g, a['r'] - math.hypot(x - a['cx'], y - a['cy']) - r)
    return g


# ------------------------------------------------------------------------------------------------ design-rule check
CELL, MARG = 0.5, 0.21


def stack_step(a, b):
    """neighbouring steps of one laser / buried stack: same net, same axis, exactly one layer in common.  Anything else on one axis (a
    through via over a stack) is a second drill in the same hole"""
    return a['net'] == b['net'] and math.hypot(a['x'] - b['x'], a['y'] - b['y']) < 1e-6 and len(set(span(a)) & set(span(b))) == 1


def drc(M, detail=False):
    """exact clearance / hole-to-hole / 0.30 edge check of the whole board -> {identity key: text};  detail=True also returns
    {identity key: [(kind, object), ...]} (the objects of each violation, for judge's geometric base relief)"""
    viol, who = {}, {}
    for layer in STACK:
        ob = [('p', p) for p in M['pads'] if layer in pad_layers(p)] + [('t', t) for t in M['tracks'] if t['layer'] == layer] + \
            [('v', v) for v in M['vias'] if layer in v['span']]
        grid = defaultdict(list)
        for i, (k, o) in enumerate(ob):
            x0, y0, x1, y1 = bbox(k, o)
            for gx in range(int(math.floor((x0 - MARG) / CELL)), int(math.floor((x1 + MARG) / CELL)) + 1):
                for gy in range(int(math.floor((y0 - MARG) / CELL)), int(math.floor((y1 + MARG) / CELL)) + 1):
                    grid[(gx, gy)].append(i)
        seen = set()
        for cell in grid.values():
            for a in range(len(cell)):
                i = cell[a]
                ki, oi = ob[i]
                ni = oi.get('net') or ''
                for b in range(a + 1, len(cell)):
                    j = cell[b]
                    kj, oj = ob[j]
                    nj = oj.get('net') or ''
                    if ni and ni == nj:
                        continue
                    pr = (i, j) if i < j else (j, i)
                    if pr in seen:
                        continue
                    seen.add(pr)
                    if ki == 'p' and kj == 'p' and oi['ref'] == oj['ref']:
                        continue                                  # pad spacing inside a footprint is the footprint's
                    clr = max(R.clearance(ni, layer), R.clearance(nj, layer))
                    g = gap(ki, oi, kj, oj)
                    if g < clr - 1e-4:
                        kk = ('clr', layer, frozenset((key(ki, oi), key(kj, oj))))
                        viol[kk] = 'clearance %s %.4f < %.3f: %s | %s' % (layer, g, clr, desc(ki, oi), desc(kj, oj))
                        who[kk] = [(ki, oi), (kj, oj)]
    vias = M['vias']
    grid = defaultdict(list)
    for i, v in enumerate(vias):
        grid[(int(v['x']), int(v['y']))].append(i)
    for i, v in enumerate(vias):
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for j in grid.get((int(v['x']) + dx, int(v['y']) + dy), ()):
                    o = vias[j]
                    if j <= i or not set(o['span']) & set(v['span']):
                        continue
                    dd = math.hypot(o['x'] - v['x'], o['y'] - v['y'])
                    if not stack_step(v, o) and dd - (o['hole'] + v['hole']) / 2 < R.HOLE_HOLE - 1e-4:
                        kk = ('hole', frozenset((key('v', v), key('v', o))))
                        viol[kk] = 'hole-hole %.4f: %s | %s' % (dd - (o['hole'] + v['hole']) / 2, desc('v', v), desc('v', o))
                        who[kk] = [('v', v), ('v', o)]
    for p in M['pads']:
        if p['drill'] <= 0:
            continue
        for v in vias:
            if abs(p['x'] - v['x']) > 3 or abs(p['y'] - v['y']) > 3:
                continue
            g = hole_gap('v', v, 'p', p)
            if g < R.HOLE_HOLE - 1e-4:
                kk = ('hole', frozenset((key('v', v), key('p', p))))
                viol[kk] = 'hole-pad %.4f: %s | %s' % (g, desc('v', v), desc('p', p))
                who[kk] = [('v', v), ('p', p)]
    for k, o in [('t', t) for t in M['tracks']] + [('v', v) for v in vias]:
        if edge_gap(M, k, o) < R.EDGE - 1e-4:
            viol[('edge', key(k, o))] = 'edge %.4f < %.2f: %s' % (edge_gap(M, k, o), R.EDGE, desc(k, o))
            who[('edge', key(k, o))] = [(k, o)]
    return (viol, who) if detail else viol


def hole_gap(ka, a, kb, b):
    """wall-to-wall distance of two holes; X1's plated slots (MH1 / MH2) are 0.50 x 1.20 along x (Pads6)"""
    s = SLOTS.get((b['ref'], b['pad'])) if kb == 'p' else None
    if s and ka == 'v':
        h = (s['length'] - s['width']) / 2
        if s['axis'] == 'x':
            xx, yy = min(max(a['x'], b['x'] - h), b['x'] + h), b['y']
        else:
            xx, yy = b['x'], min(max(a['y'], b['y'] - h), b['y'] + h)
        return math.hypot(xx - a['x'], yy - a['y']) - s['width'] / 2 - a['hole'] / 2
    return math.hypot(a['x'] - b['x'], a['y'] - b['y']) - (a['hole'] if ka == 'v' else a['drill']) / 2 - \
        (b['hole'] if kb == 'v' else b['drill']) / 2


# ------------------------------------------------------------------------------------------------ plan application
def match_removals(B, P):
    """one-to-one match of plan remove / remove_vias with base objects (2 um) -> (track indexes, via indexes, problems)"""
    probs, out = [], []
    for name, pool, kf, d in (('remove', B['tracks'], tk, 't'), ('remove_vias', B['vias'], vk, 'v')):
        by, used = defaultdict(list), set()
        for i, o in enumerate(pool):
            by[(o['net'], o.get('layer'))].append(i)

        def near(o, r):
            q = lambda a, b: abs(a - b) < 0.002
            if d == 'v':
                return q(o['x'], r['x']) and q(o['y'], r['y']) and q(o['hole'], r['hole']) and q(o['size'], r['size']) and \
                    (span(o)[0], span(o)[-1]) == (span(r)[0], span(r)[-1])
            return q(o['w'], r['w']) and (all(q(o[c], r[c]) for c in ('x1', 'y1', 'x2', 'y2')) or (
                q(o['x1'], r['x2']) and q(o['y1'], r['y2']) and q(o['x2'], r['x1']) and q(o['y2'], r['y1'])))
        n_want, n_have = Counter(), {}
        for r in P.get(name, []):
            hits = [i for i in by.get((r['net'], r.get('layer')), ()) if near(pool[i], r)]
            free = [i for i in hits if i not in used]
            n_want[kf(r)] += 1
            n_have[kf(r)] = len(hits)
            if free:
                used.add(free[0])
            else:
                probs.append('%s entry %s: %s' % (name, 'listed more often than it exists (%d on the base)' % len(hits) if hits else
                                                  'is not on the base', desc(d, r)))
        for q, n in n_want.items():
            if 0 < n < n_have[q]:
                probs.append('%s: the base holds %d identical copies of this object, list it %d times: %s' % (name, n_have[q], n_have[q], q))
        out.append(used)
    return out[0], out[1], probs


def projected(M):
    """different-net vias whose holes overlap in projection on disjoint spans (drill-through risk, WARN)"""
    g = defaultdict(list)
    for i, v in enumerate(M['vias']):
        g[(int(v['x']), int(v['y']))].append(i)
    rows = set()
    for i, v in enumerate(M['vias']):
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for j in g.get((int(v['x']) + dx, int(v['y']) + dy), ()):
                    o = M['vias'][j]
                    if j <= i or o['net'] == v['net'] or set(o['span']) & set(v['span']):
                        continue
                    if math.hypot(o['x'] - v['x'], o['y'] - v['y']) < (o['hole'] + v['hole']) / 2 - 1e-6:
                        rows.add(tuple(sorted((desc('v', v), desc('v', o)))))
    return rows


JOIN = 0.01


def junctions(M, added):
    """every end of an added track: the smallest angle between the same-net same-layer tracks meeting there"""
    by = defaultdict(list)
    for t in M['tracks']:
        by[(t['net'], t['layer'])].append(t)
    ang = lambda dx, dy: math.degrees(math.atan2(dy, dx)) % 360.0
    rows, seen = [], set()
    for a in added:
        for x, y in ((a['x1'], a['y1']), (a['x2'], a['y2'])):
            q = (a['net'], a['layer'], round(x, 3), round(y, 3))
            if q in seen:
                continue
            seen.add(q)
            dirs = []
            for t in by[(a['net'], a['layer'])]:
                e1, e2 = math.hypot(t['x1'] - x, t['y1'] - y) <= JOIN, math.hypot(t['x2'] - x, t['y2'] - y) <= JOIN
                if e1 and not e2:
                    dirs.append(ang(t['x2'] - x, t['y2'] - y))
                elif e2 and not e1:
                    dirs.append(ang(t['x1'] - x, t['y1'] - y))
                elif not e1 and not e2 and C.seg_dist(*seg(t), x, y) <= t['w'] / 2 + 1e-4:
                    L = tlen(t)
                    if L and JOIN < ((x - t['x1']) * (t['x2'] - t['x1']) + (y - t['y1']) * (t['y2'] - t['y1'])) / L < L - JOIN:
                        dirs += [ang(t['x2'] - x, t['y2'] - y), ang(t['x1'] - x, t['y1'] - y)]
            if len(dirs) < 2:
                continue
            ds = sorted(dirs)
            gs = [(ds[(i + 1) % len(ds)] - ds[i]) % 360.0 for i in range(len(ds))]
            rows.append((round(min(gs), 2), a['net'], a['layer'], (round(x, 3), round(y, 3))))
    return sorted(rows)
