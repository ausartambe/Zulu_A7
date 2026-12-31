"""min gap of trial segments to other-net copper (after the cfg rip, with the cfg's manual copper minus the trial net's
segments on that layer).  python -B gapcheck.py <cfg.json> <routes.json> <net> <layer> x1,y1 x2,y2 [x3,y3 ...]"""
import json, math, sys
sys.dont_write_bytecode = True
args = sys.argv[1:]
sys.argv = ['simplify_B.py', args[0], args[1], 'NUL']
src = open(__file__.replace('gapcheck.py', 'simplify_B.py')).read().split('new_tracks = []')[0]
exec(src)
net, layer = args[2], args[3]
pts = [tuple(map(float, a.split(','))) for a in args[4:]]
G = obstacles(net, layer, [t for t in R['tracks'] if t['net'] != net])
for a, b in zip(pts, pts[1:]):
    s = {'net': net, 'layer': layer, 'w': 0.0762, 'x1': a[0], 'y1': a[1], 'x2': b[0], 'y2': b[1]}
    best = (9, None)
    for v in G.values():
        for k, o in v:
            g = J.gap('t', s, k, o)
            if g < best[0]:
                best = (g, J.desc(k, o) if hasattr(J, 'desc') else (k, o.get('net')))
    print('%s-%s  min %.4f  %s' % (a, b, best[0], best[1]))
