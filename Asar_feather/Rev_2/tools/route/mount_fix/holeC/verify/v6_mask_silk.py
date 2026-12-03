"""Verifier step 6: solder mask and silk around the moved parts.
Mask: openings = pad copper grown by its rule expansion (default 0.05, X3 0.04, U2/R130/R133 0.035, C3 0.02, U1 0;
vias tented). Sliver between the moved pads' openings and every other Bottom opening (rule 0.1), other-net copper
exposed inside a new opening, and the same on the Top for the new Top copper.
Silk: every overlay primitive (tracks, arcs, texts) near the old and new sites; R80/R82's own primitives; silk to
the new mask openings (SilkToSolderMaskClearance 0.254)."""
from vgeo import *
st = load_state()
b = st['b']
d = b['d']
C = b['C']
MASKX = {'X3': 0.04, 'U2': 0.035, 'C3': 0.02, 'R130': 0.035, 'R133': 0.035, 'U1': 0.0}
fails, warns = [], []
after = st['after']
for L in (32, 1):
    pads = [o for o in after if o.kind == 'pad' and o.layer == L]
    newp = [o for o in pads if getattr(o, 'new', False)]
    if not newp:
        continue
    print('== %s mask' % NAME[L])
    for a in newp:
        ea = MASKX.get(a.ref, 0.05)
        res = []
        for p in pads:
            if p is a or abs(p.bb[0] - a.bb[0]) > 4 or abs(p.bb[1] - a.bb[1]) > 4:
                continue
            ep = MASKX.get(p.ref, 0.05)
            g = dist(a, p) - ea - ep
            res.append((round(g, 4), p.desc))
        res.sort()
        print('  %s opening: nearest openings %s' % (a.desc, res[:3]))
        for g, w in res:
            if 0 < g < 0.1:
                fails.append('mask sliver %.4f %s | %s' % (g, a.desc, w))
        # other-net copper inside / near the opening
        for o in after:
            if o.layer != L or o.kind == 'pad' or o.net == a.net or abs(o.bb[0] - a.bb[0]) > 3 or abs(o.bb[1] - a.bb[1]) > 3:
                continue
            g = dist(a, o) - ea
            if g < 0.10:
                fails.append('other-net copper %.4f from the %s opening: %s' % (g, a.desc, o.desc))
            elif g < 0.3:
                print('     other-net copper %.4f from the opening: %s' % (g, o.desc))

# ---------------- silk
U_ = U
silk = []
for r in records(d, 'Tracks6/Data'):
    s = r[1][0]
    L = s[0]
    if L not in (33, 34):
        continue
    ci = struct.unpack_from('<H', s, 7)[0]
    x1, y1, x2, y2, w = [v * U_ for v in struct.unpack_from('<5i', s, 13)]
    silk.append(dict(kind='track', L=L, ref=C[ci]['SOURCEDESIGNATOR'] if ci < len(C) else None, shape=Cap(x1, y1, x2, y2, w / 2),
                     desc='track L%d (%.3f,%.3f)-(%.3f,%.3f) w%.3f' % (L, x1, y1, x2, y2, w)))
for r in records(d, 'Arcs6/Data'):
    s = r[1][0]
    L = s[0]
    if L not in (33, 34):
        continue
    ci = struct.unpack_from('<H', s, 7)[0]
    cx, cy, rad = [v * U_ for v in struct.unpack_from('<3i', s, 13)]
    sa, ea = struct.unpack_from('<dd', s, 25)
    w = struct.unpack_from('<i', s, 41)[0] * U_
    silk.append(dict(kind='arc', L=L, ref=C[ci]['SOURCEDESIGNATOR'] if ci < len(C) else None, shape=Cap(cx, cy, cx, cy, rad + w / 2),
                     desc='arc L%d c(%.3f,%.3f) r%.3f w%.3f %g-%g' % (L, cx, cy, rad, w, sa, ea)))
texts = []
for r in records(d, 'Texts6/Data'):
    s = r[1][0]
    t = r[1][1]
    L = s[0]
    ci = struct.unpack_from('<H', s, 7)[0]
    x, y, h = [v * U_ for v in struct.unpack_from('<3i', s, 13)]
    rot = struct.unpack_from('<d', s, 27)[0]
    txt = t[1:].decode('latin1', errors='replace') if t else ''
    texts.append(dict(L=L, ref=C[ci]['SOURCEDESIGNATOR'] if ci < len(C) else None, x=x, y=y, h=h, rot=rot, txt=txt))
comp = {c['SOURCEDESIGNATOR']: c for c in C}
for ref in ('R80', 'R82'):
    c = comp[ref]
    print('%s NAMEON %s COMMENTON %s' % (ref, c.get('NAMEON'), c.get('COMMENTON')))
    print('   own overlay primitives:', [x['desc'] for x in silk if x['ref'] == ref])
    print('   own texts:', [(t['L'], t['txt'], round(t['x'], 3), round(t['y'], 3)) for t in texts if t['ref'] == ref])
sites = {'new (Bottom)': (36.8, 2.4, 41.9, 5.4), 'old (Top)': (45.5, 3.0, 50.8, 6.6)}
for nm, bb in sites.items():
    print('silk near the %s site %s:' % (nm, bb))
    for x in silk:
        sb = x['shape'].bb
        if sb[2] > bb[0] - 0.5 and sb[0] < bb[2] + 0.5 and sb[3] > bb[1] - 0.5 and sb[1] < bb[3] + 0.5:
            print('    ', x['ref'], x['desc'])
    for t in texts:
        if bb[0] - 2 < t['x'] < bb[2] + 0.5 and bb[1] - 2 < t['y'] < bb[3] + 0.5:
            print('     text L%d %s %r at (%.3f,%.3f) h%.3f rot%g' % (t['L'], t['ref'], t['txt'], t['x'], t['y'], t['h'], t['rot']))
# silk (Bottom overlay) to the new Bottom openings
newp = [o for o in after if o.kind == 'pad' and getattr(o, 'new', False)]
for a in newp:
    best = (9, None)
    for x in silk:
        if x['L'] != 34:
            continue
        g = dist(a, x['shape'], R=6) - 0.05
        if g < best[0]:
            best = (g, x['desc'])
    for t in texts:
        if t['L'] != 34:
            continue
        g = math.hypot(t['x'] - (a.bb[0] + a.bb[2]) / 2, t['y'] - (a.bb[1] + a.bb[3]) / 2)
        if g < 3:
            warns.append('Bottom text %r at %.3f from %s centre (check box)' % (t['txt'], g, a.desc))
    print('%s: nearest Bottom-overlay primitive %.4f from its mask opening (%s)' % (a.desc, best[0], best[1]))
    if best[0] < 0.254:
        fails.append('silk to mask %.4f %s' % (best[0], a.desc))
json.dump(dict(fails=fails, warns=warns), open('v6_result.json', 'w'), indent=1)
print('WARNS:', warns)
print('FAILS:' if fails else 'STEP6 PASS')
for f in fails:
    print('  ', f)
