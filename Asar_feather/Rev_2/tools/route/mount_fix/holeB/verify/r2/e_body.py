"""Check 3 (bodies), own measurement on body_check's body model (datasheet box centred on the pad extent, turned by
the comps rotation; connectors from body_mech offsets). comps patched from parts.json (rotation and side).
  - body nominal / max-tolerance distance from hole B centre (>= 2.50)
  - every pair involving a moved part: body-body (nominal >= 0.10, max no overlap), body-pad (nominal >= 0.10, max
    no overlap), and >= 0.25 to connector bodies and connector shell / tab pads (X1, X3, X4, X5)
  - whole-board body_check finding list, base vs after (body_check.check is only used for this diff)
"""
# 2026-12-02 privacy fix (public repository): the local absolute paths are computed at run time, not written.
import os as _os
_ASAR = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', '..', '..', '..')).replace(chr(92), '/') + '/'   # Asar_feather/
import copy
import json
import math
import sys

sys.path.insert(0, _ASAR + 'Rev_2/tools')
import body_check as BC  # noqa: E402  (body model data + build())
from g import HOLE_B, REV, jl  # noqa: E402

HERE = _ASAR + 'Rev_2/tools/route/mount_fix/holeB/verify/r2'
rev = int(sys.argv[1]) if len(sys.argv) > 1 else 2
R = REV[rev]
B = jl(R['base'])
A = jl('%s/placed_rev%d.json' % (HERE, rev))
parts = jl(R['d'] + '/parts.json')
D0 = jl(R['comps'])
D1 = copy.deepcopy(D0)
for pt in parts:
    for c in D1['comps']:
        if c['ref'] == pt['ref']:
            assert c['layer'] == pt['from']['layer'].upper() and abs(c['rot'] - pt['from']['rot']) < 1e-6, (c, pt['from'])
            c['rot'] = float(pt['to']['rot'])
            c['layer'] = pt['to']['layer'].upper()
# the designer's comps_after.json must equal mine
Dd = jl(R['d'] + '/comps_after.json')
print('=' * 20, 'Rev', rev, '| designer comps_after == mine:', Dd == D1)


def boxd(pt, b):
    dx = max(b[0] - pt[0], 0, pt[0] - b[2])
    dy = max(b[1] - pt[1], 0, pt[1] - b[3])
    return math.hypot(dx, dy)


def gap(a, b):
    dx = max(a[0] - b[2], b[0] - a[2])
    dy = max(a[1] - b[3], b[1] - a[3])
    if dx < 0 and dy < 0:
        return max(dx, dy)
    return math.hypot(max(dx, 0), max(dy, 0))


PB = BC.build(B, D0)
PA = BC.build(A, D1)
moved = [p['ref'] for p in parts]
print('\n== body distance from hole B centre (nominal / max), base -> after')
for side in ('Top', 'Bottom'):
    for tag, PP in (('base', PB), ('after', PA)):
        near = []
        for ref, P in PP[side].items():
            for b, bt in zip(P['body'], P['bodyt'] or P['body']):
                near.append((round(boxd(HOLE_B, b), 4), round(boxd(HOLE_B, bt), 4), ref))
        near.sort(key=lambda r: r[1])
        print('  %-6s %-5s %s' % (side, tag, near[:5]))
for ref in moved:
    for side in ('Top', 'Bottom'):
        if ref in PA[side] and PA[side][ref]['body']:
            print('  %s body nominal %s max %s' % (ref, [round(v, 4) for v in PA[side][ref]['body'][0]], [round(v, 4) for v in PA[side][ref]['bodyt'][0]]))

print('\n== pairs involving moved parts (same side): gaps < 0.40 listed; FAIL marks')
CONN = {'X1', 'X3', 'X4', 'X5'}
for side in ('Top', 'Bottom'):
    P = PA[side]
    for m in moved:
        if m not in P:
            continue
        M = P[m]
        rows = []
        for o, O in P.items():
            if o.split('[')[0] == m:
                continue
            need = 0.25 if o.split('[')[0] in CONN else 0.10
            for x, xt in zip(M['body'], M['bodyt'] or M['body']):
                for y, yt in zip(O['body'], O['bodyt'] or O['body']):
                    g, gt = gap(x, y), gap(xt, yt)
                    if g < 0.40:
                        rows.append((round(g, 4), round(gt, 4), 'body-body', m, o, '', 'FAIL' if g < need or gt < 0 else ('max<%.2f' % need if gt < need else '')))
                for pb, p in O['pads']:
                    g, gt = gap(x, pb), gap(xt, pb)
                    if g < 0.40:
                        rows.append((round(g, 4), round(gt, 4), 'body-pad', m, o, p['pad'], 'FAIL' if g < need or gt < 0 else ('max<%.2f' % need if gt < need else '')))
            # other bodies over my pads
            for y, yt in zip(O['body'], O['bodyt'] or O['body']):
                for pb, p in M['pads']:
                    g, gt = gap(y, pb), gap(yt, pb)
                    if g < 0.40:
                        rows.append((round(g, 4), round(gt, 4), 'pad-body', m + '-' + p['pad'], o, '', 'FAIL' if g < need or gt < 0 else ('max<%.2f' % need if gt < need else '')))
        for r in sorted(rows):
            print('  %-6s %s' % (side, r))

print('\n== whole-board body_check findings, base vs after (gap 0.10)')
fb = set(BC.check(PB, None, 0.10))
fa = set(BC.check(PA, None, 0.10))
print('  base %d, after %d' % (len(fb), len(fa)))
print('  new:', sorted(fa - fb))
print('  gone:', sorted(fb - fa))
print('  mech_mismatch after:', BC.mech_mismatch(D1))
