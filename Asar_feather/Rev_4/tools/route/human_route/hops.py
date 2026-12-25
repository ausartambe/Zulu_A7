"""hops.py RESULT [RESULT..] [--list] -- how often the signal nets change layer (power, ground and pair nets are not counted)
  stacks   via sites (co-located vias of a net count once)      runs   connected pieces of copper on one layer
  short    runs between vias (no pad) shorter than 1.5 mm       spare  vias without which every pad stays connected
  COST = 4 x stacks + 3 x short + 4 x spare   (add it to judge.py's TOTAL score: that sum is the figure to minimise)"""
# Asar Feather Rev 4 port (2026-12-23) of Zulu_A7_Fab_B/Rev_7/tools/route/human_route/hops.py; unchanged: power, ground and pair nets come from judge.FROZEN (Asar rules)
import collections, json, math, os, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/'); sys.path.insert(0, HERE)
import judge as J
G = J.G


def lays(k, o): return G.pad_layers(o) if k == 'p' else [o['layer']] if k == 't' else o['span']


def measure(M):
    by = collections.defaultdict(lambda: ([], [], []))
    for i, k in enumerate(('pads', 'tracks', 'vias')):
        for o in M[k]:
            if o['net'] and o['net'] not in J.FROZEN: by[o['net']][i].append(o)
    R = {}
    for net, (P, T, V) in by.items():
        O = [('p', o) for o in P] + [('t', o) for o in T] + [('v', o) for o in V]; bb = [G.bbox(*o) for o in O]; ly = [set(lays(*o)) for o in O]
        adj = collections.defaultdict(set)
        for i in range(len(O)):
            for j in range(i):
                if ly[i] & ly[j] and bb[i][0] <= bb[j][2] + .01 and bb[j][0] <= bb[i][2] + .01 and bb[i][1] <= bb[j][3] + .01 and bb[j][1] <= bb[i][3] + .01 \
                        and G.gap(*O[i], *O[j]) <= 1e-4: adj[i].add(j); adj[j].add(i)

        def reach(drop):
            s = [0]; seen = {0} | drop
            while s:
                for b in adj[s.pop()]:
                    if b not in seen: seen.add(b); s.append(b)
            return seen
        nv0 = len(P) + len(T); spare = []
        if len(P) > 1:
            full = reach(set()); need = [i for i in range(len(P)) if i in full]
            for q in range(nv0, len(O)):
                s = reach({q})
                if all(i in s for i in need): spare.append(O[q][1])
        site = lambda v: (round(v['x'], 2), round(v['y'], 2))
        runs = []; seen = set()
        for i in range(len(P), nv0):
            if i in seen: continue
            s = [i]; seen.add(i); c = []; tv = set(); tp = set()
            while s:
                a = s.pop(); c.append(a)
                for b in adj[a]:
                    if b < len(P): tp.add(b)
                    elif b >= nv0: tv.add(site(O[b][1]))
                    elif b not in seen: seen.add(b); s.append(b)
            runs.append((O[i][1]['layer'], sum(G.tlen(O[a][1]) for a in c), tv, len(tp)))
        R[net] = {'pads': len(P), 'stacks': len({site(v) for v in V}), 'vias': len(V), 'runs': len(runs),
                  'short': [r for r in runs if not r[3] and r[1] < 1.5], 'spare': spare}
    return R


def total(R):
    s, h, p = sum(r['stacks'] for r in R.values()), sum(len(r['short']) for r in R.values()), sum(len(r['spare']) for r in R.values())
    return s, h, p, 4 * s + 3 * h + 4 * p


if __name__ == '__main__':
    for f in [x for x in sys.argv[1:] if x.endswith('.json')]:
        M = J.load(HERE + '/model_base.json'); r = json.load(open(f)); M['tracks'], M['vias'] = r['tracks'], r['vias']
        for v in M['vias']: v['span'] = G.span(v)
        R = measure(M); s, h, p, c = total(R)
        print('%-28s stacks %d  vias %d  runs %d  short %d  spare %d  COST %d' % (f, s, sum(r['vias'] for r in R.values()), sum(r['runs'] for r in R.values()), h, p, c))
        if '--list' in sys.argv:
            for n, r in sorted(R.items(), key=lambda k: -k[1]['stacks']):
                print('   %-14s pads %d stacks %d runs %d short %d spare %d' % (n, r['pads'], r['stacks'], r['runs'], len(r['short']), len(r['spare'])))
