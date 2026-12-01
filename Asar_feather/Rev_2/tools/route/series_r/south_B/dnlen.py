import json, math, sys
P = json.load(open(sys.argv[1]))
nets = sys.argv[2].split(',')
for n in nets:
    ts = [t for t in P['tracks'] if t['net'] == n]; vs = [v for v in P['vias'] if v['net'] == n]
    L = sum(math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) for t in ts)
    pts = sorted(set((round(v['x'], 3), round(v['y'], 3)) for v in vs))
    print('%-9s %3d tracks %6.2f mm  %2d via objects at %d points %s' % (n, len(ts), L, len(vs), len(pts),
          {l: round(sum(math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) for t in ts if t['layer'] == l), 2) for l in sorted(set(t['layer'] for t in ts))}))
