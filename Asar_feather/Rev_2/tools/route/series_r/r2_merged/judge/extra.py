"""python extra.py A|B : via end-layer connectivity, collateral net stats, sensitive-net proximity, U3 body gap exact"""
import json, sys, math
from collections import defaultdict
sys.path.insert(0, 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Asar_feather/Rev_2/tools')
import route_conn as C
S = 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Asar_feather/Rev_2/tools/route/series_r/'
c = sys.argv[1]
placed = sys.argv[2] if len(sys.argv) > 2 else 'placed_%s.json' % c
plan = sys.argv[3] if len(sys.argv) > 3 else S + 'r2_south_%s/plan.json' % c
M = json.load(open(placed)); P = json.load(open(plan)); B = json.load(open(S + 'model_base.json'))
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']


def span(v): return v['span'] if 'span' in v else STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]


bad = []
for v in P['vias']:
    sp = span(v)
    for L in (sp[0], sp[-1]):
        if L in ('L2-GND', 'L5-VCC3V3') and v['net'] not in ('GND', 'VCC3V3'):
            # must meet another via on that layer
            ok = any(u is not v and u['net'] == v['net'] and L in u['span'] and abs(u['x'] - v['x']) < 1e-6 and abs(u['y'] - v['y']) < 1e-6
                     and u['span'] != sp for u in M['vias'])
        else:
            ok = any(t['net'] == v['net'] and t['layer'] == L and min(math.hypot(t['x1'] - v['x'], t['y1'] - v['y']), math.hypot(t['x2'] - v['x'], t['y2'] - v['y'])) < 1e-3 for t in M['tracks']) \
                or any(p['net'] == v['net'] and L in p['layers'] and C.pad_point(p, v['x'], v['y']) <= 0 for p in M['pads']) \
                or any(u['net'] == v['net'] and L in u['span'] and u['span'] != sp and abs(u['x'] - v['x']) < 1e-6 and abs(u['y'] - v['y']) < 1e-6 for u in M['vias'])
        if not ok: bad.append((v['net'], v['x'], v['y'], sp[0], sp[-1], 'end layer', L))
print('via end layers not connected:', bad)
# collateral stats
nets = sorted({t['net'] for t in P['tracks']} | {t['net'] for t in P['remove']} | {v['net'] for v in P['vias']})


def stat(Mx, n):
    L = sum(math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) for t in Mx['tracks'] if t['net'] == n)
    V = sum(1 for v in Mx['vias'] if v['net'] == n)
    lay = sorted({t['layer'][:3] for t in Mx['tracks'] if t['net'] == n})
    return '%.2f mm/%d vias %s' % (L, V, ','.join(lay))


for n in nets:
    print('  %-10s base %-28s now %s' % (n, stat(B, n), stat(M, n)))
# sensitive proximity of plan copper
SENS = lambda n: n.startswith(('CHAN', 'NODE_P', 'ANALOG-IO', 'FPGA-T')) or n.startswith('AIN')
newt = P['tracks']; newv = [dict(v, span=span(v)) for v in P['vias']]
rows = []
sens_pads = [p for p in M['pads'] if SENS(p['net'])] + [p for p in M['pads'] if p['ref'] == 'U1' and p['pad'] == 'J2']
for t in newt:
    for u in M['tracks']:
        if SENS(u['net']) and u['layer'] == t['layer']:
            d = C.seg_seg((t['x1'], t['y1'], t['x2'], t['y2']), (u['x1'], u['y1'], u['x2'], u['y2'])) - (t['w'] + u['w']) / 2
            if d < 0.2: rows.append((round(d, 4), t['net'], u['net'], t['layer'][:3]))
    for p in sens_pads:
        if t['layer'] in p['layers']:
            d = C.pad_seg(p, (t['x1'], t['y1'], t['x2'], t['y2'])) - t['w'] / 2
            if d < 0.2: rows.append((round(d, 4), t['net'], 'pad %s-%s %s' % (p['ref'], p['pad'], p['net']), t['layer'][:3]))
for v in newv:
    for u in M['tracks']:
        if SENS(u['net']) and u['layer'] in v['span']:
            d = C.seg_dist(u['x1'], u['y1'], u['x2'], u['y2'], v['x'], v['y']) - (u['w'] + v['size']) / 2
            if d < 0.2: rows.append((round(d, 4), 'via ' + v['net'], u['net'], u['layer'][:3]))
best = {}
for r in sorted(rows):
    best.setdefault((r[1], r[2]), r)
print('plan copper within 0.2 mm of XADC/JTAG copper:')
for r in sorted(best.values()): print('  ', r)
