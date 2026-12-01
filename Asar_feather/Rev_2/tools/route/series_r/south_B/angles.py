import json, math, sys
P = json.load(open(sys.argv[1]))
bad = []
for t in P['tracks']:
    L = math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1'])
    a = math.degrees(math.atan2(t['y2'] - t['y1'], t['x2'] - t['x1'])) % 45
    if L > 1e-6 and min(a, 45 - a) > 0.05:
        bad.append((t['net'], t['layer'], round(L, 3), round(math.degrees(math.atan2(t['y2'] - t['y1'], t['x2'] - t['x1'])), 1)))
from collections import Counter
print('%d of %d new tracks off 0/45/90 deg; by net %s' % (len(bad), len(P['tracks']), dict(Counter(b[0] for b in bad))))
print('longest off-angle:', sorted(bad, key=lambda b: -b[2])[:8])
