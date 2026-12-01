"""(r3_final copy of r3_north_C/bodies.py; comps_final.json = all 16 R0201 + R83)
Body gate: each new R0201 as a 0.66 x 0.36 box, the moved R83 (R0402) as its maximum-tolerance 1.05 x 0.55 box, must be
>= 0.26 from every other Top body (tools/body_check.py bodies with comps_final.json; U1/U3 included), and no new / moved pad
may lie under the U1 / U3 body (nominal or maximum outline).
    python bodies.py model_placed.json REF [REF ...]"""
from common import *
import body_check
M = load(sys.argv[1]); D = load(os.path.join(HERE, 'comps_final.json')); refs = sys.argv[2:]
top = body_check.build(M, D)['Top']


def bgap(a, b):
    dx = max(a[0] - b[2], b[0] - a[2]); dy = max(a[1] - b[3], b[1] - a[3])
    return max(dx, dy) if dx < 0 and dy < 0 else math.hypot(max(dx, 0), max(dy, 0))


rows = []; under = []
for r in refs:
    ps = [p for p in M['pads'] if p['ref'] == r]
    cx, cy = sum(p['x'] for p in ps) / 2, sum(p['y'] for p in ps) / 2
    hz = abs(ps[0]['x'] - ps[1]['x']) > abs(ps[0]['y'] - ps[1]['y'])
    L, Wd = (1.05, 0.55) if r == 'R83' else (0.66, 0.36)
    w, h = (L, Wd) if hz else (Wd, L)
    b = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
    g, o = min((bgap(b, x), k) for k, v in top.items() if k != r for x in v['body'])
    rows.append((round(g, 4), r, o, '%.2f x %.2f' % (w, h)))
    for p in ps:
        pb = (p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2)
        for big in ('U1', 'U3'):
            for x in top[big]['body'] + top[big]['bodyt']:
                if bgap(pb, x) < 0: under.append((r, p['pad'], big))
for x in sorted(rows): print('  %.4f %-5s nearest body %-6s (box %s)' % x)
print('  pads under U1/U3 bodies: %d %s' % (len(under), under))
bad = [x for x in rows if x[0] < 0.26]
print('bodies: %s' % ('FAIL %d' % (len(bad) + len(under)) if bad or under else 'PASS (min %.4f)' % min(rows)[0]))
sys.exit(1 if bad or under else 0)
