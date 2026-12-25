"""the saved board against the planned model: python -B compare_saved.py SAVED.json PLAN.json [BASE.json for pads]"""
# Asar Feather Rev 4 port (2026-12-23) of Zulu_A7_Fab_B/Rev_7/tools/route/human_route/compare_saved.py; pads are checked against the base (= Rev 3 board cb7d230a)
import json, os, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/')
S, P, B = [json.load(open(x)) for x in (sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else HERE + '/model_base.json')]
def near(a, b, tol=0.0011):
    """multiset match within 1 um per coordinate"""
    g = collections.defaultdict(list)
    for x in b: g[x[0]].append(list(x[1]))
    miss, worst = [], 0.0
    for k, c in a:
        best = min(((max(abs(p - q) for p, q in zip(c, d)), i) for i, d in enumerate(g[k])), default=(9, -1))
        if best[0] > tol: miss.append((k, c, round(best[0], 5)))
        else: worst = max(worst, best[0]); g[k].pop(best[1])
    return miss, [(k, d) for k, v in g.items() for d in v], worst
def T(M):
    r = []
    for t in M['tracks']:
        a, b = sorted([(t['x1'], t['y1']), (t['x2'], t['y2'])], key=lambda p: (round(p[0], 4), round(p[1], 4)))
        r.append(((t['net'], t['layer'], round(t['w'], 3)), a + b))
    return r
sp = lambda v: (v['span'][0], v['span'][-1]) if 'span' in v else (v['from'], v['to'])
V = lambda M: [((v['net'],) + sp(v) + (round(v['size'], 3), round(v['hole'], 3)), (v['x'], v['y'])) for v in M['vias']]
A = lambda M: [((p['ref'], p['pad'], p['net'], p['shape'], p['drill']), (p['x'], p['y'], p['w'], p['h'])) for p in M['pads']]
bad = 0
for n, f, X in (('tracks', T, P), ('vias', V, P), ('pads (against Rev 3)', A, B)):
    m, e, w = near(f(S), f(X)); bad += len(m) + len(e)
    print('%-22s saved %d plan %d  not in plan %d  missing %d  largest shift %.5f mm' % (n, len(f(S)), len(f(X)), len(m), len(e), w))
    for x in m[:5]: print('   saved only', x)
    for x in e[:5]: print('   plan only ', x)
print('outline', S['board'] == B['board'], 'planes', S['planes'] == B['planes'])
print('SAME' if not bad else 'DIFFERENT'); sys.exit(bool(bad))
