"""Remove the copper of the given nets that connects nothing: a track or via is dropped when the net's pads stay in one
island without it (greedy, leaves first, repeated until nothing changes). Only nets whose pads are all in one island
are pruned (an open net is left alone).

    python prune.py <model_in> <model_out> <plan_out.json> NET [NET ...]
plan_out: {remove: [tracks], remove_vias: [vias (from/to)], tracks: [], vias: []} relative to model_in.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', '..', '..')))
import route_conn as C  # noqa: E402


def sub(M, net):
    return {'board': M['board'], 'planes': M['planes'], 'pads': [p for p in M['pads'] if p['net'] == net],
            'tracks': [t for t in M['tracks'] if t['net'] == net], 'vias': [v for v in M['vias'] if v['net'] == net]}


def connected(S, net):
    isl = C.islands(S).get(net, [])
    with_pads = [g for g in isl if g['pads']]
    return len(with_pads) == 1 and len(with_pads[0]['pads']) == len(S['pads'])


def touches(S, kind, i):
    """number of other elements of the sub-model this one touches (cheap degree for ordering)"""
    return 0


def prune_net(M, net):
    S = sub(M, net)
    if not S['pads'] or not connected(S, net):
        return [], []
    gone_t, gone_v = [], []
    changed = True
    while changed:
        changed = False
        for kind in ('tracks', 'vias'):
            i = 0
            while i < len(S[kind]):
                o = S[kind].pop(i)
                if connected(S, net):
                    (gone_t if kind == 'tracks' else gone_v).append(o)
                    changed = True
                else:
                    S[kind].insert(i, o)
                    i += 1
    return gone_t, gone_v


def main():
    M = json.load(open(sys.argv[1]))
    nets = sys.argv[4:]
    rt, rv = [], []
    for n in nets:
        t, v = prune_net(M, n)
        rt += t
        rv += v
        print('%-6s pruned %d tracks %d vias' % (n, len(t), len(v)))
    ids_t, ids_v = {id(t) for t in rt}, {id(v) for v in rv}
    M['tracks'] = [t for t in M['tracks'] if id(t) not in ids_t]
    M['vias'] = [v for v in M['vias'] if id(v) not in ids_v]
    json.dump(M, open(sys.argv[2], 'w'))
    json.dump({'remove': rt, 'remove_vias': [{'net': v['net'], 'x': v['x'], 'y': v['y'], 'size': v['size'],
                                               'hole': v['hole'], 'from': v['span'][0], 'to': v['span'][-1]}
                                              for v in rv], 'tracks': [], 'vias': []},
              open(sys.argv[3], 'w'), indent=0)


if __name__ == '__main__':
    main()
