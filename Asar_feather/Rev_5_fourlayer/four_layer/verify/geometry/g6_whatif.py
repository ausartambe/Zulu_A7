"""Part 6: what blocks A4's Bottom at the binding cuts, and how much capacity a 4-layer re-placement of the Bottom
passives would free (band 0.25 and min-cut strip +-0.5, clr 0.09 and 3 mil)."""
import sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from g2_cut import M, GONE, pad_obs, track_obs, via_obs_a4, capacity, mst_cross, interval_on_line, WD  # noqa
from g4_mincut import mincut  # noqa
kept = lambda n: n not in GONE
refpad = {}
for p in M['pads']:
    refpad[(p['x'], p['y'])] = p['ref']
def pad_obs_ref(layer, drop):
    out = []
    for p in M['pads']:
        if not (layer in p['layers'] or len(p['layers']) > 2): continue
        if drop(p): continue
        if p['shape'] == 'circle': out.append({'k': 'circle', 'x': p['x'], 'y': p['y'], 'r': p['w'] / 2, 'net': p['net']})
        else: out.append({'k': 'rect', 'x': p['x'], 'y': p['y'], 'hw': p['w'] / 2, 'hh': p['h'] / 2, 'net': p['net']})
    return out
for X in (32.0, 30.0, 21.0):
    blockers = collections.Counter()
    for p in M['pads']:
        if not ('Bottom Layer' in p['layers'] or len(p['layers']) > 2): continue
        if abs(p['x'] - X) < p['w'] / 2 + 0.25 + 0.13: blockers[p['ref']] += 1
    bp = lambda p: p['layers'] == ['Bottom Layer'] and p['ref'][:1] in ('C', 'R', 'L') and not (19.4 < p['x'] < 29.4 and 6.4 < p['y'] < 16.5)
    d = mst_cross(X, GONE - {'GND', 'VCC3V3'})[1]
    print('x=%.0f Bottom parts within reach: %s ; MST demand %.1f' % (X, dict(blockers), d))
    for clr in (0.09, 0.0762):
        for name, drop in (('as placed', lambda p: False), ('Bottom passives outside U1 removed', bp)):
            b0 = capacity(pad_obs_ref('Bottom Layer', drop) + track_obs('Bottom Layer', kept), X, clr, 0.25)[0]
            b2 = capacity(pad_obs_ref('Bottom Layer', drop) + track_obs('Bottom Layer', kept) + via_obs_a4('Bottom Layer'), X, clr, 0.25)[0]
            t0 = capacity(pad_obs_ref('Top Layer', lambda p: False) + track_obs('Top Layer', kept), X, clr, 0.25)[0]
            t2 = capacity(pad_obs_ref('Top Layer', lambda p: False) + track_obs('Top Layer', kept) + via_obs_a4('Top Layer'), X, clr, 0.25)[0]
            m2 = sum(mincut(pad_obs_ref(l, drop if l == 'Bottom Layer' else (lambda p: False)) + track_obs(l, kept) + via_obs_a4(l), X, 0.5, clr, 0.30, 22.56)
                     for l in ('Top Layer', 'Bottom Layer'))
            print('   clr %.4f %-36s band: V0 T%d+B%d=%d  V2 T%d+B%d=%d (q %.2f, x1.108 %.2f) ; min-cut V2 %d (q %.2f)' % (
                clr, name, t0, b0, t0 + b0, t2, b2, t2 + b2, d / (t2 + b2), 1.108 * d / (t2 + b2), m2, d / m2))
