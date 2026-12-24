"""compare67.py REV6.json REV7.json OUTDIR -- side by side pictures of the four signal layers (whole board one above the other, and
close-ups left / right).  Same colours, same scale; segments off the 45-degree grid in red on both."""
import json, os, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import render as R
from PIL import Image, ImageDraw, ImageFont
from multiprocessing import Pool
LY = [('top', 'Top Layer', 'Top'), ('l3', 'L3-SIG', 'Layer 3 (signal)'), ('l4', 'L4-SIG', 'Layer 4 (signal)'), ('bottom', 'Bottom Layer', 'Bottom')]
ZOOM = {'top': (36, 4, 60, 21), 'l3': (18, 4, 44, 20), 'l4': (18, 4, 44, 20), 'bottom': (14, 0.5, 46, 13)}
F = lambda s: ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', s)


def put(d, x, y, s, size, fill): d.text((x, y), s, font=F(size), fill=fill)


def job(a):
    k, L, name, p6, p7, out = a
    M6, M7 = json.load(open(p6)), json.load(open(p7)); base = json.load(open(HERE + '/model_base.json'))
    M6, M7 = dict(base, **{q: M6[q] for q in ('tracks', 'vias')}), dict(base, **{q: M7[q] for q in ('tracks', 'vias')})
    n = [sum(1 for t in M['tracks'] if t['layer'] == L and R.off(t)) for M in (M6, M7)]
    W, H = 68.58, 25.4; s = 28; im = [R.draw(M, L, (0, 0, W, H), s) for M in (M6, M7)]
    w, h = im[0].size; o = Image.new('RGB', (w + 40, 2 * h + 170), (245, 246, 248)); d = ImageDraw.Draw(o)
    y = 12
    for i, t in ((0, 'Rev 6'), (1, 'Rev 7')):
        put(d, 20, y, '%s  -  %s' % (t, name), 34, (20, 24, 32)); put(d, 640, y + 10, '%d segments off the 45-degree grid (red)' % n[i], 24, (180, 40, 30) if n[i] else (30, 110, 60))
        o.paste(im[i], (20, y + 54)); y += h + 54 + 20
    o.save('%s/compare_%s.png' % (out, k))
    b = ZOOM[k]; z = 1100 / (b[2] - b[0]); im = [R.draw(M, L, b, z) for M in (M6, M7)]
    w, h = im[0].size; o = Image.new('RGB', (2 * w + 60, h + 80), (245, 246, 248)); d = ImageDraw.Draw(o)
    for i, t in ((0, 'Rev 6'), (1, 'Rev 7')):
        put(d, 20 + i * (w + 20), 10, '%s  -  %s, close-up' % (t, name), 32, (20, 24, 32)); o.paste(im[i], (20 + i * (w + 20), 60))
    o.save('%s/closeup_%s.png' % (out, k))


if __name__ == '__main__':
    p6, p7, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True)
    with Pool(4) as P: P.map(job, [(k, L, n, p6, p7, out) for k, L, n in LY])
