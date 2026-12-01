"""pairs.py -- same-layer parallel coupling between every net whose copper the r3_final plan changed (aggressor list =
plan tracks + removes) and every other signal net, on model_base and r3_final/model_placed.
For each (net A, net B, layer): coupled length at edge gap <= 0.10 / 0.15 / 0.20 mm (victim B sampled every 0.01 mm,
gap = centre distance to A's nearest track minus both half widths) and the minimum edge gap. Writes pairs.json.
Analysis only."""
import json, os, re, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
SR = os.path.join(HERE, '..', '..', '..', 'tools', 'route', 'series_r')
BASE = json.load(open(os.path.join(SR, 'model_base.json')))
NOW = json.load(open(os.path.join(SR, 'r3_final', 'model_placed.json')))
PLAN = json.load(open(os.path.join(SR, 'r3_final', 'plan.json')))
CHANGED = sorted(set(t['net'] for t in PLAN['tracks']) | set(t['net'] for t in PLAN['remove']))
SKIP = re.compile(r'^(GND|VCC|VCCINT|VCCAUX|VCCBRAM|VCC1V0|VCC1V8|VCC3V3|1V0|1V8|3V3|VBUS|VBAT|VSYS|AGND)')
GAPS = (0.10, 0.15, 0.20)


def seg_dist(px, py, t):
    ax, ay, bx, by = t['x1'], t['y1'], t['x2'], t['y2']
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    u = np.clip(((px - ax) * dx + (py - ay) * dy) / L2, 0, 1) if L2 > 0 else np.zeros_like(px)
    return np.hypot(px - (ax + u * dx), py - (ay + u * dy))


def coupled(M, agg):
    out = {}
    A_all = [t for t in M['tracks'] if t['net'] == agg]
    for lay in sorted(set(t['layer'] for t in A_all)):
        A = [t for t in A_all if t['layer'] == lay]
        ax0 = min(min(t['x1'], t['x2']) for t in A) - 0.4
        ax1 = max(max(t['x1'], t['x2']) for t in A) + 0.4
        ay0 = min(min(t['y1'], t['y2']) for t in A) - 0.4
        ay1 = max(max(t['y1'], t['y2']) for t in A) + 0.4
        for v in M['tracks']:
            if v['layer'] != lay or v['net'] == agg or SKIP.match(v['net']):
                continue
            if max(v['x1'], v['x2']) < ax0 or min(v['x1'], v['x2']) > ax1 or max(v['y1'], v['y2']) < ay0 or \
                    min(v['y1'], v['y2']) > ay1:
                continue
            L = math.hypot(v['x2'] - v['x1'], v['y2'] - v['y1'])
            n = max(2, int(L / 0.01) + 1)
            s = np.linspace(0, 1, n)
            px, py = v['x1'] + s * (v['x2'] - v['x1']), v['y1'] + s * (v['y2'] - v['y1'])
            g = np.full(n, 9.0)
            for a in A:
                g = np.minimum(g, seg_dist(px, py, a) - a['w'] / 2 - v['w'] / 2)
            if g.min() > max(GAPS):
                continue
            k = (v['net'], lay)
            d = out.setdefault(k, {'min_gap': 9.0, **{G: 0.0 for G in GAPS}})
            d['min_gap'] = min(d['min_gap'], float(g.min()))
            for G in GAPS:
                d[G] += float(np.mean(g <= G)) * L
    return out


res = []
for agg in CHANGED:
    if SKIP.match(agg):
        continue
    b, n = coupled(BASE, agg), coupled(NOW, agg)
    for k in sorted(set(b) | set(n)):
        db, dn = b.get(k), n.get(k)
        res.append(dict(aggressor=agg, victim=k[0], layer=k[1],
                        base={'min_gap': round(db['min_gap'], 4), **{'%.2f' % G: round(db[G], 3) for G in GAPS}} if db else None,
                        now={'min_gap': round(dn['min_gap'], 4), **{'%.2f' % G: round(dn[G], 3) for G in GAPS}} if dn else None))
json.dump(dict(changed=CHANGED, pairs=res), open(os.path.join(HERE, 'pairs.json'), 'w'), indent=1)

# tightest NEW / grown pairs (now, gap <= 0.10 length grew by > 0.2 mm), ranked by length at <= 0.10
rows = []
for r in res:
    if r['now'] is None:
        continue
    ln, lb = r['now']['0.10'], (r['base']['0.10'] if r['base'] else 0.0)
    rows.append((ln, lb, r))
rows.sort(key=lambda x: -x[0])
print('aggressor -> victim, layer: <=0.10 mm now / base, <=0.15 now / base, min gap now / base')
seen = set()
for ln, lb, r in rows:
    key = tuple(sorted((r['aggressor'], r['victim']))) + (r['layer'],)
    if key in seen or ln < 0.3:
        continue
    seen.add(key)
    print('%-10s %-12s %-12s %6.3f / %6.3f   %6.3f / %6.3f   %.4f / %s' % (
        r['aggressor'], r['victim'], r['layer'], ln, lb, r['now']['0.15'], r['base']['0.15'] if r['base'] else 0.0,
        r['now']['min_gap'], '%.4f' % r['base']['min_gap'] if r['base'] else '-'))
print('--- CHAN20 (all layers, gap <= 0.20)')
for r in res:
    if 'CHAN20' in (r['aggressor'], r['victim']):
        print(r)
