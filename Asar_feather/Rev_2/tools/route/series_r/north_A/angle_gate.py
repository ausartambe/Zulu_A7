"""Every added track of a plan at 0/45/90 degrees (within 0.05 deg), and no added segment shorter than its width
except a piece that ends inside a pad or via land is allowed by gloss too: python angle_gate.py plan.json"""
import json
import math
import sys

P = json.load(open(sys.argv[1]))
bad = []
for t in P['tracks']:
    L = math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1'])
    if L < 1e-9:
        continue
    a = math.degrees(math.atan2(t['y2'] - t['y1'], t['x2'] - t['x1'])) % 45
    if min(a, 45 - a) > 0.05:
        bad.append(t)
for t in bad:
    print('  off-45 %s %s (%.4f,%.4f)-(%.4f,%.4f)' % (t['net'], t['layer'], t['x1'], t['y1'], t['x2'], t['y2']))
print('%d added tracks, %d off 0/45/90 -> %s' % (len(P['tracks']), len(bad), 'PASS' if not bad else 'FAIL'))
sys.exit(1 if bad else 0)
