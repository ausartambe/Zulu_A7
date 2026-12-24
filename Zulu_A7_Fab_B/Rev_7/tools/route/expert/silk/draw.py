"""draw.py Top|Bottom before|after|changes OUT.png [x0 y0 x1 y1 SCALE] [part files]: overlay with Altium's own glyph strokes over pads, openings, bodies, copper.  Bottom is mirrored as seen from below.
Needs the board from before silk.json was applied."""
import sys; sys.dont_write_bytecode = True
from sk import *
from PIL import Image, ImageDraw
side, mode, out = sys.argv[1:4]; a = [x for x in sys.argv[4:] if not x.endswith('.json')]; parts = [x for x in sys.argv[4:] if x.endswith('.json')]
x0, y0, x1, y1, K = map(float, a) if a else (0, 0, W, H, 30.0); SS = 3; k = K * SS
G = json.load(open(S + '/glyphs.json')); T, L = overlay(); P = json.load(open(R + '/tools/route/expert/parts/silk.json'))
keep = [t for t in T if t['shown']] + L; G.setdefault('.', [[[1/3,0],[1/3,0]]]); after, new, err = apply(T, L, P); assert not err, err
M, PADS, OPEN, BOD, VIA = world(parts); m = side == 'Bottom'
im = Image.new('RGB', (int((x1 - x0) * k), int((y1 - y0) * k)), (24, 66, 48)); d = ImageDraw.Draw(im)
X = (lambda x: (x1 - x) * k) if m else (lambda x: (x - x0) * k); Y = lambda y: (y1 - y) * k
def cap(a, b, r, c):
    p, q = (X(a[0]), Y(a[1])), (X(b[0]), Y(b[1])); r = r * k; l = math.dist(p, q)
    if l > 0:
        u, v = (q[1] - p[1]) / l * r, -(q[0] - p[0]) / l * r; d.polygon([(p[0] + u, p[1] + v), (q[0] + u, q[1] + v), (q[0] - u, q[1] - v), (p[0] - u, p[1] - v)], fill=c)
    for z in (p, q): d.ellipse([z[0] - r, z[1] - r, z[0] + r, z[1] + r], fill=c)
def obj(o, c, line=None):
    if o.n > 2:
        q = [(X(x), Y(y)) for x, y in o.pts]
        if line: d.line(q + q[:1], fill=line, width=max(1, int(.04 * k))); return
        d.polygon(q, fill=c)
        if o.r > 0:
            for e in gl.edges(o): cap(*e, o.r, c)
    else: cap(o.pts[0], o.pts[-1], o.r, c)
for t in M['tracks']:
    if t['layer'] == side + ' Layer': cap((t['x1'], t['y1']), (t['x2'], t['y2']), t['w'] / 2, (38, 92, 62))
for v in VIA[side]: cap((v['x'], v['y']), (v['x'], v['y']), v['size'] / 2, (52, 112, 76))
for o in OPEN[side]: obj(o, (120, 100, 40))
for o in PADS[side]: obj(o, (212, 175, 80))
for q in M['tp']:
    if q['drill']: h = q['drill']; cap((q['x'], q['y']), (q['x'], q['y']), float(h[1] if h[0] == 'oval' else h[0]) / 2, (15, 15, 15))
for o in BOD[side]: obj(o, None, (110, 130, 190))
def ink(q, c):
    if q['kind'] == 'line': cap((q['x1'], q['y1']), (q['x2'], q['y2']), q['w'] / 2, c)
    elif q['kind'] == 'dot': cap((q['x'], q['y']), (q['x'], q['y']), q['r'], c)
    else:
        o = 0; h = q['h']; s = -1 if q['mirror'] else 1
        for ch in q['text']:
            for a, b in G.get(ch, []):
                z = [((o + p[0] * h) * s, p[1] * h) for p in (a, b)]
                z = [(q['x'] + p[0], q['y'] + p[1]) if q['rot'] == 0 else (q['x'] - p[1], q['y'] + p[0]) for p in z]; cap(*z, q['w'] / 2, c)
            o += adv(ch, h)
WH = (245, 245, 245)
for q in (keep if mode == 'before' else after):
    if q['layer'].startswith(side): ink(q, (90, 230, 255) if mode == 'changes' and q.get('new') else WH)
im = im.resize((int((x1 - x0) * K), int((y1 - y0) * K)), Image.LANCZOS); im.save(out); print(out, im.size)
