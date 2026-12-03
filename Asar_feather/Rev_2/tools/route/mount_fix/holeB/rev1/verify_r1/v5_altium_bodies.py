# Rev 1 copy of the round-1 verifier script (holeB/verify/v5_altium_bodies.py), paths re-pointed to the Rev 1 board / model
# and to holeB/rev1/; logic unchanged. Generated 2026-12-02.
"""Verifier step 3a: Altium's own 3D-body outlines (ShapeBasedComponentBodies6) for the moved parts and their
neighbours, moved with parts.json, checked against the board's ComponentClearance rule (10 mil = 0.254 mm, All/All),
plus the r 2.50 keep-out of those outlines."""
# 2026-12-02 privacy fix (public repository): the local absolute paths are computed at run time, not written.
import os as _os
_ASAR = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', '..', '..', '..')).replace(chr(92), '/') + '/'   # Asar_feather/
from vlib import *
d = load(PCB); C = comps(d)
parts = json.load(open(_ASAR + 'Rev_2/tools/route/mount_fix/holeB/rev1/parts.json'))
mv = {P['ref']: P for P in parts}
bodies = []
for k in ('ShapeBasedComponentBodies6/Data',):
    for r in records(d, k):
        s = r[1][0]
        L = s[0]
        comp = struct.unpack_from('<H', s, 7)[0]
        ref = C[comp]['SOURCEDESIGNATOR'] if comp < len(C) else '-'
        try:
            g = region(s, True)
        except Exception as e:
            print('parse fail', ref, e); continue
        props = g['props']
        pts = g['outline']
        bodies.append(dict(ref=ref, layer=L, pts=pts, sa=props.get('STANDOFFHEIGHT'), oh=props.get('OVERALLHEIGHT'),
                           side=props.get('BODYPROJECTION'), model=props.get('MODEL.NAME', props.get('IDENTIFIER', ''))))
print('bodies decoded', len(bodies))
near = [bb for bb in bodies if min(p[0] for p in bb['pts']) < 10 and max(p[1] for p in bb['pts']) > 11]
for bb in near:
    xs = [p[0] for p in bb['pts']]; ys = [p[1] for p in bb['pts']]
    print('%-5s L%-3d bbox (%.3f,%.3f)-(%.3f,%.3f) n%d proj %s h %s' % (bb['ref'], bb['layer'], min(xs), min(ys), max(xs), max(ys), len(xs), bb['side'], bb['oh']))
# side of each comp
side = {c['SOURCEDESIGNATOR']: c['LAYER'] for c in C}
def moved_pts(bb):
    if bb['ref'] in mv:
        return [xform_pt(p, mv[bb['ref']]) for p in bb['pts']]
    return bb['pts']
polys = []
for bb in bodies:
    pts = moved_pts(bb)
    polys.append((bb['ref'], side.get(bb['ref']), Poly([pts])))
print('\n== Altium body outlines after the move: keep-out to hole B and the 0.254 ComponentClearance (outline gap)')
H0 = Cap(HOLE_B[0], HOLE_B[1], HOLE_B[0], HOLE_B[1], 0)
for ref, sd, P in polys:
    if P.bb[0] < 9 and P.bb[3] > 14:
        dd = dist(H0, P, R=5)
        print('  %-5s %-6s r from hole B %.4f%s' % (ref, sd, dd, '  INSIDE 2.50' if dd < 2.5 else ''))
rows = []
for i, (ra, sa_, Pa) in enumerate(polys):
    if ra not in mv: continue
    for rb, sb, Pb in polys:
        if rb == ra or sb != sa_: continue
        if Pb.bb[0] > Pa.bb[2] + 1 or Pb.bb[2] < Pa.bb[0] - 1 or Pb.bb[1] > Pa.bb[3] + 1 or Pb.bb[3] < Pa.bb[1] - 1: continue
        dd = dist(Pa, Pb, R=2)
        rows.append((round(dd, 4), ra, rb, sa_))
for r in sorted(rows): print('  ', r, 'FAIL <0.254' if r[0] < 0.254 - 1e-4 else '')
