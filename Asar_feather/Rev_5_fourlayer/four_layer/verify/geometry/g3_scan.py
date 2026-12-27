"""Part 3: (a) Rev 4 full-cut utilisation scan x = 1..49 (band 0.25 / 0.0 at 0.09), to test 'highest is 0.455 at x = 32';
(b) C4 capacity and demand at the x = 30 window and the x = 32 full cut."""
import sys, os, math, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from g2_cut import *  # noqa
def wnet(n):
    if n in SDRAM: return (0.10 + 0.10) / 0.1662
    if n in ('VU', 'USB5V0', 'VBATT', 'NetL1_1', 'NetL2_1', 'NetL3_1'): return (0.20 + 0.09) / 0.1662
    if n in ('VCC1V0', 'VCC1V8', 'VCCADC', 'GNDADC', 'FT-VCORE', 'FT-VPHY', 'FT-VPLL', 'USB_D_P', 'USB_D_N'): return (0.15 + 0.09) / 0.1662
    return 1.0
def real_w(X, nets_ok, y0=-1, y1=99, layers=('Top Layer', 'L3-SIG', 'L4-SIG', 'Bottom Layer')):
    tot = 0.0; n = 0
    for t in M['tracks']:
        if t['layer'] not in layers or not nets_ok(t['net']): continue
        xa, xb = sorted((t['x1'], t['x2']))
        if xa < X < xb or (xa == X != xb):
            y = t['y1'] + (X - t['x1']) / (t['x2'] - t['x1']) * (t['y2'] - t['y1'])
            if y0 <= y <= y1: tot += wnet(t['net']); n += 1
    return n, tot
mode = sys.argv[1] if len(sys.argv) > 1 else 'scan'
L4 = ('Top Layer', 'L3-SIG', 'L4-SIG', 'Bottom Layer')
if mode == 'scan':
    obs = {l: pad_obs(l) + via_obs_r4(l) for l in L4}
    rows = []
    for band in (0.25, 0.0):
        for xi in range(1, 50):
            X = float(xi)
            cap = sum(capacity(obs[l], X, 0.09, band)[0] for l in L4)
            n, w = real_w(X, lambda q: q not in ('GND', 'VCC3V3'))
            n2, w2 = real_w(X, lambda q: True)
            rows.append((band, X, cap, n, w, w / cap if cap else 0, w2 / cap if cap else 0))
        top = sorted([r for r in rows if r[0] == band], key=lambda r: -r[5])[:6]
        print('band %.2f: top utilisation (weighted non-plane crossings / Rev 4 capacity):' % band)
        for r in top: print('   x=%2d cap %3d crossings %3d weighted %.1f util %.3f (incl. plane-net tracks %.3f)' % (r[1], r[2], r[3], r[4], r[5], r[6]))
else:
    X = float(sys.argv[2]); y0 = float(sys.argv[3]); y1 = float(sys.argv[4])
    kept = lambda n: n not in GONE
    def via_obs_c4(layer):
        seen = set(); out = []
        for v in M['vias']:
            key = (round(v['x'], 3), round(v['y'], 3))
            plane = v['net'] == 'GND'
            if plane:
                # GND: Top laser (Top); Bottom ties pass L3 (Bottom, L3); L3 ties (L3)
                want = (layer == 'Top Layer' and 'Top Layer' in v['span']) or (layer != 'Top Layer' and 'Bottom Layer' in v['span'])
                sz = v['size'] if layer != 'L3-SIG' else 0.27
            else:
                sp = set(v['span'])
                want = (layer == 'Top Layer' and 'Top Layer' in sp) or (layer == 'Bottom Layer' and ('Bottom Layer' in sp or 'L5-VCC3V3' in sp)) or \
                       (layer == 'L3-SIG')
                sz = 0.27 if layer == 'L3-SIG' else 0.25
            if want and (key, layer) not in seen:
                seen.add((key, layer)); out.append({'k': 'circle', 'x': v['x'], 'y': v['y'], 'r': sz / 2, 'net': v['net']})
        return out
    for clr in (0.09, 0.0762):
        for band in (0.25, 0.0):
            caps = {}
            for l in ('Top Layer', 'L3-SIG', 'Bottom Layer'):
                base = pad_obs(l) + (track_obs(l, kept) if l != 'L3-SIG' else [])
                caps[l] = (capacity(base, X, clr, band, y0, y1)[0], capacity(base + via_obs_c4(l), X, clr, band, y0, y1)[0])
            print('  clr %.4f band %.2f C4 V0 %s=%d  V2-like %s=%d' % (clr, band, [c[0] for c in caps.values()], sum(c[0] for c in caps.values()),
                  [c[1] for c in caps.values()], sum(c[1] for c in caps.values())))
    cnt, tot, per = mst_cross(X, (GONE - {'GND'}) | {'VCC3V3'}, y0, y1)
    cv, tv, _ = mst_cross(X, {'VCC3V3'}, y0, y1)
    print('  C4 MST demand (stripped + VCC3V3): %d edges, %.1f weighted (VCC3V3 part %d)' % (cnt, tot, cv))
    n, w = real_w(X, lambda q: q not in ('GND', 'VCC3V3'), y0, y1)
    print('  Rev 4 weighted real crossings (non-plane, signal layers) %d / %.1f' % (n, w))
