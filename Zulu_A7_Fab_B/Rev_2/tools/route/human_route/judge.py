"""Referee of the Rev 7 re-route on the 45-degree grid: hard electrical gates against the base board, and a style score per layer.

    python -B judge.py RESULT.json [--base model_base.json] [--layers "Top Layer,L3-SIG"] [--json out.json] [--list N] [--no-dead]

RESULT.json   {"tracks": [ALL tracks of the board], "vias": [ALL vias]}   same objects as model_base.json (a model file is fine).
              Pads never change.  --layers judges and scores only these layers (the other layers must equal the base).
Exit 0 = every gate PASS.  The score is only comparable between results that pass.

GATES (all measured against the base; nothing the base already has is held against a result)
  objects    pads untouched; six via types only; layers Top / L3 / L4 / Bottom only; finite numbers; no zero-length or duplicate track
  drc        exact clearance 0.09, SDRAM nets on L3/L4 0.10 (both halves of the DQ nets), SDRAM-CLK there 0.20, holes 0.24, edge 0.30
  edge       new copper >= 0.40 mm from the outline, or as far as the same net had on that layer
  keepout    no new Top copper in the nine X3 (Molex) no-copper areas; >= 0.25 mm from the walls of non-plated holes, or as base
  conn       every net one island, no island without a pad
  dead       no dangling track, no dead via (prune_stubs), beyond what the base has
  width      track widths of a net and layer are widths the base used there (wider allowed up to the Altium Width rule), and
             the widest-path width between any two terminals (pads / via stacks) of a net on a layer is not reduced
  length     per net total track length <= 1.10 x base + 0.5 mm
  pairs      USB_D_P/N: 0.15 wide, coupled share, skew at most 0.5 mm (3 ps; USB high speed allows about 3.8 mm);  AIN15, AIN16: leg length difference <= base + 0.3 mm
  vias       (only with --vias) power, ground and pair nets keep their vias; a new via keeps 0.10 mm from every SMD pad of its outer
             layer, 0.40 mm from the edge, out of the X3 areas, and no laser is newly stacked over an L3-L4 buried via
  through    no through-via land over an SMD pad (new ones), no via moved unless --vias is given
STYLE (counted on copper that shows: a track end inside its own pad or via land is not judged)
  off45      segments not at a multiple of 45 degrees and longer than 0.03 mm            10 each + 2 per mm
  micro      segments shorter than max(own width, 0.10) that are not hidden at a pad / via 5
  acute      free bends sharper than 90 degrees                                          10
  square     free 90-degree corners (a person mitres them)                                2
  jog        S-shaped side steps of less than 0.25 mm                                     3
  tee        T joints whose branch leaves at less than 40 degrees or off the 45 grid       3
  overlap    track wholly inside a wider same-net track, collinear unmerged joints         2
  bends      every free bend                                                            0.3
  detour     free-run length over the octilinear distance of its ends, mm in excess        1 per mm
  tight      mm of track run closer than 0.12 to foreign copper (0.13 for SDRAM inner)      0.05 per mm
"""
import collections
import json
import math
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/')
TOOLS = os.path.dirname(os.path.dirname(HERE))
for p in (TOOLS, TOOLS + '/route/x3_molex/lib'):
    if p not in sys.path:
        sys.path.insert(0, p)
import geo as G  # noqa: E402
import prune_stubs as PS  # noqa: E402

C, R = G.C, G.R
R.SDRAM |= {'SDRAM-D%d' % i for i in range(16)}      # Altium's SDRAM_DATA class holds both halves of every data bit
ROUTE = G.ROUTE
PAIRS = {'USB': ('USB_D_P', 'USB_D_N'), 'AIN15': ('AIN15_P', 'AIN15_N'), 'AIN16': ('AIN16_P', 'AIN16_N')}
KO = json.load(open(TOOLS + '/route/x3_molex/final2/keepouts.json'))['areas']
KOF = json.load(open(TOOLS + '/route/x3_molex/final2/keepouts.json'))['fills']      # Altium keep-out fills: the 0.09 mm rule applies to them
DEAD_VIAS = {('VCC3V3', 33.65, 19.525, 'Top Layer'), ('USB5V0', 25.875, 21.725, 'Top Layer'), ('GND', 25.375, 21.5, 'Top Layer'),
             ('GND', 52.475, 21.125, 'Top Layer'), ('FT-VPHY', 25.175, 15.4, 'L2-GND'), ('VBATT', 12.7, 1.86, 'Top Layer'),
             ('VBATT', 12.7, 2.3, 'Top Layer')}      # carried nothing on Rev 6 (joined on one layer only, or only to each other)
WMAX = {'VCC3V3': 1.5, 'VU': 1.5, 'USB5V0': 1.5, 'VBATT': 1.5, 'VCC1V0': 1.5, 'VCC1V8': 1.0, 'VCCADC': 1.0, 'FT-VCORE': 1.0,
        'FT-VPHY': 1.0, 'FT-VPLL': 1.0, 'PWR_SW': 1.5, 'PWR_SW1': 1.5, 'PWR_SW2': 1.5, 'PWR_SWAB3': 1.5, 'PWR_SWCD3': 1.5,
        'NetL3_1': 1.5}
FROZEN = set(WMAX) | {'GND', 'GNDADC'} | {n for p in PAIRS.values() for n in p}     # nets whose vias may not change
WEIGHT = {'off45': 10, 'off45_mm': 2, 'micro': 5, 'acute': 10, 'square': 2, 'jog': 3, 'tee': 3, 'overlap': 2, 'bends': 0.3,
          'detour_mm': 1, 'tight_mm': 0.05}


def inner_land(p):
    """a plated through-hole pad drawn as a box -> the round land it has on the inner layers (never larger than any of its layers)"""
    if p['drill'] > 0 and p['plated'] and p['shape'] == 'rect' and abs(p['w'] - p['h']) < 1e-3:
        return dict(p, shape='circle', w=p['w'] * 0.9238, h=p['h'] * 0.9238)
    return p


def drc(M):
    """geo.drc forgives a shortfall of 0.0001 mm, Altium's DRC forgives none: ask for that much more (1e-6 mm is left for rounding)"""
    c, h = R.clearance, R.HOLE_HOLE
    R.clearance, R.HOLE_HOLE = lambda net, layer: c(net, layer) + 9.9e-5, h + 9.9e-5
    try: return G.drc(M)
    finally: R.clearance, R.HOLE_HOLE = c, h


def split_lands(M):
    """the same model with the square / octagon through-hole pads drawn as they are: the box on the outer layers, the round land on L3 / L4"""
    pads = []
    for p in M['pads']:
        q = inner_land(p)
        if q is p:
            pads.append(p)
            continue
        ls = G.pad_layers(p)
        pads.append(dict(p, layers=[x for x in ls if x not in ('L3-SIG', 'L4-SIG')]))
        pads.append(dict(q, layers=[x for x in ls if x in ('L3-SIG', 'L4-SIG')], drill=0.0))
    return dict(M, pads=pads)


def wmax(net):
    if net in R.SDRAM:
        return 0.15
    return WMAX.get(net, 0.5)


def load(path):
    M = json.load(open(path))
    for v in M['vias']:
        v['span'] = G.span(v)
    return M


def terminals(M, net, layer):
    """pads and via stacks of a net on a layer: [(kind, object)]"""
    out = [('p', p) for p in M['pads'] if p['net'] == net and layer in G.pad_layers(p)]
    seen = set()
    for v in M['vias']:
        if v['net'] == net and layer in v['span'] and (round(v['x'], 3), round(v['y'], 3)) not in seen:
            seen.add((round(v['x'], 3), round(v['y'], 3)))
            out.append(('v', v))
    return out


def bottleneck(M, net, layer):
    """widest-path width between terminals: {(terminal i, terminal j): width}, by joining tracks from wide to narrow"""
    T = terminals(M, net, layer)
    tr = sorted([t for t in M['tracks'] if t['net'] == net and t['layer'] == layer], key=lambda t: -t['w'])
    par = list(range(len(T) + len(tr)))

    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a
    members = {i: {i} for i in range(len(T))}
    res = {}
    done = []

    def join(a, b, w):
        a, b = find(a), find(b)
        if a == b:
            return
        for i in members.get(a, ()):
            for j in members.get(b, ()):
                res[(min(i, j), max(i, j))] = w
        par[a] = b
        members[b] = members.get(b, set()) | members.pop(a, set())
    for i in range(len(T)):
        for j in range(i):
            if G.gap(*T[i], *T[j]) <= 1e-4:
                join(i, j, 9.0)
    for t in tr:
        me = len(T) + len(done)
        for i, (k, o) in enumerate(T):
            if G.gap(k, o, 't', t) <= 1e-4:
                join(me, i, t['w'])
        for d, u in enumerate(done):
            if G.gap('t', u, 't', t) <= 1e-4:
                join(me, len(T) + d, t['w'])
        done.append(t)
    name = [(k, round(o['x'], 3), round(o['y'], 3)) for k, o in T]
    return {(name[i], name[j]): w for (i, j), w in res.items()}


# ------------------------------------------------------------------------------------------------ style
def style(M, layer):
    tr = [t for t in M['tracks'] if t['layer'] == layer]
    own = collections.defaultdict(list)
    for k, o in [('p', p) for p in M['pads'] if layer in G.pad_layers(p) and p['net']] + \
            [('v', v) for v in M['vias'] if layer in v['span']]:
        own[o['net']].append((k, o))
    key = lambda x, y: (round(x, 3), round(y, 3))
    ends = collections.defaultdict(list)
    by = collections.defaultdict(list)
    for i, t in enumerate(tr):
        by[t['net']].append(i)
        ends[(t['net'], key(t['x1'], t['y1']))].append(i)
        ends[(t['net'], key(t['x2'], t['y2']))].append(i)

    def covered(net, x, y):
        for k, o in own[net]:
            if k == 'v':
                if math.hypot(o['x'] - x, o['y'] - y) <= o['size'] / 2 + 1e-4:
                    return True
            elif C.pad_point(o, x, y) <= 1e-4:
                return True
        return False
    cov = {}
    for (net, q) in ends:
        cov[(net, q)] = covered(net, *q)

    def dirn(t, q):
        a, b = (t['x1'], t['y1']), (t['x2'], t['y2'])
        if key(*a) != q:
            a, b = b, a
        return b[0] - a[0], b[1] - a[1]

    def hidden(t):
        """the whole segment lies inside one own land (rectangles and circles are convex)"""
        for k, o in own[t['net']]:
            if k == 'v':
                r = o['size'] / 2 - t['w'] / 2
                if math.hypot(o['x'] - t['x1'], o['y'] - t['y1']) <= r + 1e-4 and math.hypot(o['x'] - t['x2'], o['y'] - t['y2']) <= r + 1e-4:
                    return True
            elif not C.pad_round(o) and min(t['x1'], t['x2']) - t['w'] / 2 >= o['x'] - o['w'] / 2 - 1e-4 and \
                    max(t['x1'], t['x2']) + t['w'] / 2 <= o['x'] + o['w'] / 2 + 1e-4 and \
                    min(t['y1'], t['y2']) - t['w'] / 2 >= o['y'] - o['h'] / 2 - 1e-4 and max(t['y1'], t['y2']) + t['w'] / 2 <= o['y'] + o['h'] / 2 + 1e-4:
                return True
        return False
    out = collections.defaultdict(list)
    n = collections.Counter()
    for i, t in enumerate(tr):
        L = G.tlen(t)
        r = math.degrees(math.atan2(t['y2'] - t['y1'], t['x2'] - t['x1'])) % 45
        if L > 0.03 and min(r, 45 - r) > 0.3 and not hidden(t):
            out['off45'].append(t)
            n['off45_mm'] += L
        if L < max(t['w'], 0.10) - 1e-4 and not cov[(t['net'], key(t['x1'], t['y1']))] and not cov[(t['net'], key(t['x2'], t['y2']))]:
            out['micro'].append(t)
        for j in by[t['net']]:
            u = tr[j]
            if j != i and (u['w'], j) > (t['w'], i) and u['w'] >= t['w'] - 1e-9 and \
                    C.seg_dist(*G.seg(u), t['x1'], t['y1']) <= (u['w'] - t['w']) / 2 + 1e-4 and \
                    C.seg_dist(*G.seg(u), t['x2'], t['y2']) <= (u['w'] - t['w']) / 2 + 1e-4:
                out['overlap'].append(t)
                break
    for (net, q), ii in ends.items():
        if cov[(net, q)]:
            continue
        d = [dirn(tr[i], q) for i in ii]
        body = [j for j in by[net] if j not in ii and C.seg_dist(*G.seg(tr[j]), *q) <= 1e-3]
        if len(ii) == 2 and not body:
            (ax, ay), (bx, by_) = d
            la, lb = math.hypot(ax, ay), math.hypot(bx, by_)
            if la < 1e-9 or lb < 1e-9:
                continue
            ins = math.degrees(math.acos(max(-1, min(1, (ax * bx + ay * by_) / la / lb))))
            if ins > 179.7:
                if abs(tr[ii[0]]['w'] - tr[ii[1]]['w']) < 1e-6:
                    out['overlap'].append(tr[ii[0]])
                continue
            n['bends'] += 1
            if ins < 89.5:
                out['acute'].append(tr[ii[0]])
            elif ins < 90.5:
                out['square'].append(tr[ii[0]])
        elif body or len(ii) > 2:
            rays = list(d)
            for j in body:
                u = tr[j]
                rays += [(u['x1'] - q[0], u['y1'] - q[1]), (u['x2'] - q[0], u['y2'] - q[1])]
            an = sorted(math.degrees(math.atan2(b, a)) % 360 for a, b in rays if math.hypot(a, b) > 1e-6)
            if any(min((y - x) % 360, 360 - (y - x) % 360) < 40 for x, y in zip(an, an[1:] + an[:1]) if len(an) > 1):
                out['tee'].append(tr[ii[0]])
    # jogs and detours along free chains
    free = {k: ii for k, ii in ends.items() if len(ii) == 2 and not cov[k]}
    used = set()
    for i0 in range(len(tr)):
        if i0 in used:
            continue
        t = tr[i0]
        used.add(i0)
        pts = [key(t['x1'], t['y1']), key(t['x2'], t['y2'])]
        for side in (1, 0):
            cur = i0
            while True:
                q = pts[-1] if side else pts[0]
                ii = free.get((t['net'], q))
                if not ii:
                    break
                nx = ii[0] if ii[1] == cur else ii[1]
                if nx in used:
                    break
                used.add(nx)
                u = tr[nx]
                a, b = key(u['x1'], u['y1']), key(u['x2'], u['y2'])
                f = b if a == q else a
                pts = pts + [f] if side else [f] + pts
                cur = nx
        dx, dy = abs(pts[-1][0] - pts[0][0]), abs(pts[-1][1] - pts[0][1])
        octd = max(dx, dy) + (math.sqrt(2) - 1) * min(dx, dy)
        ln = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))
        n['detour_mm'] += max(0.0, ln - octd)
        for a, b, c, e in zip(pts, pts[1:], pts[2:], pts[3:]):
            v1, v2, v3 = (b[0] - a[0], b[1] - a[1]), (c[0] - b[0], c[1] - b[1]), (e[0] - c[0], e[1] - c[1])
            l1, l3 = math.hypot(*v1), math.hypot(*v3)
            if l1 < 1e-6 or l3 < 1e-6:
                continue
            if (v1[0] * v3[0] + v1[1] * v3[1]) / l1 / l3 > 0.9995 and abs(v1[0] * v2[1] - v1[1] * v2[0]) / l1 < 0.25:
                out['jog'].append({'net': t['net'], 'layer': layer, 'w': t['w'], 'x1': b[0], 'y1': b[1], 'x2': c[0], 'y2': c[1]})
    n['tight_mm'] = tight(M, layer, tr)
    for k in ('off45', 'micro', 'acute', 'square', 'jog', 'tee', 'overlap'):
        n[k] = len(out[k])
    n['tracks'] = len(tr)
    n['length_mm'] = sum(G.tlen(t) for t in tr)
    n['score'] = sum(WEIGHT[k] * n[k] for k in WEIGHT)
    return n, out


def tight(M, layer, tr):
    """mm of track run with a foreign object nearer than 0.12 (0.13 SDRAM inner), sampled every 0.1 mm"""
    ob = [('p', p) for p in M['pads'] if layer in G.pad_layers(p)] + [('t', t) for t in tr] + [('v', v) for v in M['vias'] if layer in v['span']]
    grid = collections.defaultdict(list)
    for k, o in ob:
        x0, y0, x1, y1 = G.bbox(k, o)
        for gx in range(int((x0 - .2) / .5), int((x1 + .2) / .5) + 1):
            for gy in range(int((y0 - .2) / .5), int((y1 + .2) / .5) + 1):
                grid[(gx, gy)].append((k, o))
    s = 0.0
    for t in tr:
        L = G.tlen(t)
        lim = max(0.12, R.clearance(t['net'], layer) + 0.03)
        m = max(1, int(L / 0.1))
        for i in range(m):
            f = (i + .5) / m
            x, y = t['x1'] + (t['x2'] - t['x1']) * f, t['y1'] + (t['y2'] - t['y1']) * f
            for k, o in grid.get((int(x / .5), int(y / .5)), ()):
                if o['net'] == t['net'] and o['net']:
                    continue
                g = C.pad_point(o, x, y) if k == 'p' else C.seg_dist(*G.seg(o), x, y) - o['w'] / 2 if k == 't' else math.hypot(o['x'] - x, o['y'] - y) - o['size'] / 2
                if g - t['w'] / 2 < lim - 1e-6:
                    s += L / m
                    break
    return s


def pair_stats(M, a, b):
    """leg lengths, share of leg a that runs parallel to leg b at its usual spacing, and that spacing"""
    ta, tb = ([t for t in M['tracks'] if t['net'] == n] for n in (a, b))
    la, lb = sum(map(G.tlen, ta)), sum(map(G.tlen, tb))
    d = []
    for t in ta:
        m = max(1, int(G.tlen(t) / 0.05))
        for i in range(m):
            f = (i + .5) / m
            x, y = t['x1'] + (t['x2'] - t['x1']) * f, t['y1'] + (t['y2'] - t['y1']) * f
            g = [C.seg_dist(*G.seg(u), x, y) - (u['w'] + t['w']) / 2 for u in tb if u['layer'] == t['layer']]
            d.append((min(g) if g else 9.0, G.tlen(t) / m))
    near = sorted(g for g, _ in d if g < 0.6)
    med = near[len(near) // 2] if near else 9.0
    return {'len': (round(la, 3), round(lb, 3)), 'skew': round(abs(la - lb), 3), 'gap': round(med, 4),
            'coupled': round(sum(w for g, w in d if abs(g - med) <= 0.03) / max(la, 1e-9), 3)}


# ------------------------------------------------------------------------------------------------ gates
def judge(B, N, layers=ROUTE, vias_ok=False, dead=True):
    F = collections.OrderedDict()
    btk, bvk = collections.Counter(map(G.tk, B['tracks'])), collections.Counter(map(G.vk, B['vias']))
    ntk = collections.Counter(map(G.tk, N['tracks']))
    new = [t for t in N['tracks'] if G.tk(t) not in btk]
    f = F['objects'] = []
    for t in N['tracks']:
        if t['layer'] not in ROUTE or not all(math.isfinite(t[c]) for c in ('x1', 'y1', 'x2', 'y2', 'w')):
            f.append('bad track %s' % t)
        elif G.tlen(t) < 0.002:
            f.append('zero length %s' % G.desc('t', t))
    f += ['duplicate %s' % (k,) for k, n in ntk.items() if n > max(1, btk.get(k, 0))]
    f += ['via type %s' % G.desc('v', v) for v in N['vias'] if not G.vtype(v)]
    if set(layers) != set(ROUTE):
        for L in set(ROUTE) - set(layers):
            if collections.Counter(k for k in ntk.elements() if k[1] == L) != collections.Counter(k for k in btk.elements() if k[1] == L):
                f.append('layer %s changed' % L)
    nvk = collections.Counter(map(G.vk, N['vias']))
    if not vias_ok and nvk != bvk:
        f.append('vias changed: %d gone, %d new' % (sum((bvk - nvk).values()), sum((nvk - bvk).values())))
    b0, n0 = drc(split_lands(B)), drc(split_lands(N))
    F['drc'] = [n0[k] for k in n0 if k not in b0]
    f = F['edge'] = []
    bedge = collections.defaultdict(lambda: 9.0)
    for t in B['tracks']:
        bedge[(t['net'], t['layer'])] = min(bedge[(t['net'], t['layer'])], G.edge_gap(B, 't', t))
    for t in new:
        if G.edge_gap(N, 't', t) < min(0.40, bedge[(t['net'], t['layer'])]) - 1e-4:
            f.append('%.3f %s' % (G.edge_gap(N, 't', t), G.desc('t', t)))
    f = F['keepout'] = []
    bk = {(t['net'], i) for t in B['tracks'] if t['layer'] == 'Top Layer' for i, a in enumerate(KO) if G.obj_box('t', t, a) <= 1e-6}
    for t in new:
        if t['layer'] == 'Top Layer':
            f += ['area %d %s' % (i, G.desc('t', t)) for i, a in enumerate(KO) if G.obj_box('t', t, a) <= 1e-6 and (t['net'], i) not in bk]
    for o, k in [(t, 't') for t in N['tracks'] if t['layer'] == 'Top Layer'] + [(v, 'v') for v in N['vias'] if v['span'][0] == 'Top Layer']:
        f += ['%.4f to keep-out fill %d: %s' % (G.obj_box(k, o, a), i, G.desc(k, o)) for i, a in enumerate(KOF) if G.obj_box(k, o, a) < 0.09 - 1e-6]
    np = [p for p in N['pads'] if p['drill'] > 0 and not p['plated']]
    for p in np:
        lim = lambda t: C.seg_dist(*G.seg(t), p['x'], p['y']) - p['drill'] / 2 - t['w'] / 2
        old = min([lim(t) for t in B['tracks']] + [9.0])
        f += ['NPTH %s-%s %.3f %s' % (p['ref'], p['pad'], lim(t), G.desc('t', t)) for t in new if lim(t) < min(0.25, old) - 1e-4]
    # Copper contact is tested on the real lands (2026-12-23): the square / octagon through-hole pads (J1, JP3-1, JP4-1, X2-1) are ROUND
    # on the inner layers, 0.924 x their outer width (Altium's Gerbers: J1 1.7365, X2-1 1.408), so a track that ends in the corner of the
    # square box is an open.  End tracks at the pad centre.
    isl = C.islands(dict(N, pads=[inner_land(p) for p in N['pads']]))
    F['conn'] = ['%s: %d islands (track ends must reach the ROUND inner land of J1 / JP / X2-1: end them at the pad centre)' % (n, len(g))
                 for n, g in isl.items() if len([x for x in g if x['pads'] or x['plane']]) > 1]
    if dead:
        def dd(M):
            Mx = {'pads': M['pads'], 'tracks': [dict(t) for t in M['tracks']], 'vias': [dict(v) for v in M['vias']], 'planes': M['planes'], 'board': M['board']}
            _, _, lt, lv = PS.analyse(Mx)
            return collections.Counter(map(G.tk, M['tracks'])) - collections.Counter(map(G.tk, lt)), \
                collections.Counter(map(G.vk, M['vias'])) - collections.Counter(map(G.vk, lv))
        (bt, bv), (nt, nv) = dd(B), dd(N)
        F['dead'] = [str(k) for k in (nt - bt)] + [str(k) for k in (nv - bv)]
    f = F['width'] = []
    ws = collections.defaultdict(set)
    for t in B['tracks']:
        ws[(t['net'], t['layer'])].add(round(t['w'], 4))
    for t in new:
        s = ws[(t['net'], t['layer'])] or {0.0762}
        if t['w'] < min(s) - 1e-6 or t['w'] > max(max(s), wmax(t['net'])) + 1e-6:
            f.append('width %s (base %s)' % (G.desc('t', t), sorted(s)))
    touched = {(t['net'], t['layer']) for t in new} | {(k[0], k[1]) for k in (btk - ntk)}
    vmoved = {k[0] for k in (nvk - bvk)} | {k[0] for k in (bvk - nvk)}      # nets whose vias changed: other terminals, width kept by class only
    if True:
        for net, L in sorted(touched):
            if net in vmoved:
                continue
            if max(ws[(net, L)] or {0}) <= min(ws[(net, L)] or {0}) + 1e-9 and all(t['w'] >= min(ws[(net, L)] or {0}) - 1e-6 for t in new if (t['net'], t['layer']) == (net, L)):
                continue
            bb, nn = bottleneck(B, net, L), bottleneck(N, net, L)
            f += ['narrower %s %s %s: %.3f -> %.3f' % (net, L, k, w, nn.get(k, 0)) for k, w in bb.items() if nn.get(k, nn.get((k[1], k[0]), 0)) < w - 1e-4]
    lb, ln = collections.Counter(), collections.Counter()
    for M, c in ((B, lb), (N, ln)):
        for t in M['tracks']:
            c[t['net']] += G.tlen(t)
    for t in N['tracks']:            # per-layer minimum widths of the board's Width rules (DRC of 2026-12-23: SDRAM 0.10 and VCC3V3 0.20 on Bottom)
        lo = 0.0999 if t['net'] in R.SDRAM and t['layer'] == 'Bottom Layer' else 0.1999 if t['net'] == 'VCC3V3' and t['layer'] == 'Bottom Layer' else 0.0761
        if t['w'] < lo:
            F['width'].append('under the rule of its layer: %s' % G.desc('t', t))
    F['length'] = ['%s %.2f -> %.2f' % (n, lb[n], ln[n]) for n in ln if ln[n] > 1.10 * lb[n] + 0.5]
    f = F['pairs'] = []
    P = {}
    for nm, (a, b) in PAIRS.items():
        sb, sn = pair_stats(B, a, b), pair_stats(N, a, b)
        P[nm] = {'base': sb, 'new': sn}
        if nm == 'USB' and (sn['coupled'] < sb['coupled'] - 0.02 or sn['skew'] > 0.5 or abs(sn['gap'] - sb['gap']) > 0.01):
            f.append('USB %s -> %s' % (sb, sn))
        if nm != 'USB' and sn['skew'] > sb['skew'] + 0.3:
            f.append('%s %s -> %s' % (nm, sb, sn))
    if vias_ok:
        gone = bvk - nvk
        dead_ok = {G.vk(v) for v in B['vias'] if (v['net'], round(v['x'], 3), round(v['y'], 3), v['span'][0]) in DEAD_VIAS}
        touched = {v['net'] for v in B['vias'] if G.vk(v) in gone and G.vk(v) not in dead_ok} | {v['net'] for v in N['vias'] if G.vk(v) not in bvk}
        f = F['vias'] = ['frozen net %s: vias changed' % n for n in sorted(touched & FROZEN)]
        site = collections.defaultdict(set)
        for v in N['vias']:
            site[(v['net'], round(v['x'], 3), round(v['y'], 3))].add((v['span'][0], v['span'][-1]))
        bs = collections.defaultdict(set)
        for v in B['vias']:
            bs[(v['net'], round(v['x'], 3), round(v['y'], 3))].add((v['span'][0], v['span'][-1]))
        for v in N['vias']:
            if G.vk(v) in bvk:
                continue
            k = (v['net'], round(v['x'], 3), round(v['y'], 3))
            for p in N['pads']:
                if p['drill'] <= 0 and set(G.pad_layers(p)) & set(v['span']) and C.pad_point(p, v['x'], v['y']) < v['size'] / 2 + 0.10 - 1e-4:
                    f.append('new %s within 0.10 of %s-%s' % (G.desc('v', v), p['ref'], p['pad']))
            if ('L3-SIG', 'L4-SIG') in site[k] and len(site[k]) > 1 and not (len(bs[k]) > 1 and ('L3-SIG', 'L4-SIG') in bs[k]):
                f.append('new stack over a buried via: %s' % G.desc('v', v))
            if min(v['x'], v['y'], N['board']['x1'] - v['x'] if 'x1' in N['board'] else 9, 9) - v['size'] / 2 < 0.40 - 1e-4 or G.edge_gap(N, 'v', v) < 0.40 - 1e-4:
                f.append('new via near the edge: %s' % G.desc('v', v))
            if v['span'][0] == 'Top Layer':
                f += ['area %d %s' % (i, G.desc('v', v)) for i, a in enumerate(KO) if G.obj_box('v', v, a) <= 1e-6]
    f = F['through'] = []
    for v in N['vias']:
        if v['span'][0] == 'Top Layer' and v['span'][-1] == 'Bottom Layer' and G.vk(v) not in bvk:
            f += ['%s over %s-%s' % (G.desc('v', v), p['ref'], p['pad']) for p in N['pads'] if p['drill'] <= 0 and C.pad_point(p, v['x'], v['y']) < v['size'] / 2 - 1e-4]
    return F, P


def main():
    a = sys.argv[1:]

    def opt(n, d):
        if n in a:
            i = a.index(n)
            v = a[i + 1]
            del a[i:i + 2]
            return v
        return d
    base, layers = opt('--base', HERE + '/model_base.json'), opt('--layers', ','.join(ROUTE)).split(',')
    dst, lst = opt('--json', None), int(opt('--list', '6'))
    flags = {x for x in a if x.startswith('--')}
    res = [x for x in a if not x.startswith('--')][0]
    B, N = load(base), load(res)
    N = {'tracks': N['tracks'], 'vias': N['vias'], 'pads': B['pads'], 'planes': B['planes'], 'board': B['board']}
    F, P = judge(B, N, layers, '--vias' in flags, '--no-dead' not in flags)
    ok = not any(F.values())
    print('VERDICT', 'PASS' if ok else 'FAIL')
    for k, f in F.items():
        print('  %-8s %s' % (k, 'PASS' if not f else 'FAIL %d' % len(f)))
        for x in f[:lst]:
            print('           ', x)
    print('pairs', json.dumps(P))
    cols = ['tracks', 'off45', 'off45_mm', 'micro', 'acute', 'square', 'jog', 'tee', 'overlap', 'bends', 'detour_mm', 'tight_mm', 'length_mm', 'score']
    print('%-13s' % 'layer' + ''.join('%10s' % c for c in cols))
    tot, S = collections.Counter(), {}
    for L in layers:
        for nm, M in (('base', B), ('new', N)):
            n, o = style(M, L)
            S[L + '/' + nm] = {c: round(float(n[c]), 2) for c in cols}
            if nm == 'new':
                S[L + '/list'] = {k: v for k, v in o.items()}
            print('%-13s' % (L[:8] + ' ' + nm) + ''.join('%10.1f' % n[c] if isinstance(n[c], float) else '%10d' % n[c] for c in cols))
            for c in cols:
                tot[(nm, c)] += n[c]
    for nm in ('base', 'new'):
        print('%-13s' % ('TOTAL ' + nm) + ''.join('%10.1f' % tot[(nm, c)] for c in cols))
    if dst:
        json.dump({'verdict': 'PASS' if ok else 'FAIL', 'gates': F, 'pairs': P, 'style': S}, open(dst, 'w'))
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
