"""2026-11-27 post-apply patch of two re-routed nets (fab_facts findings):
 - LED0_B: through via (21.75,10.025) sat 0.015 mm from LD0-2 inside its mask opening -> moved to (21.80,10.10),
   pad exit rebuilt as one 45 deg + one vertical; the orphan in-pad Top-L2 microvia at (21.70,9.60) removed.
 - N$LD0R: L4-L5/L5-Bottom stack (26.175,12.40) projected 0.009 mm onto GND Top-L2 (26.075,12.30) -> moved 0.125 mm east
   to (26.30,12.40), 0.246 mm from the GND hole (the 45 deg slide hit A4 on L4; a grid search with route_check found this spot),
   with a short L4 flat and a short Bottom vertical.
    python tools/route/gloss/patch_led0.py <in_model> <out_model>"""
import json, sys
M = json.load(open(sys.argv[1]))
def near(a, b): return abs(a[0] - b[0]) < 1e-3 and abs(a[1] - b[1]) < 1e-3
def ends(t): return (t['x1'], t['y1']), (t['x2'], t['y2'])
def drop_t(net, layer, a, b):
    k = [t for t in M['tracks'] if t['net'] == net and t['layer'] == layer and
         ((near(ends(t)[0], a) and near(ends(t)[1], b)) or (near(ends(t)[0], b) and near(ends(t)[1], a)))]
    assert len(k) == 1, (net, layer, a, b, len(k)); M['tracks'].remove(k[0]); return k[0]
def add_t(tmpl, a, b): M['tracks'].append(dict(tmpl, x1=a[0], y1=a[1], x2=b[0], y2=b[1]))
def vias_at(net, xy): return [v for v in M['vias'] if v['net'] == net and near((v['x'], v['y']), xy)]
# LED0_B
t = drop_t('LED0_B', 'Top Layer', (21.725, 9.775), (21.725, 9.8))
drop_t('LED0_B', 'Top Layer', (21.725, 9.8), (21.75, 9.825))
drop_t('LED0_B', 'Top Layer', (21.75, 9.825), (21.75, 10.025))
b = drop_t('LED0_B', 'Bottom Layer', (21.75, 10.025), (21.8, 10.075))
drop_t('LED0_B', 'Bottom Layer', (21.8, 10.075), (21.8, 13.8))
add_t(t, (21.725, 9.775), (21.8, 9.85)); add_t(t, (21.8, 9.85), (21.8, 10.1)); add_t(b, (21.8, 10.1), (21.8, 13.8))
v = vias_at('LED0_B', (21.75, 10.025)); assert len(v) == 1; v[0]['x'], v[0]['y'] = 21.8, 10.1
v = vias_at('LED0_B', (21.7, 9.6)); assert len(v) == 1 and v[0]['span'] == ['Top Layer', 'L2-GND']; M['vias'].remove(v[0])
# N$LD0R
l4 = drop_t('N$LD0R', 'L4-SIG', (24.625, 10.85), (26.175, 12.4))
bt = drop_t('N$LD0R', 'Bottom Layer', (26.175, 12.4), (27.95, 14.175))
add_t(l4, (24.625, 10.85), (26.175, 12.4)); add_t(l4, (26.175, 12.4), (26.3, 12.4))
add_t(bt, (26.3, 12.4), (27.95, 14.05)); add_t(bt, (27.95, 14.05), (27.95, 14.175))
v = vias_at('N$LD0R', (26.175, 12.4)); assert len(v) == 2
for w in v: w['x'], w['y'] = 26.3, 12.4
json.dump(M, open(sys.argv[2], 'w'))
print('patched')
