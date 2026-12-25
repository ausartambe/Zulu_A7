"""fid_check.py -- the six fiducials of the saved board, measured from the file (read-only).

    python -B fid_check.py

For each FD: pad record (side, size, shape, hole, net, mask and paste expansion and whether set by hand); nearest copper of
any kind on its side (tracks, vias, pads, regions) from the dot edge; nearest other mask opening (pads; vias are tented by
rule) and the mask web; nearest EXPOSED copper of another feature from the fiducial centre (the vision clear zone: >= 1.0 mm
= dot radius beyond the dot is the usual minimum, 1.5 mm preferred); nearest print (ink boxes of shown texts, overlay
lines / arcs) from the opening edge; nearest part body on that side with its height; routed edge and hole centres.
Pattern: per side, the three dots against their own image under a 180 degree turn (a symmetric set lets a turned board pass).
"""
import json
import math
import os
import sys

sys.dont_write_bytecode = True
import rd  # noqa: E402

TOOLS = rd.ROOT + '/tools'
sys.path.insert(0, TOOLS)
import body_check  # noqa: E402

B = rd.load(rd.SAVED)
MASKX = {'U1': 0.0, 'U2': 0.035, 'R130': 0.035, 'R133': 0.035, 'C3': 0.02, 'X3': 0.04}
HT = json.load(open(TOOLS + '/body_heights.json'))['height_max_mm']
M = json.load(open(TOOLS + '/route/body_gate/model.json'))
D = json.load(open(TOOLS + '/route/body_gate/comps.json'))
bodies = body_check.build(M, D)
pat = {c['ref']: c['pattern'] for c in D['comps']}


def mask_of(p):
    if p['flags'] and p['flags'][1] == 2:
        return p['mask']
    return MASKX.get(p['ref'], 0.05)


def pad_dist(p, L, x, y, grow=0.0):
    q = rd.pad_poly(p, L, grow)
    return rd.ring_pt_dist([q], x, y) if q else 9e9


def ink_box(t):
    h, e = t['h'], t['stroke'] / 2
    s = t['text']
    w = sum((5 / 6 if c in '1I' else 1) for c in s[:-1]) * h + (1 / 3 if s[-1] in '1I' else 2 / 3) * h
    x, y = t['x'], t['y']
    bx = {0: [x - e, y - e, x + w + e, y + h + e], 90: [x - h - e, y - e, x + e, y + w + e],
          180: [x - w - e, y - h - e, x + e, y + e], 270: [x - e, y - w - e, x + h + e, y + e]}[t['rot']]
    if t['layer'] == 'Bottom Overlay' and t['mirror']:
        bx = [2 * x - bx[2], bx[1], 2 * x - bx[0], bx[3]]
    return bx


def box_dist(b, x, y):
    return math.hypot(max(b[0] - x, 0, x - b[2]), max(b[1] - y, 0, y - b[3]))


def main():
    fids = sorted([p for p in B['pads'] if p['ref'] is None and p['pad'].startswith('FD')], key=lambda p: p['pad'])
    print('fiducial pads found:', [p['pad'] for p in fids])
    for f in fids:
        L = f['layer']
        side = 'Top' if L == 'Top Layer' else 'Bottom'
        ov = 'Top Overlay' if side == 'Top' else 'Bottom Overlay'
        x, y = f['x'], f['y']
        dot = f['top'][0] / 2
        Ro = dot + f['mask']
        print('%s %s at (%.3f, %.3f): dot %.3f x %.3f shape %d, hole %.2f, net %s, mask %+.3f (opening %.2f mm), paste %+.3f, by hand %s' % (
            f['pad'], side, x, y, f['top'][0], f['top'][1], f['top'][2], f['hole'], f['net'], f['mask'], 2 * Ro, f['paste'], f['flags']))
        cu = []
        for t in B['tracks']:
            if t['layer'] == L:
                cu.append((rd.seg_pt(t['x1'], t['y1'], t['x2'], t['y2'], x, y) - t['w'] / 2, 'track ' + str(t['net'])))
        for v in B['vias']:
            if L in v['span']:
                cu.append((math.hypot(v['x'] - x, v['y'] - y) - v['size'] / 2, 'via %s %s' % (v['net'], '/'.join(s[:3] for s in (v['span'][0], v['span'][-1])))))
        for p in B['pads']:
            if p is f:
                continue
            d = pad_dist(p, L, x, y)
            if d < 9e8:
                cu.append((d, 'pad %s-%s %s' % (p['ref'], p['pad'], p['net'])))
        for r in B['regions']:
            if r['layer'] == L and r['kind'] in ('0', '') and not r['keepout']:
                cu.append((rd.ring_pt_dist([r['pts']] + r['holes'], x, y), 'region ' + (r['pname'] or 'teardrop ' + str(r['net']))))
        cu.sort()
        print('    nearest copper from the dot edge: %s' % ', '.join('%.3f %s' % (d - dot, w) for d, w in cu[:3]))
        op = []
        for p in B['pads']:
            if p is f or not (p['layer'] == L or (p['layer'] == 'Multi-Layer')):
                continue
            g = mask_of(p) if p['ref'] is not None else p['mask']
            d = pad_dist(p, L, x, y, g)
            if d < 9e8:
                ex = pad_dist(p, L, x, y)           # exposed copper of that pad (pad copper inside its opening)
                op.append((d - Ro, ex, 'opening %s-%s' % (p['ref'], p['pad'])))
        op.sort()
        print('    nearest other mask opening: web %.3f mm (%s); nearest exposed copper of another feature %.3f mm from the centre (%s)' % (
            op[0][0], op[0][2], min(o[1] for o in op), min(op, key=lambda o: o[1])[2]))
        ink = []
        for t in B['texts']:
            if t['layer'] == ov and t['shown'] and t['text'].strip():
                ink.append((box_dist(ink_box(t), x, y) - Ro, 'text %r (%s)' % (t['text'], t['owner'] or 'free')))
        for t in B['tracks']:
            if t['layer'] == ov:
                ink.append((rd.seg_pt(t['x1'], t['y1'], t['x2'], t['y2'], x, y) - t['w'] / 2 - Ro, 'line ' + str(t['comp'] or 'free')))
        for a in B['arcs']:
            if a['layer'] == ov:
                ink.append((abs(math.hypot(a['x'] - x, a['y'] - y) - a['r']) - a['w'] / 2 - Ro, 'arc ' + str(a['comp'] or 'free')))
        ink.sort()
        print('    nearest print from the opening edge: %s' % ', '.join('%.3f %s' % z for z in ink[:2]))
        bd = []
        for ref, part in bodies[side].items():
            for b in part['body']:
                bd.append((box_dist(b, x, y) - Ro, ref, HT.get(pat.get(ref, ''), None)))
        bd.sort()
        print('    nearest bodies from the opening edge: %s' % ', '.join('%.3f %s (h %s mm)' % z for z in bd[:3]))
        tall = [z for z in bd if z[2] and z[2] >= 1.0 and z[0] < 3.0]
        print('    bodies >= 1.0 mm tall within 3 mm of the opening: %s' % (', '.join('%.2f %s h%.2f' % z for z in tall) or 'none'))
        print('    routed edge %.3f mm from the centre; nearest hole centre %.3f mm' % (rd.edge_dist(x, y), min(math.hypot(x - a, y - b) for a, b in rd.HOLES)))
    for side in ('Top Layer', 'Bottom Layer'):
        P = [(f['x'], f['y']) for f in fids if f['layer'] == side]
        rot = [(rd.W - a, rd.H - b) for a, b in P]
        worst = max(min(math.hypot(a - c, b - d) for c, d in P) for a, b in rot)
        best = min(min(math.hypot(a - c, b - d) for c, d in P) for a, b in rot)
        s = sorted(math.dist(P[i], P[j]) for i in range(3) for j in range(i))
        area = abs((P[1][0] - P[0][0]) * (P[2][1] - P[0][1]) - (P[2][0] - P[0][0]) * (P[1][1] - P[0][1])) / 2
        mx = [(rd.W - a, b) for a, b in P]
        print('%s pattern: sides %s mm, triangle %.1f mm2; 180-degree image: nearest dot-to-image %.2f mm, farthest %.2f mm' % (
            side, ['%.2f' % v for v in s], area, best, worst))


if __name__ == '__main__':
    main()
