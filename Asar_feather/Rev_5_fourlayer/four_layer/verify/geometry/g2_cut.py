"""Adversarial geometry check, part 2: independent cut capacity at a vertical line (claims 4, 5).
Own simple method: for each obstacle on a layer, the y-interval it blocks for a track CENTRELINE crossing the line
(obstacle grown by clearance + w/2), either exactly on the line (BAND=0) or anywhere within +-BAND of it (projection of
the grown shape over the strip). Free centreline interval L holds floor(L/(w+c)) + 1 tracks.
Edge keep-out 0.30 mm. Obstacles: pads (TH on every layer), vias by span, and (A4) the kept outer-only nets' Top/Bottom
copper (run4l.strip logic). Demand: (a) MST over the stripped nets' pads (no GND/VCC3V3) crossing the line, (b) Rev 4's
real crossings of those nets."""
import json, math, os, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__))
M = json.load(open(os.path.join(HERE, '..', '..', 'rev4_model.json')))
WD = 0.0762
BH = M['board']['h']
S6 = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
INNER6 = set(S6[1:5])
SDRAM = set(['D%d' % i for i in range(16)] + ['SDRAM-D%d' % i for i in range(16)] + ['A%d' % i for i in range(13)] +
            ['BS0', 'BS1', 'CAS#', 'RAS#', 'WE#', 'CKE', 'LDQM', 'UDQM', 'SDRAM-CS#', 'SDRAM-CLK'])

def strip_sets():
    used = collections.defaultdict(set); tl = collections.defaultdict(set)
    for t in M['tracks']:
        used[t['net']].add(t['layer']); tl[t['net']].add(t['layer'])
    for v in M['vias']:
        used[v['net']].update(v['span'])
    gone = {n for n, s in used.items() if s & {'L3-SIG', 'L4-SIG'} or tl[n] & INNER6} - {'GND', 'VCC3V3'}
    return gone
GONE = strip_sets()

def interval_on_line(o, X, r):
    """y-interval of points (X, y) within distance r of obstacle o (dict kind rect/circle/seg), or None"""
    k = o['k']
    if k == 'circle':
        dx = abs(X - o['x']); R = o['r'] + r
        if dx > R: return None
        h = math.sqrt(R * R - dx * dx); return (o['y'] - h, o['y'] + h)
    if k == 'rect':
        dx = abs(X - o['x']) - o['hw']
        if dx > r: return None
        e = r if dx <= 0 else math.sqrt(r * r - dx * dx)
        return (o['y'] - o['hh'] - e, o['y'] + o['hh'] + e)
    if k == 'seg':
        R = o['r'] + r; lo, hi = 1e9, -1e9
        n = 60
        for i in range(n + 1):
            s = i / n
            x = o['x1'] + s * (o['x2'] - o['x1']); y = o['y1'] + s * (o['y2'] - o['y1'])
            dx = abs(X - x)
            if dx <= R:
                h = math.sqrt(R * R - dx * dx); lo = min(lo, y - h); hi = max(hi, y + h)
        return (lo, hi) if hi > lo else None

def blocked(obs, X, r, band):
    iv = []
    for o in obs:
        if band <= 0:
            v = interval_on_line(o, X, r)
            if v: iv.append(v)
        else:
            lo, hi = 1e9, -1e9
            for i in range(-10, 11):
                v = interval_on_line(o, X + band * i / 10, r)
                if v: lo = min(lo, v[0]); hi = max(hi, v[1])
            if hi > lo: iv.append((lo, hi))
    return iv

def capacity(obs, X, clr, band, y0=0.0, y1=None, edge=0.30):
    if y1 is None: y1 = BH
    r = clr + WD / 2
    iv = blocked(obs, X, r, band)
    lo_lim = max(y0, edge + r - clr) if y0 <= edge else y0     # centre must be edge + clr(edge=0.30 keep-out incl.) ...
    lo_lim = max(y0, edge + WD / 2) ; hi_lim = min(y1, BH - edge - WD / 2)
    iv = sorted(iv)
    free = []; cur = lo_lim
    for a, b in iv:
        if b <= cur: continue
        if a > cur: free.append((cur, min(a, hi_lim)))
        cur = max(cur, b)
        if cur >= hi_lim: break
    if cur < hi_lim: free.append((cur, hi_lim))
    n = sum(int(math.floor((b - a) / (WD + clr) + 1e-9)) + 1 for a, b in free if b - a >= 0)
    return n, free

def pad_obs(layer):
    out = []
    for p in M['pads']:
        on = layer in p['layers'] or (len(p['layers']) > 2)
        if not on: continue
        if p['shape'] == 'circle':
            out.append({'k': 'circle', 'x': p['x'], 'y': p['y'], 'r': p['w'] / 2, 'net': p['net']})
        else:
            out.append({'k': 'rect', 'x': p['x'], 'y': p['y'], 'hw': p['w'] / 2, 'hh': p['h'] / 2, 'net': p['net']})
    return out

def track_obs(layer, nets_ok):
    return [{'k': 'seg', 'x1': t['x1'], 'y1': t['y1'], 'x2': t['x2'], 'y2': t['y2'], 'r': t['w'] / 2, 'net': t['net']}
            for t in M['tracks'] if t['layer'] == layer and nets_ok(t['net'])]

def via_obs_r4(layer):
    return [{'k': 'circle', 'x': v['x'], 'y': v['y'], 'r': v['size'] / 2, 'net': v['net']} for v in M['vias'] if layer in v['span']]

def via_obs_a4(layer):
    """Rev 4 via sites mapped to A4: signal-net via columns -> 0.25 stack lands on Top and Bottom (one per xy);
    GND/VCC3V3 vias touching Top -> Top land; touching Bottom -> Bottom land (ties)"""
    seen = set(); out = []
    for v in M['vias']:
        key = (round(v['x'], 3), round(v['y'], 3))
        plane = v['net'] in ('GND', 'VCC3V3')
        if plane:
            want = (layer == 'Top Layer' and 'Top Layer' in v['span']) or (layer == 'Bottom Layer' and 'Bottom Layer' in v['span'])
            sz = v['size']
        else:
            want = True; sz = 0.25 if v['size'] < 0.35 else 0.35
        if want and (key, plane) not in seen:
            seen.add((key, plane)); out.append({'k': 'circle', 'x': v['x'], 'y': v['y'], 'r': sz / 2, 'net': v['net']})
    return out

def mst_cross(X, nets, y0=-1, y1=99, spread=False):
    """MST (Euclidean) over each net's pads; count edges whose endpoints straddle x = X (crossing point in window)."""
    pads = collections.defaultdict(list)
    for p in M['pads']:
        if p['net'] in nets: pads[p['net']].append((p['x'], p['y']))
    tot = 0.0; cnt = 0; per = collections.Counter()
    for n, pts in pads.items():
        pts = list(set(pts))
        if len(pts) < 2: continue
        inT = {0}; edges = []
        best = {i: (math.dist(pts[0], pts[i]), 0) for i in range(1, len(pts))}
        while best:
            i = min(best, key=lambda k: best[k][0]); d, j = best.pop(i); inT.add(i); edges.append((j, i))
            for k in best:
                dd = math.dist(pts[i], pts[k])
                if dd < best[k][0]: best[k] = (dd, i)
        for a, b in edges:
            (xa, ya), (xb, yb) = pts[a], pts[b]
            if (xa - X) * (xb - X) < 0:
                yc = ya + (X - xa) / (xb - xa) * (yb - ya)
                if y0 <= yc <= y1:
                    wgt = (0.10 + 0.10) / (WD + 0.09) if n in SDRAM else 1.0
                    tot += wgt; cnt += 1; per[n] += 1
    return cnt, tot, per

def real_cross(X, layers, nets_ok, y0=-1, y1=99):
    c = collections.Counter()
    for t in M['tracks']:
        if t['layer'] not in layers or not nets_ok(t['net']): continue
        xa, xb = sorted((t['x1'], t['x2']))
        if xa < X < xb or (xa == X != xb):
            y = t['y1'] + (X - t['x1']) / (t['x2'] - t['x1']) * (t['y2'] - t['y1'])
            if y0 <= y <= y1: c[t['layer']] += 1
    return c

if __name__ == '__main__':
    X = float(sys.argv[1]) if len(sys.argv) > 1 else 32.0
    y0 = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
    y1 = float(sys.argv[3]) if len(sys.argv) > 3 else BH
    kept = lambda n: n not in GONE           # kept outer-only nets incl. GND/VCC3V3 Top/Bottom copper (harness start)
    print('x = %.2f, y %.1f-%.1f; stripped nets %d' % (X, y0, y1, len(GONE)))
    for clr in (0.09, 0.0762):
        for band in (0.0, 0.25):
            res = {}
            for lay in ('Top Layer', 'Bottom Layer'):
                base = pad_obs(lay) + track_obs(lay, kept)
                n0, _ = capacity(base, X, clr, band, y0, y1)
                n2, _ = capacity(base + via_obs_a4(lay), X, clr, band, y0, y1)
                res[lay] = (n0, n2)
            r4 = {}
            for lay in ('Top Layer', 'L3-SIG', 'L4-SIG', 'Bottom Layer'):
                r4[lay] = capacity(pad_obs(lay) + via_obs_r4(lay), X, clr, band, y0, y1)[0]
            print('  clr %.4f band %.2f: A4 V0 T %d + B %d = %d ; A4 V2-like T %d + B %d = %d ; Rev4 own (pads+vias) %s = %d' % (
                clr, band, res['Top Layer'][0], res['Bottom Layer'][0], res['Top Layer'][0] + res['Bottom Layer'][0],
                res['Top Layer'][1], res['Bottom Layer'][1], res['Top Layer'][1] + res['Bottom Layer'][1],
                {k[:3]: v for k, v in r4.items()}, sum(r4.values())))
    dem_nets = GONE - {'GND', 'VCC3V3'}
    cnt, tot, per = mst_cross(X, dem_nets, y0, y1)
    allnets = set(p['net'] for p in M['pads'] if p['net']) - {'GND', 'VCC3V3'}
    cnt_all, tot_all, _ = mst_cross(X, allnets, y0, y1)
    print('  MST demand, stripped nets: %d edges, weighted %.1f (SDRAM 1.20) ; all nets but GND/VCC3V3: %d edges, %.1f' % (cnt, tot, cnt_all, tot_all))
    rc = real_cross(X, S6, lambda n: n in dem_nets, y0, y1)
    rc_all = real_cross(X, S6, lambda n: n not in ('GND', 'VCC3V3'), y0, y1)
    rc_kept = real_cross(X, S6, lambda n: n not in GONE and n not in ('GND', 'VCC3V3'), y0, y1)
    print('  Rev 4 real crossings of stripped nets %s = %d; all non-plane nets %d; kept (outer-only) nets %d' % (
        {k[:3]: v for k, v in rc.items()}, sum(rc.values()), sum(rc_all.values()), sum(rc_kept.values())))
