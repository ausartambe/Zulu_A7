"""(2) shorts and clearance, (3) holes, (4) edge, for a model.  python -B clear.py MODEL [--saved]"""
import sys, math, collections, json
from gl import *
def run(M, unit):
    obs, _ = build(M, True, unit); viol, tight, hist = [], [], collections.Counter()
    for L in STACK:
        o = obs[L]
        for i, j in pairs(o):
            a, b = o[i], o[j]
            if a.uid == b.uid or (a.net == b.net and a.net): continue
            r = rule(a.net, b.net, L); rr = {0.09: 35433, 0.10: 39370, 0.20: 78740}[r] * U if unit else r
            g = gap(a, b)
            if g < rr - 1e-10: viol.append((g - rr, g, r, L, a, b))
            if g < r + 0.0005: tight.append((g, r, L, a, b)); hist[(r, SH[L])] += 1
    return viol, tight, hist, obs
def fmt(g, r, L, a, b): return '%s %.6f (rule %.2f) %s %s | %s %s' % (SH[L], g, r, a.net or '-', a.lab, b.net or '-', b.lab)
if __name__ == '__main__':
    f = sys.argv[1]; M = json.load(open(f)); unit = '--saved' in sys.argv
    if unit: M, same = as_saved(M); print('objects kept from base (tracks, vias):', same)
    v, t, h, obs = run(M, unit)
    print(f, 'saved-units' if unit else 'raw', 'violations', len(v), 'within +0.0005:', len(t), dict(h))
    for x in sorted(v, key=lambda x: x[0])[:60]: print('  %.6f under: ' % -x[0], fmt(*x[1:]))
    # holes
    H = []
    for q in TP:
        if q['drill']:
            if q['drill'][0] == 'oval': w, hh = float(q['drill'][1]), float(q['drill'][2]); H.append(([(q['x'], q['y'] - (hh - w) / 2), (q['x'], q['y'] + (hh - w) / 2)], w / 2, 0, 5, q['ref'] + '-' + q['pad'], q['net']))
            else: H.append(([(q['x'], q['y'])], float(q['drill'][0]) / 2, 0, 5, q['ref'] + '-' + q['pad'], q['net']))
    for w in M['vias']: H.append(([(w['x'], w['y'])], w['hole'] / 2, STACK.index(w['span'][0]), STACK.index(w['span'][-1]), 'via', w['net']))
    H.sort(key=lambda a: a[0][0][0]); bad = []; low = []; stacks = collections.Counter(); nearax = []; proj = []
    for i, a in enumerate(H):
        for b in H[i + 1:]:
            if b[0][0][0] - a[0][0][0] > 1.6: break
            sh = min(a[3], b[3]) - max(a[2], b[2])
            d = min(pt_seg(*p, *a[0][0], *a[0][-1]) for p in b[0]); d = min(d, min(pt_seg(*p, *b[0][0], *b[0][-1]) for p in a[0]))
            g = d - a[1] - b[1]
            if sh < 0:
                if g < 0 and a[5] != b[5]: proj.append((round(d, 4), a, b))
                continue
            if d < 1e-9 and sh == 0: stacks[(a[2], a[3], b[2], b[3])] += 1; continue
            if g < 0.24 - 1e-9: bad.append((g, a, b))
            elif g < 0.2405: low.append((g, a, b))
    print('hole pairs under 0.24:', len(bad), ' 0.24..0.2405:', len(low), 'stacks', dict(stacks), 'foreign-net projected overlaps (no common layer)', len(proj))
    for g, a, b in sorted(bad, key=lambda x: x[0])[:20]: print('   ', round(g, 6), a, b)
    for g, a, b in sorted(low, key=lambda x: x[0])[:8]: print('   low', round(g, 6), a[4:], a[0], b[4:], b[0])
    # edge
    e = []
    for L in STACK:
        for o in obs[L]:
            d = min(o.bb[0], o.bb[1], 68.58 - o.bb[2], 25.4 - o.bb[3])
            if d < 0.40 - 1e-7: e.append((round(d, 5), SH[L], o.k, o.net, o.lab))
    print('copper nearer than 0.40 to the edge:', len(e), collections.Counter((x[2]) for x in e))
    for x in sorted(e): print('   ', x) if x[2] != 'p' else None
    # foreign copper / own copper to plated hole walls and to slots
    n = []
    TH = [h for h in H if h[4] != 'via']
    for L in STACK:
        for o in obs[L]:
            if o.k == 'p': continue
            for h in TH:
                hx = O('h', h[5], h[0], h[1], None, -1, h[4]); g = gap(o, hx)
                if o.net != h[5] and g < 0.32: n.append((round(g, 4), SH[L], o.net, o.lab, h[4]))
    print('foreign copper nearer than 0.32 to a plated hole wall:', len(n)); [print('   ', x) for x in sorted(n)[:12]]
