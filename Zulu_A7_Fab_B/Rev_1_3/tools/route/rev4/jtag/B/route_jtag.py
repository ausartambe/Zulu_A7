"""route_jtag.py -- planner B: route the four JTAG header branches with tools/router.py's A* (library use).

    python -B route_jtag.py <router_model.json> <out_plan.json> [order=TCK,TMS,TDO,TDI] [xlim=34] [clear=0.10]

router.py's own driver joins the header island to the WHOLE rest of the net (which runs to x 64), so its window spans
the board and A* runs out of expansions.  Here the target is the part of the net's main island west of `xlim` (the
U2 end), so the window stays local.  Edge keep-back 0.40 (the gate's new-copper rule), clearance `clear`.
"""
import json
import math
import os
import sys
import time

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import blib  # noqa: E402,F401  (puts tools/ on the path)
import router as R  # noqa: E402
import fastroute as FR  # noqa: E402
import route_conn as C  # noqa: E402

HDR = {'TCK': ('JP3', '1'), 'TMS': ('JP3', '2'), 'TDI': ('JP4', '1'), 'TDO': ('JP4', '2')}


def main():
    model, out = sys.argv[1], sys.argv[2]
    order = (sys.argv[3] if len(sys.argv) > 3 else 'TCK,TMS,TDO,TDI').split(',')
    xlim = float(sys.argv[4]) if len(sys.argv) > 4 else 34.0
    R.CLEAR = float(sys.argv[5]) if len(sys.argv) > 5 else 0.10
    R.EDGE = 0.40
    M = json.load(open(model))
    t0 = time.time()
    B = R.Board(M)
    Rt = FR.FastRouter(B, int(os.environ.get('POPS', '3000000')))
    Rt.hw = float(os.environ.get('HW', '1.0'))
    VC = float(os.environ.get('VC', '2.0'))
    R.VIA_COST.update({'stack_top': VC, 'stack_bot': VC, 'buried': VC, 'through': float(os.environ.get('THRU', '3.0'))})
    print('board raster %.1f s' % (time.time() - t0), flush=True)
    isl = C.islands(M)
    res = {}
    for net in order:
        ref, pad = HDR[net]
        pi = [i for i, p in enumerate(M['pads']) if p['ref'] == ref and p['pad'] == pad][0]
        hdr = [g for g in isl[net] if pi in g['pads']][0]
        rest = [g for g in isl[net] if pi not in g['pads']]
        main_g = max(rest, key=lambda g: len(g['tracks']) + len(g['pads']))
        sub = {'pads': [i for i in main_g['pads'] if M['pads'][i]['x'] <= xlim],
               'tracks': [i for i in main_g['tracks'] if max(M['tracks'][i]['x1'], M['tracks'][i]['x2']) <= xlim],
               'vias': [i for i in main_g['vias'] if M['vias'][i]['x'] <= xlim]}
        r = None
        for mg in (1.5, 3.0, 5.0):
            t1 = time.time()
            win = R.window(B, [R.bbox(M, hdr), R.bbox(M, sub)], mg)
            r = Rt.route(net, R.island_mask(B, M, hdr, win), R.island_mask(B, M, sub, win), win)
            print('  %s margin %.1f: %s (%.1f s) %s' % (net, mg, 'ok' if r else 'fail', time.time() - t1,
                                                       '' if r else getattr(Rt, 'why', '')), flush=True)
            if r:
                break
        if r:
            n0t, n0v = len(Rt.out_t), len(Rt.out_v)
            Rt.commit(net, *r)
            nt, nv = Rt.out_t[n0t:], Rt.out_v[n0v:]
            L = sum(math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) for t in nt)
            res[net] = (round(L, 2), len(nt), [(v['from'][:3], v['to'][:3]) for v in nv])
            print('%s: %.2f mm, %d tracks, vias %s' % (net, L, len(nt), res[net][2]), flush=True)
        else:
            res[net] = None
            print('%s: FAIL' % net, flush=True)
    json.dump({'tracks': Rt.out_t, 'vias': Rt.out_v, 'remove': [], 'log': ['%s %s' % kv for kv in res.items()]},
              open(out, 'w', newline='\n'), indent=0)
    print('total %.2f mm' % sum(v[0] for v in res.values() if v), res, flush=True)


if __name__ == '__main__':
    main()
