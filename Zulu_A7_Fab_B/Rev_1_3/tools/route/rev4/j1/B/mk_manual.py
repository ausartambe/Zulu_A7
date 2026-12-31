"""write a manual-route file from a compact polyline description.  python -B mk_manual.py <in.py-dict json> <out.json>
in: {"tracks": [[net, layer, w, [[x,y],[x,y],...]], ...], "vias": [[net, x, y, kind], ...]}
kinds: th (0.35/0.20 Top-Bot), L5B, L4L5, L3L4 (0.27), L2L3, TL2"""
import json, sys
KIND = {'th': (0.35, 0.20, 'Top Layer', 'Bottom Layer'), 'L5B': (0.30, 0.15, 'L5-VCC3V3', 'Bottom Layer'),
        'L4L5': (0.30, 0.15, 'L4-SIG', 'L5-VCC3V3'), 'L3L4': (0.27, 0.15, 'L3-SIG', 'L4-SIG'),
        'L2L3': (0.30, 0.15, 'L2-GND', 'L3-SIG'), 'TL2': (0.30, 0.15, 'Top Layer', 'L2-GND')}
LAY = {'T': 'Top Layer', 'L3': 'L3-SIG', 'L4': 'L4-SIG', 'B': 'Bottom Layer'}
D = json.load(open(sys.argv[1]))
out = {'tracks': [], 'vias': []}
for net, lay, w, pts in D['tracks']:
    for a, b in zip(pts, pts[1:]):
        out['tracks'].append({'net': net, 'layer': LAY.get(lay, lay), 'w': w, 'x1': round(a[0], 4), 'y1': round(a[1], 4),
                              'x2': round(b[0], 4), 'y2': round(b[1], 4)})
for net, x, y, kind in D['vias']:
    s, h, f, t = KIND[kind]
    out['vias'].append({'net': net, 'x': round(x, 4), 'y': round(y, 4), 'size': s, 'hole': h, 'from': f, 'to': t})
json.dump(out, open(sys.argv[2], 'w', newline='\n'), indent=0)
print('%d tracks %d vias -> %s' % (len(out['tracks']), len(out['vias']), sys.argv[2]))
