"""pads.py -- two-terminal SMD parts: what each land offers the solder and the heat, before / after the pass (read-only).

    python -B pads.py [REF ...]
Per pad (raster 0.005 mm, same-net copper of the pad's layer only):
  wet   copper inside the pad's mask opening (pad + exposed track / spoke / fill / teardrop copper), mm2
  cu1   same-net copper of that layer joined to the pad within 1.0 mm of the pad centre (lateral heat spreading), mm2
  via   same-net vias on that layer within 1.0 mm of the pad centre joined to that copper
Prints every 0201 / 0402 part whose wet or cu1 ratio between its two pads changed by more than 15 % with the pass, plus the
named REFs; then the worst cu1 ratios on the saved board.
"""
import collections
import math
import sys

import numpy as np
from PIL import ImageDraw
from scipy import ndimage

sys.dont_write_bytecode = True
import rd  # noqa: E402

MASKX = {'U1': 0.0, 'U2': 0.035, 'R130': 0.035, 'R133': 0.035, 'C3': 0.02, 'X3': 0.04}
C = 0.005


def mask_of(p):
    if p['flags'] and p['flags'][1] == 2:
        return p['mask']
    return MASKX.get(p['ref'], 0.05)


def bb(pts):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def index(B):
    for r in B['regions']:
        r['bb'] = bb(r['pts'])
    for t in B['tracks']:
        t['bb'] = (min(t['x1'], t['x2']) - t['w'] / 2, min(t['y1'], t['y2']) - t['w'] / 2, max(t['x1'], t['x2']) + t['w'] / 2, max(t['y1'], t['y2']) + t['w'] / 2)


def hit(b, box):
    return not (b[0] > box[2] or b[2] < box[0] or b[1] > box[3] or b[3] < box[1])


def measure(B, ref):
    ps = [p for p in B['pads'] if p['ref'] == ref]
    if len(ps) != 2 or any(p['hole'] > 0 for p in ps) or ps[0]['layer'] != ps[1]['layer'] or ps[0]['layer'] not in ('Top Layer', 'Bottom Layer'):
        return None
    L = ps[0]['layer']
    cx, cy = (ps[0]['x'] + ps[1]['x']) / 2, (ps[0]['y'] + ps[1]['y']) / 2
    box = (cx - 1.6, cy - 1.6, cx + 1.6, cy + 1.6)
    R = rd.Raster(C, box)
    X = box[0] + (np.arange(R.nx) + .5) * C
    Y = box[1] + (np.arange(R.ny) + .5) * C
    XX, YY = np.meshgrid(X, Y)
    out = []
    for p in ps:
        im = R.img()
        dr = ImageDraw.Draw(im)
        for r in B['regions']:
            if r['layer'] == L and r['kind'] in ('0', '') and not r['keepout'] and r['net'] == p['net'] and hit(r['bb'], box):
                R.poly(dr, r['pts'], 1)
                [R.poly(dr, h, 0) for h in r['holes']]
        for t in B['tracks']:
            if t['layer'] == L and t['net'] == p['net'] and hit(t['bb'], box):
                R.poly(dr, rd.capsule(t['x1'], t['y1'], t['x2'], t['y2'], t['w'] / 2), 1)
        vias = [v for v in B['vias'] if L in v['span'] and v['net'] == p['net'] and abs(v['x'] - cx) < 1.6 and abs(v['y'] - cy) < 1.6]
        for v in vias:
            R.poly(dr, rd.capsule(v['x'], v['y'], v['x'], v['y'], v['size'] / 2), 1)
        for q in B['pads']:
            if q['net'] == p['net'] and abs(q['x'] - cx) < 3 and abs(q['y'] - cy) < 3:
                g = rd.pad_poly(q, L)
                if g:
                    R.poly(dr, g, 1)
        cu = R.arr(im)
        im = R.img()
        dr = ImageDraw.Draw(im)
        R.poly(dr, rd.pad_poly(p, L, mask_of(p)), 1)
        opn = R.arr(im)
        lab, n = ndimage.label(cu)
        iy, ix = int((p['y'] - box[1]) / C), int((p['x'] - box[0]) / C)
        own = lab == lab[iy, ix] if lab[iy, ix] else np.zeros_like(cu)
        near = (XX - p['x']) ** 2 + (YY - p['y']) ** 2 <= 1.0
        nv = sum(1 for v in vias if math.hypot(v['x'] - p['x'], v['y'] - p['y']) <= 1.0 and own[int((v['y'] - box[1]) / C), int((v['x'] - box[0]) / C)])
        out.append(dict(pad=p['pad'], net=p['net'], wet=(cu & opn).sum() * C * C, cu1=(own & near).sum() * C * C, via=nv,
                        size=(p['top'][0], p['top'][1])))
    return L, out


def ratio(a, b):
    return max(a, b) / max(min(a, b), 1e-9)


if __name__ == '__main__':
    A, Z = rd.load(rd.BEFORE), rd.load(rd.SAVED)
    index(A)
    index(Z)
    named = sys.argv[1:]
    refs = sorted({p['ref'] for p in Z['pads'] if p['ref'] and p['ref'][0] in 'CRLD'})
    rows = []
    for ref in refs:
        z = measure(Z, ref)
        if not z:
            continue
        a = measure(A, ref)
        small = max(z[1][0]['size']) < 0.65
        zw, zc = ratio(z[1][0]['wet'], z[1][1]['wet']), ratio(z[1][0]['cu1'], z[1][1]['cu1'])
        if a:
            aw, ac = ratio(a[1][0]['wet'], a[1][1]['wet']), ratio(a[1][0]['cu1'], a[1][1]['cu1'])
        else:
            aw = ac = float('nan')
        rows.append((ref, z, a, zw, zc, aw, ac, small))
    fmt = lambda o: '%s %s wet %.4f cu1 %.3f via %d' % (o['pad'], o['net'], o['wet'], o['cu1'], o['via'])
    print('parts measured: %d' % len(rows))
    print('0201/0402 parts whose pad-to-pad ratio changed > 15 %% (wet or cu1), or named:')
    for ref, z, a, zw, zc, aw, ac, small in rows:
        ch = (not a) or abs(zw / aw - 1) > .15 or abs(zc / ac - 1) > .15
        if (small and ch) or ref in named:
            print('  %-5s %s  AFTER [%s | %s] wet x%.2f cu1 x%.2f   BEFORE %s' % (
                ref, z[0][:3], fmt(z[1][0]), fmt(z[1][1]), zw, zc,
                ('[%s | %s] %s wet x%.2f cu1 x%.2f' % (fmt(a[1][0]), fmt(a[1][1]), a[0][:3], aw, ac)) if a else 'n/a'))
    print('worst cu1 ratio, 0201/0402, saved board:')
    for ref, z, a, zw, zc, aw, ac, small in sorted([r for r in rows if r[7]], key=lambda r: -r[4])[:12]:
        print('  %-5s %s [%s | %s] cu1 x%.2f (before x%.2f)' % (ref, z[0][:3], fmt(z[1][0]), fmt(z[1][1]), zc, ac))
