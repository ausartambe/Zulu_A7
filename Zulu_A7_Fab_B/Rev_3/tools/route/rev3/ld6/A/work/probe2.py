"""probe.py -- planner A scratch: route FT-RXTX-LED (and optionally NetLD6_A / VCC3V3) with tools/router.py on the
CURRENT board with LD6/R136 at a candidate placement and the old LD6 copper removed.
    python -B probe.py LD6x LD6y LD6rot [kinds] [out.json]
kinds: comma list of router via kinds allowed (default stack_top,buried,stack_bot)"""
import json, sys, os, math
sys.dont_write_bytecode = True
TOOLS = 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Zulu_A7_Fab_B/Rev_3/tools'
sys.path.insert(0, TOOLS)
sys.path.insert(0, TOOLS + '/route/rev3/ld6/harness')
import ld6lib as L
import router as R
import route_conn as C
x, y, rot = float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3])
kinds = (sys.argv[4] if len(sys.argv) > 4 else 'stack_top,buried,stack_bot').split(',')
outp = sys.argv[5] if len(sys.argv) > 5 else None
if len(sys.argv) > 6: R.MARGIN = float(sys.argv[6])
for k in list(R.VIAS):
    if k not in kinds:
        del R.VIAS[k]
M = json.load(open(L.CURRENT))
for v in M['vias']:
    v['span'] = L.span(v)
bp = {(p['ref'], p['pad']): p for p in M['pads']}
moved = {}
for q in L.place_pads(bp, 'LD6', x, y, rot, 'TOP'):
    moved[(q['ref'], q['pad'])] = q
M['pads'] = [moved.get((p['ref'], p['pad']), p) for p in M['pads']]
ot, ov = set(L.old_track_keys()), set(L.old_via_keys())
M['tracks'] = [t for t in M['tracks'] if L.tk(t) not in ot]
M['vias'] = [v for v in M['vias'] if L.vk(v) not in ov]
# R136 out of the way for this probe (park its pads far away on the same spot it is now)
isl = C.islands(M)
g = isl['FT-RXTX-LED']
print('FT-RXTX-LED islands', len(g))
def has_pad(gr, ref, pad):
    return any(M['pads'][i]['ref'] == ref and M['pads'][i]['pad'] == pad for i in gr['pads'])
src = [gr for gr in g if has_pad(gr, 'U2', '54')][0]
dst = [gr for gr in g if has_pad(gr, 'LD6', 'K')][0]
B = R.Board(M)
Rt = R.Router(B, 3000000)
for k in R.VIA_COST: R.VIA_COST[k] *= float(os.environ.get("VCM", "1"))
for mg in [float(m) for m in os.environ.get("MGS", "2.5,5.0").split(",")]:
    win = R.window(B, [R.bbox(M, src), R.bbox(M, dst)], mg)
    r = Rt.route('FT-RXTX-LED', R.island_mask(B, M, src, win), R.island_mask(B, M, dst, win), win)
    if r:
        break
if not r:
    print('NO PATH', Rt.why, getattr(Rt, 'pops', None))
    sys.exit(1)
path, ev = r
Rt.commit('FT-RXTX-LED', path, ev)
print('pops', Rt.pops)
for v in Rt.out_v:
    print('VIA', v)
for t in Rt.out_t:
    print('TRK', t['layer'], t['w'], (t['x1'], t['y1']), (t['x2'], t['y2']))
L_ = sum(math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) for t in Rt.out_t)
print('length %.3f, vias %d' % (L_, len(Rt.out_v)))
if outp:
    json.dump({'tracks': Rt.out_t, 'vias': Rt.out_v}, open(outp, 'w'), indent=1)
