"""Build C/design.json and C/plan.json:  python -B C/make_plan.py [OUTDIR] [--no-signals]

removal = what conflicts.py finds at (XF, YC) + the boxes of power.DROP + signals.DROP, then everything of the touched nets that is left
without a job (prune, repeated);  additions = power.py (by hand) + signals.py (topology from route.py, drawn clean by hand)."""
import collections
import copy
import importlib
import json
import os
import sys
sys.dont_write_bytecode = True
ME = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/')
H = os.path.dirname(ME)
sys.path[:0] = [ME, H, H + '/lib']
import geo as G  # noqa: E402
import conflicts as Q  # noqa: E402
import power as PW  # noqa: E402
import pattern as P  # noqa: E402

with open(H + '/model_base.json') as f:
    BASE = json.load(f)


def inside(k, o, b):
    q = G.bbox(k, o)
    return q[0] >= b[0] - 1e-6 and q[1] >= b[1] - 1e-6 and q[2] <= b[2] + 1e-6 and q[3] <= b[3] + 1e-6


def dropped(drop, keep=()):
    """base objects of the DROP boxes; a via leaves step by step: a step goes when it touches the named layer (None = all of them)"""
    rt, rv = [], []
    for net, lay, *b in drop:
        rt += [t for t in BASE['tracks'] if t['net'] == net and (lay is None or t['layer'] == lay) and inside('t', t, b)]
        rv += [v for v in BASE['vias'] if v['net'] == net and (lay is None or lay in v['span']) and inside('v', v, b) and
               not any(net == n and abs(v['x'] - x) < 2e-3 and abs(v['y'] - y) < 2e-3 for n, x, y in keep)]
    return rt, rv


def uniq(objs):
    return list({id(o): o for o in objs}.values())


def compose(extra_drop=(), extra_keep=(), tracks=(), vias=()):
    rows, B = Q.find(BASE, PW.XF, PW.YC)
    top_only = [o for k, o, _ in rows if k == 'v']
    rt = [o for k, o, _ in rows if k == 't']
    rv = []
    for v in top_only:                                                    # a stack loses only its Top land unless DROP says more
        rv.append(v)
    a, b = dropped(list(PW.DROP) + list(extra_drop), list(PW.KEEP) + list(extra_keep))
    rt, rv = uniq(rt + a), uniq(rv + b)
    return rt, rv, list(PW.tracks) + list(tracks), list(PW.vias) + list(vias), B


def model(rt, rv, at, av):
    ir, iv = {id(o) for o in rt}, {id(o) for o in rv}
    B = P.board(PW.XF, PW.YC)
    pads = [p for p in BASE['pads'] if p['ref'] != 'X3'] + [p for p in Q.new_pads(B)]
    vs = [dict(net=v['net'], x=v['x'], y=v['y'], size=v['size'], hole=v['hole'], span=G.span(v), new=1) for v in av]
    return dict(BASE, pads=pads, tracks=[t for t in BASE['tracks'] if id(t) not in ir] + [dict(t, new=1) for t in at],
                vias=[v for v in BASE['vias'] if id(v) not in iv] + vs)


def prune(rt, rv, at, av, nets, rounds=30):
    """drop base copper of the touched nets that dangles now, until nothing changes; additions that dangle are reported"""
    import prune_stubs as PS
    rt, rv, notes = list(rt), list(rv), []
    for _ in range(rounds):
        M = model(rt, rv, at, av)
        more = 0
        for n in sorted(nets):
            one = lambda objs, kf: list({kf(o): o for o in objs if o['net'] == n}.values())
            dt, dv = PS.analyse(dict(M, pads=[p for p in M['pads'] if p['net'] == n], tracks=one(M['tracks'], G.tk), vias=one(M['vias'], G.vk)))[:2]
            kt = {G.tk(t) for t in dt if not t.get('trimmed')}
            kv = {G.vk(v) for v in dv}
            for o in M['tracks']:
                if G.tk(o) in kt:
                    if o.get('new'):
                        notes.append('NEW dangling ' + G.desc('t', o))
                    else:
                        rt.append(o)
                        more += 1
            for o in M['vias']:
                if G.vk(o) in kv:
                    if o.get('new'):
                        notes.append('NEW dangling ' + G.desc('v', o))
                    else:
                        rv.append(o)
                        more += 1
        if not more:
            break
    return rt, rv, sorted(set(notes))


def write(out, rt, rv, at, av, note=''):
    os.makedirs(out, exist_ok=True)
    clean = lambda o: {k: v for k, v in o.items() if k != 'new'}
    with open(out + '/design.json', 'w', newline='\n') as f:
        json.dump({'xf': PW.XF, 'yc': PW.YC, 'note': note, 'moves': {}}, f, indent=1)
        f.write('\n')
    with open(out + '/plan.json', 'w', newline='\n') as f:
        f.write('{\n')
        for i, (k, v) in enumerate((('remove', rt), ('remove_vias', rv), ('tracks', at), ('vias', av))):
            f.write(' "%s": [\n' % k + ',\n'.join('  ' + json.dumps(clean(o)) for o in v) + '\n ]' + (',' if i < 3 else '') + '\n')
        f.write('}\n')


def main():
    av = [a for a in sys.argv[1:] if not a.startswith('--')]
    out = av[0] if av else ME
    tr, vi, drop, keep = [], [], [], []
    if '--no-signals' not in sys.argv:
        S = importlib.import_module(os.environ.get('C_MODULE', 'signals'))
        tr, vi, drop, keep = S.tracks, S.vias, S.DROP, S.KEEP
    rt, rv, at, vs, B = compose(drop, keep, tr, vi)
    nets = {o['net'] for o in rt + rv + at + vs}
    rt, rv, notes = prune(rt, rv, at, vs, nets)
    write(out, rt, rv, at, vs, 'plan C: least change, best power integrity')
    print('plan: -%d tracks -%d vias +%d tracks +%d vias' % (len(rt), len(rv), len(at), len(vs)))
    for n in notes:
        print('   ', n)


if __name__ == '__main__':
    main()
