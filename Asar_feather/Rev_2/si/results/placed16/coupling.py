"""coupling.py -- collateral check for the round-2 layout: same-layer coupled length (edge gap <= G) between every
net whose copper changed (plan nets) and the sensitive victims (XADC CHAN*/AIN*/NODE_P*/ANALOG-IO*, JTAG FPGA-T*,
FPGA-CCLK, SDRAM-* and D*), base model vs r2_merged model_placed. Victim tracks are sampled every 0.01 mm.
Writes coupling.json. Analysis only."""
import json, os, re, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
SR = os.path.join(HERE, '..', '..', '..', 'tools', 'route', 'series_r')
BASE = json.load(open(os.path.join(SR, 'model_base.json')))
NOW = json.load(open(os.path.join(SR, 'r2_merged', 'model_placed.json')))
PLAN = json.load(open(os.path.join(SR, 'r2_merged', 'plan.json')))
AGG = sorted(set(t['net'] for t in PLAN['tracks']) | set(t['net'] for t in PLAN['remove']))
SENS = re.compile(r'^(CHAN|AIN|NODE_P|ANALOG-IO|FPGA-T|FPGA-CCLK|LED|BTN|SDRAM-|D\d|A\d)')
GAPS = (0.10, 0.15, 0.20)


def seg_dist(px, py, t):
    ax, ay, bx, by = t['x1'], t['y1'], t['x2'], t['y2']
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    u = np.clip(((px - ax) * dx + (py - ay) * dy) / L2, 0, 1) if L2 > 0 else np.zeros_like(px)
    return np.hypot(px - (ax + u * dx), py - (ay + u * dy))


def coupled(M, agg):
    by_layer = {}
    for t in M['tracks']:
        by_layer.setdefault(t['layer'], []).append(t)
    out = {}
    for lay, ts in by_layer.items():
        A = [t for t in ts if t['net'] == agg]
        if not A:
            continue
        ax0 = min(min(t['x1'], t['x2']) for t in A) - 0.5
        ax1 = max(max(t['x1'], t['x2']) for t in A) + 0.5
        ay0 = min(min(t['y1'], t['y2']) for t in A) - 0.5
        ay1 = max(max(t['y1'], t['y2']) for t in A) + 0.5
        for v in ts:
            if v['net'] == agg or not SENS.match(v['net']):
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
            for G in GAPS:
                frac = float(np.mean(g <= G))
                if frac > 0:
                    k = (v['net'], lay, G)
                    out[k] = out.get(k, 0.0) + frac * L
    return out


res = []
for agg in AGG:
    b, n = coupled(BASE, agg), coupled(NOW, agg)
    for k in sorted(set(b) | set(n)):
        lb, ln = b.get(k, 0.0), n.get(k, 0.0)
        if abs(ln - lb) > 0.02:
            res.append(dict(aggressor=agg, victim=k[0], layer=k[1], gap=k[2], base_mm=round(lb, 3), now_mm=round(ln, 3)))
json.dump(res, open(os.path.join(HERE, 'coupling.json'), 'w'), indent=1)
for r in res:
    if r['gap'] == 0.20 and not (r['victim'].startswith('D') or r['victim'].startswith('SDRAM-')):
        print('%-10s -> %-12s %-12s gap<=%.2f  base %.3f  now %.3f mm' % (
            r['aggressor'], r['victim'], r['layer'], r['gap'], r['base_mm'], r['now_mm']))
print('--- DQ-to-DQ (gap <= 0.15, |change| > 0.02 mm)')
for r in res:
    if r['gap'] == 0.15 and (r['victim'].startswith('D') or r['victim'].startswith('SDRAM-')):
        print('%-10s -> %-12s %-12s base %.3f  now %.3f mm' % (r['aggressor'], r['victim'], r['layer'], r['base_mm'],
                                                            r['now_mm']))
