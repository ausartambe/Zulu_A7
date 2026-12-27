"""Independent re-count of Rev 4 GND<->VCC3V3 reference changes (claim 5), from rev4_model.json.

Rev 4 stack: Top (ref L2 GND), L2 GND, L3-SIG (ref L2 at 0.071), L4-SIG (ref L5 at 0.071), L5 VCC3V3, Bottom (ref L5).
A site = one (net, x, y) via location (stacked chain). Two counts:
  span   : the via chain touches a GND-ref layer AND a VCC-ref layer (what measure.py counts)
  used   : the signal actually has copper (track end or SMD pad) on both groups at that site
Also counts sites where a Top<->Bottom change would happen if all inner routing went outward (A4 proxy).
"""
import json, math, collections, os
HERE = os.path.dirname(os.path.abspath(__file__))
M = json.load(open(os.path.join(HERE, '..', '..', 'rev4_model.json')))
P, T, V = M['pads'], M['tracks'], M['vias']
G = {'Top Layer', 'L3-SIG'}; W = {'L4-SIG', 'Bottom Layer'}
PWR = {'GND', 'VCC3V3', 'VCC1V0', 'VCC1V8', 'VU', 'VBATT', 'USB5V0', 'VCCADC', '', None}

# SDRAM nets: U3 signal nets + the other side of any 2-pin R touching one
sd = {p['net'] for p in P if p['ref'] == 'U3' and p['net'] not in PWR}
byref = collections.defaultdict(list)
for p in P: byref[p['ref']].append(p)
for ref, ps in byref.items():
    if ref.startswith('R') and len(ps) == 2:
        n = {q['net'] for q in ps}
        if n & sd: sd |= (n - PWR)
print('SDRAM nets:', len(sd))

sites = collections.defaultdict(lambda: {'span': set(), 'r': 0.0})
for v in V:
    if v['net'] in PWR: continue
    k = (v['net'], round(v['x'], 3), round(v['y'], 3))
    sites[k]['span'] |= set(v['span']); sites[k]['r'] = max(sites[k]['r'], v['size'] / 2)

ends = collections.defaultdict(list)   # (net, layer) -> list of points
for t in T:
    ends[(t['net'], t['layer'])] += [(t['x1'], t['y1']), (t['x2'], t['y2'])]
padat = collections.defaultdict(list)
for p in P:
    for l in p['layers']:
        padat[(p['net'], l)].append(p)


def used_layers(net, x, y, r):
    u = set()
    for l in ('Top Layer', 'L3-SIG', 'L4-SIG', 'Bottom Layer'):
        if any(math.hypot(a - x, b - y) <= r + 0.02 for a, b in ends[(net, l)]):
            u.add(l)
        elif any(abs(p['x'] - x) <= p['w'] / 2 + 0.01 and abs(p['y'] - y) <= p['h'] / 2 + 0.01 for p in padat[(net, l)]):
            u.add(l)
    return u

cnt = collections.Counter()
far_list = []
for (net, x, y), s in sites.items():
    span = s['span']; u = used_layers(net, x, y, s['r'])
    is_sd = net in sd
    if (span & G) and (span & W):
        cnt['span_all'] += 1; cnt['span_sd'] += is_sd
    if (u & G) and (u & W):
        cnt['used_all'] += 1; cnt['used_sd'] += is_sd
    cnt['sites_all'] += 1; cnt['sites_sd'] += is_sd
    # A4 proxy: any layer change of a signal where outer layers are both used (Top<->Bottom) or any inner use
    if is_sd and len(u) >= 2: cnt['sd_multi_layer_sites'] += 1
print(dict(cnt))

# SDRAM nets that in Rev 4 run on both reference groups (have track copper in G and in W)
both = 0
for n in sd:
    ls = {t['layer'] for t in T if t['net'] == n}
    if ls & G and ls & W: both += 1
print('SDRAM nets with copper on both reference groups:', both, 'of', len(sd))
