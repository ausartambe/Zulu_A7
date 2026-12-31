"""Own geometry: every copper object = convex skeleton (point / segment / polygon) + radius.  mm.  Nothing imported from the author's tools."""
import json, math, collections, sys
sys.dont_write_bytecode = True
HR = '../../'
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
SH = {'Top Layer': 'Top', 'L2-GND': 'L2', 'L3-SIG': 'L3', 'L4-SIG': 'L4', 'L5-VCC3V3': 'L5', 'Bottom Layer': 'Bot'}
U = 2.54e-6                       # Altium internal unit in mm
SD = set(['SDRAM-D%d' % i for i in range(16)] + ['D%d' % i for i in range(16)] + ['A%d' % i for i in range(13)] +
         ['BS0', 'BS1', 'CAS#', 'RAS#', 'WE#', 'CKE', 'LDQM', 'UDQM', 'SDRAM-CS#'])

def rule(a, b, L):
    r = 0.09
    if L in ('L3-SIG', 'L4-SIG'):
        if a in SD or b in SD: r = 0.10
        if a == 'SDRAM-CLK' or b == 'SDRAM-CLK': r = 0.20
    return r

class O:
    __slots__ = ('k', 'net', 'pts', 'r', 'src', 'uid', 'lab', 'bb', 'n')
    def __init__(s, k, net, pts, r, src, uid, lab):
        s.k, s.net, s.pts, s.r, s.src, s.uid, s.lab = k, net, pts, r, src, uid, lab
        s.n = len(pts)
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        s.bb = (min(xs) - r, min(ys) - r, max(xs) + r, max(ys) + r)

def pt_seg(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay; q = dx * dx + dy * dy
    t = 0.0 if q == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / q))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)

def cross(ax, ay, bx, by, cx, cy): return (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)

def segseg(a, b, c, d):
    d1, d2 = cross(*c, *d, *a), cross(*c, *d, *b); d3, d4 = cross(*a, *b, *c), cross(*a, *b, *d)
    if ((d1 > 0 and d2 < 0) or (d1 < 0 and d2 > 0)) and ((d3 > 0 and d4 < 0) or (d3 < 0 and d4 > 0)): return 0.0
    return min(pt_seg(*a, *c, *d), pt_seg(*b, *c, *d), pt_seg(*c, *a, *b), pt_seg(*d, *a, *b))

def inside(p, poly):
    s = 0
    for i in range(len(poly)):
        c = cross(*poly[i], *poly[(i + 1) % len(poly)], *p)
        if abs(c) < 1e-15: continue
        if s == 0: s = 1 if c > 0 else -1
        elif (c > 0) != (s > 0): return False
    return True

def edges(o):
    if o.n == 1: return [(o.pts[0], o.pts[0])]
    if o.n == 2: return [(o.pts[0], o.pts[1])]
    return [(o.pts[i], o.pts[(i + 1) % o.n]) for i in range(o.n)]

def skel(a, b):
    """distance between the skeletons (0 when they meet)"""
    if a.n > 2 and any(inside(p, a.pts) for p in b.pts): return 0.0
    if b.n > 2 and any(inside(p, b.pts) for p in a.pts): return 0.0
    return min(segseg(*e, *f) for e in edges(a) for f in edges(b))

def gap(a, b): return skel(a, b) - a.r - b.r

def depth(p, o):
    """how deep a point lies inside the copper of o (negative = outside)"""
    if o.n > 2:
        d = min(pt_seg(*p, *e[0], *e[1]) for e in edges(o))
        return (d if inside(p, o.pts) else -d) + o.r
    return o.r - min(pt_seg(*p, *e[0], *e[1]) for e in edges(o))

TP = json.load(open('truepads.json'))
def pad_shape(q, L, conservative_clear=True):
    s = q['layers'][L]; w, h = s['w'], s['h'] or s['w']
    if s['rot'] % 180 > 45: w, h = h, w
    x, y = q['x'], q['y']; sh = s['shape']
    if sh == 'circle' or (sh == 'roundrect' and s['rr'] == 0.5): return [(x, y)], min(w, h) / 2
    if sh == 'oval':
        r = min(w, h) / 2
        return ([(x - w / 2 + r, y), (x + w / 2 - r, y)] if w > h else [(x, y - h / 2 + r), (x, y + h / 2 - r)]), r
    if sh == 'roundrect' and s['ch']:
        c = (0.25 if conservative_clear else 0.29290) * min(w, h); a, b = w / 2, h / 2
        return [(x - a + c, y - b), (x + a - c, y - b), (x + a, y - b + c), (x + a, y + b - c), (x + a - c, y + b), (x - a + c, y + b), (x - a, y + b - c), (x - a, y - b + c)], 0.0
    r = s['rr'] * min(w, h) if s['rr'] else 0.0; a, b = w / 2 - r, h / 2 - r
    return [(x - a, y - b), (x + a, y - b), (x + a, y + b), (x - a, y + b)], r

def rnd(v): return round(v / U) * U
def tkey(t):
    a, b = (round(t['x1'], 3), round(t['y1'], 3)), (round(t['x2'], 3), round(t['y2'], 3))
    return (t['net'], t['layer'], round(t['w'], 3)) + tuple(sorted([a, b]))
def vkey(v): return (v['net'], round(v['x'], 3), round(v['y'], 3), round(v['hole'], 3), v['span'][0], v['span'][-1])

def as_saved(M):
    """the copper as Altium will hold it: untouched base objects keep their stored coordinates, new ones are rounded to one unit"""
    K = json.load(open('kicad_base_copper.json'))
    kt, kv = collections.defaultdict(list), collections.defaultdict(list)
    for t in K['tracks']: kt[tkey(t)].append(t)
    for v in K['vias']: kv[vkey(v)].append(v)
    T, V, same = [], [], [0, 0]
    for t in M['tracks']:
        c = kt.get(tkey(t))
        if c: u = c[0]; same[0] += 1
        else: u = t
        T.append(dict(t, **{k: rnd(u[k]) for k in ('x1', 'y1', 'x2', 'y2', 'w')}))
    for v in M['vias']:
        c = kv.get(vkey(v)); u = c[0] if c else v; same[1] += bool(c)
        V.append(dict(v, x=rnd(u['x']), y=rnd(u['y']), size=rnd(v['size']), hole=rnd(v['hole'])))
    return dict(M, tracks=T, vias=V), same

def build(M, clear=True, unit=False):
    """{layer: [O]}; uid = one per physical object (a via / plated pad has one uid on all its layers)"""
    out = {L: [] for L in STACK}; uid = 0
    for q in TP:
        for L in q['layers']:
            pts, r = pad_shape(q, L, clear)
            if unit: pts = [(rnd(a), rnd(b)) for a, b in pts]; r = rnd(2 * r) / 2
            out[L].append(O('p', q['net'], pts, r, q, uid, '%s-%s' % (q['ref'], q['pad'])))
        uid += 1
    for t in M['tracks']:
        a, b = (t['x1'], t['y1']), (t['x2'], t['y2'])
        out[t['layer']].append(O('t', t['net'], [a, b] if a != b else [a], t['w'] / 2, t, uid, 'track %.4f (%.4f,%.4f)-(%.4f,%.4f)' % (t['w'], *a, *b)))
        uid += 1
    for v in M['vias']:
        s = v['span']; i, j = STACK.index(s[0]), STACK.index(s[-1])
        for L in STACK[i:j + 1]:
            out[L].append(O('v', v['net'], [(v['x'], v['y'])], v['size'] / 2, v, uid, 'via %s-%s (%.4f,%.4f) %.2f' % (SH[s[0]], SH[s[-1]], v['x'], v['y'], v['size'])))
        uid += 1
    return out, uid

def pairs(obs, m=0.21, c=0.6):
    g = collections.defaultdict(list)
    for i, o in enumerate(obs):
        x0, y0, x1, y1 = o.bb
        for gx in range(math.floor((x0 - m / 2) / c), math.floor((x1 + m / 2) / c) + 1):
            for gy in range(math.floor((y0 - m / 2) / c), math.floor((y1 + m / 2) / c) + 1): g[(gx, gy)].append(i)
    seen = set()
    for l in g.values():
        for a in range(len(l)):
            A = obs[l[a]].bb
            for b in range(a + 1, len(l)):
                B = obs[l[b]].bb
                if A[0] - m > B[2] or B[0] - m > A[2] or A[1] - m > B[3] or B[1] - m > A[3]: continue
                k = (l[a], l[b])
                if k not in seen: seen.add(k); yield k

def load(p): return json.load(open(HR + p if '/' not in p[:3] and not p.startswith(('C:', './')) else p))
