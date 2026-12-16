"""Independent review: plan-view census of drills in different laminations (spans share no copper layer), and the
stacked-site histogram, from a route_model json."""
import json, math, sys
from collections import Counter, defaultdict
m = json.load(open(sys.argv[1]))
V = m['vias']
pairs = []
for i in range(len(V)):
    a = V[i]; sa = set(a['span'])
    for j in range(i + 1, len(V)):
        b = V[j]
        if abs(a['x'] - b['x']) > 0.6 or abs(a['y'] - b['y']) > 0.6:
            continue
        if sa & set(b['span']):
            continue
        d = math.hypot(a['x'] - b['x'], a['y'] - b['y'])
        if d < 1e-6:
            continue   # coincident = a stack, counted separately
        e = d - (a['hole'] + b['hole']) / 2
        if e < 0.24 - 1e-9:
            pairs.append((round(e, 4), a, b))
pairs.sort(key=lambda p: p[0])
print('offset pairs < 0.24 edge-edge:', len(pairs), 'overlapping (<0):', sum(1 for p in pairs if p[0] < 0))
e, a, b = pairs[0]
print('worst', e, a['net'], a['span'][0], a['span'][-1], a['hole'], (a['x'], a['y']), '|', b['net'], b['span'][0], b['span'][-1], b['hole'], (b['x'], b['y']))
for x, y in ((4.85, 15.95), (37.75, 3.95)):
    for e, a, b in pairs:
        if (abs(a['x'] - x) < 1e-3 and abs(a['y'] - y) < 1e-3) or (abs(b['x'] - x) < 1e-3 and abs(b['y'] - y) < 1e-3):
            print('site', (x, y), e, a['net'], a['span'][0] + '-' + a['span'][-1], a['hole'], (a['x'], a['y']), '|', b['net'], b['span'][0] + '-' + b['span'][-1], b['hole'], (b['x'], b['y']))
# stacked sites (coincident XY, blind/buried only)
sites = defaultdict(list)
for v in V:
    if v['span'][0] == 'Top Layer' and v['span'][-1] == 'Bottom Layer':
        continue
    sites[(round(v['x'], 4), round(v['y'], 4))].append(v)
print('hdi sites', len(sites), 'hist', sorted(Counter(len(s) for s in sites.values()).items()))
thr = {(round(v['x'], 4), round(v['y'], 4)) for v in V if v['span'][0] == 'Top Layer' and v['span'][-1] == 'Bottom Layer'}
print('hdi sites on a through via', len(set(sites) & thr))
