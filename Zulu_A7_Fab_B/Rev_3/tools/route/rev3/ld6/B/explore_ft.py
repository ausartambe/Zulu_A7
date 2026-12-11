"""explore FT-RXTX-LED routes (read-only): python -B explore_ft.py <base_moved.json> <net> <dst_pad e.g. LD6-K> [--no-through] [--clear 0.10]
Removes the old LD6/R136 copper (ld6lib OLD_*), paints a USB-pair keep-out on L2 (no via through L2 within 0.10 of
the pair), and A*-routes <net> from its existing island(s) to the destination pad with the board's via types."""
import json, sys, os, math, argparse
sys.dont_write_bytecode = True
TOOLS = 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Zulu_A7_Fab_B/Rev_3/tools'
sys.path.insert(0, TOOLS)
sys.path.insert(0, TOOLS + '/route/rev3/ld6/harness')
import numpy as np
import router as R
import route_conn as C
import ld6lib as L

ap = argparse.ArgumentParser()
ap.add_argument('base')
ap.add_argument('net')
ap.add_argument('dst')
ap.add_argument('--no-through', action='store_true')
ap.add_argument('--clear', type=float, default=0.10)
ap.add_argument('--through-cost', type=float, default=1.5)
ap.add_argument('--out', default='')
ap.add_argument('--win', default='22,14,40,25.4')
ap.add_argument('--keep-old', action='store_true')
ap.add_argument('--via-mult', type=float, default=1.0)
ap.add_argument('--slack', type=float, default=0.02)
a = ap.parse_args()
R.CLEAR = a.clear
R.EDGE = 0.40
R.MARGIN = a.slack
if a.no_through:
    del R.VIAS['through']
R.VIA_COST['through'] = a.through_cost
for k in list(R.VIA_COST):
    R.VIA_COST[k] *= a.via_mult
M = json.load(open(a.base))
for v in M['vias']:
    v['span'] = L.span(v)
if not a.keep_old:
    ot, ov = set(L.old_track_keys()), set(L.old_via_keys())
    M['tracks'] = [t for t in M['tracks'] if L.tk(t) not in ot]
    M['vias'] = [v for v in M['vias'] if L.vk(v) not in ov]
B = R.Board(M)
# USB keep-out on L2: paint the pair 0.47 wide on L2 as a foreign net
B.nid['__USBKEEP'] = max(B.nid.values()) + 1
B.net_by_nid[B.nid['__USBKEEP']] = '__USBKEEP'
for t in M['tracks']:
    if t['net'] in ('USB_D_P', 'USB_D_N'):
        B.add_track('__USBKEEP', 'L2-GND', 0.47, t['x1'], t['y1'], t['x2'], t['y2'])
B.base = {l: arr.copy() for l, arr in B.r.items()}
Rt = R.Router(B, 3000000)
x0, y0, x1, y1 = [float(v) for v in a.win.split(',')]
win = (int(y0 / R.G), min(B.H, int(y1 / R.G) + 1), int(x0 / R.G), min(B.W, int(x1 / R.G) + 1))
isl = C.islands(M)[a.net]
ref, pad = a.dst.split('-')
dpi = [i for i, p in enumerate(M['pads']) if p['ref'] == ref and p['pad'] == pad][0]
src_isl = [g for g in isl if dpi not in g['pads']]
dst_isl = [g for g in isl if dpi in g['pads']]
print('islands', len(isl), 'src', [(len(g['pads']), len(g['tracks']), len(g['vias'])) for g in src_isl])
src = {}
for g in src_isl:
    for l, m in R.island_mask(B, M, g, win).items():
        src[l] = src.get(l, np.zeros_like(m)) | m
dst = R.island_mask(B, M, dst_isl[0], win)
res = Rt.route(a.net, src, dst, win)
if not res:
    print('NO ROUTE', Rt.why, getattr(Rt, 'pops', None))
    sys.exit(1)
path, endv = res
Rt.commit(a.net, path, endv)
print('pops', Rt.pops)
tl = 0
for t in Rt.out_t:
    l = math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1'])
    tl += l
    print('  T %-12s w%.4f (%.4f,%.4f)-(%.4f,%.4f) %.3f' % (t['layer'], t['w'], t['x1'], t['y1'], t['x2'], t['y2'], l))
for v in Rt.out_v:
    print('  V (%.4f,%.4f) %.2f/%.2f %s-%s' % (v['x'], v['y'], v['size'], v['hole'], v['from'], v['to']))
print('tracks %d len %.3f, vias %d' % (len(Rt.out_t), tl, len(Rt.out_v)))
if a.out:
    json.dump({'tracks': Rt.out_t, 'vias': Rt.out_v}, open(a.out, 'w'), indent=1)
