"""Altium 3D bodies (ShapeBasedComponentBodies6), own decode: outline + side + heights of each part's body; moved parts'
bodies transformed with parts.json; Altium ComponentClearance (10 mil general; JP3/JP4, X2, C165/R117, C166/R118,
R1/R34 specials) measured in plan view between bodies on the same side, for pairs involving a moved part, before and
after. Also each moved body's distance from hole B."""
# 2026-12-02 privacy fix (public repository): the local absolute paths are computed at run time, not written.
import os as _os
_ASAR = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', '..', '..', '..')).replace(chr(92), '/') + '/'   # Asar_feather/
import math
import struct
import sys

import pcb
from g import HOLE_B, REV, S, dist, jl

HERE = _ASAR + 'Rev_2/tools/route/mount_fix/holeB/verify/r2'
rev = int(sys.argv[1]) if len(sys.argv) > 1 else 2
R = REV[rev]
d = pcb.load(R['pcb'])
C = pcb.comps(d)
parts = jl(R['d'] + '/parts.json')
moved = {p['ref']: p for p in parts}
bodies = []
for _, (r,) in pcb.split_bin(d['ShapeBasedComponentBodies6/Data'], 1):
    comp = struct.unpack_from('<H', r, 7)[0]
    i = 18
    n = struct.unpack_from('<I', r, i)[0]
    i += 4
    props = pcb.kv(r[i:i + n])
    i += n
    nv = struct.unpack_from('<I', r, i)[0]
    i += 4
    pts = []
    for _ in range(nv + 1):
        x, y = struct.unpack_from('<2i', r, i + 1)
        i += 37
        pts.append((x * pcb.U, y * pcb.U))
    ref = pcb.owner(C, comp)
    side = None
    if ref:
        side = [c for c in C if c['SOURCEDESIGNATOR'] == ref][0]['LAYER']
    h = float(props.get('OVERALLHEIGHT', '0mil').replace('mil', '')) * 0.0254
    so = float(props.get('STANDOFFHEIGHT', '0mil').replace('mil', '')) * 0.0254
    bodies.append(dict(ref=ref, side=side, pts=pts[:-1] if pts[0] == pts[-1] else pts, h=h, so=so, proj=props.get('BODYPROJECTION'), layer=props.get('V7_LAYER')))
print('=' * 20, 'Rev', rev, '| bodies', len(bodies))


def xf(ref, x, y):
    p = moved[ref]
    ox, oy = p['origin_from']
    nx, ny = p['origin_to']
    a = math.radians(p['to']['rot'] - p['from']['rot'])
    dx, dy = x - ox, y - oy
    return nx + dx * math.cos(a) - dy * math.sin(a), ny + dx * math.sin(a) + dy * math.cos(a)


for b in bodies:
    b['before'] = S(b['pts'], 0)
    b['after'] = S([xf(b['ref'], *p) for p in b['pts']], 0) if b['ref'] in moved else b['before']
for b in bodies:
    if b['ref'] in moved:
        xs = [p[0] for p in b['after'].pts]
        ys = [p[1] for p in b['after'].pts]
        print(' %s body %s side %s h %.3f standoff %.3f proj %s: after bb x %.3f..%.3f y %.3f..%.3f; r from hole B before %.4f after %.4f' % (
            b['ref'], b['layer'], b['side'], b['h'], b['so'], b['proj'], min(xs), max(xs), min(ys), max(ys),
            dist(S([HOLE_B], 0), b['before']), dist(S([HOLE_B], 0), b['after'])))
GAP = {('JP3', 'JP4'): 0.1, ('C165', 'R117'): 0.15, ('C166', 'R118'): 0.15, ('R1', 'R34'): 0.15}


def need(a, b):
    if 'X2' in (a, b):
        return 0.05
    return GAP.get(tuple(sorted((a, b))), 0.254)


for tag in ('before', 'after'):
    rows = []
    for a in bodies:
        if a['ref'] not in moved:
            continue
        for b in bodies:
            if b is a or b['ref'] == a['ref'] or b['side'] != a['side']:
                continue
            g = dist(a[tag], b[tag])
            if g < 0.6:
                rows.append((round(g, 4), a['ref'], b['ref'], 'FAIL' if g < need(a['ref'], b['ref']) else ''))
    print(' %s: moved-part 3D-body gaps < 0.6 (same side): %s' % (tag, sorted(set(rows))))
