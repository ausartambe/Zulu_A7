"""Which nets can reach their other island at all on the fixed copper (each net alone, nothing else routed)?
    python diag.py [model_route.json] [NET,...]"""
import json
import sys
import os
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import router_nb2 as R  # noqa: E402

R.CLEAR = 0.077
M = json.load(open(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'model_route.json')))
nets = sys.argv[2].split(',') if len(sys.argv) > 2 else ['D%d' % i for i in range(8)] + ['A3', 'BS1', 'SD-CMD', 'WE#']
B = R.Board(M)
Rt = R.Router(B, 800000)
isl = R.C.islands(M)
for n in nets:
    gs = isl[n]
    res = []
    for a in range(len(gs)):
        for b in range(a + 1, len(gs)):
            ok = None
            for mg in (2.5, 6.0, 15.0):
                win = R.window(B, [R.bbox(M, gs[a]), R.bbox(M, gs[b])], mg)
                r = Rt.route(n, R.island_mask(B, M, gs[a], win), R.island_mask(B, M, gs[b], win), win)
                if r:
                    ok = mg
                    break
            ba, bb = R.bbox(M, gs[a]), R.bbox(M, gs[b])
            res.append('%d-%d %s (%s | %s)' % (a, b, ('path @margin %.1f' % ok) if ok else 'NO PATH (%s)' % getattr(Rt, 'why', '?'),
                                               ','.join('%.2f' % v for v in ba), ','.join('%.2f' % v for v in bb)))
    print(n, len(gs), 'islands:', '; '.join(res), flush=True)
