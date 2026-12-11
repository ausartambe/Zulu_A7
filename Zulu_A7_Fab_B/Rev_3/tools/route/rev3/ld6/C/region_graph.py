"""region_graph.py -- planner C scratch: graph of free routing regions joined by placeable vias (FT-RXTX-LED).
python -B region_graph.py x y rot [margin]"""
import json, math, sys, os
sys.dont_write_bytecode = True
T = 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Zulu_A7_Fab_B/Rev_3/tools'
sys.path.insert(0, T); sys.path.insert(0, T + '/route/rev3/ld6/harness'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import router as R
from scipy import ndimage
import numpy as np
from collections import defaultdict
from route_try import model_for
x, y, rot = map(float, sys.argv[1:4])
if len(sys.argv) > 4:
    R.MARGIN = float(sys.argv[4])
M = model_for((x, y, rot))
B = R.Board(M)
Rt = R.Router(B)
win = (int(15.0 / R.G), int(25.0 / R.G), int(22.0 / R.G), int(40.0 / R.G))
D = Rt.dist('FT-RXTX-LED', win)
lab = {}
for l in R.ROUTE:
    free = D[l] >= R.width('FT-RXTX-LED', l) / 2 + R.MARGIN
    lab[l] = ndimage.label(free, structure=np.ones((3, 3)))[0]
def reg(l, px, py):
    i, j = int(round(py / R.G)) - win[0], int(round(px / R.G)) - win[2]
    return int(lab[l][i, j])
src = ('L3-SIG', reg('L3-SIG', 31.75, 19.1))
# LD6-K pad region on Top
K = [p for p in M['pads'] if p['ref'] == 'LD6' and p['pad'] == 'K'][0]
dst = ('Top Layer', reg('Top Layer', K['x'], K['y']))
print('src', src, 'dst', dst, 'K', K['x'], K['y'])
edges = defaultdict(list)
step = 2   # every 0.05 mm
i0, i1, j0, j1 = win
for kind in ('buried', 'stack_top', 'stack_bot', 'through'):
    objs, occ, joins = R.VIAS[kind]
    land = max(o[2] for o in objs) / 2
    ok = np.ones(D['Top Layer'].shape, bool)
    for l in occ:
        ok &= D[l] >= land + R.MARGIN
    for (ii, jj) in np.argwhere(ok):
        if ii % step or jj % step:
            continue
        px, py = (jj + j0) * R.G, (ii + i0) * R.G
        if not Rt.via_ok('FT-RXTX-LED', kind, px, py, D, win):
            continue
        rs = tuple((l, int(lab[l][ii, jj])) for l in joins)
        if any(r[1] == 0 for r in rs):
            continue
        for a in rs:
            for b in rs:
                if a != b:
                    edges[(a, b, kind)].append((round(px, 3), round(py, 3)))
# BFS by via objects
import heapq
nobj = {'buried': 1, 'stack_top': 2, 'stack_bot': 2, 'through': 1}
adj = defaultdict(list)
for (a, b, kind), pts in edges.items():
    adj[a].append((b, kind, pts))
dist = {src: (0, 0, [])}
pq = [(0, 0, src, [])]
seen = set()
res = []
while pq:
    n, nt, u, path = heapq.heappop(pq)
    if u in seen:
        continue
    seen.add(u)
    if u == dst:
        print('min via objects %d (through %d): %s' % (n, nt, path))
        break
    for v, kind, pts in adj[u]:
        if v in seen:
            continue
        heapq.heappush(pq, (n + nobj[kind], nt + (kind == 'through'), v, path + [(kind, u, v, len(pts), pts[0], pts[-1])]))
# also: dst reachable with stack_top in the K pad region?
print('regions touching src by via:')
for v, kind, pts in adj[src]:
    print('   ', kind, v, len(pts), pts[0], pts[-1])
print('regions touching dst by via:')
for v, kind, pts in adj[dst]:
    print('   ', kind, v, len(pts), pts[0], pts[-1])
