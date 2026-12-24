"""compare_pdf.py REV6.json REV7.json OUT.pdf [--status "text"] [--date YYYY-MM-DD] [--note "text" ...]

One PDF with the Rev 6 / Rev 7 comparison: a page of numbers, one page per signal layer (whole board, Rev 6 above Rev 7) and the
close-ups side by side.  The copper is drawn as vectors, so it stays sharp at any zoom.  The numbers come from judge.py and hops.py."""
import argparse, json, os, re, subprocess, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import pymupdf
import render as R
from compare67 import ZOOM
LY = [('top', 'Top Layer', 'Top'), ('l3', 'L3-SIG', 'Layer 3 (signal)'), ('l4', 'L4-SIG', 'Layer 4 (signal)'), ('bottom', 'Bottom Layer', 'Bottom')]
W, H = 68.58, 25.4
K = 10.0                       # points per mm of the source drawings
PW, PH, MG = 792, 612, 36      # letter, landscape
C = lambda r, g, b: (r / 255, g / 255, b / 255)
BG, PAD, TRK, RED, VIA, HOLE = C(16, 20, 28), C(120, 110, 60), C(90, 150, 210), C(240, 70, 60), C(180, 180, 190), C(40, 40, 50)
INK, MUTE, GOOD, BAD, RULE = C(20, 24, 32), C(95, 102, 114), C(30, 110, 60), C(180, 40, 30), C(214, 218, 224)
FONT = {'r': 'C:/Windows/Fonts/segoeui.ttf', 'b': 'C:/Windows/Fonts/segoeuib.ttf'}
FO = {k: pymupdf.Font(fontfile=v) for k, v in FONT.items()}


def layer_page(doc, M, L):
    pg = doc.new_page(width=W * K, height=H * K); s = pg.new_shape()
    P = lambda x, y: pymupdf.Point(x * K, (H - y) * K)
    s.draw_rect(pg.rect); s.finish(fill=BG, color=None)
    for p in M['pads']:
        if L in p['layers'] or p['drill'] > 0:
            r = pymupdf.Rect(P(p['x'] - p['w'] / 2, p['y'] + p['h'] / 2), P(p['x'] + p['w'] / 2, p['y'] - p['h'] / 2))
            (s.draw_oval if p['shape'] == 'circle' else s.draw_rect)(r)
    s.finish(fill=PAD, color=None)
    ts = [t for t in M['tracks'] if t['layer'] == L]
    for red in (False, True):
        by = {}
        for t in ts:
            if R.off(t) == red: by.setdefault(t['w'], []).append(t)
        for w, g in sorted(by.items(), reverse=True):
            for t in g: s.draw_line(P(t['x1'], t['y1']), P(t['x2'], t['y2']))
            s.finish(color=RED if red else TRK, width=w * K, lineCap=1, lineJoin=1, closePath=False)
    vs = [v for v in M['vias'] if L in v['span']]
    for q, c in (('size', VIA), ('hole', HOLE)):
        for v in vs: s.draw_circle(P(v['x'], v['y']), v[q] / 2 * K)
        if vs: s.finish(fill=c, color=None)
    s.commit()


def text(pg, x, y, s, size=10, face='r', color=INK, right=False):
    if right: x -= FO[face].text_length(s, size)
    pg.insert_text((x, y), s, fontsize=size, fontname='F' + face, fontfile=FONT[face], color=color)
    return x + FO[face].text_length(s, size)


def wrap(pg, x, y, w, s, size=10, face='r', color=INK, lead=1.4):
    line = ''
    for word in s.split() + [None]:
        if word is None or FO[face].text_length((line + ' ' + word).strip(), size) > w:
            text(pg, x, y, line, size, face, color); y += size * lead; line = word or ''
        else: line = (line + ' ' + word).strip()
    return y


def stats(p6, p7):
    """per-layer and total numbers of both boards, from the referee itself"""
    run = lambda *a: subprocess.Popen([sys.executable, '-B', *a], cwd=HERE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    js = [run('judge.py', p, '--vias') for p in (p6, p7)]; hs = [run('hops.py', p) for p in (p6, p7)]
    jo = [q.communicate()[0] for q in js]; ho = [q.communicate()[0] for q in hs]
    for q, o in zip(js, jo):
        if q.returncode: sys.exit('judge.py does not pass:\n' + o[-3000:])
    out = []
    for o, h, p in zip(jo, ho, (p6, p7)):
        head = re.search(r'^layer\s+(.*)$', o, re.M).group(1).split(); d = {}
        for tag, key in (('Top Laye', 'top'), ('L3-SIG', 'l3'), ('L4-SIG', 'l4'), ('Bottom L', 'bottom'), ('TOTAL', 'all')):
            v = re.search('^' + tag + r' new\s+(.*)$', o, re.M).group(1).split(); d[key] = dict(zip(head, map(float, v)))
        d['stacks'] = int(re.search(r'stacks (\d+)', h).group(1)); d['vias'] = len(json.load(open(p))['vias']); out.append(d)
    return out


def main():
    a = argparse.ArgumentParser(); a.add_argument('rev6'); a.add_argument('rev7'); a.add_argument('out')
    a.add_argument('--status', default=''); a.add_argument('--date', default=''); a.add_argument('--note', action='append', default=[]); a = a.parse_args()
    a.rev6, a.rev7 = os.path.abspath(a.rev6), os.path.abspath(a.rev7)
    base = json.load(open(HERE + '/model_base.json')); src = pymupdf.open(); M = []
    for p in (a.rev6, a.rev7):
        m = json.load(open(p)); M.append(dict(base, tracks=m['tracks'], vias=m['vias']))
    for m in M:
        for _, L, _ in LY: layer_page(src, m, L)
    s6, s7 = stats(a.rev6, a.rev7); doc = pymupdf.open(); n = lambda v: format(int(round(v)), ',')

    # page 1: the numbers
    pg = doc.new_page(width=PW, height=PH)
    text(pg, MG, 62, 'Zulu A7 Fab B: Rev 7 routing compared with Rev 6', 22, 'b')
    y = 84
    if a.status or a.date: y = wrap(pg, MG, y, PW - 2 * MG, '  '.join(x for x in (a.date + '.' if a.date else '', a.status) if x), 10.5, 'r', MUTE) + 6
    rows = [('Track pieces at odd angles (not 0, 45 or 90 degrees)', *(s['all']['off45'] for s in (s6, s7))), ('Tiny track pieces', *(s['all']['micro'] for s in (s6, s7))),
            ('Sharp or square corners', *(s['all']['acute'] + s['all']['square'] for s in (s6, s7))), ('Small side steps (under 0.25 mm)', *(s['all']['jog'] for s in (s6, s7))),
            ('Bends', *(s['all']['bends'] for s in (s6, s7))), ('Track pieces', *(s['all']['tracks'] for s in (s6, s7))),
            ('Total track length, mm', *(s['all']['length_mm'] for s in (s6, s7))), ('Vias', s6['vias'], s7['vias']), ('Places where signal nets change layer', s6['stacks'], s7['stacks'])]
    x6, x7, xe = 470, 580, 700; y += 14
    for x, t in ((x6, 'Rev 6'), (x7, 'Rev 7'), (xe, 'Change')): text(pg, x, y, t, 11, 'b', right=True)
    y += 8; pg.draw_line((MG, y), (xe, y), color=INK, width=0.8)
    for t, u, v in rows:
        y += 20; text(pg, MG, y, t, 11); text(pg, x6, y, n(u), 11, right=True); text(pg, x7, y, n(v), 11, 'b', right=True)
        text(pg, xe, y, '%+.0f %%' % (100 * (v - u) / u) if u else '', 11, 'r', GOOD if v < u else BAD, right=True)
        pg.draw_line((MG, y + 6), (xe, y + 6), color=RULE, width=0.5)
    y += 34
    for t in a.note: y = wrap(pg, MG, y, PW - 2 * MG, t, 10.5) + 4
    y = max(y + 8, 545); x = MG
    for c, t in ((TRK, 'track'), (RED, 'track at an odd angle'), (PAD, 'component pad'), (VIA, 'via')):
        pg.draw_rect((x, y - 8, x + 16, y), fill=c, color=None); x = text(pg, x + 21, y, t, 10, 'r', MUTE) + 20
    text(pg, MG, y + 18, 'The drawings are vector graphics: zoom in as far as you like.', 10, 'r', MUTE)

    # one page per layer
    for i, (k, L, name) in enumerate(LY):
        pg = doc.new_page(width=PW, height=PH); text(pg, MG, 30, name, 16, 'b'); w = 680; h = w * H / W; y = 38
        for j, (rev, s) in enumerate((('Rev 6', s6[k]), ('Rev 7', s7[k]))):
            x = text(pg, MG, y + 13, rev, 11.5, 'b')
            text(pg, x + 14, y + 13, '%s odd-angle pieces,  %s tiny pieces,  %s side steps,  %s bends' % tuple(n(s[q]) for q in ('off45', 'micro', 'jog', 'bends')), 10, 'r', BAD if s['off45'] else GOOD)
            pg.show_pdf_page(pymupdf.Rect(MG, y + 18, MG + w, y + 18 + h), src, j * 4 + i); y += h + 26

    # close-ups, two layers a page
    for i, (k, L, name) in enumerate(LY):
        if i % 2 == 0: pg = doc.new_page(width=PW, height=PH); text(pg, MG, 30, 'Close-ups', 16, 'b'); y = 40
        b = ZOOM[k]; w = (PW - 2 * MG - 12) / 2; h = w * (b[3] - b[1]) / (b[2] - b[0]); f = min(1, 236 / h); w, h = w * f, h * f
        clip = pymupdf.Rect(b[0] * K, (H - b[3]) * K, b[2] * K, (H - b[1]) * K)
        for j, rev in enumerate(('Rev 6', 'Rev 7')):
            x = MG + j * ((PW - 2 * MG - 12) / 2 + 12); text(pg, x, y + 13, '%s, %s' % (rev, name), 11.5, 'b')
            pg.show_pdf_page(pymupdf.Rect(x, y + 18, x + w, y + 18 + h), src, j * 4 + i, clip=clip)
        y += h + 32
    for i, pg in enumerate(doc): text(pg, PW - MG, PH - 14, '%d / %d' % (i + 1, len(doc)), 8.5, 'r', MUTE, right=True)
    doc.set_metadata({'title': 'Zulu A7 Fab B: Rev 7 routing compared with Rev 6'})
    doc.subset_fonts(); doc.save(a.out, garbage=4, deflate=True); print(a.out, len(doc), 'pages', os.path.getsize(a.out), 'bytes')


if __name__ == '__main__': main()
