"""explore2d.py -- 2-D scan of an LD6 translation alone (board expansions unchanged): best achievable LD6 web. Read-only."""
import json, os, sys, copy
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sliver as S
P = S.read_pcb(S.PCB)
M0 = json.load(open(os.path.join(HERE, '..', 'final', 'model_saved.json')))
O0, _, _ = S.build(M0, P)
others = [o for o in O0['Top'] if o['ref'] not in ('LD6', 'R136') and abs(o['x'] - 35.5) < 4 and abs(o['y'] - 20) < 4]
best = []
for ix in range(-20, 21):
    dx = ix * 0.02
    for iy in range(-15, 8):
        dy = iy * 0.01
        M = copy.deepcopy(M0)
        M['pads'] = [dict(p, x=p['x'] + dx, y=p['y'] + dy) if p['ref'] == 'LD6' else p for p in M0['pads'] if p['ref'] == 'LD6']
        O, _, _ = S.build(M, P, check_sizes=False) if False else (None, None, None)
        L = []
        for p in M['pads']:
            rec = P['pads'][(p['ref'], p['pad'])]
            core, r, kind = S.opening(rec, 'Top', p['x'], p['y'], 0.05)
            L.append(dict(core=core, r=r, name=p['pad']))
        g = min((S.gap(a, b), a['name'] + '/' + b['ref'] + '-' + b['pad']) for a in L for b in others)
        best.append((round(g[0], 4), round(dx, 2), round(dy, 2), g[1]))
best.sort(reverse=True)
print('LD6 translation alone (dx -0.40..+0.40 step 0.02, dy -0.15..+0.07 step 0.01), board expansions, R136 ignored (as if moved away): top 5 min webs')
for b in best[:5]:
    print('  min %.4f at dx %+.2f dy %+.2f (%s)' % b)
