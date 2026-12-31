"""silk_fix1.py -- silkscreen gate for fix 1 (rev3_silk.full_check + LD6 dot), read-only.  python -B silk_fix1.py

Inputs (tools/route/x2_label_swap/geom.py on the CURRENT PcbDoc 704a641b, which already carries the Rev 3 silk):
  geom_saved.json  overlay + pads of final/model_saved.json (the board as it is)
  geom_fix1.json   overlay + pads of model_fix1.json (LD6 pads moved); LD6's own overlay (its cathode dot arc) is
                   moved here by the plan's (dx, dy), as FabB3_Fix1 moves it with the part.
geom.py writes pad openings with its own table (0.05, U2 0.035, U1 0, X3 0.04); the plan's new rules (LD6, R84: 0) are
applied to the 'opening' metric here, and the check is also run with the old 0.05 (stricter) to show it passes either way.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'silk'))
import rev3_silk as S  # noqa: E402

PLAN = json.load(open(os.path.join(HERE, 'fix1_plan.json')))


def load(name, plan=None, rules=True):
    G = json.load(open(os.path.join(HERE, name)))
    for p in G['pads']:
        p['cu'] = [p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2]
    if plan:
        mv = {m['ref']: (m['dx'], m['dy']) for m in plan['moves']}
        for s in G['tracks']:
            d = mv.get(s['ref'])
            if d:
                s['x1'] += d[0]; s['x2'] += d[0]; s['y1'] += d[1]; s['y2'] += d[1]
        for a in G['arcs']:
            d = mv.get(a['ref'])
            if d:
                a['cx'] += d[0]; a['cy'] += d[1]
        if rules:
            zero = {r['scope'].split("'")[1]: r['expansion_mm'] for r in plan['mask_rules']}
            for p in G['pads']:
                if p['ref'] in zero:
                    e = zero[p['ref']]
                    p['mask'] = [p['cu'][0] - e, p['cu'][1] - e, p['cu'][2] + e, p['cu'][3] + e]
    return G


def dot_report(G, owner='LD6', kpad='K'):
    a = [x for x in G['arcs'] if x['ref'] == owner]
    assert len(a) == 1, a
    a = a[0]
    near = []
    for p in G['pads']:
        if p['side'] == 'Top':
            near.append((S.circ_box(a['cx'], a['cy'], 0.0, p['cu']) - S.DOT_R, '%s-%s' % (p['ref'], p['pad'])))
    near.sort()
    T = S.shown_texts(G, {})
    out = {'dot': (round(a['cx'], 4), round(a['cy'], 4)), 'nearest_cu': [(round(g, 4), w) for g, w in near[:3]],
           'k_is_nearest': near[0][1] == '%s-%s' % (owner, kpad), 'lead': round(near[1][0] - near[0][0], 4)}
    for metric in ('copper', 'opening'):
        gs = S.dot_gaps(G, a['cx'], a['cy'], owner, T, metric)
        w = S.worst([g for g in gs if g[2] > 0])
        out['worst_' + metric] = (round(w[0], 4), w[1], w[2])
    return out


def label_report(G, text='LD6'):
    T = S.shown_texts(G, {})
    t = [u for u in T if u['text'] == text and u['kind'] == 'free']
    assert len(t) == 1
    out = {'at': (round(t[0]['x'], 4), round(t[0]['y'], 4))}
    for metric in ('copper', 'opening'):
        gs = S.text_gaps(G, t[0], [u for u in T if u['idx'] != t[0]['idx']], metric)
        w = S.worst([g for g in gs if g[2] > 0])
        out['worst_' + metric] = (round(w[0], 4), w[1], w[2])
    return out


def main():
    cases = [('saved', load('geom_saved.json')),
             ('fix1 (rules applied)', load('geom_fix1.json', PLAN, True)),
             ('fix1 (old 0.05 openings)', load('geom_fix1.json', PLAN, False))]
    base = None
    ok = True
    for name, G in cases:
        T = S.shown_texts(G, {})
        res = {m: S.full_check(G, T, m) for m in ('copper', 'opening')}
        if base is None:
            base = res
        new = {m: [f for f in res[m] if f not in base[m]] for m in res}
        d, lab = dot_report(G), label_report(G)
        print('%-26s fails copper %d opening %d | new vs saved: copper %d opening %d' % (
            name, len(res['copper']), len(res['opening']), len(new['copper']), len(new['opening'])))
        for m in new:
            for f in new[m]:
                print('    NEW', m, f)
        print('    LD6 dot %s nearest %s  K nearest=%s lead %.4f  worst copper %s  opening %s' % (
            d['dot'], d['nearest_cu'][:2], d['k_is_nearest'], d['lead'], d['worst_copper'], d['worst_opening']))
        print('    LD6 label %s worst copper %s  opening %s' % (lab['at'], lab['worst_copper'], lab['worst_opening']))
        ok = ok and not new['copper'] and not new['opening'] and d['k_is_nearest'] and d['worst_opening'][0] >= 0.254 - 1e-4
    print('SILK PASS' if ok else 'SILK FAIL')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
