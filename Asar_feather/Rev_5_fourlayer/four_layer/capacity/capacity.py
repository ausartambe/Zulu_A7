"""Asar Rev 5 four-layer study: routing capacity against demand on cut lines, independent of any router.

    python -B capacity.py            -> cuts.csv, results.json, heat_*.png, cuts_*.png (this folder)

Input: ../rev4_model.json (route_model.py dump of the released Rev 4 board, md5 4a2e0821), read only.

Demand  every open connection of a net is an edge of a minimum spanning tree over the net's islands (pads joined by
        copper that is kept). GND is a plane in every case, VCC3V3 a plane in Rev 4 and A4 and a routed net in C4.
          R4  every net but GND/VCC3V3, bare pads (what the six-layer board had to carry)
          A4 / C4  the harness start (run4l.strip): the 122 nets that used L3/L4 are stripped, the 50 outer-only nets
              keep their Top/Bottom copper, which here is an obstacle, not demand.
        An edge crosses a cut when its two pads lie on opposite sides. Weight = (width + clearance) / 0.1662 (default
        3 mil track at 0.09 clearance = 1), SDRAM 0.1 + 0.10 = 1.20, power nets at the router's outer widths.
Capacity per layer, per cut: the free length along the cut after removing every obstacle whose clearance-grown
        outline touches a band of +-BAND mm around the line (a crossing track runs straight across the band; with
        BAND = 0.25 a 0.5 mm BGA row always counts), the 0.30 mm edge keep-out and corner arcs, the four 2.5 mm NPTH
        (0.25 mm to track on inner layers, the r 2.5 mm fastener keep-out on Top and Bottom), the 13 X3 Bottom keep-out
        fills; each free gap g holds floor((g + 0.09) / 0.1662) default tracks.
        Variants: V0 no vias; V1 + plane-tie vias at Rev 4's sites mapped to the 4-layer layers; V2 V1 + Rev 4's
        signal via columns mapped (A4: Top+Bottom stacked; C4: Top/L3/Bottom by span). R4 uses its own vias.
Reference: the real Rev 4 crossings, every track segment that crosses the line, per layer.
"""
import csv
import json
import math
import os
import sys
from collections import defaultdict

import numpy as np
from scipy.sparse.csgraph import minimum_spanning_tree

HERE = os.path.dirname(os.path.abspath(__file__))
FL = os.path.dirname(HERE)
R4T = os.path.join(os.path.dirname(os.path.dirname(FL)), 'Rev_4', 'tools')
sys.path.insert(0, R4T)
import route_conn as C  # noqa: E402  (read-only import of Rev 4's connectivity judge)

M = json.load(open(os.path.join(FL, 'rev4_model.json')))
W, H = M['board']['w'], M['board']['h']
EDGE, WD = 0.30, 0.0762
CLR = float(os.environ.get('CAP_CLR', '0.09'))
TAG = os.environ.get('CAP_TAG', '')
PITCH = WD + CLR
BAND = float(os.environ.get('CAP_BAND', '0.25'))
NPTH_CLR, FASTENER_R, KO_CLR = 0.25, 2.5, 0.0762
CORNER_R = 2.54
S6 = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
INNER6 = {'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3'}
SDRAM = set(['D%d' % i for i in range(16)] + ['SDRAM-D%d' % i for i in range(16)] + ['A%d' % i for i in range(13)] +
            ['BS0', 'BS1', 'CAS#', 'RAS#', 'WE#', 'CKE', 'LDQM', 'UDQM', 'SDRAM-CS#', 'SDRAM-CLK'])
X3_KO = [(42.70, 8.26, 47.70, 17.30), (42.70, 8.26, 47.60, 17.40), (40.10, 17.40, 47.60, 18.26), (40.00, 7.61, 42.70, 17.46),
         (40.10, 7.61, 42.70, 17.56), (38.85, 12.00, 40.10, 17.46), (37.55, 9.70, 38.85, 17.46), (37.45, 12.15, 38.85, 17.46),
         (37.45, 9.70, 38.85, 10.90), (36.67, 9.70, 37.45, 10.90), (42.70, 4.60, 45.10, 5.30), (37.25, 6.195, 39.40, 6.71),
         (37.0655, 8.21, 37.60, 8.76)]          # Rev_4/tools/AsarX3Keepout_MX1.pas, Bottom only


def width_outer(net):
    """per-connection width for the 4-layer demand (the router's outer widths; SDRAM per the study brief)"""
    if net in SDRAM:
        return 0.10, 0.10
    if net in ('VU', 'USB5V0', 'VBATT', 'NetL1_1', 'NetL2_1', 'NetL3_1'):
        return 0.20, CLR
    if net in ('VCC1V0', 'VCC1V8', 'VCCADC', 'GNDADC', 'FT-VCORE', 'FT-VPHY', 'FT-VPLL', 'USB_D_P', 'USB_D_N'):
        return 0.15, CLR
    return WD, CLR


def weight(net):
    w, c = width_outer(net)
    return (w + c) / PITCH


# ------------------------------------------------------------------ models
def strip(M):
    """run4l.strip, verbatim logic: (stripped model, stripped nets)"""
    used = defaultdict(set)
    for t in M['tracks']:
        used[t['net']].add(t['layer'])
    for v in M['vias']:
        used[v['net']].update(v['span'])
    tl = defaultdict(set)
    for t in M['tracks']:
        tl[t['net']].add(t['layer'])
    gone = {n for n, s in used.items() if s & {'L3-SIG', 'L4-SIG'} or tl[n] & INNER6} - {'GND', 'VCC3V3'}
    out = dict(M)
    out['tracks'] = [t for t in M['tracks'] if t['net'] not in gone and t['layer'] not in INNER6]
    out['vias'] = [v for v in M['vias'] if v['net'] not in gone and v['net'] not in ('GND', 'VCC3V3')]
    return out, gone


def to4(Ms, stack, planes):
    out = dict(Ms, planes=planes)
    out['pads'] = [dict(p, layers=list(stack)) if len(p['layers']) > 2 else p for p in Ms['pads']]
    return out


Ms, GONE = strip(M)
A4 = to4(Ms, ['Top Layer', 'L2-GND', 'L3-PWR', 'Bottom Layer'], {'L2-GND': 'GND', 'L3-PWR': 'VCC3V3'})
C4 = to4(Ms, ['Top Layer', 'L2-GND', 'L3-SIG', 'Bottom Layer'], {'L2-GND': 'GND'})
R4bare = dict(M, tracks=[], vias=[], planes={})


def edges(model, skip):
    """MST edges over each net's islands: [(net, xa, ya, xb, yb, weight)], and the open count per net"""
    isl = C.islands(model)
    P = model['pads']
    out, oc = [], {}
    for net, gs in isl.items():
        if net in skip or len(gs) < 2:
            continue
        pts = [[(P[i]['x'], P[i]['y']) for i in g['pads']] for g in gs]
        pts = [p for p in pts if p]
        n = len(pts)
        if n < 2:
            continue
        D = np.zeros((n, n))
        best = {}
        for a in range(n):
            A = np.array(pts[a])
            for b in range(a + 1, n):
                B = np.array(pts[b])
                d = np.hypot(A[:, None, 0] - B[None, :, 0], A[:, None, 1] - B[None, :, 1])
                k = np.unravel_index(np.argmin(d), d.shape)
                D[a, b] = D[b, a] = max(d[k], 1e-6)
                best[(a, b)] = (pts[a][k[0]], pts[b][k[1]])
        T = minimum_spanning_tree(D).tocoo()
        for a, b in zip(T.row, T.col):
            a, b = min(a, b), max(a, b)
            (xa, ya), (xb, yb) = best[(a, b)]
            out.append((net, xa, ya, xb, yb, weight(net)))
        oc[net] = n - 1
    return out, oc


E_R4, OC_R4 = edges(R4bare, {'GND', 'VCC3V3'})
E_A4, OC_A4 = edges(A4, {'GND', 'VCC3V3'})
E_C4, OC_C4 = edges(C4, {'GND'})


# ------------------------------------------------------------------ obstacles
def box(x0, y0, x1, y1, e):
    return (x0 - e, x1 + e, y0 - e, y1 + e)


def pad_boxes(layer_test):
    out = []
    for p in M['pads']:
        if not layer_test(p):
            continue
        if p['drill'] > 0 and not p['plated']:
            continue                                     # NPTH handled separately
        if C.pad_round(p):
            r = min(p['w'], p['h']) / 2
            out.append(box(p['x'] - r, p['y'] - r, p['x'] + r, p['y'] + r, CLR))
        else:
            out.append(box(p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2, CLR))
    return out


NPTH = [(p['x'], p['y'], p['drill']) for p in M['pads'] if p['drill'] > 0 and not p['plated']]


def hole_boxes(outer):
    out = []
    for x, y, d in NPTH:
        r = FASTENER_R if outer else d / 2 + NPTH_CLR
        out.append((x - r, x + r, y - r, y + r))
    return out


def via_boxes(vl):
    return [(x - s / 2 - CLR, x + s / 2 + CLR, y - s / 2 - CLR, y + s / 2 + CLR) for x, y, s in vl]


def track_arr(tl):
    if not tl:
        return np.zeros((0, 5))
    return np.array([(t['x1'], t['y1'], t['x2'], t['y2'], t['w'] / 2 + CLR) for t in tl])


def layer_obstacles(kind, layer, tracks, vias):
    """kind: 'outer-top' | 'outer-bot' | 'inner' (6L L3/L4 or 4L L3)"""
    if kind == 'outer-top':
        pb = pad_boxes(lambda p: 'Top Layer' in p['layers'])
    elif kind == 'outer-bot':
        pb = pad_boxes(lambda p: 'Bottom Layer' in p['layers'])
    else:
        pb = pad_boxes(lambda p: len(p['layers']) > 2)
    bx = pb + hole_boxes(kind != 'inner') + via_boxes(vias)
    if kind == 'outer-bot':
        bx += [box(*k, KO_CLR) for k in X3_KO]
    return {'boxes': np.array(bx) if bx else np.zeros((0, 4)), 'tracks': track_arr(tracks)}


# Rev 4 via columns -> per-layer lands
def columns():
    col = defaultdict(list)
    for v in M['vias']:
        col[(v['net'], round(v['x'], 3), round(v['y'], 3))].append(v)
    out = []
    for (net, x, y), vs in col.items():
        span = set()
        for v in vs:
            span |= set(v['span'])
        land = {}
        for l in S6:
            s = [v['size'] for v in vs if l in v['span']]
            if s:
                land[l] = max(s)
        out.append({'net': net, 'x': x, 'y': y, 'span': span, 'land': land})
    return out


COLS = columns()


def vias_for(model):
    """{layer: [(x, y, land)]} for variant V1 (plane ties) and V2 (ties + signal columns), and R4 (own vias)"""
    V1, V2 = defaultdict(list), defaultdict(list)
    for c in COLS:
        s, net = c['span'], c['net']
        top, bot = 'Top Layer' in s, 'Bottom Layer' in s
        inner = bool(s & {'L3-SIG', 'L4-SIG'})
        lt = c['land'].get('Top Layer', 0.30)
        lb = c['land'].get('Bottom Layer', 0.30)
        occ = []
        if net == 'GND':
            if top:
                occ.append(('Top Layer', lt))
            if bot:
                occ.append(('Bottom Layer', lb))
                if model == 'C4':
                    occ.append(('L3', 0.30))
            tgt = (V1, V2)
        elif net == 'VCC3V3':
            if model == 'C4':
                continue                                    # routed in C4: demand, not a tie
            if top:
                occ.append(('Top Layer', lt))
            if bot:
                occ.append(('Bottom Layer', lb))
            tgt = (V1, V2)
        else:
            if net not in GONE:
                continue
            if model == 'A4':
                if top or bot:
                    occ += [('Top Layer', lt), ('Bottom Layer', lb)]
            else:
                if top:
                    occ.append(('Top Layer', lt))
                if bot:
                    occ.append(('Bottom Layer', lb))
                if (top and (bot or inner)) or (bot and inner):
                    occ.append(('L3', 0.30 if bot else 0.27))
            tgt = (V2,)
        for l, s_ in occ:
            for t in tgt:
                t[l].append((c['x'], c['y'], s_))
    return V1, V2


def vias_r4():
    V = defaultdict(list)
    for c in COLS:
        for l, s in c['land'].items():
            if l in ('Top Layer', 'L3-SIG', 'L4-SIG', 'Bottom Layer'):
                V[l].append((c['x'], c['y'], s))
    return V


KEPT_T = defaultdict(list)
for t in Ms['tracks']:
    KEPT_T[t['layer']].append(t)
KIND = {'Top Layer': 'outer-top', 'Bottom Layer': 'outer-bot', 'L3-SIG': 'inner', 'L4-SIG': 'inner', 'L3': 'inner'}

SCEN = {}
VR4 = vias_r4()
SCEN['R4_bare'] = {l: layer_obstacles(KIND[l], l, [], []) for l in ('Top Layer', 'L3-SIG', 'L4-SIG', 'Bottom Layer')}
SCEN['R4_vias'] = {l: layer_obstacles(KIND[l], l, [], VR4[l]) for l in ('Top Layer', 'L3-SIG', 'L4-SIG', 'Bottom Layer')}
for mdl, layers in (('A4', ('Top Layer', 'Bottom Layer')), ('C4', ('Top Layer', 'L3', 'Bottom Layer'))):
    V1, V2 = vias_for(mdl)
    for var, VV in (('V0', defaultdict(list)), ('V1', V1), ('V2', V2)):
        SCEN['%s_%s' % (mdl, var)] = {l: layer_obstacles(KIND[l], l, KEPT_T.get(l, []), VV[l]) for l in layers}


# ------------------------------------------------------------------ cut geometry
def routable(axis, c):
    """(lo, hi) along a cut: 0.30 mm from the outline, corner arcs of r 2.54 included (worst point of the band)"""
    L = H if axis == 'v' else W
    span = W if axis == 'v' else H
    lo = EDGE
    for s in (c - BAND, c, c + BAND):
        d = min(s, span - s)                 # distance from the near end of the perpendicular axis
        if d < EDGE:
            return None
        if d < CORNER_R:
            k = CORNER_R - d
            rr = CORNER_R - EDGE
            if k >= rr:
                return None
            lo = max(lo, CORNER_R - math.sqrt(rr * rr - k * k))
    return lo, L - lo


def intervals(axis, c, ob):
    """projected blocked intervals along the cut from boxes and tracks touching the band"""
    out = []
    B = ob['boxes']
    if len(B):
        if axis == 'v':
            m = (B[:, 0] <= c + BAND) & (B[:, 1] >= c - BAND)
            out += [tuple(r) for r in B[m][:, 2:4]]
        else:
            m = (B[:, 2] <= c + BAND) & (B[:, 3] >= c - BAND)
            out += [tuple(r) for r in B[m][:, 0:2]]
    T = ob['tracks']
    if len(T):
        if axis == 'v':
            u1, v1, u2, v2 = T[:, 0], T[:, 1], T[:, 2], T[:, 3]
        else:
            u1, v1, u2, v2 = T[:, 1], T[:, 0], T[:, 3], T[:, 2]
        R = T[:, 4]
        a, b = c - BAND - R, c + BAND + R
        umin, umax = np.minimum(u1, u2), np.maximum(u1, u2)
        m = (umax >= a) & (umin <= b)
        for i in np.nonzero(m)[0]:
            if abs(u2[i] - u1[i]) < 1e-9:
                vs = (v1[i], v2[i])
            else:
                t0 = (a[i] - u1[i]) / (u2[i] - u1[i])
                t1 = (b[i] - u1[i]) / (u2[i] - u1[i])
                t0, t1 = max(0, min(t0, t1)), min(1, max(t0, t1))
                vs = (v1[i] + t0 * (v2[i] - v1[i]), v1[i] + t1 * (v2[i] - v1[i]))
            out.append((min(vs) - R[i], max(vs) + R[i]))
    return out


def free_gaps(axis, c, ob):
    rg = routable(axis, c)
    if rg is None:
        return []
    lo, hi = rg
    iv = sorted(intervals(axis, c, ob))
    gaps, cur = [], lo
    for a, b in iv:
        if b <= cur:
            continue
        if a > cur:
            gaps.append((cur, min(a, hi)))
        cur = max(cur, b)
        if cur >= hi:
            break
    if cur < hi:
        gaps.append((cur, hi))
    return [(a, b) for a, b in gaps if b - a > 0]


def tracks_in(g, pitch=PITCH, clr=CLR):
    return int(math.floor((g + clr) / pitch + 1e-9)) if g > 0 else 0


def cap_profile(axis, c, ob, nseg):
    """total default tracks, and per 1 mm segment along the cut (gap tracks spread by overlap length)"""
    seg = np.zeros(nseg)
    tot = 0
    for a, b in free_gaps(axis, c, ob):
        n = tracks_in(b - a)
        if n == 0:
            continue
        tot += n
        k0, k1 = int(math.floor(a)), int(math.floor(b - 1e-9))
        for k in range(max(0, k0), min(nseg - 1, k1) + 1):
            ov = min(b, k + 1) - max(a, k)
            if ov > 0:
                seg[k] += n * ov / (b - a)
    return tot, seg


def demand_profile(axis, c, E, nseg):
    """weighted and counted crossings of MST edges; the crossing point spread uniformly over the edge's span"""
    seg = np.zeros(nseg)
    w = n = 0
    for net, xa, ya, xb, yb, wt in E:
        ua, ub, va, vb = (xa, xb, ya, yb) if axis == 'v' else (ya, yb, xa, xb)
        if (ua - c) * (ub - c) >= 0:
            continue
        w += wt
        n += 1
        lo, hi = min(va, vb), max(va, vb)
        if hi - lo < 1e-6:
            k = min(nseg - 1, max(0, int(lo)))
            seg[k] += wt
            continue
        for k in range(max(0, int(math.floor(lo))), min(nseg - 1, int(math.floor(hi))) + 1):
            ov = min(hi, k + 1) - max(lo, k)
            if ov > 0:
                seg[k] += wt * ov / (hi - lo)
    return w, n, seg


def real_crossings(axis, c, layer, nseg, skip=()):
    """Rev 4 tracks crossing the line on a layer: count, weighted, per-segment weighted"""
    seen = set()
    seg = np.zeros(nseg)
    n = 0
    w = 0.0
    for t in M['tracks']:
        if t['layer'] != layer or t['net'] in skip:
            continue
        u1, v1, u2, v2 = (t['x1'], t['y1'], t['x2'], t['y2']) if axis == 'v' else (t['y1'], t['x1'], t['y2'], t['x2'])
        if not (min(u1, u2) < c <= max(u1, u2)):
            continue
        v = v1 + (c - u1) * (v2 - v1) / (u2 - u1)
        key = (t['net'], round(v / 0.05))
        if key in seen:
            continue
        seen.add(key)
        cl = 0.10 if (layer in ('L3-SIG', 'L4-SIG') and t['net'] in SDRAM) else CLR
        wt = (t['w'] + cl) / PITCH
        n += 1
        w += wt
        seg[min(nseg - 1, max(0, int(v)))] += wt
    return n, w, seg


# ------------------------------------------------------------------ run
STEP = 1.0
CUTS = [('v', float(x)) for x in np.arange(1.0, W - 0.5, STEP)] + [('h', float(y)) for y in np.arange(1.0, H - 0.5, STEP)]
NSEG = {'v': int(math.ceil(H)), 'h': int(math.ceil(W))}
R4L = ('Top Layer', 'L3-SIG', 'L4-SIG', 'Bottom Layer')
PLANE_NETS = ('GND', 'VCC3V3')

rows, prof = [], {}
for axis, c in CUTS:
    ns = NSEG[axis]
    r = {'axis': axis, 'c': c}
    for nm, E in (('R4', E_R4), ('A4', E_A4), ('C4', E_C4)):
        w, n, seg = demand_profile(axis, c, E, ns)
        r['dem_%s' % nm], r['demn_%s' % nm] = round(w, 2), n
        prof[(axis, c, 'dem', nm)] = seg
    for sc, obs in SCEN.items():
        tot = 0
        segs = np.zeros(ns)
        for l, ob in obs.items():
            t, s = cap_profile(axis, c, ob, ns)
            r['cap_%s_%s' % (sc, l.split()[0])] = t
            tot += t
            segs += s
        r['cap_%s' % sc] = tot
        prof[(axis, c, 'cap', sc)] = segs
    xw = xn = xw_sig = xn_sig = 0
    segs = np.zeros(ns)
    for l in R4L:
        n, w, s = real_crossings(axis, c, l, ns)
        n2, w2, _ = real_crossings(axis, c, l, ns, skip=PLANE_NETS)
        r['x_%s' % l.split()[0]] = n
        xw += w
        xn += n
        xw_sig += w2
        xn_sig += n2
        segs += s
    r['xn_R4'], r['xw_R4'], r['xn_R4_sig'], r['xw_R4_sig'] = xn, round(xw, 2), xn_sig, round(xw_sig, 2)
    prof[(axis, c, 'x', 'R4')] = segs
    rows.append(r)

keys = list(rows[0].keys())
with open(os.path.join(HERE, 'cuts%s.csv' % TAG), 'w', newline='') as f:
    wr = csv.DictWriter(f, keys)
    wr.writeheader()
    wr.writerows(rows)


def ratio(a, b):
    return a / b if b > 0 else float('inf')


# per cut: Rev 4 utilisation (crossings / capacity with its own vias), detour (crossings / MST demand),
# 4-layer demand / capacity per variant
for r in rows:
    r['u_R4'] = ratio(r['xw_R4'], r['cap_R4_vias'])
    r['u_R4_bare'] = ratio(r['xw_R4'], r['cap_R4_bare'])
    r['detour'] = ratio(r['xn_R4_sig'], r['demn_R4'])
    for m in ('A4', 'C4'):
        for v in ('V0', 'V1', 'V2'):
            r['q_%s_%s' % (m, v)] = ratio(r['dem_%s' % m], r['cap_%s_%s' % (m, v)])

sig = [r for r in rows if r['demn_R4'] >= 10]
det = sorted(r['detour'] for r in sig)
det_med = det[len(det) // 2]
tot_det = sum(r['xn_R4_sig'] for r in sig) / sum(r['demn_R4'] for r in sig)
uR4 = sorted((r['u_R4'] for r in rows if r['cap_R4_vias'] > 0), reverse=True)


def top(m, v, k=12):
    key = 'q_%s_%s' % (m, v)
    return sorted(rows, key=lambda r: -r[key] if r[key] != float('inf') else -1e9)[:k]


summary = {
    'model': 'rev4_model.json', 'band_mm': BAND, 'step_mm': STEP, 'pitch_mm': PITCH,
    'open_connections': {'R4': sum(OC_R4.values()), 'A4': sum(OC_A4.values()), 'C4': sum(OC_C4.values()),
                         'C4_VCC3V3': OC_C4.get('VCC3V3', 0)},
    'stripped_nets': len(GONE),
    'detour_median': round(det_med, 3), 'detour_total': round(tot_det, 3),
    'u_R4_max': round(uR4[0], 3), 'u_R4_p90': round(uR4[len(uR4) // 10], 3),
    'u_R4_top5': [(r['axis'], r['c'], round(r['u_R4'], 3), r['xw_R4'], r['cap_R4_vias']) for r in
                  sorted(rows, key=lambda r: -r['u_R4'])[:5]],
}
for m in ('A4', 'C4'):
    for v in ('V0', 'V1', 'V2'):
        key = 'q_%s_%s' % (m, v)
        over = [r for r in rows if r[key] > 1]
        summary['%s_%s' % (m, v)] = {
            'cuts_over_1': len(over), 'cuts_total': len(rows),
            'max_required_util_with_detour': round(max(r[key] for r in rows) * tot_det, 3),
            'cuts_detour_over_1': len([r for r in rows if r[key] * tot_det > 1]),
            'cuts_over_R4max': len([r for r in rows if r[key] > uR4[0]]),
            'worst': [(r['axis'], r['c'], round(r[key], 2), r['dem_%s' % m], r['cap_%s_%s' % (m, v)],
                       round(r['dem_%s' % m] - r['cap_%s_%s' % (m, v)], 1)) for r in top(m, v, 8)],
        }

# ------------------------------------------------------------------ regional windows (segment sums)
REG = {
    'U1-U3 corridor (x 30, 31; y 6-17)': [('v', 30.0, 6, 17), ('v', 31.0, 6, 17)],
    'U1-U2 corridor (x 19; y 3-16)': [('v', 19.0, 3, 16)],
    'U1 north edge (y 17; x 19-30)': [('h', 17.0, 19, 30)],
    'U1 south edge (y 6; x 19-30)': [('h', 6.0, 19, 30)],
    'X2 south strip band (y 2-3; x 3-48)': [('h', 2.0, 3, 48), ('h', 3.0, 3, 48)],
    'X2 north strip band (y 20-21; x 3-48)': [('h', 20.0, 3, 48), ('h', 21.0, 3, 48)],
    'U3 east, U3-X3 (x 39; y 4-19)': [('v', 39.0, 4, 19)],
    'U2 west, X1-U2 (x 6, 8; y 2-21)': [('v', 6.0, 2, 21), ('v', 8.0, 2, 21)],
}
regional = {}
for name, cuts in REG.items():
    res = []
    for axis, c, a, b in cuts:
        sl = slice(a, b)
        e = {'cut': '%s %.0f [%d,%d]' % (axis, c, a, b)}
        for m in ('R4', 'A4', 'C4'):
            e['dem_' + m] = round(float(prof[(axis, c, 'dem', m)][sl].sum()), 1)
        e['x_R4'] = round(float(prof[(axis, c, 'x', 'R4')][sl].sum()), 1)
        for sc in ('R4_vias', 'A4_V0', 'A4_V2', 'C4_V0', 'C4_V2'):
            e['cap_' + sc] = round(float(prof[(axis, c, 'cap', sc)][sl].sum()), 1)
        e['u_R4'] = round(ratio(e['x_R4'], e['cap_R4_vias']), 2)
        for m in ('A4', 'C4'):
            for v in ('V0', 'V2'):
                e['q_%s_%s' % (m, v)] = round(ratio(e['dem_' + m], e['cap_%s_%s' % (m, v)]), 2)
        res.append(e)
    regional[name] = res
summary['regional'] = regional
json.dump(summary, open(os.path.join(HERE, 'results%s.json' % TAG), 'w'), indent=1, default=float)

# ------------------------------------------------------------------ pictures
try:
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap, BoundaryNorm
except Exception:                                        # pragma: no cover
    plt = None


def heat(m, sc, kind='dem', win=3):
    """2-D map on a 1 mm grid: for every cell, the larger of the vertical- and horizontal-cut ratios through it, each
    summed over a sliding window of `win` 1 mm segments along its cut"""
    Z = np.zeros((int(math.ceil(H)), int(math.ceil(W))))
    Zv = np.full_like(Z, np.nan)
    Zh = np.full_like(Z, np.nan)
    k = win // 2
    for axis, c in CUTS:
        d = prof[(axis, c, kind, m)]
        cp = prof[(axis, c, 'cap', sc)]
        n = len(d)
        for s in range(n):
            a, b = max(0, s - k), min(n, s + k + 1)
            # a window with under MINCAP tracks of capacity is no channel at all (edge keep-out, header pads): masked
            q = d[a:b].sum() / cp[a:b].sum() if cp[a:b].sum() >= MINCAP else np.nan
            if axis == 'v':
                j = int(c)
                for jj in (j - 1, j):
                    if 0 <= jj < Z.shape[1]:
                        Zv[s, jj] = np.fmax(Zv[s, jj], q)
            else:
                i = int(c)
                for ii in (i - 1, i):
                    if 0 <= ii < Z.shape[0]:
                        Zh[ii, s] = np.fmax(Zh[ii, s], q)
    return np.fmax(Zv, Zh)


MINCAP = 3


OUTL = {'U1': (19.77, 29.02, 6.8, 16.05), 'U2': (8.9, 18.5, 2.6, 12.2), 'U3': (31.6, 38.4, 8.03, 14.83),
        'X3 (B)': (36.67, 50.5, 4.6, 18.26), 'U8 (B)': (8.25, 12.75, 14.55, 20.05)}

if plt and not TAG:
    cmap = LinearSegmentedColormap.from_list('q', ['#f2f2f2', '#9ecae1', '#3182bd', '#fdae6b', '#e6550d', '#a50f15'])
    bounds = [0, 0.25, 0.5, 0.75, 1.0, 1.5, 3.0]
    norm = BoundaryNorm(bounds, cmap.N)
    panels = [('Rev 4 (6L, 4 signal layers): real crossings / capacity with its vias', 'R4', 'R4_vias', 'x'),
              ('A4 (Top+Bottom): demand / capacity, plane-tie + signal vias (V2)', 'A4', 'A4_V2', 'dem'),
              ('C4 (Top+L3+Bottom): demand / capacity, plane-tie + signal vias (V2)', 'C4', 'C4_V2', 'dem')]
    HEAT_STATS = {}
    fig, axs = plt.subplots(3, 1, figsize=(11, 13.5))
    for ax, (title, m, sc, kind) in zip(axs, panels):
        Z = heat(m, sc, kind)
        ok = ~np.isnan(Z)
        HEAT_STATS[m] = {'cells': int(ok.sum()), 'over_1': int((Z[ok] > 1).sum()), 'over_0.75': int((Z[ok] > 0.75).sum()),
                         'over_1.5': int((Z[ok] > 1.5).sum()), 'p90': round(float(np.percentile(Z[ok], 90)), 3),
                         'p97': round(float(np.percentile(Z[ok], 97)), 3), 'p99': round(float(np.percentile(Z[ok], 99)), 3)}
        ax.set_facecolor('#d9d9d9')
        im = ax.imshow(Z, origin='lower', extent=(0, Z.shape[1], 0, Z.shape[0]), cmap=cmap, norm=norm,
                       interpolation='nearest')
        for nm, (x0, x1, y0, y1) in OUTL.items():
            ax.add_patch(plt.Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, lw=1.0, ls='--' if '(B)' in nm else '-',
                                       ec='k'))
            ax.text(x0 + 0.2, y1 - 0.9, nm, fontsize=8)
        ax.add_patch(plt.Rectangle((0, 0), W, H, fill=False, lw=1.2, ec='k'))
        ax.set_title(title, fontsize=10, loc='left')
        ax.set_xlim(0, W)
        ax.set_ylim(0, H)
        ax.set_aspect('equal')
        ax.set_xlabel('x, mm')
        ax.set_ylabel('y, mm')
    cb = fig.colorbar(im, ax=axs, shrink=0.6, ticks=bounds)
    cb.set_label('demand / capacity (3 mm window along each cut; cell = worse of the two cut directions;\n'
                 'grey = window under 3 tracks of capacity, no channel)')
    fig.savefig(os.path.join(HERE, 'heat_demand_capacity.png'), dpi=130, bbox_inches='tight')
    plt.close(fig)
    summary['heat_cells'] = HEAT_STATS
    json.dump(summary, open(os.path.join(HERE, 'results%s.json' % TAG), 'w'), indent=1, default=float)
    print('heat cells', HEAT_STATS)

    for axis, lab in (('v', 'vertical cut at x, mm'), ('h', 'horizontal cut at y, mm')):
        rr = [r for r in rows if r['axis'] == axis]
        xs = [r['c'] for r in rr]
        fig, ax = plt.subplots(figsize=(11, 4.6))
        ax.plot(xs, [r['xw_R4'] for r in rr], 'k-', lw=1.2, label='Rev 4 real crossings, 4 signal layers (weighted)')
        ax.plot(xs, [r['cap_R4_vias'] for r in rr], 'k:', lw=1.2, label='Rev 4 capacity, 4 layers with its vias')
        ax.plot(xs, [r['dem_A4'] for r in rr], '-', color='#e6550d', lw=1.6, label='4L demand (stripped nets), A4')
        ax.plot(xs, [r['dem_C4'] for r in rr], '-', color='#3182bd', lw=1.6, label='4L demand incl. VCC3V3, C4')
        ax.plot(xs, [r['cap_A4_V2'] for r in rr], '--', color='#e6550d', lw=1.2, label='A4 capacity Top+Bottom (V2)')
        ax.plot(xs, [r['cap_C4_V2'] for r in rr], '--', color='#3182bd', lw=1.2, label='C4 capacity Top+L3+Bottom (V2)')
        ax.plot(xs, [r['dem_A4'] * tot_det for r in rr], ':', color='#e6550d', lw=1.0,
                label='A4 demand x Rev 4 detour %.2f' % tot_det)
        ax.set_xlabel(lab)
        ax.set_ylabel('default-track equivalents')
        ax.grid(alpha=0.3)
        ax.legend(fontsize=7, ncol=2)
        fig.savefig(os.path.join(HERE, 'cuts_%s.png' % axis), dpi=130, bbox_inches='tight')
        plt.close(fig)

print(json.dumps({k: v for k, v in summary.items() if k != 'regional'}, indent=1, default=float))
for k, v in regional.items():
    print(k)
    for e in v:
        print('   ', e)
