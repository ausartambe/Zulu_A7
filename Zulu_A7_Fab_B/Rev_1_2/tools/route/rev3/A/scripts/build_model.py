"""build_model.py <out_model.json> [plan.json ...] [--rip rip.json ...]: router start model = prep/after_rip.json (with
the 12 KO pads) - extra rips + the copper of the given plans (hand copper, earlier router passes) as fixed board copper."""
import json
import sys

import ageo as X


def main():
    args = sys.argv[1:]
    rips = []
    if '--rip' in args:
        k = args.index('--rip')
        rips = args[k + 1:]
        args = args[:k]
    out, plans = args[0], args[1:]
    M = X.load(X.PREP + '/after_rip.json')
    rt, rv = set(), set()
    for f in rips:
        Rp = json.load(open(f))
        rt |= {X.tk(t) for t in Rp.get('remove', [])}
        rv |= {X.vk(v) for v in Rp.get('remove_vias', [])}
    n0t, n0v = len(M['tracks']), len(M['vias'])
    M['tracks'] = [t for t in M['tracks'] if X.tk(t) not in rt]
    M['vias'] = [v for v in M['vias'] if X.vk(v) not in rv]
    print('extra rip: %d tracks, %d vias' % (n0t - len(M['tracks']), n0v - len(M['vias'])))
    for f in plans:
        P = json.load(open(f))
        M['tracks'] += [{k: t[k] for k in ('net', 'layer', 'w', 'x1', 'y1', 'x2', 'y2')} for t in P['tracks']]
        M['vias'] += [{'net': v['net'], 'x': v['x'], 'y': v['y'], 'size': v['size'], 'hole': v['hole'],
                       'span': X.STACK[X.STACK.index(v['from']):X.STACK.index(v['to']) + 1]} if 'span' not in v else
                      {k: v[k] for k in ('net', 'x', 'y', 'size', 'hole', 'span')} for v in P['vias']]
        print('+ %s: %d tracks, %d vias' % (f, len(P['tracks']), len(P['vias'])))
    json.dump(M, open(out, 'w'))
    sys.path.insert(0, X.TOOLS)
    import route_conn as C
    oc = C.open_count(C.islands(M))
    print('model %s: open %d %s' % (out, sum(oc.values()), dict(sorted(oc.items()))))


if __name__ == '__main__':
    main()
