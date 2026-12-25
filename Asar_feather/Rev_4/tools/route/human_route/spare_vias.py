"""spare_vias.py RESULT -- vias of signal nets that no pad-to-pad connection needs (after removal every pad stays joined), with the
copper that hangs on each layer they touch"""
# Asar Feather Rev 4 port (2026-12-23) of Zulu_A7_Fab_B/Rev_7/tools/route/human_route/spare_vias.py; power nets from judge.POWER
import collections, json, math, os, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/'); sys.path.insert(0, HERE)
import judge as J
G = J.G
M = J.load(HERE + '/model_base.json'); r = json.load(open(sys.argv[1])); M['tracks'] = r['tracks']; M['vias'] = r['vias']
for v in M['vias']: v['span'] = G.span(v)
SKIP = {'GND', 'VCC3V3', 'GNDADC'} | set(J.POWER)        # Asar: J.WMAX holds every net, the power nets are J.POWER
by = collections.defaultdict(lambda: ([], [], []))
for i, k in enumerate(('pads', 'tracks', 'vias')):
    for o in M[k]:
        if o['net'] and o['net'] not in SKIP: by[o['net']][i].append(o)
def lays(k, o): return G.pad_layers(o) if k == 'p' else [o['layer']] if k == 't' else o['span']
for net, (P, T, V) in sorted(by.items()):
    O = [('p', o) for o in P] + [('t', o) for o in T] + [('v', o) for o in V]
    adj = collections.defaultdict(set)
    for i in range(len(O)):
        for j in range(i):
            if set(lays(*O[i])) & set(lays(*O[j])) and G.gap(O[i][0], O[i][1], O[j][0], O[j][1]) <= 1e-4: adj[i].add(j); adj[j].add(i)
    def pads_joined(drop):
        if len(P) < 2: return True
        s = [0]; seen = {0} | drop
        while s:
            for b in adj[s.pop()]:
                if b not in seen: seen.add(b); s.append(b)
        return all(i in seen for i in range(len(P)))
    for q in range(len(P) + len(T), len(O)):
        if pads_joined({q}):
            v = O[q][1]; same = [w for w in V if w is not v and math.hypot(w['x'] - v['x'], w['y'] - v['y']) < 1e-3]
            print(net, (v['x'], v['y']), v['span'][0], '-', v['span'][-1], 'hole', v['hole'], '| stack:', [(w['span'][0] + '-' + w['span'][-1]) for w in same], '| on layers:',
                  {l: [(round(t['x1'], 3), round(t['y1'], 3), round(t['x2'], 3), round(t['y2'], 3)) for t in T if t['layer'] == l and G.gap('t', t, 'v', v) <= 1e-4] for l in v['span']},
                  'pad', [p['ref'] + '-' + p['pad'] for p in P if G.gap('p', p, 'v', v) <= 1e-4])
