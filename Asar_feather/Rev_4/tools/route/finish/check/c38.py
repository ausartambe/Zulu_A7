"""c38.py -- C38 (0201, 10 nF, Q1 bypass) on the Top: the heat path each land sees during reflow (read-only).

    python -B c38.py
Lists the copper on each C38 land (tracks, vias, pads they reach, fill distance), the conduction of each strap (1-D,
k_Cu 390 W/mK, outer copper 35 um, via barrel 18 um plating, Top-L2 dielectric 0.071 mm) and before vs after.
"""
import math
import sys

sys.dont_write_bytecode = True
import rd  # noqa: E402

K, T_OUT, T_BAR, H12 = 390.0, 35e-6, 18e-6, 0.071e-3


def touching(B, L, x, y, net, r=0.02):
    hit = []
    for t in B['tracks']:
        if t['layer'] == L and t['net'] == net and rd.seg_pt(t['x1'], t['y1'], t['x2'], t['y2'], x, y) <= t['w'] / 2 + r:
            hit.append(t)
    return hit


for tag, path in (('before', rd.BEFORE), ('after', rd.SAVED)):
    B = rd.load(path)
    print('==', tag)
    for p in [q for q in B['pads'] if q['ref'] == 'C38']:
        L = p['layer']
        print(' C38-%s %s %s at (%.3f, %.3f) %.2f x %.2f' % (p['pad'], p['net'], L, p['x'], p['y'], p['top'][0], p['top'][1]))
        seen, front, tot = set(), [(p['x'], p['y'])], 0.0
        # walk the tracks from the pad
        tr = []
        while front:
            x, y = front.pop()
            for t in touching(B, L, x, y, p['net']):
                k = (round(t['x1'], 3), round(t['y1'], 3), round(t['x2'], 3), round(t['y2'], 3))
                if k in seen:
                    continue
                seen.add(k)
                tr.append(t)
                for e in ((t['x1'], t['y1']), (t['x2'], t['y2'])):
                    if math.hypot(e[0] - p['x'], e[1] - p['y']) < 2.0:
                        front.append(e)
        for t in tr:
            ln = math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1'])
            print('    track w%.2f (%.3f, %.3f)-(%.3f, %.3f) length %.3f' % (t['w'], t['x1'], t['y1'], t['x2'], t['y2'], ln))
        ends = {(round(t['x1'], 3), round(t['y1'], 3)) for t in tr} | {(round(t['x2'], 3), round(t['y2'], 3)) for t in tr} | {(round(p['x'], 3), round(p['y'], 3))}
        for v in B['vias']:
            if L in v['span'] and v['net'] == p['net'] and any(math.hypot(v['x'] - a, v['y'] - b) < v['size'] / 2 + 0.01 for a, b in ends):
                print('    via %.2f/%.2f %s-%s at (%.3f, %.3f), %.3f from the land centre' % (v['size'], v['hole'], v['span'][0], v['span'][-1], v['x'], v['y'], math.hypot(v['x'] - p['x'], v['y'] - p['y'])))
        for q in B['pads']:
            if q is p or q['net'] != p['net']:
                continue
            g = rd.pad_poly(q, L)
            if g and any(rd.ring_pt_dist([g], a, b) < 0.01 for a, b in ends):
                print('    reaches pad %s-%s %.2f x %.2f at (%.3f, %.3f)' % (q['ref'], q['pad'], q['top'][0], q['top'][1], q['x'], q['y']))
        fl = [(rd.ring_pt_dist([r['pts']] + r['holes'], p['x'], p['y']), r['pname']) for r in B['regions'] if r['layer'] == L and r['pname'] and r['net'] == p['net']]
        if fl:
            d = min(fl)
            print('    nearest own-net poured copper on %s: %.3f mm from the land centre (%s)' % (L, d[0], d[1]))
        else:
            print('    no own-net poured copper on %s' % L)
# 1-D conduction of the two straps on the saved board
s1 = 0.38 - 0.175       # C38-1 land edge (y 16.65) to the land of the 0.35 via at (16.94, 16.365) along the strap
g1 = K * 0.30e-3 * T_OUT / (s1 * 1e-3)
gb = K * math.pi * 0.20e-3 * T_BAR / H12
print('C38-1 strap 0.30 x %.3f mm: %.4f W/K; via barrel Top-L2 (0.20 hole): %.4f W/K; in series %.4f W/K into the L2 GND plane' % (s1, g1, gb, 1 / (1 / g1 + 1 / gb)))
