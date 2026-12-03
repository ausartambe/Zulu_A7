"""Independent review: copper delta pre-mount-fix (9909beed) -> saved (d341acbe) from the two route models,
grouped by nearest hole; via spans summarised; through-via moves listed."""
import json, sys, math
from collections import Counter
a = json.load(open(sys.argv[1])); b = json.load(open(sys.argv[2]))
HOLES = {'A': (2.54, 2.54), 'B': (2.54, 20.32), 'C': (48.26, 2.54), 'D': (48.26, 20.32)}
def near(x, y):
    return min(HOLES, key=lambda h: math.hypot(HOLES[h][0] - x, HOLES[h][1] - y))
def key(o): return json.dumps(o, sort_keys=True)
for kind in ('tracks', 'vias'):
    A = Counter(key(o) for o in a[kind]); B = Counter(key(o) for o in b[kind])
    rem = list((A - B).elements()); add = list((B - A).elements())
    print(kind, 'removed', len(rem), 'added', len(add))
    for lab, L in (('removed', rem), ('added', add)):
        c = Counter()
        for s in L:
            o = json.loads(s)
            x, y = (o['x'], o['y']) if kind == 'vias' else (o['x1'], o['y1'])
            c[near(x, y)] += 1
        print('   ', lab, dict(sorted(c.items())))
    if kind == 'vias':
        def cls(o):
            sp = (o['span'][0], o['span'][-1])
            return 'through' if sp == ('Top Layer', 'Bottom Layer') else ('buried' if sp == ('L3-SIG', 'L4-SIG') else 'laser')
        for lab, L in (('removed', rem), ('added', add)):
            c = Counter((near(json.loads(s)['x'], json.loads(s)['y']), cls(json.loads(s))) for s in L)
            print('   ', lab, 'by class', dict(sorted(c.items())))
        for lab, L in (('removed', rem), ('added', add)):
            print('   through', lab, sorted((json.loads(s)['net'], json.loads(s)['x'], json.loads(s)['y']) for s in L if cls(json.loads(s)) == 'through'))
        for xy in ((2.58, 5.85), (1.875, 5.10)):
            for lab, M in (('pre', a), ('saved', b)):
                col = [(v['net'], v['span'][0] + '-' + v['span'][-1]) for v in M['vias'] if abs(v['x'] - xy[0]) < 1e-3 and abs(v['y'] - xy[1]) < 1e-3]
                print('   column', xy, lab, col)
        # nearest changed copper to the board edge
        best = (9, None)
        for s in add:
            o = json.loads(s)
            r = o['size'] / 2
            d = min(o['x'] - r, 50.8 - o['x'] - r, o['y'] - r, 22.86 - o['y'] - r)
            if d < best[0]: best = (round(d, 4), (o['net'], o['x'], o['y'], o['span'][0], o['span'][-1]))
        print('   nearest added via land to an edge', best)
