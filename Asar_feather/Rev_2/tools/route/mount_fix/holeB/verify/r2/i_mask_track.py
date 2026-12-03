"""Outer-layer tracks of another net next to a pad's mask opening (not a DRC rule; registration exposure risk).
New tracks after vs the whole base board distribution, Rev 2."""
# 2026-12-02 privacy fix (public repository): the local absolute paths are computed at run time, not written.
import os as _os
_ASAR = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', '..', '..', '..')).replace(chr(92), '/') + '/'   # Asar_feather/
import collections

from g import REV, S, Grid, dist, jl, key_t, rect_pts

HERE = _ASAR + 'Rev_2/tools/route/mount_fix/holeB/verify/r2'
EXP = {'R130': 0.035, 'R133': 0.035, 'C3': 0.02, 'U2': 0.035, 'U1': 0.0, 'X3': 0.04}


def run(M, only_new=None):
    out = []
    for side in ('Top Layer', 'Bottom Layer'):
        ops = []
        for p in M['pads']:
            if side in (p['layers'] or []) and not (p['ref'] == 'X2' and not p['pad']):
                e = EXP.get(p['ref'], 0.05)
                sh = S([(p['x'], p['y'])], p['w'] / 2 + e) if p['shape'] == 'circle' else S(rect_pts(p['x'], p['y'], p['w'], p['h'], e), 0)
                sh.meta.update(p=p)
                ops.append(sh)
        G = Grid(ops, 0.5)
        for t in M['tracks']:
            if t['layer'] != side:
                continue
            if only_new is not None and only_new[key_t(t)]:
                continue
            ts = S([(t['x1'], t['y1']), (t['x2'], t['y2'])], t['w'] / 2)
            for o in G.near(ts, 0.2):
                p = o.p
                if p['net'] == t['net']:
                    continue
                d = dist(ts, o)
                if d < 0.10:
                    out.append((round(d, 4), side[:3], '%s (%.3f,%.3f)-(%.3f,%.3f) w%.3f' % (t['net'], t['x1'], t['y1'], t['x2'], t['y2'], t['w']), '%s-%s %s' % (p['ref'], p['pad'], p['net'])))
    return sorted(set(out))


B = jl(REV[2]['base'])
A = jl(HERE + '/placed_rev2.json')
bt = collections.Counter(key_t(t) for t in B['tracks'])
base = run(B)
print('base: other-net outer tracks within 0.10 of a pad mask opening: %d; < 0.05: %d; < 0.075: %d' % (len(base), sum(1 for b in base if b[0] < 0.05), sum(1 for b in base if b[0] < 0.075)))
print('  base smallest:', base[:6])
new = run(A, bt)
print('NEW tracks within 0.10 of an other-net opening:')
for n in new:
    print('   ', n)
