"""picture.py BOARD.PcbDoc MODEL.json Top|Bottom OUT.png [SCALE] [x0 y0 x1 y1]: one outer side of a saved board as it looks through green solder mask:
bare laminate dark, copper under mask lighter (tracks, areas with their gaps, vias), pads gold, holes black, printing white.  MODEL.json is tools/route_model.py of the same board.
Bottom is mirrored, as seen from below.  Read-only."""
import json, math, sys
sys.dont_write_bytecode = True
import os; sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)) + '/silk', os.path.dirname(os.path.abspath(__file__))]
import regions, sk
from PIL import Image, ImageDraw
f, mj, side, out = sys.argv[1:5]; a = list(map(float, sys.argv[5:])); K = a[0] if a else 30.; x0, y0, x1, y1 = a[1:5] if len(a) > 1 else (0, 0, sk.W, sk.H)
SS = 3; k = K * SS; m = side == 'Bottom'; LY = side + ' Layer'; M = json.load(open(mj)); R, P, N = regions.load(f)
BARE, CU, GOLD, INK, HOLE = (18, 52, 38), (46, 116, 74), (222, 186, 92), (246, 246, 246), (12, 12, 12)
X = (lambda x: (x1 - x) * k) if m else (lambda x: (x - x0) * k); Y = lambda y: (y1 - y) * k; S = (int((x1 - x0) * k), int((y1 - y0) * k))
im = Image.new('RGB', S, BARE); d = ImageDraw.Draw(im)
def cap(p, q, r, c):
    p, q = (X(p[0]), Y(p[1])), (X(q[0]), Y(q[1])); r *= k; l = math.dist(p, q)
    if l > 0: u, v = (q[1] - p[1]) / l * r, -(q[0] - p[0]) / l * r; d.polygon([(p[0] + u, p[1] + v), (q[0] + u, q[1] + v), (q[0] - u, q[1] - v), (p[0] - u, p[1] - v)], fill=c)
    for z in (p, q): d.ellipse([z[0] - r, z[1] - r, z[0] + r, z[1] + r], fill=c)
for r in R:
    if r['layer'] == LY and r['net'] and not r['keepout'] and (r['poly'] is None or r['stream'] == 'ShapeBasedRegions6'):
        ma = Image.new('1', S); e = ImageDraw.Draw(ma); e.polygon([(X(x), Y(y)) for x, y in r['pts']], fill=1)
        for h in r['holes']: e.polygon([(X(x), Y(y)) for x, y in h], fill=0)
        im.paste(CU, mask=ma)
for t in M['tracks']:
    if t['layer'] == LY: cap((t['x1'], t['y1']), (t['x2'], t['y2']), t['w'] / 2, CU)
for v in M['vias']:
    if LY in v['span']: cap((v['x'], v['y']), (v['x'], v['y']), v['size'] / 2, (60, 140, 92))
for q in M['pads']:
    if LY not in q['layers']: continue
    w, h, x, y = q['w'], q['h'], q['x'], q['y']; b = [min(X(x - w / 2), X(x + w / 2)), Y(y + h / 2), max(X(x - w / 2), X(x + w / 2)), Y(y - h / 2)]
    if q['shape'] == 'circle': d.ellipse(b, fill=GOLD)
    elif q['shape'] in ('oval', 'roundrect'): d.rounded_rectangle(b, min(w, h) * k * (.5 if q['shape'] == 'oval' else .25), fill=GOLD)
    else: d.rectangle(b, fill=GOLD)
    if q['drill']: r = float(min(q['drill']) if isinstance(q['drill'], (list, tuple)) else q['drill']) / 2; cap((x, y), (x, y), r, HOLE)
G = json.load(open(sk.S + '/glyphs.json')); G.setdefault('.', [[[1/3, 0], [1/3, 0]]]); T, L = sk.overlay(f)
for q in [t for t in T if t['shown']] + L:
    if not q['layer'].startswith(side): continue
    if q['kind'] == 'line': cap((q['x1'], q['y1']), (q['x2'], q['y2']), q['w'] / 2, INK)
    elif q['kind'] == 'dot': cap((q['x'], q['y']), (q['x'], q['y']), q['r'], INK)
    else:
        o = 0; h = q['h']; s = -1 if q['mirror'] else 1
        for ch in q['text']:
            for A, B in G.get(ch, []):
                z = [((o + p[0] * h) * s, p[1] * h) for p in (A, B)]; cap(*[(q['x'] + p[0], q['y'] + p[1]) if q['rot'] == 0 else (q['x'] - p[1], q['y'] + p[0]) for p in z], q['w'] / 2, INK)
            o += sk.adv(ch, h)
im.resize((int((x1 - x0) * K), int((y1 - y0) * K)), Image.LANCZOS).save(out)
