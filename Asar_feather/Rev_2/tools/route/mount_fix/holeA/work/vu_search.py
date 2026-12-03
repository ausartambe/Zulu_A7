"""Search a spot for the moved VU through via (and its legs) by margin; uses chk.py geometry. Read-only."""
import sys, json, math, os
sys.dont_write_bytecode = True
import chk as K
M = json.load(open('../model_parts.json'))
# the model with the plan applied EXCEPT the VU via / VU legs
PL = json.load(open('../plan.json'))
rm = PL['remove']; rmv = PL['remove_vias']
M['tracks'] = [t for t in M['tracks'] if t not in rm] + [t for t in PL['tracks'] if t['net'] != 'VU']
M['vias'] = [v for v in M['vias'] if v not in rmv] + [dict(net=v['net'], x=v['x'], y=v['y'], size=v['size'], hole=v['hole'],
             span=K.STACK[K.STACK.index(v['from']):K.STACK.index(v['to']) + 1]) for v in PL['vias'] if v['net'] != 'VU']
O = K.objs(M, (6, 3, 10, 7))
tp = [p for p in K.outer_pads(M, 'Top Layer') + K.outer_pads(M, 'Bottom Layer')]
res = []
for i in range(0, 41):
    for j in range(0, 33):
        x = 7.55 + i * 0.025; y = 4.70 + j * 0.025
        news = [(('pt', x, y, 0.175), K.STACK, 'via'),
                (('seg', 7.65, 4.825, x, y, 0.2), ['Bottom Layer'], 'bot'),
                (('seg', 7.49, 4.15, x, y, 0.125), ['L3-SIG', 'L5-VCC3V3'], 'leg')]
        m = 9; why = ''
        for s, ls, nm in news:
            for k, o, so in O:
                if K.is_npth(o) or o['net'] in ('VU', ''): continue
                L = set(K.layers_of(k, o)) & set(ls)
                if not L: continue
                g = K.dist(s, so) - 0.0762
                if g < m: m, why = g, '%s vs %s' % (nm, K.desc(k, o))
        # via land / hole vs other-net openings, outer layers
        for p in tp:
            if p['net'] == 'VU': continue
            g1 = K.dist(('pt', x, y, 0.175), K.opening(p)) - 0.10
            g2 = K.dist(('pt', x, y, 0.10), K.opening(p)) - 0.10
            g = min(g1, g2)
            if g < m: m, why = g, 'land/hole vs opening %s-%s' % (p['ref'], p['pad'])
        for v in M['vias']:
            if not (K.dielectrics(v['span']) & set(range(5))): continue
            g = math.hypot(v['x'] - x, v['y'] - y) - v['hole'] / 2 - 0.1 - 0.24
            if g < m: m, why = g, 'hole %s' % K.desc('v', v)
        res.append((round(m, 4), round(x, 3), round(y, 3), why))
res.sort(reverse=True)
for r in res[:15]: print(r)
print([r for r in res if (r[1], r[2]) in ((7.8, 5.05), (7.85, 5.1), (7.825, 5.075))])
