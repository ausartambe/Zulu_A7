"""Check 6 (silk), my own code on the raw Altium decode (raw_dump.py): every Top Overlay primitive owned by a moved
part moves with it; silk-to-silk 0.254 (visible texts as Altium ink boxes and BoundingRectangles), silk to exposed
copper 0.254 (and to the mask opening, reported), on-board, cathode dot beside the K pad of its own LED, no orphan
left at the old site, NameOn/CommentOn of the moved parts."""
import json
import math

from geo import Cap, Poly, dist, point_dist, rect, grow_poly_rect
import world as W

R = json.load(open('raw_base.json'))
after, _, _ = W.build(True)
base, _, _ = W.build(False)
edge = W.outline()
moved = set(W.TF)
findings = []

# visible free / component texts on Top Overlay (Altium ink box from the stroke-font metrics used in led_labels.md:
# DONE / RXTX ink and BoundingRectangle were measured from the saved board there)
INK = {'DONE': (4.88, 7.485, 7.963, 8.435), 'RXTX': (0.305, 4.26, 1.255, 7.343)}
BR = {'DONE': (4.805, 7.41, 8.037, 8.51), 'RXTX': (0.230, 4.185, 1.330, 7.418)}
comps = {c['ref']: c for c in R['comps']}
print('== NameOn / CommentOn of the moved parts (raw Components6):')
for r in sorted(moved):
    c = comps[r]
    print('  %s NAMEON %s COMMENTON %s rot %.0f layer %s' % (r, c['nameon'], c['commenton'], c['rot'], c['layer']))
    if c['nameon'] != 'FALSE' or c['commenton'] != 'FALSE':
        findings.append(('CHECK', 'visible designator/comment on a moved part', r))

# silk objects (Top Overlay = 33)
silk_b, silk_a = [], []
for a in R['ov_arcs']:
    if a['L'] != 33:
        continue
    full = abs((a['ea'] - a['sa']) % 360) < 1e-6 or abs(a['ea'] - a['sa']) >= 359.999
    assert full, a
    S = Cap(a['c'], a['c'], a['r'] + a['w'] / 2, id='arc %s (%.3f,%.3f)' % (a['owner'], a['c'][0], a['c'][1]), owner=a['owner'])
    silk_b.append(S)
    f = W.TF.get(a['owner'])
    silk_a.append(S.moved(f, id='arc %s -> (%.3f,%.3f)' % (a['owner'], *f(a['c']))) if f else S)
for t in R['ov_tracks']:
    if t['L'] != 33:
        continue
    S = Cap(t['a'], t['b'], t['w'] / 2, id='ovtrack %s (%.3f,%.3f)-(%.3f,%.3f)' % (t['owner'], *t['a'], *t['b']), owner=t['owner'])
    silk_b.append(S)
    f = W.TF.get(t['owner'])
    silk_a.append(S.moved(f) if f else S)
owned_moved = [s for s in silk_b if s.owner in moved]
print('== Top Overlay primitives owned by moved parts: %s' % [s.id for s in owned_moved])
texts = []
for t in R['texts']:
    if t['L'] != 33:
        continue
    vis = t['owner'] is None or (t['is_designator'] and comps[t['owner']]['nameon'] == 'TRUE') or (
        t['is_comment'] and comps[t['owner']]['commenton'] == 'TRUE')
    if not vis:
        continue
    if t['text'] in INK:
        texts.append((t['text'], Poly(rect((INK[t['text']][0] + INK[t['text']][2]) / 2, (INK[t['text']][1] + INK[t['text']][3]) / 2,
                                           INK[t['text']][2] - INK[t['text']][0], INK[t['text']][3] - INK[t['text']][1])),
                      Poly(rect((BR[t['text']][0] + BR[t['text']][2]) / 2, (BR[t['text']][1] + BR[t['text']][3]) / 2,
                                BR[t['text']][2] - BR[t['text']][0], BR[t['text']][3] - BR[t['text']][1]))))
    else:
        # generic: approximate box from anchor (rot 0/90/180/270), width ~ 0.75*h per char + stroke, conservative
        n = len(t['text'])
        w = 0.8 * t['h'] * n
        x, y = t['pos']
        rot = round(t['rot']) % 360
        if rot == 0:
            bx = (x - 0.1, y - 0.1, x + w + 0.1, y + t['h'] + 0.1)
        elif rot == 90:
            bx = (x - t['h'] - 0.1, y - 0.1, x + 0.1, y + w + 0.1)
        elif rot == 180:
            bx = (x - w - 0.1, y - t['h'] - 0.1, x + 0.1, y + 0.1)
        else:
            bx = (x - 0.1, y - w - 0.1, x + t['h'] + 0.1, y + 0.1)
        P = Poly(rect((bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2, bx[2] - bx[0], bx[3] - bx[1]))
        texts.append((t['text'], P, P))
print('== visible Top texts:', [(n, [round(v, 3) for v in P.bb]) for n, P, Q in texts])

# Top exposed copper: Top SMD pads and TH pads (vias are tented: SolderMaskExpansion_Vias tenting TRUE)
MASK_EXP = {'R130': 0.035, 'R133': 0.035, 'C3': 0.02, 'U2': 0.035, 'U1': 0.0, 'X3': 0.04}


def tops(objs):
    return [o for o in objs if o.kind == 'pad' and o.layer == 'Top Layer']


def opening(o):
    e = MASK_EXP.get(o.ref, 0.05)
    return grow_poly_rect(o, e) if len(o.outline) == 4 else Poly(o.outline, o.holes, e)


print()
print('== moved dots: silk-to-silk, silk-to-copper, silk-to-mask-opening, board edge, own pads')
for s0, s in zip(silk_b, silk_a):
    if s0.owner not in moved:
        continue
    others = [o for o in silk_a if o is not s]
    ss = min((dist(s, o, cap=2), o.id) for o in others)
    st = min((min(dist(s, P, cap=2), 99), n) for n, P, Q in texts)
    stb = min((min(dist(s, Q, cap=2), 99), n) for n, P, Q in texts)
    sc = min((dist(s, p, cap=2), p.id) for p in tops(after))
    sm = min((dist(s, opening(p), cap=2), p.id) for p in tops(after))
    se = min(dist(s, e, cap=3) for e in edge)
    inside = s.a[0] > 0 and s.a[1] > 0
    own = {p.pad: point_dist(s.a, p) for p in tops(after) if p.ref == s0.owner}
    print('  %s: silk %.4f (%s) | text ink %.4f / BR %.4f (%s) | Cu %.4f (%s) | mask %.4f | edge %.4f | own pads %s' % (
        s.id, ss[0], ss[1], st[0], stb[0], st[1], sc[0], sc[1], sm[0], se, {k: round(v, 3) for k, v in own.items()}))
    if ss[0] < 0.254 - 1e-6 or st[0] < 0.254 - 1e-6:
        findings.append(('BLOCK', 'silk-to-silk', s.id, ss, st))
    if sc[0] < 0.254 - 1e-6:
        findings.append(('BLOCK', 'silk-to-exposed-copper', s.id, sc))
    if se < 0.1 or not inside:
        findings.append(('BLOCK', 'silk off board', s.id, se))
    if s0.owner.startswith('LD') and not (own.get('K', 9) < own.get('A', 9)):
        findings.append(('BLOCK', 'cathode dot not at K', s.id, own))
    # relative position unchanged vs K
    kb = [p for p in tops(base) if p.ref == s0.owner and p.pad == 'K'][0].pos
    ka = [p for p in tops(after) if p.ref == s0.owner and p.pad == 'K'][0].pos
    print('       K offset base (%.4f,%.4f) after (%.4f,%.4f)' % (s0.a[0] - kb[0], s0.a[1] - kb[1], s.a[0] - ka[0], s.a[1] - ka[1]))
    # base value
    bs = min((dist(s0, o, cap=2), o.id) for o in silk_b if o is not s0)
    bc = min((dist(s0, p, cap=2), p.id) for p in tops(base))
    print('       base: silk %.4f (%s), Cu %.4f (%s)' % (bs[0], bs[1], bc[0], bc[1]))

print()
print('== visible texts vs exposed Top copper (after vs base): ink box / BoundingRectangle')
for n, P, Q in texts:
    if P.bb[0] > 12 or P.bb[1] > 12:
        continue
    for name, objs in (('base', base), ('after', after)):
        c = min((dist(P, p, cap=2), p.id) for p in tops(objs))
        cq = min((dist(Q, p, cap=2), p.id) for p in tops(objs))
        print('  %-5s %-6s ink %.4f (%s) | BR %.4f (%s)' % (n, name, c[0], c[1], cq[0], cq[1]))
        if name == 'after' and c[0] < 0.254 - 1e-6:
            # only a finding if it got worse than base
            cb = min(dist(P, p, cap=2) for p in tops(base))
            if c[0] < cb - 1e-6:
                findings.append(('BLOCK', 'text to copper worse', n, c, cb))

print()
print('== orphans: any Top Overlay primitive (free) left within 0.3 of an old dot / old moved-pad site')
for s0 in owned_moved:
    near = [o.id for o in silk_b if o.owner is None and dist(o, s0, cap=0.5) < 0.3]
    print('  old %s: free silk nearby %s' % (s0.id, near))
print()
print('CHECK6 findings:', findings if findings else 'none')
