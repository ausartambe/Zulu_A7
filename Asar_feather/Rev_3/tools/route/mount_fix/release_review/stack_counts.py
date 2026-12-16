"""Independent review: Q3 stack counts (a)-(d) from a route_model json."""
import json, sys
from collections import defaultdict, Counter
m = json.load(open(sys.argv[1]))
S = {('Top Layer', 'L2-GND'): 'T2', ('L2-GND', 'L3-SIG'): '23', ('L3-SIG', 'L4-SIG'): '34', ('L4-SIG', 'L5-VCC3V3'): '45', ('L5-VCC3V3', 'Bottom Layer'): '5B'}
site = defaultdict(dict)
for v in m['vias']:
    k = (v['span'][0], v['span'][-1])
    if k in S:
        site[(round(v['x'], 4), round(v['y'], 4))][S[k]] = v['hole']
c = Counter()
for s in site.values():
    if 'T2' in s and '23' in s: c['a T2 on 23'] += 1; c['a hole %s/%s' % (s['T2'], s['23'])] += 1
    if '23' in s and '34' in s: c['b 23 on 34'] += 1; c['b 23 laser %s' % s['23']] += 1
    if '45' in s and '34' in s: c['b 45 on 34'] += 1; c['b 45 laser %s' % s['45']] += 1
    if '23' in s and '34' in s and '45' in s:
        c['c L2-L5'] += 1
        if 'T2' in s: c['c with T2'] += 1
        if 'T2' in s and '5B' in s: c['d full'] += 1
    if '45' in s and '5B' in s: c['e 45 on 5B'] += 1; c['e hole %s/%s' % (s['45'], s['5B'])] += 1
for k in sorted(c): print(k, c[k])
