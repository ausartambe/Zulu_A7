"""Planner A: counts of a twin plan (tracks / vias removed and added, vias by span, per net, track length added /
removed per JTAG net).   python -B tools/route/rev4/jtag/A/summ.py <plan.json>"""
import json
import math
import sys
from collections import Counter

STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
AB = {'Top Layer': 'Top', 'L2-GND': 'L2', 'L3-SIG': 'L3', 'L4-SIG': 'L4', 'L5-VCC3V3': 'L5', 'Bottom Layer': 'Bot'}


def sp(v):
    if 'span' in v and v['span']:
        return AB[v['span'][0]] + '-' + AB[v['span'][-1]]
    return AB[v['from']] + '-' + AB[v['to']]


def kind(s):
    return {'Top-Bot': 'through', 'L3-L4': 'buried'}.get(s, 'laser')


P = json.load(open(sys.argv[1]))
tl = lambda t: math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1'])  # noqa: E731
print('tracks removed %d, added %d' % (len(P['remove']), len(P['tracks'])))
print('vias removed %d %s' % (len(P['remove_vias']), dict(Counter(sp(v) for v in P['remove_vias']))))
print('vias added   %d %s' % (len(P['vias']), dict(Counter(sp(v) for v in P['vias']))))
rk = Counter(kind(sp(v)) for v in P['remove_vias'])
ak = Counter(kind(sp(v)) for v in P['vias'])
print('by kind: removed %s added %s; laser delta %+d, through added %d (net %+d), buried net %+d' % (
    dict(rk), dict(ak), ak['laser'] - rk['laser'], ak['through'], ak['through'] - rk['through'], ak['buried'] - rk['buried']))
nets = sorted({o['net'] for o in P['remove'] + P['tracks'] + P['remove_vias'] + P['vias']})
print('nets touched %d: %s' % (len(nets), ' '.join(nets)))
for n in nets:
    rt = [t for t in P['remove'] if t['net'] == n]
    at = [t for t in P['tracks'] if t['net'] == n]
    rv = [v for v in P['remove_vias'] if v['net'] == n]
    av = [v for v in P['vias'] if v['net'] == n]
    print('  %-8s tracks -%d (%.2f mm) +%d (%.2f mm); vias -%d %s +%d %s' % (
        n, len(rt), sum(map(tl, rt)), len(at), sum(map(tl, at)), len(rv), dict(Counter(sp(v) for v in rv)), len(av),
        dict(Counter(sp(v) for v in av))))
