"""Writes design.json and plan.json of plan B:  python -B build.py  (power.py = hand-laid supplies, signals.json = routed signals)"""
import json
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/')
MX = os.path.dirname(HERE)
for p in (HERE, MX, MX + '/lib'):
    sys.path.insert(0, p)
import conflicts as CF  # noqa: E402
import geo as G  # noqa: E402
import pattern as PT  # noqa: E402
import power as W  # noqa: E402

PTB = PT.board(W.XF, W.YC)


def base():
    with open(MX + '/model_base.json') as f:
        return json.load(f)


def plan(M, sig=None):
    rows, _ = CF.find(M, W.XF, W.YC)
    rem = CF.removal(M, rows)
    idle = [t for n in ('VU', 'USB5V0') for t in CF.idle_supply(M, n)]
    idle = [t for t in idle if not (t['layer'] == W.T and t['net'] == 'VU' and t['x1'] > 13)]
    rt, rv = W.extra_removals(M, idle)
    keep = lambda v: any(v['net'] == n and W.near(v['x'], v['y'], (x, y)) and v['span'][0] not in up for n, x, y, up in W.KEEP_LOWER)
    R, V = list(rem['remove']), [v for v in rem['remove_vias'] if not keep(v)]
    add_t, add_v = W.copper()
    if sig:
        for t in M['tracks']:
            if G.tk(t) in sig['rip_t']:
                rt.append(t)
        rv += [v for v in M['vias'] if G.vk(v) in sig['rip_v']]
        add_t += sig['tracks']
        add_v += sig['vias']
    uniq = lambda o: list({id(x): x for x in o}.values())
    R, V = uniq(R + rt), uniq(V + rv)
    k = {G.tk(t) for t in R}
    R = [t for t in M['tracks'] if G.tk(t) in k]                        # every copy of a duplicate
    same_t, same_v = {G.tk(t) for t in R} & {G.tk(t) for t in add_t}, {G.vk(v) for v in V} & {G.vk(v) for v in add_v}
    R, add_t = [t for t in R if G.tk(t) not in same_t], [t for t in add_t if G.tk(t) not in same_t]
    V, add_v = [v for v in V if G.vk(v) not in same_v], [v for v in add_v if G.vk(v) not in same_v]
    return {'remove': R, 'remove_vias': V, 'tracks': add_t, 'vias': add_v}


def load_sig(path):
    if not os.path.exists(path):
        return None
    with open(path) as f:
        s = json.load(f)
    tup = lambda q: tuple(tuple(tup(x) if isinstance(x, list) else x for x in e) if isinstance(e, list) else e for e in q)
    return {'rip_t': {tup(q) for q in s['rip_t']}, 'rip_v': {tup(q) for q in s['rip_v']}, 'tracks': s['tracks'], 'vias': s['vias']}


def apply(M, P):
    import copy
    kt, kv, probs = G.match_removals(M, P)
    assert not probs, probs[:5]
    Bd = PTB
    pads = [p for p in M['pads'] if p['ref'] != 'X3'] + CF.new_pads(Bd)
    tr = [t for i, t in enumerate(M['tracks']) if i not in kt] + copy.deepcopy(P['tracks'])
    vi = [v for i, v in enumerate(M['vias']) if i not in kv] + [dict(v, span=G.span(v)) for v in copy.deepcopy(P['vias'])]
    return dict(M, pads=pads, tracks=tr, vias=vi), Bd


def main():
    M = base()
    P = plan(M, load_sig(HERE + '/signals.json'))
    with open(HERE + '/design.json', 'w', newline='\n') as f:
        json.dump({'xf': W.XF, 'yc': W.YC, 'moves': {}, 'note': 'plan B: socket south, VU trunk on L3, USB5V0 kept north'}, f, indent=1)
    with open(HERE + '/plan.json', 'w', newline='\n') as f:
        json.dump(P, f, indent=0)
    print('remove %d tracks %d vias, add %d tracks %d vias' % tuple(len(P[k]) for k in ('remove', 'remove_vias', 'tracks', 'vias')))


if __name__ == '__main__':
    main()
