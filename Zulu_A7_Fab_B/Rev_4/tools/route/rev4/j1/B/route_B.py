"""planner B router driver: tools/router.py's Board / Router (imported, not changed) on the B rip of a place_j1 model.
python -B route_B.py <cfg.json> <out_routes.json>
cfg: {"place": "v1/place", "nets": [...], "manual": "v1/manual.json" (tracks/vias pre-added, router format),
      "extra_rip_t": [[net, layer, [x,y], [x,y]], ...], "extra_rip_v": [[net, x, y], ...], "skip_rip_t": [...], "skip_rip_v": [...],
      "vm": 3.0, "box": [55, 0, 68.58, 25.4], "clear": 0.10, "layer_cost": {net: {layer: mult}}, "pops": 3000000}
Differences from router.py's CLI (as planner C's route_jtag.py): board-edge band 0.40, a window, bucketed hole-to-hole
scan; plus: no through-via land within 0.05 of ANY SMD pad (Fab B rule), a laser on an outer layer either fully inside a
same-net SMD pad or >= 0.05 clear of every SMD pad; tracks committed without string pulling (0/45/90 kept)."""
import json, math, sys, time
from collections import defaultdict
sys.dont_write_bytecode = True
import blib as BL
sys.path.insert(0, BL.TOOLS)
import router as R
import route_conn as C

cfg = json.load(open(sys.argv[1]))
out = sys.argv[2]
R.EDGE = 0.40
R.CLEAR = cfg.get('clear', 0.10)
vm = cfg.get('vm', 3.0)
for k in R.VIA_COST:
    R.VIA_COST[k] *= vm
M = BL.load(BL.BDIR + '/' + cfg['place'] + '/model.json')
tup = lambda L: [(a[0], a[1], tuple(a[2]), tuple(a[3])) for a in L]
rt, rv = BL.rip_set(M, extra_t=tup(cfg.get('extra_rip_t', [])), extra_v=[tuple(v) for v in cfg.get('extra_rip_v', [])],
                    skip_t=tup(cfg.get('skip_rip_t', [])), skip_v=[tuple(v) for v in cfg.get('skip_rip_v', [])])
M = BL.without(M, rt, rv)
man = json.load(open(BL.BDIR + '/' + cfg['manual'])) if cfg.get('manual') else {'tracks': [], 'vias': []}
for t in man['tracks']:
    M['tracks'].append(dict(t))
for v in man['vias']:
    M['vias'].append(dict(v, span=BL.span(v)))
t0 = time.time()
Bd = R.Board(M)
print('board %.1f s; ripped %d tracks %d vias; manual %d tracks %d vias' % (time.time() - t0, len(rt), len(rv), len(man['tracks']), len(man['vias'])), flush=True)
Rt = R.Router(Bd, cfg.get('pops', 3000000))
for net, lc in cfg.get('layer_cost', {}).items():
    Rt.layer_cost[net] = lc
SMD = [p for p in M['pads'] if p['drill'] == 0 and p['ref'] != 'KO' and p['layers'] and p['layers'][0] in (BL.TOP, BL.BOT)]
SMDB = defaultdict(list)
for p in SMD:
    SMDB[(int(p['x']), int(p['y']))].append(p)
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
for h in Bd.holes:
    HB[(int(h[0]), int(h[1]))].append(h)


def smd_rule(net, kind, x, y):
    objs, occ, _ = R.VIAS[kind]
    cx, cy = int(x), int(y)
    near = [p for gx in (cx - 1, cx, cx + 1) for gy in (cy - 1, cy, cy + 1) for p in SMDB.get((gx, gy), ())]
    for fr, to, size, hole in objs:
        r = size / 2
        for p in near:
            side = p['layers'][0]
            if side not in (fr, to) and not (kind == 'through'):
                continue
            if kind == 'through' and side not in occ:
                continue
            g = C.pad_point(p, x, y) - r
            if kind == 'through' or (fr, to) == ('Top Layer', 'Bottom Layer'):
                if g < 0.05:
                    return False
            else:
                inside = abs(x - p['x']) + r <= p['w'] / 2 + 1e-6 and abs(y - p['y']) + r <= p['h'] / 2 + 1e-6
                if not inside and g < 0.05:
                    return False
                if inside and p['net'] != net:
                    return False
    return True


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
                if dd > 1e-6 and vspan & set(occ) and dd < R.HOLE_HOLE + hole + vh / 2 + 0.01:
                    return False
            for hx, hy, hd in HB.get((gx, gy), ()):
                if math.hypot(hx - x, hy - y) < R.HOLE_HOLE + hole + hd / 2 + 0.01:
                    return False
    return smd_rule(net, kind, x, y)


R.Router.via_ok = via_ok
box = tuple(cfg.get('box', (55.0, 0.0, 68.58, 25.4)))
log = []
added_t, added_v = [], []


def model_now():
    N = dict(M)
    N['tracks'] = M['tracks'] + Rt.out_t
    N['vias'] = M['vias'] + [dict(v, span=BL.span(v)) for v in Rt.out_v]
    return N


for net in cfg['nets']:
    for attempt in range(8):
        N = model_now()
        gs = [g for g in C.islands(N).get(net, []) if g['pads'] or g['plane']]
        if len(gs) <= 1:
            break
        gs.sort(key=lambda g: -(len(g['pads']) * 100 + len(g['tracks']) + len(g['vias'])))
        src = gs[0]
        dst = {'pads': sum((g['pads'] for g in gs[1:]), []), 'tracks': sum((g['tracks'] for g in gs[1:]), []),
               'vias': sum((g['vias'] for g in gs[1:]), []), 'plane': False}
        win = R.window(Bd, [box], 0.0)
        t1 = time.time()
        r = Rt.route(net, R.island_mask(Bd, N, src, win), R.island_mask(Bd, N, dst, win), win)
        if r:
            n0t, n0v = len(Rt.out_t), len(Rt.out_v)
            Rt.commit(net, *r, pull=False)
            Lm = sum(math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) for t in Rt.out_t[n0t:])
            log.append('%s: routed in %.1f s, pops %d, %d tracks %.2f mm, %d vias %s' % (
                net, time.time() - t1, Rt.pops, len(Rt.out_t) - n0t, Lm, len(Rt.out_v) - n0v,
                sorted('%s-%s' % (v['from'][:3], v['to'][:3]) for v in Rt.out_v[n0v:])))
        else:
            log.append('%s: FAIL (%s) in %.1f s, pops %d, islands %d' % (net, Rt.why, time.time() - t1, Rt.pops, len(gs)))
            print(log[-1], flush=True)
            break
        print(log[-1], flush=True)
json.dump({'vias': Rt.out_v, 'tracks': Rt.out_t, 'manual': man, 'rip_t': rt, 'rip_v': rv, 'log': log}, open(out, 'w', newline='\n'), indent=0)
print('wrote', out)
