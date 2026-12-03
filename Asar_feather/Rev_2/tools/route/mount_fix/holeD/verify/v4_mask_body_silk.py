"""Verifier step 4: Level 1 keepout, mask webs / exposure, bodies, silk -- own measurement, base vs placed.
Bodies: (a) the 3D body outlines decoded from ComponentBodies6 (dec.json, study decoder re-run on 9909beed), moved
rigidly with U4 / C11; (b) body_check's datasheet boxes (nominal / maximum) centred on the pad extent.
Rules6: ComponentClearance 10 mil (0.254) All-All (X2 0.05), SilkToSolderMask 10 mil to exposed copper,
SilkToSilk 10 mil, MinimumSolderMaskSliver 3.937 mil (0.10), mask expansion default 1.9685 mil (0.05; U1 0, U2 0.035,
X3 0.04, C3 0.02, R130/R133 0.035), vias tented.
"""
import json
import math
import os

from vgeom import dist, point_dist, bbox, pad_shape, track_shape, via_shape, grow, segseg

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.dirname(HERE)
base = json.load(open(os.path.join(D, '..', 'model_base.json')))
placed = json.load(open(os.path.join(HERE, 'my_placed.json')))
plan = json.load(open(os.path.join(D, 'plan.json')))
parts = json.load(open(os.path.join(D, 'parts.json')))
dec = json.load(open(os.path.join(HERE, 'dec.json')))
comps = json.load(open(os.path.join(D, 'comps_base.json')))
MOVE = {p['ref']: (p['dx'], p['dy']) for p in parts}
HX, HY = 48.26, 20.32
HOLES = [(2.54, 2.54), (2.54, 20.32), (48.26, 2.54), (48.26, 20.32)]
EXP = {'R130': 0.035, 'R133': 0.035, 'C3': 0.02, 'U2': 0.035, 'U1': 0.0, 'X3': 0.04}
fails = []
should = []


def mexp(ref):
    return EXP.get(ref, 0.05)


# ------------------------------------------------------------------ Level 1 keepout, all four holes, both sides
print('== 4a Level 1 keepout (outer copper of any kind, r < 2.50 from the hole centre)')
for tag, M in (('base', base), ('placed', placed)):
    for hx, hy in HOLES:
        for side in ('Top Layer', 'Bottom Layer'):
            items = []
            for p in M['pads']:
                if side in p['layers'] and not (p['ref'] == 'X2' and p['pad'] == ''):
                    items.append((point_dist(hx, hy, pad_shape(p)), 'pad %s-%s [%s]' % (p['ref'], p['pad'], p['net'])))
            for t in M['tracks']:
                if t['layer'] == side:
                    items.append((point_dist(hx, hy, track_shape(t)), 'track [%s] (%.3f,%.3f)-(%.3f,%.3f)' % (t['net'], t['x1'], t['y1'], t['x2'], t['y2'])))
            for v in M['vias']:
                if side in v['span']:
                    items.append((point_dist(hx, hy, via_shape(v)), 'via [%s] (%.3f,%.3f)' % (v['net'], v['x'], v['y'])))
            items.sort()
            inside = [i for i in items if i[0] < 2.5]
            if (hx, hy) == (HX, HY) or tag == 'placed':
                print('  %-6s hole (%.2f,%.2f) %-12s inside 2.50: %d; nearest %s' % (
                    tag, hx, hy, side, len(inside), ', '.join('%.4f %s' % i for i in items[:2])))
            if tag == 'placed' and (hx, hy) == (HX, HY) and inside:
                fails.append(('L1 copper', side, inside))

# ------------------------------------------------------------------ bodies
print('== 4b bodies: 3D outlines (ComponentBodies6) moved with the parts')


def poly_gap(A, B):
    """gap between two simple polygons (lists of (x, y)); 0 if overlapping (vertex inside or edges crossing)"""
    def pip(pt, ring):
        x, y = pt; ins = False
        for i in range(len(ring)):
            x1, y1 = ring[i]; x2, y2 = ring[(i + 1) % len(ring)]
            if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
                ins = not ins
        return ins
    if any(pip(p, B) for p in A) or any(pip(p, A) for p in B):
        return 0.0
    return min(segseg(A[i], A[(i + 1) % len(A)], B[j], B[(j + 1) % len(B)]) for i in range(len(A)) for j in range(len(B)))


def pt_poly(px, py, P):
    return min(math.hypot(px - x, py - y) if False else segseg((px, py), (px, py), P[i], P[(i + 1) % len(P)]) for i, (x, y) in enumerate(P))


side_of = {c['ref']: c['layer'] for c in comps['comps']}
bodies = []
for b in dec['bodies']:
    dx, dy = MOVE.get(b['ref'], (0, 0))
    bodies.append(dict(ref=b['ref'], proj=b['proj'], h=b['h'], so=b['so'],
                       base=[tuple(p) for p in b['outline']], placed=[(p[0] + dx, p[1] + dy) for p in b['outline']]))
for ref in MOVE:
    for b in [x for x in bodies if x['ref'] == ref]:
        res = []
        for o in bodies:
            if o['ref'] == ref or o['proj'] != b['proj']:
                continue
            gb, gp = poly_gap(b['base'], o['base']), poly_gap(b['placed'], o['placed'])
            if gp < 1.0 or gb < 1.0:
                res.append((round(gp, 4), round(gb, 4), o['ref'], round(o['h'], 2)))
        res.sort()
        need = [r for r in res if r[0] < 0.254 - 1e-4]
        dh = min(pt_poly(HX, HY, b['placed']) if True else 0, 9)
        print('  %s body h%.2f proj %s: hole D centre -> body %.4f (base %.4f); nearest bodies placed/base %s' % (
            ref, b['h'], b['proj'], dh, pt_poly(HX, HY, b['base']), res[:4]))
        if need:
            print('     UNDER Rules6 ComponentClearance 0.254:', need)
            fails.append(('body gap', ref, need))
# 3D body vs other parts' pads (same side): Altium does not check this, body_check does (0.10)
for ref in MOVE:
    for b in [x for x in bodies if x['ref'] == ref]:
        side = 'Top Layer' if b['proj'] == '0' else 'Bottom Layer'
        res = []
        for p in placed['pads']:
            if p['ref'] == ref or side not in p['layers']:
                continue
            S = pad_shape(p)
            x0, y0, x1, y1 = bbox(S)
            g = poly_gap(b['placed'], [(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
            if g < 0.6:
                res.append((round(g, 4), '%s-%s' % (p['ref'], p['pad'])))
        res.sort()
        print('  %s body vs other parts\' pads (placed): %s' % (ref, res[:4]))
        if res and res[0][0] < 0.10:
            fails.append(('body-pad', ref, res[0]))

print('== 4b2 body_check-style datasheet boxes (nominal / maximum), centred on the pad extent')
BODY = {'WSON-8-6X5-P1.27': (6.0, 5.0, 6.1, 5.1), 'C0402': (1.0, 0.5, 1.15, 0.65), 'R0201': (0.6, 0.3, 0.63, 0.33),
        'R0402': (1.0, 0.5, 1.05, 0.55), 'IND0603': (1.6, 0.8, 1.75, 0.95), 'C0201': (0.6, 0.3, 0.63, 0.33)}
pat = {c['ref']: (c['pattern'], c['rot'], c['layer']) for c in comps['comps']}


def box_of(M, ref, which):
    ps = [p for p in M['pads'] if p['ref'] == ref]
    x0 = min(p['x'] - p['w'] / 2 for p in ps); x1 = max(p['x'] + p['w'] / 2 for p in ps)
    y0 = min(p['y'] - p['h'] / 2 for p in ps); y1 = max(p['y'] + p['h'] / 2 for p in ps)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    L, W, Lm, Wm = BODY[pat[ref][0]]
    l, w = (L, W) if which == 'nom' else (Lm, Wm)
    if int(round(pat[ref][1])) % 180 == 90:
        l, w = w, l
    return ('box', cx - l / 2, cy - w / 2, cx + l / 2, cy + w / 2)


for ref in MOVE:
    for which in ('nom', 'max'):
        bb = box_of(base, ref, which); bp = box_of(placed, ref, which)
        print('  %s %s box placed %s: hole D centre -> %.4f (base %.4f)' % (
            ref, which, tuple(round(v, 3) for v in bp[1:]), point_dist(HX, HY, bp), point_dist(HX, HY, bb)))
        if point_dist(HX, HY, bp) < 2.5:
            fails.append(('L1 body', ref, which))
        if which == 'max' and point_dist(HX, HY, bp) < 2.6:
            should.append(('L1 body < 2.60 at max', ref))
        # vs every other Top part's datasheet box
        res = []
        for r2, (pt, rot, layer) in pat.items():
            if r2 == ref or pt not in BODY or layer != 'TOP':
                continue
            b2 = box_of(placed, r2, which)
            g = dist(bp, b2)
            if g < 0.6:
                res.append((round(g, 4), r2))
        res.sort()
        print('      nearest other %s boxes: %s' % (which, res[:4]))

# ------------------------------------------------------------------ mask
print('== 4c solder mask: webs between openings (rule 0.10) and other-net copper reaching an opening')


def opening(p):
    return grow(pad_shape(p), mexp(p['ref']))


def webs(M, refs):
    out = []
    side = 'Top Layer'
    ps = [p for p in M['pads'] if side in p['layers']]
    for p in ps:
        if p['ref'] not in refs:
            continue
        A = opening(p)
        for q in ps:
            if q is p:
                continue
            if q['ref'] in refs and (q['ref'], q['pad']) < (p['ref'], p['pad']):
                continue
            w = dist(A, opening(q))
            if w < 0.30:
                out.append((round(w, 4), '%s-%s [%s]' % (p['ref'], p['pad'], p['net']), '%s-%s [%s]' % (q['ref'], q['pad'], q['net'])))
    return sorted(out)


wb, wp = webs(base, MOVE), webs(placed, MOVE)
print('  base   webs < 0.30 involving U4/C11: %s' % wb[:6])
print('  placed webs < 0.30 involving U4/C11: %s' % wp[:6])
if wp and wp[0][0] < 0.10:
    fails.append(('mask web', wp[0]))
# other-net copper vs the moved pads' openings, and changed copper vs every opening
newt = [track_shape(t) for t in plan['tracks']]
newv = [via_shape(v) for v in plan['vias']]
expo = []
for p in placed['pads']:
    if 'Top Layer' not in p['layers'] and 'Bottom Layer' not in p['layers']:
        continue
    A = opening(p)
    sides = [s for s in ('Top Layer', 'Bottom Layer') if s in p['layers']]
    moved = p['ref'] in MOVE
    for t in placed['tracks']:
        if t['layer'] not in sides or t['net'] == p['net']:
            continue
        S = track_shape(t)
        if not moved and S not in newt:
            continue
        g = dist(A, S)
        if g < 0.15:
            expo.append((round(g, 4), '%s-%s [%s] opening' % (p['ref'], p['pad'], p['net']), 'track [%s] (%.3f,%.3f)-(%.3f,%.3f)' % (t['net'], t['x1'], t['y1'], t['x2'], t['y2'])))
    for v in placed['vias']:
        if not (set(v['span']) & set(sides)) or v['net'] == p['net']:
            continue
        S = via_shape(v)
        if not moved and S not in newv:
            continue
        g = dist(A, S)
        hole = point_dist(v['x'], v['y'], A) - v['hole'] / 2
        if g < 0.15:
            expo.append((round(g, 4), '%s-%s [%s] opening' % (p['ref'], p['pad'], p['net']), 'via [%s] (%.3f,%.3f) %s..%s hole-to-opening %.4f' % (v['net'], v['x'], v['y'], v['span'][0], v['span'][-1], hole)))
expo.sort()
print('  other-net copper within 0.15 of a moved pad opening / changed copper within 0.15 of any opening:')
for e in expo:
    print('    %.4f  %s  <->  %s' % e)
if expo and expo[0][0] <= 0:
    fails.append(('exposed other-net copper', expo[0]))
# through vias of the plan: hole edge to every opening on both outer sides (vip_tight 0.10), land to openings
print('  new through vias vs every mask opening (any net), both sides:')
for v in plan['vias']:
    if not (v['from'] == 'Top Layer' and v['to'] == 'Bottom Layer'):
        continue
    res = []
    for p in placed['pads']:
        if not (set(p['layers']) & {'Top Layer', 'Bottom Layer'}):
            continue
        A = opening(p)
        land = dist(A, via_shape(v))
        hole = point_dist(v['x'], v['y'], A) - v['hole'] / 2
        if land < 0.4:
            res.append((round(land, 4), round(hole, 4), '%s-%s [%s]' % (p['ref'], p['pad'], p['net'])))
    res.sort()
    print('    via [%s] (%.3f,%.3f): land-to-opening / hole-to-opening %s' % (v['net'], v['x'], v['y'], res[:3]))
    if res and (res[0][0] <= 0 or res[0][1] < 0.10):
        fails.append(('thru via vs mask', v))
# vias in pads after the move (same net incl.), class change
print('  vias touching a moved pad (copper) or its opening, base vs placed:')
for tag, M in (('base', base), ('placed', placed)):
    for p in M['pads']:
        if p['ref'] not in MOVE:
            continue
        for v in M['vias']:
            if 'Top Layer' not in v['span']:
                continue
            g = dist(pad_shape(p), via_shape(v))
            go = dist(opening(p), via_shape(v))
            if go < 0.0:
                pass
            if go <= 1e-9:
                x0, y0, x1, y1 = bbox(pad_shape(p))
                r = v['size'] / 2
                inside = x0 <= v['x'] - r and v['x'] + r <= x1 and y0 <= v['y'] - r and v['y'] + r <= y1
                print('    %-6s %s-%s [%s]  via [%s] (%.3f,%.3f) %.2f/%.2f %s..%s  copper gap %.4f  land %s pad' % (
                    tag, p['ref'], p['pad'], p['net'], v['net'], v['x'], v['y'], v['size'], v['hole'], v['span'][0], v['span'][-1], g,
                    'fully inside' if inside else 'crosses the edge of'))

# ------------------------------------------------------------------ silk
print('== 4d silk (Top Overlay): U4-owned primitives moved by (-0.55, 0); every silk primitive vs moved pads')
silk = []
for t in dec['tracks']:
    if t['L'] == 33:
        silk.append(dict(owner=t['comp'] or 'FREE', shape=('cap', t['a'][0], t['a'][1], t['b'][0], t['b'][1], t['w'] / 2)))
for a in dec['arcs']:
    if a['L'] == 33 and abs(a['ea'] - a['sa']) >= 359.9:
        silk.append(dict(owner='arc', shape=('cap', a['c'][0], a['c'][1], a['c'][0], a['c'][1], a['r'] + a['w'] / 2)))
U4own = [s for s in silk if s['owner'] == 'U4']
dot = [s for s in silk if s['owner'] == 'arc' and abs(s['shape'][1] - 40.975) < 1e-3 and abs(s['shape'][2] - 18.275) < 1e-3]
print('  U4 overlay tracks decoded: %d, U4 pin-1 dot found: %d (silk.json lists 3 + 1)' % (len(U4own), len(dot)))
for s in U4own + dot:
    s['owner'] = 'U4'
    S = s['shape']
    s['moved'] = ('cap', S[1] - 0.55, S[2], S[3] - 0.55, S[4], S[5])
sj = json.load(open(os.path.join(D, 'silk.json')))
for op in sj:
    if op['op'] != 'move':
        continue
    o, n = op['old'], op['new']
    if op['kind'] == 'track':
        hit = [s for s in U4own if {(round(s['shape'][1], 3), round(s['shape'][2], 3)), (round(s['shape'][3], 3), round(s['shape'][4], 3))} ==
               {(round(o['x1'], 3), round(o['y1'], 3)), (round(o['x2'], 3), round(o['y2'], 3))}]
        okn = abs(n['x1'] - o['x1'] + 0.55) < 1e-6 and abs(n['x2'] - o['x2'] + 0.55) < 1e-6 and n['y1'] == o['y1']
    else:
        hit = dot if abs(o['cx'] - 40.975) < 1e-3 else []
        okn = abs(n['cx'] - o['cx'] + 0.55) < 1e-6 and n['cy'] == o['cy']
    print('  silk.json %s %s: decoded match %d, new = old - 0.55 %s' % (op['kind'], o, len(hit), okn))
    if len(hit) != 1 or not okn:
        fails.append(('silk.json', o))
ppads = [p for p in placed['pads'] if 'Top Layer' in p['layers']]
for s in U4own + dot:
    res = []
    for p in ppads:
        g = dist(s['moved'], pad_shape(p))
        go = dist(s['moved'], opening(p))
        if g < 0.6:
            res.append((round(g, 4), round(go, 4), '%s-%s' % (p['ref'], p['pad'])))
    res.sort()
    S = s['moved']
    print('  U4 silk %s -> nearest pads (copper, opening): %s' % (tuple(round(v, 3) for v in S[1:5]), res[:3]))
    if res and res[0][0] < 0.254:
        fails.append(('silk to exposed copper', S, res[0]))
    elif res and res[0][1] < 0.254:
        should.append(('silk within 0.254 of a mask opening (rule measures exposed copper)', tuple(round(v, 3) for v in S[1:5]), res[0]))
    # silk to silk (other owners)
    oth = []
    for o in silk:
        if o['owner'] == 'U4':
            continue
        g = dist(S, o['shape'])
        if g < 0.6:
            oth.append((round(g, 4), o['owner'], tuple(round(v, 3) for v in o['shape'][1:5])))
    if oth:
        print('      other silk within 0.6:', sorted(oth)[:3])
# every non-U4 silk primitive vs the moved pads (C11 and U4) copper
for s in silk:
    if s['owner'] == 'U4':
        continue
    for p in placed['pads']:
        if p['ref'] in MOVE and 'Top Layer' in p['layers']:
            g = dist(s['shape'], pad_shape(p))
            if g < 0.3:
                print('  OTHER silk %s %s vs moved pad %s-%s: %.4f' % (s['owner'], tuple(round(v, 3) for v in s['shape'][1:5]), p['ref'], p['pad'], g))
                if g < 0.254:
                    fails.append(('other silk vs moved pad', s['owner'], p['ref'], p['pad'], g))
print('STEP 4 %s %s' % ('PASS' if not fails else 'FAIL', fails))
print('should_fix candidates:', should)
