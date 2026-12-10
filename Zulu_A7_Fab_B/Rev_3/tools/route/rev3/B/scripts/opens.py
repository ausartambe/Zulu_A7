"""opens.py <model.json | -> hand> : list nets with more than one pad island (C.islands), with a nearest-gap estimate"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bgeo as G


def opens(M):
    isl = G.C.islands(M)
    out = {}
    for n, gs in isl.items():
        gs = [g for g in gs if g['pads']]
        if len(gs) > 1:
            out[n] = [[M['pads'][k]['ref'] + '-' + M['pads'][k]['pad'] for k in g['pads']] for g in gs]
    return out


if __name__ == '__main__':
    if sys.argv[1] == 'hand':
        import hand as H
        H.main()
        h = json.load(open(os.path.join(G.WORK, 'hand.json')))
        M = H.model()
        M['tracks'] += h['tracks']
        M['vias'] += [dict(v, span=G.STACK[G.STACK.index(v['from']):G.STACK.index(v['to']) + 1]) for v in h['vias']]
    else:
        M = G.load(sys.argv[1])
    o = opens(M)
    for n, gs in sorted(o.items()):
        print('%-14s %d islands: %s' % (n, len(gs), ' | '.join(','.join(g[:4]) + ('..' if len(g) > 4 else '') for g in gs)))
    print('open nets', len(o))
