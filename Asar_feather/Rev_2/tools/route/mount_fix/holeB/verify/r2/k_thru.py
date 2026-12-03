"""NO-PLUG rule, own code, whole board: no through via land touching an SMD pad (any net); through-via land >= 0.0762
from SMD pad copper and hole >= 0.10 from the pad's mask opening; plus every via (any type) now inside a MOVED pad."""
# 2026-12-02 privacy fix (public repository): the local absolute paths are computed at run time, not written.
import os as _os
_ASAR = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', '..', '..', '..')).replace(chr(92), '/') + '/'   # Asar_feather/
import sys
from g import REV, jl, S, dist, rect_pts, Grid
EXP = {'R130': 0.035, 'R133': 0.035, 'C3': 0.02, 'U2': 0.035, 'U1': 0.0, 'X3': 0.04}
HERE = _ASAR + 'Rev_2/tools/route/mount_fix/holeB/verify/r2'
rev = int(sys.argv[1]) if len(sys.argv) > 1 else 2
B = jl(REV[rev]['base']); A = jl('%s/placed_rev%d.json' % (HERE, rev)); parts = jl(REV[rev]['d'] + '/parts.json')
moved = {p['ref'] for p in parts}
def run(M, tag):
    bad = []
    pads = []
    for p in M['pads']:
        if p['drill']:
            continue
        for L in p['layers']:
            cu = S([(p['x'], p['y'])], p['w'] / 2) if p['shape'] == 'circle' else S(rect_pts(p['x'], p['y'], p['w'], p['h']), 0)
            e = EXP.get(p['ref'], 0.05)
            op = S([(p['x'], p['y'])], p['w'] / 2 + e) if p['shape'] == 'circle' else S(rect_pts(p['x'], p['y'], p['w'], p['h'], e), 0)
            cu.meta.update(p=p, L=L, op=op); pads.append(cu)
    G = Grid(pads, 0.5)
    inmoved = []
    for v in M['vias']:
        land = S([(v['x'], v['y'])], v['size'] / 2); hole = S([(v['x'], v['y'])], v['hole'] / 2)
        thru = v['span'][0] == 'Top Layer' and v['span'][-1] == 'Bottom Layer'
        for c in G.near(land, 0.3):
            if c.L not in (v['span'][0], v['span'][-1]):
                continue
            dl = dist(land, c); dh = dist(hole, c.op)
            if c.p['ref'] in moved and dl <= 0:
                inmoved.append(('%s-%s %s' % (c.p['ref'], c.p['pad'], c.p['net']), v['net'], v['x'], v['y'], v['size'], v['span'][0], v['span'][-1]))
            if thru and (dl < 0.0762 - 1e-6 or dh < 0.10 - 1e-6):
                bad.append((round(dl, 4), round(dh, 4), '%s-%s %s' % (c.p['ref'], c.p['pad'], c.p['net']), v['net'], v['x'], v['y']))
    print('[%s] through vias touching / too close to SMD pads: %d %s' % (tag, len(bad), sorted(bad)[:6]))
    print('[%s] vias in/touching the moved parts pads: %s' % (tag, sorted(set(inmoved))))
run(B, 'base '); run(A, 'after')
