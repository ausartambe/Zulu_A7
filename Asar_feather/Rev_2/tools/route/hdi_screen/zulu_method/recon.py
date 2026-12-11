"""Reverse-engineer the screening that produced through_conversion_plan.json (read-only).

Reads route_inputs_before.json (the pre-conversion model of the routed board) and the plan,
computes for every HDI site (net, x, y) which candidate tests fail, and reports counts.
"""
import json, math, sys, itertools
from collections import Counter, defaultdict

TOOLS = sys.argv[1]
INP = json.load(open(TOOLS + '/route_inputs_before.json', encoding='utf-8'))
PLAN = json.load(open(TOOLS + '/through_conversion_plan.json', encoding='utf-8'))
H = PLAN['hdi']
STACK = tuple(H['stack'])
THROUGH = STACK
SIGNAL = tuple(H['signal_layers'])
SP = {tuple(s['span']): s for s in H['spans']}


def r4(v):
    return round(v, 4)


def seg_dist(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    L = dx * dx + dy * dy
    if L == 0:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / L))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


def pad_dist(px, py, p):
    """distance from a point to the pad copper (rounded rectangle, axis aligned)"""
    hx, hy = p['sx'] / 2.0, p['sy'] / 2.0
    cr = p.get('cr', 0.0) or 0.0
    if p['shape'] == 'round':
        cr = min(hx, hy)
    cr = min(cr, hx, hy)
    ix, iy = hx - cr, hy - cr
    dx = max(abs(px - p['x']) - ix, 0.0)
    dy = max(abs(py - p['y']) - iy, 0.0)
    return math.hypot(dx, dy) - cr


def kind(span):
    s = SP.get(tuple(span))
    return s['kind'] if s else 'mechanical'


def pitch_between(a, b):
    a, b = tuple(a), tuple(b)
    if not (set(a) & set(b)):
        return H['disjoint_span_pitch'] or None
    if kind(a) != kind(b):
        return H['laser_to_mechanical_pitch']
    return max(SP[a]['pitch'], SP[b]['pitch'])


vias = INP['vias']
for v in vias:
    v['span'] = tuple(v['span'])
sites = defaultdict(list)
for v in vias:
    if v['span'] != THROUGH:
        sites[(v['net'], r4(v['x']), r4(v['y']))].append(v)

plan_sel = {(p['net'], r4(p['x']), r4(p['y'])) for p in PLAN['plan']['vias']}
out = dict(n_sites=len(sites), n_through=sum(1 for v in vias if v['span'] == THROUGH),
           n_xy_all=len({(v['net'], r4(v['x']), r4(v['y'])) for v in vias}),
           plan_sites_found=len(plan_sel & set(sites)))
# weight = number of HDI objects at the site
out['plan_weights'] = Counter(len(sites[k]) for k in plan_sel)
out['all_site_weights'] = Counter(len(v) for v in sites.values())
out['site_span_patterns'] = Counter(tuple(sorted(STACK.index(v['span'][0]) for v in vs)) for vs in sites.values()).most_common(20)

THR = SP[THROUGH]
LAND_R = THR['land'] / 2.0
HOLE = THR['hole']


def measures(key, vs):
    """the raw measurements for one site: minimum gaps per test family"""
    net, x, y = key
    m = {}
    for L in SIGNAL:
        g = []
        for t in TRK[L]:
            if t['net'] == net:
                continue
            g.append(seg_dist(x, y, t['x1'], t['y1'], t['x2'], t['y2']) - t['width'] / 2.0 - LAND_R)
        m[L + '-track'] = min(g) if g else 9e9
        # same-net track gaps (for completeness)
    for nm, pads in (('top-pad', INP['top_pads']), ('bottom-pad', INP['bottom_pads'])):
        g = [pad_dist(x, y, p) - LAND_R for p in pads if p['net'] != net]
        m[nm] = min(g) if g else 9e9
        gs = [pad_dist(x, y, p) - LAND_R for p in pads if p['net'] == net]
        m[nm + '-samenet'] = min(gs) if gs else 9e9
    # through pads: copper gap (diff net) and hole-to-hole (any net)
    g = [pad_dist(x, y, p) - LAND_R for p in INP['th_pads'] if p['net'] != net]
    m['through-pad'] = min(g) if g else 9e9
    gh = [math.hypot(x - p['x'], y - p['y']) - (HOLE + p['hole']) / 2.0 for p in INP['th_pads']]
    m['through-pad-hole'] = min(gh) if gh else 9e9
    gs = [pad_dist(x, y, p) - LAND_R for p in INP['th_pads'] if p['net'] == net]
    m['through-pad-samenet'] = min(gs) if gs else 9e9
    # via spacing: centre distance minus required pitch, against every via not in the site
    own = set(id(v) for v in vs)
    worst = 9e9
    worst_h2h = 9e9
    worst_cu_diff = 9e9
    for o in VIAS_GRID.near(x, y, 1.0):
        if id(o) in own:
            continue
        d = math.hypot(o['x'] - x, o['y'] - y)
        p = pitch_between(THROUGH, o['span'])
        if p is not None:
            worst = min(worst, d - p)
        worst_h2h = min(worst_h2h, d - (HOLE + o['hole']) / 2.0)
        if o['net'] != net:
            worst_cu_diff = min(worst_cu_diff, d - LAND_R - o['size'] / 2.0)
    m['via-spacing'] = worst
    m['via-h2h'] = worst_h2h
    m['via-cu-diffnet'] = worst_cu_diff
    # board edge
    ol = INP['outline']
    m['edge'] = min(x - ol['x0'], ol['x1'] - x, y - ol['y0'], ol['y1'] - y) - LAND_R
    lf = INP['land_field']
    m['in_land_field'] = (lf['x0'] <= x <= lf['x1'] and lf['y0'] <= y <= lf['y1'])
    return m


class Grid(object):
    def __init__(self, items, cell=1.0):
        self.c = cell
        self.g = defaultdict(list)
        for it in items:
            self.g[(int(it['x'] // cell), int(it['y'] // cell))].append(it)

    def near(self, x, y, r):
        n = int(math.ceil(r / self.c))
        cx, cy = int(x // self.c), int(y // self.c)
        for i in range(cx - n, cx + n + 1):
            for j in range(cy - n, cy + n + 1):
                for it in self.g.get((i, j), ()):
                    yield it


TRK = defaultdict(list)
for t in INP['tracks']:
    TRK[t['layer']].append(t)
VIAS_GRID = Grid(vias)

M = {}
for key, vs in sites.items():
    M[key] = measures(key, vs)

json.dump({'%s|%r|%r' % k: dict(m, weight=len(sites[k]), spans=[list(v['span']) for v in sites[k]],
                                    selected=(k in plan_sel)) for k, m in M.items()},
          open(sys.argv[2], 'w', encoding='utf-8'), indent=0)
out['selected_measures'] = {('%s@%s,%s' % k): {kk: (round(vv, 4) if isinstance(vv, float) else vv) for kk, vv in M[k].items()} for k in sorted(plan_sel)}
print(json.dumps(out, indent=1, default=str))
