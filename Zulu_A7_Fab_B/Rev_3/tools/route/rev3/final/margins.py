"""tightest clearance margins of NEW copper (gap - required) per plan; new Top copper under the X1 body"""
import json, math, sys
T = 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Zulu_A7_Fab_B/Rev_3/tools'
sys.path.insert(0, T); sys.path.insert(0, T + '/route/rev2/judge')
import judge as J, router as R
R.SDRAM |= {'SDRAM-D%d' % i for i in range(16)}
tag = sys.argv[1]
Res = json.load(open(sys.argv[3] + '/judge/result.json'))
P = json.load(open(sys.argv[2]))
for v in Res['vias']: v['span'] = J.span(v)
newt = {J.tkey(t) for t in P['tracks']}
newv = {J.vkey(dict(v, span=J.span(v))) for v in P['vias']}
rows = []
for layer in J.STACK:
    objs = [('p', p) for p in Res['pads'] if layer in J.pad_layers(p)] + \
           [('t', t) for t in Res['tracks'] if t['layer'] == layer] + [('v', v) for v in Res['vias'] if layer in v['span']]
    news = [(k, o) for k, o in objs if (k == 't' and J.tkey(o) in newt) or (k == 'v' and J.vkey(o) in newv)]
    for k, o in news:
        bx = J.bbox(k, o)
        for k2, o2 in objs:
            if o2 is o: continue
            if (o.get('net') or '') == (o2.get('net') or '') and o.get('net'): continue
            b2 = J.bbox(k2, o2)
            if b2[0] > bx[2] + 0.4 or b2[2] < bx[0] - 0.4 or b2[1] > bx[3] + 0.4 or b2[3] < bx[1] - 0.4: continue
            clr = max(R.clearance(o.get('net') or '', layer), R.clearance(o2.get('net') or '', layer))
            g = J.gap(k, o, k2, o2)
            if g - clr < 0.01:
                rows.append((round(g - clr, 4), round(g, 4), clr, layer, J.desc(k, o), k2 + ' ' + J.desc(k2, o2)))
rows = sorted(set(rows))
print('new-copper clearance margins < 0.010 mm: %d' % len(rows))
for r in rows[:40]: print(r)
# new Top copper of other nets inside the X1 body footprint
xs = [p for p in Res['pads'] if p['ref'] == 'X1']
x0, x1 = min(p['x'] - p['w'] / 2 for p in xs), max(p['x'] + p['w'] / 2 for p in xs)
y0 = min(p['y'] - p['h'] / 2 for p in xs)
under = [J.desc('t', t) for t in P['tracks'] if t['layer'] == 'Top Layer' and t['net'] not in ('USB5V0', 'USB_D_P', 'USB_D_N', 'GND')
         and max(t['x1'], t['x2']) > x0 and min(t['x1'], t['x2']) < x1 and max(t['y1'], t['y2']) > y0]
print('X1 pad extent x %.2f..%.2f y>=%.2f; new other-net Top tracks there: %d' % (x0, x1, y0, len(under)))
for u in under: print('  ', u)
