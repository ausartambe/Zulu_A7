"""Signals of a route.py trial for make_plan.py (go.sh sets C_MODULE, C_CONFIG and C_SIGNALS)."""
import json
import os
import configs
ME = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/')
CONFIG = os.environ.get('C_CONFIG') or configs.CHOSEN
_cf = configs.CONFIGS[CONFIG]
with open(os.environ.get('C_SIGNALS')) as _f:
    _j = json.load(_f)


def merge(tr):
    """collinear neighbours with nothing else at their joint become one track"""
    tr = [dict(t) for t in tr]
    while True:
        ends = {}
        for i, t in enumerate(tr):
            for e in ((t['x1'], t['y1']), (t['x2'], t['y2'])):
                ends.setdefault((t['net'], t['layer'], t['w'], round(e[0], 4), round(e[1], 4)), []).append(i)
        for (n, l, w, x, y), q in ends.items():
            if len(q) != 2 or q[0] == q[1]:
                continue
            a, b = tr[q[0]], tr[q[1]]
            far = lambda t: (t['x2'], t['y2']) if abs(t['x1'] - x) + abs(t['y1'] - y) < 1e-3 else (t['x1'], t['y1'])
            p, r = far(a), far(b)
            c, s = (p[0] - x) * (r[1] - y) - (p[1] - y) * (r[0] - x), (p[0] - x) * (r[0] - x) + (p[1] - y) * (r[1] - y)
            if abs(c) < 1e-6 and s < 0:
                tr = [t for i, t in enumerate(tr) if i not in q] + [dict(a, x1=p[0], y1=p[1], x2=r[0], y2=r[1])]
                break
        else:
            return tr


tracks = merge(_j['tracks'] + list(_cf.get('tracks', ())))
vias = _j['vias'] + list(_cf.get('vias', ()))
DROP, KEEP = list(_cf['drop']), list(_cf.get('keep', ()))
