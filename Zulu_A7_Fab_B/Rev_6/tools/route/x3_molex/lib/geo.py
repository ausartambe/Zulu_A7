"""geo.py -- exact copper geometry, object keys and the whole-board design-rule check (Fab B Rev 6 X3 harness).

The geometry and the DRC are those of Rev_5/tools/route/rev5/ne/harness/judge.py (the NE job's judge), on top of this
board's own tools/route_conn.py and tools/router.py (clearances, SDRAM rules, hole-to-hole, edge).  Differences: a pad's
key holds its position (so the new X3 pads never hide behind an old X3 violation), and removals match one to one.
"""
import math
import os
import sys
from collections import Counter, defaultdict

sys.dont_write_bytecode = True
LIB = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/')
MX = os.path.dirname(LIB)
TOOLS = os.path.dirname(os.path.dirname(MX))
REV = os.path.dirname(TOOLS)
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import route_conn as C  # noqa: E402
import router as R  # noqa: E402

STACK = R.STACK
OUTER = ('Top Layer', 'Bottom Layer')
ROUTE = ('Top Layer', 'L3-SIG', 'L4-SIG', 'Bottom Layer')
VIA_TYPES = {('Top Layer', 'L2-GND', 0.30, 0.15): 'laser Top-L2', ('L2-GND', 'L3-SIG', 0.30, 0.15): 'laser L2-L3',
             ('L4-SIG', 'L5-VCC3V3', 0.30, 0.15): 'laser L4-L5', ('L5-VCC3V3', 'Bottom Layer', 0.30, 0.15): 'laser L5-Bot',
             ('L3-SIG', 'L4-SIG', 0.27, 0.15): 'buried L3-L4', ('Top Layer', 'Bottom Layer', 0.35, 0.20): 'through'}
HOLE_SLOT = {('X1', 'MS1'), ('X1', 'MS2')}          # slotted shell holes: 0.60 x 1.30, long axis y


def span(v):
    return list(v['span']) if 'span' in v else STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]


def tk(t):
    a, b = (round(t['x1'], 4), round(t['y1'], 4)), (round(t['x2'], 4), round(t['y2'], 4))
    return (t['net'], t['layer'], round(t['w'], 4), tuple(sorted((a, b))))


def vk(v):
    s = span(v)
    return (v['net'], round(v['x'], 4), round(v['y'], 4), round(v['size'], 4), round(v['hole'], 4), s[0], s[-1])


def pk(p):
    return (p['ref'], p['pad'], round(p['x'], 4), round(p['y'], 4))


def key(k, o):
    return (k,) + (pk(o) if k == 'p' else tk(o) if k == 't' else vk(o))


def vtype(v):
    s = span(v)
    return VIA_TYPES.get((s[0], s[-1], round(v['size'], 4), round(v['hole'], 4)))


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


def edge_gap(M, k, o):
    b = bbox(k, o)
    return min(b[0], b[1], M['board']['w'] - b[2], M['board']['h'] - b[3])


# ------------------------------------------------------------------------------------------------ design-rule check
CELL, MARG = 0.5, 0.21


def stack_step(a, b):
    """neighbouring steps of one laser / buried stack: same net, same axis, exactly one layer in common.  Anything else on one axis (a
    through via over a stack) is a second drill in the same hole"""
    return a['net'] == b['net'] and math.hypot(a['x'] - b['x'], a['y'] - b['y']) < 1e-6 and len(set(span(a)) & set(span(b))) == 1


def drc(M):
    """exact clearance / hole-to-hole / 0.30 edge check of the whole board -> {identity key: text}"""
    W, H = M['board']['w'], M['board']['h']
    viol = {}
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
                        viol[('clr', layer, frozenset((key(ki, oi), key(kj, oj))))] = 'clearance %s %.4f < %.3f: %s | %s' % (
                            layer, g, clr, desc(ki, oi), desc(kj, oj))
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
                        viol[('hole', frozenset((key('v', v), key('v', o))))] = 'hole-hole %.4f: %s | %s' % (
                            dd - (o['hole'] + v['hole']) / 2, desc('v', v), desc('v', o))
    for p in M['pads']:
        if p['drill'] <= 0:
            continue
        for v in vias:
            if abs(p['x'] - v['x']) > 2 or abs(p['y'] - v['y']) > 2:
                continue
            g = hole_gap('v', v, 'p', p)
            if g < R.HOLE_HOLE - 1e-4:
                viol[('hole', frozenset((key('v', v), key('p', p))))] = 'hole-pad %.4f: %s | %s' % (g, desc('v', v), desc('p', p))
    for k, o in [('t', t) for t in M['tracks']] + [('v', v) for v in vias]:
        if edge_gap(M, k, o) < R.EDGE - 1e-4:
            viol[('edge', key(k, o))] = 'edge %.4f < %.2f: %s' % (edge_gap(M, k, o), R.EDGE, desc(k, o))
    return viol


def hole_gap(ka, a, kb, b):
    """wall-to-wall distance of two holes; X1's shell slots are 0.60 x 1.30"""
    if kb == 'p' and (b['ref'], b['pad']) in HOLE_SLOT and ka == 'v':
        yy = min(max(a['y'], b['y'] - 0.35), b['y'] + 0.35)
        return math.hypot(b['x'] - a['x'], yy - a['y']) - 0.30 - a['hole'] / 2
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
