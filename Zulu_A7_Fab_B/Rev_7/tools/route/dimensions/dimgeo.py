"""dimgeo.py [--model MODEL.json] [--picture OUT.png]: every dimension of dims.json as plain tracks (x1, y1, x2, y2, w) and one text
(string, centre x, centre y, rotation).  The measured points are read from the pads and the outline of the board model."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
OVER, GAP, CW = 0.8, 0.5, 0.95          # extension line past the dimension line, gap before it starts, text width per character / height


def label(q): return '%.*f"' % (q['prec'], (q['b'] - q['a']) / 25.4)


def points(D, M):
    """names -> coordinates"""
    E = {'W': 0.0, 'E': M['board']['w'], 'S': 0.0, 'N': M['board']['h']}; P = {(p['ref'] + '-' + p['pad']): (p['x'], p['y']) for p in M['pads']}
    val = lambda n, i: E[n] if n in E else sum(P[k][i] for k in n.split('+')) / len(n.split('+'))
    for q in D['dims']:
        i = 'xy'.index(q['axis'])
        for k in 'ab': q[k], q['f' + k] = val(q[k], i), val(q['f' + k], 1 - i)
    return D


def build(M, D=None):
    """[{id, value, tracks, text}]"""
    D = points(D or json.load(open(HERE + '/dims.json')), M); A, HT, out = D['arrow'], D['text_height'], []
    for q in D['dims']:
        T, a, b, at, s = [], q['a'], q['b'], q['at'], label(q); half = len(s) * HT * CW / 2 + 0.45
        P = (lambda u, v: (u, v)) if q['axis'] == 'x' else (lambda u, v: (v, u))
        def tr(u1, v1, u2, v2): T.append([round(c, 4) for c in P(u1, v1) + P(u2, v2)] + [D['line']])
        for u, f in ((a, q['fa']), (b, q['fb'])):
            d = 1 if at > f else -1; k = q.get('breaks') if u == b else None
            for v, w in (((f + d * GAP, k[0]), (k[1], at + d * OVER)) if k else ((f + d * GAP, at + d * OVER),)): tr(u, v, u, w)
        inside = q['text'] == 'in' and b - a > 2 * half + 2 * A
        def arrow(u, d):                  # tip at u, tail in direction d
            tr(u, at, u + d * A, at + A * 0.33); tr(u, at, u + d * A, at - A * 0.33); tr(u + d * A, at + A * 0.33, u + d * A, at - A * 0.33)
        if inside:
            m = (a + b) / 2; tr(a, at, m - half, at); tr(m + half, at, b, at); arrow(a, 1); arrow(b, -1)
        else:
            lead = 1.7; tr(a - lead, at, a, at); tr(b, at, b + lead, at); arrow(a, -1); arrow(b, 1)
            m = a - lead - half if q['text'] == 'before' else b + lead + half
        out.append({'id': q['id'], 'value': s, 'tracks': T, 'text': (s, *[round(c, 4) for c in P(m, at)], 0 if q['axis'] == 'x' else 90)})
    return out


if __name__ == '__main__':
    import sys
    sys.path.insert(0, os.path.join(HERE, '..', 'human_route'))
    from PIL import Image, ImageDraw, ImageFont
    import render as R
    V = lambda k, z: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else z
    M = json.load(open(V('--model', HERE + '/../human_route/FINAL.json'))); B = json.load(open(HERE + '/../human_route/model_base.json')); M = dict(B, tracks=M['tracks'], vias=M['vias'])
    s = 18; bd = R.draw(M, 'Top Layer', (0, 0, 68.58, 25.4), s); X0, Y0, X1, Y1 = -11, -17, 80, 38
    im = Image.new('RGB', (int((X1 - X0) * s), int((Y1 - Y0) * s)), (60, 60, 60)); d = ImageDraw.Draw(im); p = lambda x, y: ((x - X0) * s, (Y1 - y) * s)
    im.paste(bd, tuple(int(c) for c in p(0, 25.4)))
    for x, y, r in ((21.29, -6.44, 3.06), (5.06, -6.44, 3.06), (15.45, -7.72, 1.78), (10.89, -7.72, 1.78)):
        d.ellipse((*p(x - r, y + r), *p(x + r, y - r)), outline=(230, 220, 40), width=6)
    f = ImageFont.truetype('C:/Windows/Fonts/consola.ttf', int(1.27 * s * 1.35)); g = build(M)
    for q in g:
        for x1, y1, x2, y2, w in q['tracks']: d.line((*p(x1, y1), *p(x2, y2)), fill=(210, 210, 215), width=3)
        t, x, y, r = q['text']; w, h = d.textbbox((0, 0), t, font=f)[2:]; o = Image.new('L', (w + 4, h + 4)); ImageDraw.Draw(o).text((2, 0), t, font=f, fill=255); o = o.rotate(r, expand=True)
        c = p(x, y); im.paste((235, 235, 240), (int(c[0] - o.width / 2), int(c[1] - o.height / 2)), o)
    im.save(V('--picture', 'dims.png')); print(sum(len(q['tracks']) for q in g), 'tracks', len(g), 'texts')
