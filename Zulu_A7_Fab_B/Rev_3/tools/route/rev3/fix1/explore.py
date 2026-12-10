"""explore.py -- option scan for fix 1 (mask rules x LD6 translation), sliver.py geometry, read-only.
python -B explore.py"""
import copy, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sliver as S

P0 = S.read_pcb(S.PCB)
M0 = json.load(open(os.path.join(HERE, '..', 'final', 'model_saved.json')))
BOX = (29.0, 18.0, 38.5, 23.0)
WATCH = {'LD6', 'R84', 'R136'}


def rules(P, e):
    P = copy.deepcopy(P)
    add = [dict(NAME='SolderMaskExpansion_%s' % r, SCOPE1EXPRESSION="InComponent('%s')" % r, SCOPE2EXPRESSION='All',
                EXPANSION='%.6fmil' % (v / 0.0254), PRIORITY='0', ENABLED='TRUE') for r, v in e.items()]
    P['mask_rules'] = add + P['mask_rules']
    return P


def moved(M, mv):
    M = copy.deepcopy(M)
    for p in M['pads']:
        if p['ref'] in mv:
            p['x'] += mv[p['ref']][0]; p['y'] += mv[p['ref']][1]
    return M


def scan(name, e, mv):
    P = rules(P0, e)
    M = moved(M0, mv)
    O, _, _ = S.build(M, P)
    rows, _ = S.webs(O, 0.2, BOX)
    rel = [r for r in rows if r[2].split('-')[0] in WATCH | {'X1'} or r[5].split('-')[0] in WATCH | {'X1'}]
    rel = [r for r in rel if not (r[2].startswith('X1-') and r[5].startswith('X1-'))]
    mn = min(r[0] for r in rel)
    print('%-34s min %.4f  ' % (name, mn) + '  '.join('%s/%s %.4f' % (r[2], r[5], r[0]) for r in rel[:6]))


scan('as saved', {}, {})
scan('O1 rules LD6,R84,X1 = 0', {'LD6': 0, 'R84': 0, 'X1': 0}, {})
scan('O1b rules LD6,X1 = 0', {'LD6': 0, 'X1': 0}, {})
for dy in (-0.02, -0.025, -0.03, -0.035, -0.04):
    scan('M rules LD6,R84=0, LD6 dy %+.3f' % dy, {'LD6': 0, 'R84': 0}, {'LD6': (0, dy)})
for dx in (-0.01, 0.01, 0.02):
    scan('M rules LD6,R84=0, LD6 (%+.2f,-0.03)' % dx, {'LD6': 0, 'R84': 0}, {'LD6': (dx, -0.03)})
for e in (0.01, 0.0125):
    for dy in (-0.03, -0.035):
        scan('LD6 e=%.4f R84 0, dy %+.3f' % (e, dy), {'LD6': e, 'R84': 0}, {'LD6': (0, dy)})
print('-- LD6 translation alone, every expansion as on the board (fine scan around the optimum)')
best = None
for i in range(0, 13):
    dy = round(-0.035 - 0.0025 * i, 4)
    P = rules(P0, {})
    O, _, _ = S.build(moved(M0, {'LD6': (0, dy)}), P)
    rows, _ = S.webs(O, 0.2, BOX)
    rel = [r for r in rows if r[2].startswith('LD6') or r[5].startswith('LD6')]
    if best is None or rel[0][0] > best[0]:
        best = (rel[0][0], dy, rel[0][2], rel[0][5])
print('best min LD6 web %.4f at dy %+.4f (%s/%s): no LD6 translation reaches 0.10, let alone 0.11' % best)
