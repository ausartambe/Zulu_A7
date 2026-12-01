"""Body gate of the job: each new R0201 as a 0.66 x 0.36 box (0.60 x 0.30 + tolerance) must be >= 0.26 from every
other Top body (tools/body_check.py bodies; U1 / U3 included, so never under them).
    python body26.py model_placed.json comps_sb.json REF ..."""
import json, math, os, sys
TOOLS = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
sys.path.insert(0, TOOLS)
import body_check
M = json.load(open(sys.argv[1])); D = json.load(open(sys.argv[2])); refs = sys.argv[3:]
top = body_check.build(M, D)['Top']
rows = []
for r in refs:
    ps = [p for p in M['pads'] if p['ref'] == r]
    cx, cy = sum(p['x'] for p in ps) / 2, sum(p['y'] for p in ps) / 2
    hz = abs(ps[0]['x'] - ps[1]['x']) > abs(ps[0]['y'] - ps[1]['y'])
    w, h = (0.66, 0.36) if hz else (0.36, 0.66)
    b = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
    g, o = min((body_check.gap(b, x), k) for k, v in top.items() if k != r for x in v['body'])
    rows.append((round(g, 4), r, o))
for x in sorted(rows): print('  %.4f %s nearest body %s' % x)
bad = [x for x in rows if x[0] < 0.26]
print('body26: %s' % ('FAIL %d' % len(bad) if bad else 'PASS (min %.4f)' % min(rows)[0]))
sys.exit(1 if bad else 0)
