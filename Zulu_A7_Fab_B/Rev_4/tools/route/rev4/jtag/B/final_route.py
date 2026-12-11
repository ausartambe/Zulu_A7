"""final_route.py -- planner B: route the JTAG branches one after another on one board (each sees the earlier ones).

    python -B final_route.py <router_model.json> <out_plan.json> NET:vc:clr:sf:tf:mg [...]

vc = cost (mm) of one buried via; stacks cost vc*sf, a through via vc*tf; clr = clearance; mg = window margin.
Target = the net's main island west of x 34 (the U2 end).  Edge keep-back 0.40.  FastRouter (fastroute.py).
"""
import json
import math
import os
import sys
import time

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import blib  # noqa: E402,F401
import router as R  # noqa: E402
import fastroute as FR  # noqa: E402
import route_conn as C  # noqa: E402

HDR = {'TCK': ('JP3', '1'), 'TMS': ('JP3', '2'), 'TDI': ('JP4', '1'), 'TDO': ('JP4', '2')}


def main():
    model, out = sys.argv[1], sys.argv[2]
    specs = [s.split(':') for s in sys.argv[3:]]
    R.EDGE = 0.40
    M = json.load(open(model))
    B = R.Board(M)
    Rt = FR.FastRouter(B, 4000000)
    isl = C.islands(M)
    res = {}
    for net, vc, clr, sf, tf, mg in specs:
        vc, clr, sf, tf, mg = map(float, (vc, clr, sf, tf, mg))
        R.CLEAR = clr
        R.VIA_COST.update({'stack_top': vc * sf, 'stack_bot': vc * sf, 'buried': vc, 'through': vc * tf})
        ref, pad = HDR[net]
        pi = [i for i, p in enumerate(M['pads']) if p['ref'] == ref and p['pad'] == pad][0]
        hdr = [g for g in isl[net] if pi in g['pads']][0]
        main_g = max([g for g in isl[net] if pi not in g['pads']], key=lambda g: len(g['tracks']) + len(g['pads']))
        sub = {'pads': [i for i in main_g['pads'] if M['pads'][i]['x'] <= 34],
               'tracks': [i for i in main_g['tracks'] if max(M['tracks'][i]['x1'], M['tracks'][i]['x2']) <= 34],
               'vias': [i for i in main_g['vias'] if M['vias'][i]['x'] <= 34]}
        t1 = time.time()
        win = R.window(B, [R.bbox(M, hdr), R.bbox(M, sub)], mg)
        r = Rt.route(net, R.island_mask(B, M, hdr, win), R.island_mask(B, M, sub, win), win)
        if not r:
            print('%s: FAIL %s' % (net, Rt.why), flush=True)
            res[net] = None
            continue
        n0t, n0v = len(Rt.out_t), len(Rt.out_v)
        Rt.commit(net, *r)
        nt, nv = Rt.out_t[n0t:], Rt.out_v[n0v:]
        L = sum(math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) for t in nt)
        res[net] = (round(L, 2), len(nv))
        print('%s: %.2f mm, %d tracks, %d via objs: %s (%.0f s)' % (net, L, len(nt), len(nv), ' '.join(
            '%s-%s@%.3f,%.3f' % (v['from'][:2], v['to'][:2], v['x'], v['y']) for v in nv), time.time() - t1), flush=True)
    json.dump({'tracks': Rt.out_t, 'vias': Rt.out_v, 'remove': []}, open(out, 'w', newline='\n'), indent=0)
    print('total %.2f mm, %d via objs' % (sum(v[0] for v in res.values() if v), sum(v[1] for v in res.values() if v)), res)


if __name__ == '__main__':
    main()
