"""planner C: route the four JTAG header branches with tools/router.py's own Board / Router (imported, not changed).
python -B route_jtag.py <route_model.json> <out.json> [nets] [x0,y0,x1,y1 window] [hw] [pops]
differences from router.py's CLI: board-edge band 0.40 (the gate's edge_new rule) instead of 0.30, a window chosen
here instead of the whole main-island bbox, and via_ok's hole-to-hole scan bucketed by 1 mm cells (same test)."""
import json, math, sys, time
from collections import defaultdict
sys.dont_write_bytecode = True
TOOLS = 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Zulu_A7_Fab_B/Rev_4/tools'
sys.path.insert(0, TOOLS)
import router as R
import route_conn as C

R.EDGE = 0.40
model, out = sys.argv[1], sys.argv[2]
nets = sys.argv[3].split(',') if len(sys.argv) > 3 else ['TCK', 'TMS', 'TDI', 'TDO']
box = tuple(map(float, sys.argv[4].split(','))) if len(sys.argv) > 4 else (0.0, 0.0, 36.0, 25.4)
hw = float(sys.argv[5]) if len(sys.argv) > 5 else 1.0
pops = int(sys.argv[6]) if len(sys.argv) > 6 else 3000000
vm = float(sys.argv[7]) if len(sys.argv) > 7 else 1.0
for k in R.VIA_COST:
    R.VIA_COST[k] *= vm
M = json.load(open(model))
t0 = time.time()
B = R.Board(M)
print('board %.1f s' % (time.time() - t0), flush=True)
Rt = R.Router(B, pops)
Rt.hw = hw
_cache = {}

def buckets(lst):
    k = (id(lst), len(lst))
    if _cache.get('k') != k:
        bk = defaultdict(list)
        for v in lst:
            bk[(int(v[0]), int(v[1]))].append(v)
        _cache['k'], _cache['b'] = k, bk
    return _cache['b']
HB = defaultdict(list)
for h in B.holes:
    HB[(int(h[0]), int(h[1]))].append(h)

def via_ok(self, net, kind, x, y, D, win, base=False):
    i0, _, j0, _ = win
    i, j = int(round(y / R.G)) - i0, int(round(x / R.G)) - j0
    objs, occ, _ = R.VIAS[kind]
    land = max(o[2] for o in objs) / 2
    for l in occ:
        a = D[l]
        if not (0 <= i < a.shape[0] and 0 <= j < a.shape[1]) or a[i, j] < land + R.MARGIN:
            return False
    hole = max(o[3] for o in objs) / 2
    bk = buckets(self.B.base_vias if base else self.B.vias)
    cx, cy = int(x), int(y)
    for gx in (cx - 1, cx, cx + 1):
        for gy in (cy - 1, cy, cy + 1):
            for vx, vy, vh, vspan, vnet in bk.get((gx, gy), ()):
                dd = math.hypot(vx - x, vy - y)
                if dd > 1e-6 and vspan & set(occ) and dd < R.HOLE_HOLE + hole + vh / 2 + 0.001:
                    return False
            for hx, hy, hd in HB.get((gx, gy), ()):
                if math.hypot(hx - x, hy - y) < R.HOLE_HOLE + hole + hd / 2:
                    return False
    return True
R.Router.via_ok = via_ok

isl = C.islands(M)
win = R.window(B, [box], 0.0)
log = []
for net in nets:
    gs = isl[net]
    jp = [g for g in gs if any(M['pads'][i]['ref'] in ('JP3', 'JP4') for i in g['pads'])]
    rest = [g for g in gs if g not in jp]
    if len(jp) != 1 or not rest:
        log.append('%s: islands %d, nothing to do' % (net, len(gs)))
        continue
    main = {'pads': sum((g['pads'] for g in rest), []), 'tracks': sum((g['tracks'] for g in rest), []),
            'vias': sum((g['vias'] for g in rest), []), 'plane': False}
    t1 = time.time()
    r = Rt.route(net, R.island_mask(B, M, main, win), R.island_mask(B, M, jp[0], win), win)
    if r:
        n0t, n0v = len(Rt.out_t), len(Rt.out_v)
        Rt.commit(net, *r)
        L = sum(math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) for t in Rt.out_t[n0t:])
        log.append('%s: routed in %.1f s, pops %d, %d tracks %.2f mm, %d vias %s' % (
            net, time.time() - t1, Rt.pops, len(Rt.out_t) - n0t, L, len(Rt.out_v) - n0v,
            sorted('%s-%s' % (v['from'][:3], v['to'][:3]) for v in Rt.out_v[n0v:])))
    else:
        log.append('%s: FAIL (%s) in %.1f s, pops %d' % (net, getattr(Rt, 'why', '?'), time.time() - t1, Rt.pops))
    print(log[-1], flush=True)
json.dump({'vias': Rt.out_v, 'tracks': Rt.out_t, 'remove': [], 'log': log}, open(out, 'w'), indent=0)
print('wrote', out)
