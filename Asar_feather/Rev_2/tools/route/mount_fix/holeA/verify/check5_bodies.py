"""Check 5 (bodies), my own code:
 (a) the body_check model (datasheet BODY boxes, nominal + max, centred on the pad extent, turned by the comps rot;
     X2 bottom housings from the pin rows; connector outlines from 'mech'), rebuilt here from MY moved pads and MY
     patched rotations (R136 90 -> 180 from parts.json);
 (b) Altium's own 3D bodies (ComponentBodies6, decoded by raw_dump.py), moved / turned with their parts, against the
     board's Component Clearance rule (Rules6: 0.254 default, 0.05 for X2 pairs);
 keepout distance of every body from the hole A centre, both sides, nominal and max."""
import collections
import copy
import json
import math

from geo import Poly, dist, point_dist, rect
import world as W

BODY = {
    'R0201': (0.60, 0.30, 0.63, 0.33), 'C0201': (0.60, 0.30, 0.63, 0.33),
    'R0402': (1.00, 0.50, 1.05, 0.55), 'C0402': (1.00, 0.50, 1.15, 0.65),
    'C0603': (1.60, 0.80, 1.85, 1.05), 'IND0603': (1.60, 0.80, 1.75, 0.95), 'LED0603': (1.60, 0.80, 1.70, 0.90),
    'C0805': (2.00, 1.25, 2.20, 1.45), 'IND2520': (2.50, 2.00, 2.70, 2.20),
    'SOT23-5': (2.95, 1.60, 3.10, 1.75), 'QFN28-UFD-4X5': (4.00, 5.00, 4.10, 5.10),
    'XC7A35T-CPG236': (10.0, 10.0, 10.1, 10.1), '742C043': (1.60, 1.60, 1.80, 1.80), '742C083': (3.20, 1.60, 3.40, 1.80),
    '742C163': (6.40, 1.60, 6.60, 1.80), '32X25': (2.50, 3.20, 2.60, 3.30), 'EVERLIGHT-19-337': (1.60, 1.60, 1.70, 1.70),
    'PTS810': (4.20, 3.20, 4.30, 3.30),
    'QFN-64-9X9-P0.5-EP4.35': (9.0, 9.0, 9.075, 9.075), 'FBGA-54-8X8-P0.8': (8.0, 8.0, 8.1, 8.1),
    'WSON-8-6X5-P1.27': (6.0, 5.0, 6.1, 5.1), 'TDFN-8-2X3-P0.5': (2.0, 3.0, 2.15, 3.15),
}
H = W.HOLE_A
D = json.load(open('comps_mine.json'))
DA = copy.deepcopy(D)
for c in DA['comps']:
    for m in W.PARTS:
        if c['ref'] == m['ref']:
            assert round(c['rot']) % 360 == m['from']['rot'] % 360, c
            c['rot'] = float(m['to']['rot'] % 360)
            c['layer'] = 'TOP' if m['to']['layer'] == 'Top' else 'BOTTOM'
print('patched comps:', [(c['ref'], c['rot'], c['layer']) for c in DA['comps'] if c['ref'] in W.TF])
findings = []


def model(objs, comps):
    C = {c['ref']: c for c in comps['comps']}
    pads = collections.defaultdict(list)
    for o in objs:
        if o.kind == 'pad':
            pads[o.ref].append(o)
    parts = {'Top': {}, 'Bottom': {}}
    for ref, ps in pads.items():
        if ref not in C:
            continue
        own = 'Top' if C[ref]['layer'] == 'TOP' else 'Bottom'
        side_layer = 'Top Layer' if own == 'Top' else 'Bottom Layer'
        on = [p for p in ps if p.layer == side_layer]
        if not on:
            continue
        e = (min(p.bb[0] for p in on), min(p.bb[1] for p in on), max(p.bb[2] for p in on), max(p.bb[3] for p in on))
        pat = C[ref]['pattern']
        if ref in comps['mech']:
            mm = comps['mech'][ref]
            offs = mm.get('offs') or [mm['off']]
            offt = mm.get('offs_max') or offs
            nom = [Poly(rect((e[0] + o[0] + e[2] + o[2]) / 2, (e[1] + o[1] + e[3] + o[3]) / 2,
                             (e[2] + o[2]) - (e[0] + o[0]), (e[3] + o[3]) - (e[1] + o[1]))) for o in offs]
            mx = [Poly(rect((e[0] + o[0] + e[2] + o[2]) / 2, (e[1] + o[1] + e[3] + o[3]) / 2,
                            (e[2] + o[2]) - (e[0] + o[0]), (e[3] + o[3]) - (e[1] + o[1]))) for o in offt]
        elif pat in BODY:
            L, Wd, Lt, Wt = BODY[pat]
            if round(C[ref]['rot']) % 180 == 90:
                L, Wd, Lt, Wt = Wd, L, Wt, Lt
            cx, cy = (e[0] + e[2]) / 2, (e[1] + e[3]) / 2
            nom = [Poly(rect(cx, cy, L, Wd))]
            mx = [Poly(rect(cx, cy, Lt, Wt))]
        else:
            continue
        parts[own][ref] = {'nom': nom, 'max': mx}
    # X2 housings (bottom), from the pin rows
    rows = collections.defaultdict(list)
    for p in pads.get('X2', []):
        if p.pad.isdigit() and p.layer == 'Bottom Layer':
            rows[round(p.pos[1], 1)].append(p)
    for y, r in rows.items():
        xs_ = [p.pos[0] for p in r]
        ys_ = [p.pos[1] for p in r]
        h = Poly(rect((min(xs_) + max(xs_)) / 2, (min(ys_) + max(ys_)) / 2, max(xs_) - min(xs_) + 2.54, max(ys_) - min(ys_) + 2.54))
        ns = sorted(int(p.pad) for p in r)
        parts['Bottom']['X2[%d-%d]' % (ns[0], ns[-1])] = {'nom': [h], 'max': [h]}
    return parts


base, _, _ = W.build(False)
after, _, _ = W.build(True)
MB = model(base, D)
MA = model(after, DA)

print('== (a) body_check model: bodies within r 3.3 of hole A, per side (nominal / max)')
for name, M in (('BASE', MB), ('AFTER', MA)):
    for side in ('Top', 'Bottom'):
        rows = []
        for ref, b in M[side].items():
            dn = min(point_dist(H, p) for p in b['nom'])
            dm = min(point_dist(H, p) for p in b['max'])
            if min(dn, dm) < 3.3:
                rows.append((round(dn, 4), round(dm, 4), ref))
        rows.sort()
        print('  %s %s: %s' % (name, side, rows))
        if name == 'AFTER':
            for dn, dm, ref in rows:
                if min(dn, dm) < 2.50 - 1e-9:
                    findings.append(('BLOCK', 'body inside r 2.50', side, ref, dn, dm))

print()
print('== (a) moved parts: body-body (nominal >= 0.10, max no overlap) and body-pad (>= 0.10; >= 0.25 to X1 shell/tabs)')
moved = set(W.TF)
pads_after = [o for o in after if o.kind == 'pad']
for side in ('Top', 'Bottom'):
    M = MA[side]
    layer = 'Top Layer' if side == 'Top' else 'Bottom Layer'
    for ref in sorted(M):
        if ref.split('[')[0] not in moved:
            continue
        b = M[ref]
        rows = []
        for other, ob in M.items():
            if other == ref:
                continue
            g = min(dist(x, y, cap=1.0) for x in b['nom'] for y in ob['nom'])
            gm = min(dist(x, y, cap=1.0) for x in b['max'] for y in ob['max'])
            if g < 1.0:
                rows.append(('body', other, round(g, 4), round(gm, 4)))
                if g < 0.10 - 1e-9 or gm < 0:
                    findings.append(('BLOCK', 'body-body', ref, other, g, gm))
        for p in pads_after:
            if p.ref == ref or p.layer != layer:
                continue
            g = min(dist(x, p, cap=1.0) for x in b['nom'])
            gm = min(dist(x, p, cap=1.0) for x in b['max'])
            need = 0.25 if p.ref == 'X1' else 0.10
            if g < 1.0:
                rows.append(('pad', p.id, round(g, 4), round(gm, 4)))
                if g < need - 1e-9:
                    findings.append(('BLOCK', 'body-pad', ref, p.id, g, need))
                elif gm < 0:
                    findings.append(('WARN', 'body_pad_max', ref, p.id, gm))
        # other parts' bodies over this part's (moved) pads
        for other, ob in M.items():
            if other.split('[')[0] == ref:
                continue
            for p in pads_after:
                if p.ref != ref or p.layer != layer:
                    continue
                g = min(dist(x, p, cap=1.0) for x in ob['nom'])
                gm = min(dist(x, p, cap=1.0) for x in ob['max'])
                need = 0.25 if other == 'X1' else 0.10
                if g < 1.0:
                    rows.append(('pad<-body', other + ' over ' + p.id, round(g, 4), round(gm, 4)))
                    if g < need - 1e-9:
                        findings.append(('BLOCK', 'body-over-moved-pad', other, p.id, g, need))
                    elif gm < 0:
                        findings.append(('WARN', 'body_pad_max over moved pad', other, p.id, gm))
        rows.sort(key=lambda r: r[2])
        print('  %s %s nearest: %s' % (side, ref, rows[:5]))

print()
print('== (b) Altium 3D bodies (ComponentBodies6), moved with their parts; Component Clearance 0.254 (X2 pairs 0.05)')
R = json.load(open('raw_base.json'))
bodies_b, bodies_a = [], []
for b in R['bodies']:
    P = Poly(b['outline'])
    side = 'Top' if b['side'] == '0' else 'Bottom'
    bodies_b.append((b['ref'], side, P, b['h']))
    f = W.TF.get(b['ref'])
    bodies_a.append((b['ref'], side, P.moved(f) if f else P, b['h']))
for name, BB in (('BASE', bodies_b), ('AFTER', bodies_a)):
    rows = []
    for ref, side, P, h in BB:
        d = point_dist(H, P)
        if d < 3.3:
            rows.append((round(d, 4), side, ref, round(h, 2)))
    rows.sort()
    print('  %s 3D bodies within r 3.3 of hole A: %s' % (name, rows))
    if name == 'AFTER':
        for d, side, ref, h in rows:
            if d < 2.5 - 1e-9:
                findings.append(('BLOCK', '3D body inside r 2.50', ref, side, d))
for ref, side, P, h in bodies_a:
    if ref not in moved:
        continue
    rows = []
    for r2, s2, P2, h2 in bodies_a:
        if r2 == ref or s2 != side:
            continue
        g = dist(P, P2, cap=1.0)
        need = 0.05 if 'X2' in (ref, r2) else 0.254
        if g < 1.0:
            rows.append((round(g, 4), r2, need))
            if g < need - 1e-6:
                findings.append(('BLOCK', '3D component clearance', ref, r2, g, need))
    # base value for the same pair set
    gb = []
    for r0, s0, P0, h0 in bodies_b:
        if r0 != ref:
            continue
        for r2, s2, P2, h2 in bodies_b:
            if r2 == ref or s2 != s0:
                continue
            g = dist(P0, P2, cap=1.0)
            if g < 1.0:
                gb.append((round(g, 4), r2))
    rows.sort()
    gb.sort()
    print('  %s (%s): after nearest %s | base nearest %s' % (ref, side, rows[:3], gb[:3]))
print()
print('CHECK5 findings:', findings if findings else 'none')
