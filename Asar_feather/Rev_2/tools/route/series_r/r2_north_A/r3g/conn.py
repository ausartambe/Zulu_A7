"""Whole-board open connections (route_conn islands) on model_base and on model_placed, at the default EPS and at the
judge's strict EPS -0.02 (every joint must overlap by >= 0.02 mm), plus off-45 tracks board-wide before / after.
    python conn.py"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', '..', '..'))
import route_conn as C  # noqa: E402


def opens(M):
    I = C.islands(M)
    return {n: sum(1 for i in v if i['pads']) - 1 for n, v in I.items() if sum(1 for i in v if i['pads']) > 1}


def off45(M):
    k = 0
    for t in M['tracks']:
        dx, dy = t['x2'] - t['x1'], t['y2'] - t['y1']
        if math.hypot(dx, dy) < 1e-9:
            continue
        a = math.degrees(math.atan2(dy, dx)) % 45
        k += min(a, 45 - a) > 0.05
    return k


base = json.load(open(os.path.join(HERE, '..', 'model_base.json')))
pl = json.load(open(os.path.join(HERE, 'model_placed.json')))
for eps in (1e-4, -0.01, -0.02):
    C.EPS = eps
    ob, op = opens(base), opens(pl)
    print('EPS %+.4f  base opens %d %s | merged opens %d %s' % (eps, sum(ob.values()), ob, sum(op.values()), op))
print('off-45 tracks board-wide: base %d, merged %d' % (off45(base), off45(pl)))
C.EPS = 1e-4
ob, op = opens(base), opens(pl)
sys.exit(1 if sum(op.values()) else 0)
