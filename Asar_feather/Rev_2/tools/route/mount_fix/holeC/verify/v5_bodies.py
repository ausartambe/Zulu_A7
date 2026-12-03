"""Verifier step 5: bodies. Two independent models:
 (a) datasheet boxes (R0402 1.00 x 0.50 nominal, 1.05 x 0.55 maximum; the other patterns from body_check's table, as
     data) centred on the part's pad extent, connectors from tools/body_mech.json, X2 housings 2.54 wide on the Bottom;
 (b) the footprints' real 3D bodies from the PcbDoc (ComponentBodies6 outlines, the shapes Altium's Component
     Clearance check uses), with R80 / R82 re-placed by the parts.json transform (flip about x, then rotate).
Checks on the Bottom (and Top for the hole C keepout): body-body gaps against the Altium rules (ComponentClearance
0.254 default, 0.05 for X2), body-pad gaps (>= 0.10, >= 0.25 to connector shell / tab pads), and Level 1 body
distances from hole C (nominal and maximum)."""
# 2026-12-02 privacy fix (public repository): the local absolute paths are computed at run time, not written.
import os as _os
_ASAR = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', '..', '..')).replace(chr(92), '/') + '/'   # Asar_feather/
from vgeo import *
sys.path.insert(0, _ASAR + 'Rev_2/tools')
from body_check import BODY      # datasheet sizes only (data); the geometry below is this file's own
from regions import region

st = load_state()
b = st['b']
d = b['d']
C = b['C']
PA = {r['ref']: r for r in st['PA']}
mech = json.load(open(_ASAR + 'Rev_2/tools/body_mech.json'))
comp = {c['SOURCEDESIGNATOR']: c for c in C}
fails, warns = [], []


def side_of(ref):
    if ref in PA:
        return PA[ref]['to']['layer']
    return 'Top' if comp[ref]['LAYER'] == 'TOP' else 'Bottom'


def rot_of(ref):
    if ref in PA:
        return PA[ref]['to']['rot']
    return float(comp[ref]['ROTATION'])


# pads after the move, per ref, with box extents on each side
pads = collections.defaultdict(list)
for o in st['after']:
    if o.kind == 'pad' and o.layer in (1, 32):
        bb = o.bb
        pads[o.ref].append((('Top' if o.layer == 1 else 'Bottom'), (bb[0], bb[1], bb[2], bb[3]), o))


def box_gap(a, c):
    dx = max(a[0] - c[2], c[0] - a[2])
    dy = max(a[1] - c[3], c[1] - a[3])
    if dx < 0 and dy < 0:
        return max(dx, dy)
    return math.hypot(max(dx, 0), max(dy, 0))


# ---------------- (a) datasheet boxes
model = {'Top': {}, 'Bottom': {}}
for ref in pads:
    s = side_of(ref)
    pb = [bb for sd, bb, o in pads[ref] if sd == s]
    if not pb:
        continue
    e = (min(x[0] for x in pb), min(x[1] for x in pb), max(x[2] for x in pb), max(x[3] for x in pb))
    pat = comp[ref]['PATTERN']
    if ref in mech and ref != '_note':
        m = mech[ref]
        offs = m.get('offs') or [m['off']]
        offt = m.get('offs_max') or offs
        nom = [(e[0] + o[0], e[1] + o[1], e[2] + o[2], e[3] + o[3]) for o in offs]
        mx = [(e[0] + o[0], e[1] + o[1], e[2] + o[2], e[3] + o[3]) for o in offt]
    elif pat in BODY:
        L, W, Lt, Wt = BODY[pat]
        if round(rot_of(ref)) % 180 == 90:
            L, W, Lt, Wt = W, L, Wt, Lt
        cx, cy = (e[0] + e[2]) / 2, (e[1] + e[3]) / 2
        nom = [(cx - L / 2, cy - W / 2, cx + L / 2, cy + W / 2)]
        mx = [(cx - Lt / 2, cy - Wt / 2, cx + Lt / 2, cy + Wt / 2)]
    else:
        continue
    model[s][ref] = (nom, mx)
rows = collections.defaultdict(list)
for sd, bb, o in pads.get('X2', []):
    if o.pad.isdigit() and sd == 'Bottom':
        rows[round((bb[1] + bb[3]) / 2, 1)].append(((bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2))
for y, r in rows.items():
    xs = [p[0] for p in r]
    h = (min(xs) - 1.27, y - 1.27, max(xs) + 1.27, y + 1.27)
    model['Bottom']['X2row%.1f' % y] = ([h], [h])
print('(a) datasheet-box model')
for ref in ('R80', 'R82'):
    s = side_of(ref)
    nom, mx = model[s][ref]
    print('  %s on %s: nominal %s max %s' % (ref, s, [tuple(round(v, 3) for v in x) for x in nom], [tuple(round(v, 3) for v in x) for x in mx]))
    res = []
    for other, (n2, m2) in model[s].items():
        if other == ref:
            continue
        g = min(box_gap(x, y) for x in nom for y in n2)
        gt = min(box_gap(x, y) for x in mx for y in m2)
        res.append((round(g, 3), round(gt, 3), other))
    res.sort()
    print('    nearest bodies (nominal, max):', res[:4])
    for g, gt, other in res:
        if g < 0.10 or gt < 0:
            fails.append('%s body vs %s body %.3f / %.3f' % (ref, other, g, gt))
    # body vs other parts' pads (same side), and other bodies vs this part's pads
    pr = []
    for other, lst in pads.items():
        if other == ref:
            continue
        for sd, bb, o in lst:
            if sd != s:
                continue
            g = min(box_gap(x, bb) for x in nom)
            gt = min(box_gap(x, bb) for x in mx)
            pr.append((round(g, 3), round(gt, 3), '%s-%s' % (other, o.pad)))
    for other, (n2, m2) in model[s].items():
        if other == ref:
            continue
        for sd, bb, o in pads[ref]:
            if sd != s:
                continue
            g = min(box_gap(x, bb) for x in n2)
            gt = min(box_gap(x, bb) for x in m2)
            pr.append((round(g, 3), round(gt, 3), '%s body vs %s-%s pad' % (other, ref, o.pad)))
    pr.sort()
    print('    nearest body-pad (nominal, max):', pr[:5])
    for g, gt, what in pr:
        shell = what.startswith(('X1', 'X3', 'X4', 'X5', 'X2')) or ' X' in what
        need = 0.25 if shell else 0.10
        if g < need:
            fails.append('%s body-pad %s %.3f < %.2f' % (ref, what, g, need))
# Level 1 bodies at hole C
hx, hy = HOLES['C']


def pt_box(px, py, x):
    dx = max(x[0] - px, 0, px - x[2])
    dy = max(x[1] - py, 0, py - x[3])
    return math.hypot(dx, dy)


for s in ('Top', 'Bottom'):
    r = sorted((min(pt_box(hx, hy, x) for x in n), min(pt_box(hx, hy, x) for x in m), ref) for ref, (n, m) in model[s].items())
    print('  hole C %s nearest bodies (nominal, max): %s' % (s, [(round(a, 3), round(c, 3), e) for a, c, e in r[:3]]))
    for a, c, e in r:
        if a < 2.5 or c < 2.5:
            fails.append('Level 1 body %s %s %.3f/%.3f' % (s, e, a, c))

# ---------------- (b) real 3D bodies
print('(b) PcbDoc 3D bodies (ComponentBodies6)')
bodies = collections.defaultdict(list)
for r in records(d, 'ComponentBodies6/Data'):
    s = r[1][0]
    g = region(s, False)
    ci = struct.unpack_from('<H', s, 7)[0]
    if ci >= len(C):
        continue
    ref = C[ci]['SOURCEDESIGNATOR']
    p = g['props']

    def mil(v):
        return float(v.replace('mil', '')) * 0.0254
    bodies[ref].append(dict(outline=g['outline'], h=mil(p.get('OVERALLHEIGHT', '0mil')), so=mil(p.get('STANDOFFHEIGHT', '0mil')),
                            layer=p.get('V7_LAYER'), proj=p.get('BODYPROJECTION')))
for ref in ('R80', 'R82', 'X3', 'X2', 'LD0', 'R81', 'R102'):
    print('  %s: %s' % (ref, [(bd['layer'], bd['proj'], round(bd['h'], 3), [tuple(round(v, 3) for v in q) for q in bd['outline']]) for bd in bodies.get(ref, [])]))


def comp_xy(ref):
    c = comp[ref]
    return float(c['X'].replace('mil', '')) * 0.0254, float(c['Y'].replace('mil', '')) * 0.0254


def moved_outline(ref, q):
    """Top-side outline -> local -> Bottom (mirror y, then rotate by the new rot) at the new pad centroid."""
    cx, cy = comp_xy(ref)
    a0 = math.radians(float(comp[ref]['ROTATION']))
    lx = (q[0] - cx) * math.cos(-a0) - (q[1] - cy) * math.sin(-a0)
    ly = (q[0] - cx) * math.sin(-a0) + (q[1] - cy) * math.cos(-a0)
    ly = -ly
    a1 = math.radians(PA[ref]['to']['rot'])
    px = [v[0] for v in PA[ref]['to']['pads'].values()]
    py = [v[1] for v in PA[ref]['to']['pads'].values()]
    nx, ny = sum(px) / len(px), sum(py) / len(py)
    return (nx + lx * math.cos(a1) - ly * math.sin(a1), ny + lx * math.sin(a1) + ly * math.cos(a1))


def obb(out):
    xs = [q[0] for q in out]
    ys = [q[1] for q in out]
    return (min(xs), min(ys), max(xs), max(ys))


real = {'Top': {}, 'Bottom': {}}
for ref, lst in bodies.items():
    if ref not in comp:
        continue
    for bd in lst:
        # side = the body's projection ('0' top, '1' bottom); a moved part's body goes to its new side
        s = side_of(ref) if ref in PA else ('Bottom' if bd['proj'] == '1' else 'Top')
        o = [moved_outline(ref, q) for q in bd['outline']] if ref in PA else bd['outline']
        real[s].setdefault(ref, []).append(obb(o))
for ref in ('R80', 'R82'):
    s = side_of(ref)
    print('  %s real body box after move: %s' % (ref, [tuple(round(v, 3) for v in x) for x in real[s][ref]]))
    # sanity: real body centred between the moved pads
    res = []
    for other, bx in real[s].items():
        if other == ref:
            continue
        g = min(box_gap(x, y) for x in real[s][ref] for y in bx)
        res.append((round(g, 3), other))
    res.sort()
    print('    nearest real 3D bodies on %s: %s' % (s, res[:4]))
    for g, other in res:
        need = 0.05 if 'X2' in (other, ref) else 0.254
        if g < need:
            fails.append('Altium ComponentClearance %s vs %s %.3f < %.3f' % (ref, other, g, need))
    pr = []
    for other, lst in pads.items():
        if other == ref:
            continue
        for sd, bb, o in lst:
            if sd == s:
                pr.append((round(min(box_gap(x, bb) for x in real[s][ref]), 3), '%s-%s' % (other, o.pad)))
    pr.sort()
    print('    nearest pads to the real body: %s' % pr[:4])
for s in ('Top', 'Bottom'):
    r = sorted((min(pt_box(hx, hy, x) for x in bx), ref) for ref, bx in real[s].items())
    print('  hole C %s nearest real 3D bodies: %s' % (s, [(round(a, 3), e) for a, e in r[:3]]))
json.dump(dict(fails=fails, warns=warns), open('v5_result.json', 'w'), indent=1)
print('FAILS:' if fails else 'STEP5 PASS')
for f in fails:
    print('  ', f)
