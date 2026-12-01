"""negotiate path dump -> plan-like json (tracks/vias) for render.py
   python dump2plan.py runs/g4_paths.json out.json"""
import json, sys
sys.path.insert(0, '.')
D = json.load(open(sys.argv[1]))
VI = {'stack_top': [('Top Layer', 'L2-GND', 0.30), ('L2-GND', 'L3-SIG', 0.30)], 'buried': [('L3-SIG', 'L4-SIG', 0.27)],
      'stack_bot': [('L4-SIG', 'L5-VCC3V3', 0.30), ('L5-VCC3V3', 'Bottom Layer', 0.30)]}
T, V = [], []
for n, p in D['paths'].items():
    if not p:
        continue
    for a, b in zip(p, p[1:]):
        if b[3]:
            for f, t, s in VI.get(b[3], []):
                V.append(dict(net=n, x=b[1], y=b[2], size=s, hole=0.15, **{'from': f}, to=t))
        elif a[0] == b[0]:
            T.append(dict(net=n, layer=a[0], w=0.1 if a[0] != 'Top Layer' else 0.0762, x1=a[1], y1=a[2], x2=b[1], y2=b[2]))
json.dump({'tracks': T, 'vias': V, 'remove': []}, open(sys.argv[2], 'w'))
print('it', D['it'], 'over', D['over'])
