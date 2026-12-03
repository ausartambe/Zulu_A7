"""Verifier step 5: electrical / assembly lens + interaction with the hole A/B/C plans.
  * per changed net: track length, via count and via kinds, base vs placed
  * every track that ends in a U4 / C11 pad: where its end sits in the moved pad (protrusion past the pad edge)
  * C11 bypass: VCC run, GND dog-bone, plane distance from C11's GND via to U4-4's GND via
  * pad copper balance for C11 (tombstoning): copper width leaving each pad
  * bodies within 3.2 mm of hole D on both sides (3D outlines)
  * merge: hole A/B/C plan objects vs hole D's (same object removed twice, or changed copper within 0.3 mm)
"""
import collections
import json
import math
import os

from vgeom import STACK, dist, pad_shape, track_shape, via_shape, point_dist, segseg

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.dirname(HERE)
MF = os.path.dirname(D)
base = json.load(open(os.path.join(MF, 'model_base.json')))
placed = json.load(open(os.path.join(HERE, 'my_placed.json')))
plan = json.load(open(os.path.join(D, 'plan.json')))
parts = json.load(open(os.path.join(D, 'parts.json')))
dec = json.load(open(os.path.join(HERE, 'dec.json')))
MOVE = {p['ref']: (p['dx'], p['dy']) for p in parts}
nets = sorted({t['net'] for t in plan['remove'] + plan['tracks']} | {v['net'] for v in plan['vias'] + plan['remove_vias']})
print('== 5a per changed net: track length (all layers) and vias')
for n in nets:
    row = []
    for M in (base, placed):
        L = sum(math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) for t in M['tracks'] if t['net'] == n)
        byl = collections.Counter()
        for t in M['tracks']:
            if t['net'] == n:
                byl[t['layer']] += math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1'])
        vk = collections.Counter('%s-%s' % (v['span'][0][:3], v['span'][-1][:3]) for v in M['vias'] if v['net'] == n)
        row.append((round(L, 3), sum(vk.values()), dict(vk), {k: round(v, 3) for k, v in byl.items()}))
    if n in ('GND', 'VCC3V3'):
        print('  %-10s tracks %.3f -> %.3f mm, vias %d -> %d' % (n, row[0][0], row[1][0], row[0][1], row[1][1]))
    else:
        print('  %-10s tracks %.3f -> %.3f mm (%+.3f), vias %d -> %d\n      base %s %s\n      plcd %s %s' % (
            n, row[0][0], row[1][0], row[1][0] - row[0][0], row[0][1], row[1][1], row[0][2], row[0][3], row[1][2], row[1][3]))

print('== 5b tracks ending in a moved pad (end position inside the pad; how far the track runs past the pad edge)')
for tag, M in (('base', base), ('placed', placed)):
    for p in M['pads']:
        if p['ref'] not in MOVE:
            continue
        S = pad_shape(p)
        for t in M['tracks']:
            if t['layer'] not in p['layers'] or t['net'] != p['net']:
                continue
            if dist(S, track_shape(t)) > 1e-6:
                continue
            ends = []
            for ex, ey in ((t['x1'], t['y1']), (t['x2'], t['y2'])):
                inside = S[1] <= ex <= S[3] and S[2] <= ey <= S[4]
                # protrusion: distance the round end cap reaches beyond the pad box, measured outward
                over = max(S[1] - (ex - t['w'] / 2), (ex + t['w'] / 2) - S[3], S[2] - (ey - t['w'] / 2), (ey + t['w'] / 2) - S[4], 0) if inside else None
                ends.append('(%.3f,%.3f) %s' % (ex, ey, ('inside, cap past the edge %.3f' % over) if inside else 'outside'))
            print('  %-6s %s-%s [%s] <- track w%.3f %s' % (tag, p['ref'], p['pad'], p['net'], t['w'], ' / '.join(ends)))

print('== 5c C11 bypass geometry')
for tag, M in (('base', base), ('placed', placed)):
    c1 = [p for p in M['pads'] if p['ref'] == 'C11' and p['pad'] == '1'][0]
    c2 = [p for p in M['pads'] if p['ref'] == 'C11' and p['pad'] == '2'][0]
    u8 = [p for p in M['pads'] if p['ref'] == 'U4' and p['pad'] == '8'][0]
    u4 = [p for p in M['pads'] if p['ref'] == 'U4' and p['pad'] == '4'][0]
    gv = [v for v in M['vias'] if v['net'] == 'GND' and 'L2-GND' in v['span'] and 'Top Layer' in v['span'] and
          point_dist(v['x'], v['y'], pad_shape(c1)) < 1.0]
    uv = [v for v in M['vias'] if v['net'] == 'GND' and 'Top Layer' in v['span'] and dist(via_shape(v), pad_shape(u4)) <= 0]
    print('  %-6s C11-2 centre (%.3f,%.3f) to U4-8 centre %.3f mm; C11-1 GND vias %s; U4-4 GND vias %s; plane hop C11 GND via -> U4-4 via %.3f mm; C11 centre -> U4-8 %.3f' % (
        tag, c2['x'], c2['y'], math.hypot(c2['x'] - u8['x'], c2['y'] - u8['y']),
        [(v['x'], v['y'], round(math.hypot(v['x'] - c1['x'], v['y'] - c1['y']), 3)) for v in gv],
        [(v['x'], v['y']) for v in uv],
        min(math.hypot(a['x'] - b['x'], a['y'] - b['y']) for a in gv for b in uv) if gv and uv else -1,
        math.hypot((c1['x'] + c2['x']) / 2 - u8['x'], (c1['y'] + c2['y']) / 2 - u8['y'])))
    for p in (c1, c2):
        S = pad_shape(p)
        wsum = [(round(t['w'], 3), t['net']) for t in M['tracks'] if t['layer'] == 'Top Layer' and t['net'] == p['net'] and dist(S, track_shape(t)) <= 1e-6]
        vin = [v for v in M['vias'] if 'Top Layer' in v['span'] and dist(S, via_shape(v)) <= 0]
        print('         C11-%s [%s]: tracks leaving %s, vias touching %d' % (p['pad'], p['net'], wsum, len(vin)))

print('== 5d 3D bodies within 3.2 mm of hole D (48.26, 20.32)')
for b in dec['bodies']:
    dx, dy = MOVE.get(b['ref'], (0, 0))
    P = [(x + dx, y + dy) for x, y in b['outline']]
    dmin = min(segseg((48.26, 20.32), (48.26, 20.32), P[i], P[(i + 1) % len(P)]) for i in range(len(P)))
    # inside test
    if dmin < 3.2:
        print('  %-4s proj %s h%.2f: %.4f%s' % (b['ref'], b['proj'], b['h'], dmin, '  (moved)' if b['ref'] in MOVE else ''))

print('== 5e interaction with the hole A / B / C plans (same base)')
mine_rm = plan['remove']
mine_rmv = plan['remove_vias']
mine_new = [track_shape(t) for t in plan['tracks']] + [via_shape(v) for v in plan['vias']]
mine_newL = [(t['layer'],) for t in plan['tracks']]
for h in ('holeA', 'holeB', 'holeC'):
    pf = os.path.join(MF, h, 'plan.json')
    if not os.path.exists(pf):
        print('  %s: no plan.json' % h)
        continue
    P = json.load(open(pf))
    Q = json.load(open(os.path.join(MF, h, 'parts.json')))
    dup = [r for r in P.get('remove', []) if r in mine_rm] + [r for r in P.get('remove_vias', []) if r in mine_rmv]
    near = []
    for t in P.get('tracks', []):
        for u in plan['tracks']:
            if t['layer'] == u['layer'] and t['net'] != u['net']:
                d = dist(track_shape(t), track_shape(u))
                if d < 0.3:
                    near.append((round(d, 3), t, u))
    ext = []
    for coll in (P.get('tracks', []), P.get('remove', [])):
        for t in coll:
            ext += [t['x1'], t['x2']]
    xs = [t['x1'] for t in P.get('tracks', [])] + [t['x2'] for t in P.get('tracks', [])] + [v['x'] for v in P.get('vias', [])]
    ys = [t['y1'] for t in P.get('tracks', [])] + [t['y2'] for t in P.get('tracks', [])] + [v['y'] for v in P.get('vias', [])]
    moved = [q['ref'] for q in Q]
    clash = [r for r in moved if r in MOVE]
    print('  %s: %d tracks / %d vias added, region x %.2f..%.2f y %.2f..%.2f; duplicate removals with hole D %d; parts also moved by D %s; close new-new %s' % (
        h, len(P.get('tracks', [])), len(P.get('vias', [])), min(xs) if xs else 0, max(xs) if xs else 0, min(ys) if ys else 0, max(ys) if ys else 0,
        len(dup), clash, near[:2]))
