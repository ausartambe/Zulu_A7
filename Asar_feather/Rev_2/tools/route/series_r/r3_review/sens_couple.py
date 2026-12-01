"""Coupled length (copper gap <= 0.20 / 0.30 mm, same layer) between new DQ/C-A/SD-CMD copper and the sensitive nets
(XADC: CHAN*, AIN*, ANALOG-IO*, NODE_P*, VCCADC/GNDADC; JTAG: FPGA-T*), base vs final, sampled at 0.01 mm."""
import json, math, os, re
from collections import defaultdict
SR = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
B = json.load(open(os.path.join(SR, 'model_base.json'))); F = json.load(open(os.path.join(SR, 'r3_final', 'model_placed.json')))
SENS = re.compile(r'^(CHAN\d+|AIN\d+_[NP]|ANALOG-IO\d+|NODE_P\d+|VCCADC|GNDADC|FPGA-T(CK|MS|DI|DO))$')
AGG = re.compile(r'^(D\d+|SDRAM-D\d+|A\d+|BS\d|LDQM|RAS#|WE#|CAS#|SD-CMD)$')
def segpt(px, py, t):
    x1, y1, x2, y2 = t['x1'], t['y1'], t['x2'], t['y2']; dx, dy = x2 - x1, y2 - y1; L2 = dx*dx + dy*dy
    u = 0 if L2 < 1e-18 else max(0, min(1, ((px-x1)*dx + (py-y1)*dy)/L2))
    return math.hypot(px-(x1+u*dx), py-(y1+u*dy))
def victims(M, layer):
    out = []
    for t in M['tracks']:
        if t['layer'] == layer and SENS.match(t['net']): out.append(('t', t))
    for p in M['pads']:
        if layer in p['layers'] and SENS.match(p['net']): out.append(('p', p))
    for v in M['vias']:
        if layer in v['span'] and SENS.match(v['net']): out.append(('v', v))
    return out
def gapto(x, y, w, o):
    k, q = o
    if k == 't': return segpt(x, y, q) - q['w']/2 - w/2
    if k == 'v': return math.hypot(x-q['x'], y-q['y']) - q['size']/2 - w/2
    if q['shape'] == 'circle' or q['ref'] in ('U1', 'U3'): return math.hypot(x-q['x'], y-q['y']) - min(q['w'], q['h'])/2 - w/2
    return math.hypot(max(abs(x-q['x'])-q['w']/2, 0), max(abs(y-q['y'])-q['h']/2, 0)) - w/2
def coupling(M, lim):
    res = defaultdict(float); V = {l: victims(M, l) for l in ('Top Layer', 'L3-SIG', 'L4-SIG', 'Bottom Layer')}
    for t in M['tracks']:
        if not AGG.match(t['net']) or t['layer'] not in V: continue
        L = math.hypot(t['x2']-t['x1'], t['y2']-t['y1']); n = max(1, int(L / 0.01))
        cand = [o for o in V[t['layer']] if min(segpt(o[1]['x'] if o[0] != 't' else o[1]['x1'], o[1]['y'] if o[0] != 't' else o[1]['y1'], t), 9) < 3 or o[0] == 't']
        for k in range(n):
            x = t['x1'] + (t['x2']-t['x1'])*(k+0.5)/n; y = t['y1'] + (t['y2']-t['y1'])*(k+0.5)/n
            best = {}
            for o in cand:
                g = gapto(x, y, t['w'], o)
                if g <= lim:
                    best[o[1]['net']] = 1
            for vn in best: res[(t['net'], vn, t['layer'])] += L / n
    return res
for lim in (0.20,):
    b, f = coupling(B, lim), coupling(F, lim)
    keys = sorted(set(b) | set(f), key=lambda k: -(f.get(k, 0) - b.get(k, 0)))
    print('coupled length (mm) with copper gap <= %.2f mm, aggressor -> sensitive net: base -> final (changes > 0.05 mm)' % lim)
    for k in keys:
        if abs(f.get(k, 0) - b.get(k, 0)) > 0.05:
            print('  %-10s -> %-12s %-12s %6.2f -> %6.2f' % (k[0], k[1], k[2], b.get(k, 0), f.get(k, 0)))
    tb = defaultdict(float); tf = defaultdict(float)
    for k, v in b.items(): tb[k[1]] += v
    for k, v in f.items(): tf[k[1]] += v
    print('  per sensitive net totals base -> final:', {n: (round(tb[n], 2), round(tf[n], 2)) for n in sorted(set(tb) | set(tf)) if abs(tb[n]-tf[n]) > 0.05})
