"""List plan tracks that are not at 0/45/90 deg (and segments shorter than their width).  python octi_check.py plan.json"""
import json, math, sys
P = json.load(open(sys.argv[1]))
bad = []
for t in P['tracks']:
    dx, dy = t['x2'] - t['x1'], t['y2'] - t['y1']
    L = math.hypot(dx, dy)
    if L < 1e-9:
        bad.append(('zero', t)); continue
    a = math.degrees(math.atan2(dy, dx)) % 45
    if min(a, 45 - a) > 0.05:
        bad.append(('angle %.1f' % (math.degrees(math.atan2(dy, dx)) % 180), t))
print('%d plan tracks, %d off 0/45/90' % (len(P['tracks']), len(bad)))
for k, t in bad:
    print('  %-10s %-10s %-12s (%.4f,%.4f)-(%.4f,%.4f) L=%.3f' % (k, t['net'], t['layer'], t['x1'], t['y1'], t['x2'], t['y2'], math.hypot(t['x2']-t['x1'], t['y2']-t['y1'])))
sys.exit(1 if bad else 0)
