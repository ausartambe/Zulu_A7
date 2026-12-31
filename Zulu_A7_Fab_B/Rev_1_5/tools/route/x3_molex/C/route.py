"""Route the signal nets of plan C:  python -B C/route.py CONFIG OUT.json [ROUNDS] [SECONDS]     (CONFIG = name in configs.py)"""
import importlib
import json
import os
import sys
import time
sys.dont_write_bytecode = True
ME = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/')
H = os.path.dirname(ME)
sys.path[:0] = [ME, H, H + '/lib']
import make_plan as MP  # noqa: E402
import pattern as P  # noqa: E402
import power as PW  # noqa: E402
import geo as G  # noqa: E402
import router_c as RC  # noqa: E402
import configs  # noqa: E402


def main():
    cf = configs.CONFIGS[sys.argv[1]]
    out = sys.argv[2]
    rounds = int(sys.argv[3]) if len(sys.argv) > 3 else 25
    limit = float(sys.argv[4]) if len(sys.argv) > 4 else 900
    rt, rv, at, av, B = MP.compose(cf['drop'], cf.get('keep', ()), cf.get('tracks', ()), cf.get('vias', ()))
    M = MP.model(rt, rv, at, av)
    R = RC.Router(M, cf['win'], B['ko'], cf.get('g', 0.025))
    t0 = time.time()
    nets = {}
    for net, q in cf['nets'].items():
        R.prepare(net, q.get('layers', (1, 2)), q.get('through', False))
        free, via = R.free[net]
        groups = []
        for g in q['groups']:
            ids = []
            for l, x, y in g:
                i, j = R.cell(x, y)
                free[l][j, i] = True
                ids.append(R.nid(l, x, y))
            groups.append(ids)
        # in-pad stacks stay at the pad centre
        for l, x, y in q.get('inpad', ()):
            i, j = R.cell(x, y)
            keepv = bool(via['top'][j, i])
            via['top'][max(0, j - 18):j + 19, max(0, i - 24):i + 25] = False
            via['top'][j, i] = keepv
            if not keepv:
                print('  pad stack of %s at (%.3f, %.3f) is blocked' % (net, x, y))
        nets[net] = groups
    print('prepared in %.1f s; grid %d x %d' % (time.time() - t0, R.nx, R.ny), flush=True)
    pres, best = 0.0, None
    order = list(nets)
    cost0, v0 = cf.get('cost', (1.1, 1.0, 1.0, 1.3)), cf.get('vcost', {'top': 0.8, 'bur': 0.8, 'bot': 0.8, 'thr': 1.6})
    for it in range(rounds):
        for n in order:
            q = cf['nets'][n]
            r = R.route(n, nets[n], pres, q.get('cost', cost0), dict(v0, **q.get('vcost', {})))
            if r is None:
                print('  %s: no path at all' % n, flush=True)
                R.routes.pop(n, None)
                continue
            R.routes[n] = r
        cf_ = R.conflicts()
        pairs = sorted({(a, b) for a, b, *_ in cf_})
        mm = sum(G.tlen(dict(x1=a, y1=b, x2=c, y2=d)) for r in R.routes.values() for _, a, b, c, d in r['seg'])
        nv = sum(len(r['via']) for r in R.routes.values())
        print('round %2d pres %.2f: %3d conflicts %s  %.1f mm %d via steps  %.0f s' % (it, pres, len(cf_), [a[-4:] + '/' + b[-4:] for a, b in pairs], mm, nv, time.time() - t0), flush=True)
        if len(R.routes) == len(nets) and (best is None or len(cf_) < best[0] or (len(cf_) == best[0] and mm + nv < best[1])):
            best = (len(cf_), mm + nv)
            with open(out, 'w', newline='\n') as f:
                json.dump({'conflicts': cf_, 'routes': R.routes}, f)
        if not cf_ and it >= 2:
            break
        R.punish(cf.get('hist', 0.4))
        pres = 0.25 if pres == 0 else min(pres * 1.5, 30.0)
        if time.time() - t0 > limit:
            print('time limit')
            break
    for n, r in R.routes.items():
        print(n, 'vias', r['via'])
        for leg in r['legs']:
            for l, pts in leg:
                print('    ', RC.LAY[l], pts if len(pts) < 14 else pts[:6] + ['...'] + pts[-6:])


if __name__ == '__main__':
    main()
