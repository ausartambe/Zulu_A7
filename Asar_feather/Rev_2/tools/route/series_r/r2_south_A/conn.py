"""Whole-board open connections (route_conn islands) on model_base and model_placed at EPS +1e-4, -0.01, -0.02
(strict: every joint must overlap >= 0.02 mm, the judge's strict.py rule), plus off-45 tracks board-wide.
    python conn.py"""
import math
from common import *
import route_conn as C


def opens(M):
    I = C.islands(M)
    return {n: sum(1 for i in v if i['pads']) - 1 for n, v in I.items() if sum(1 for i in v if i['pads']) > 1}


def off45(M):
    k = 0
    for t in M['tracks']:
        dx, dy = t['x2'] - t['x1'], t['y2'] - t['y1']
        if math.hypot(dx, dy) < 1e-9: continue
        a = math.degrees(math.atan2(dy, dx)) % 45
        k += min(a, 45 - a) > 0.05
    return k


base = load(os.path.join(SR, 'model_base.json'))
r1 = load(os.path.join(SR, 'merged', 'model_placed.json'))
pl = load(os.path.join(HERE, 'model_placed.json'))
bad = 0
for eps in (1e-4, -0.01, -0.02):
    C.EPS = eps
    ob, o1, op = opens(base), opens(r1), opens(pl)
    bad += sum(op.values())
    print('EPS %+.4f  base opens %d %s | round-1 merged %d %s | r2_south_A %d %s' % (eps, sum(ob.values()), ob, sum(o1.values()), o1, sum(op.values()), op))
print('off-45 tracks board-wide: base %d, round-1 merged %d, r2_south_A %d' % (off45(base), off45(r1), off45(pl)))
sys.exit(1 if bad else 0)
