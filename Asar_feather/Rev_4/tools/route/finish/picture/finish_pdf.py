"""finish_pdf.py  -- docs/rev4_finishing_pass.pdf: the board before and after the finishing pass, from docs/rev4_compare/finish_*.png
(compose.py).  Page 1 and 2 = Top and Bottom, page 3 = what changed, in a short table: the rows of docs/finishing_pass.md, section
"What changed", word for word (the script stops if the two differ).  Asar Rev 4 port of Fab B Rev 7 tools/route/expert/finish_pdf.py;
long cells wrap inside their column.
    python -B compose.py && python -B finish_pdf.py"""
import os
import sys

sys.dont_write_bytecode = True
import pymupdf as F

D = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + '/../../../../docs').replace(chr(92), '/') + '/'
W, H = 842, 1050; INK = (.12, .12, .12); GREY = (.42, .42, .42); RULE = (.8, .8, .8)
TITLE = 'Asar Feather Rev 4: finishing pass of 2026-12-24'
OUT = 'rev4_finishing_pass.pdf'
ROWS = [('Ground fill, Top / Bottom (GND_TOP, GND_BOTTOM)', 'none', '231.8 mm2 in 20 pieces / 135.3 mm2 in 14; every piece tied to L2'),
        ('VCC1V0 core supply on Bottom (V1_MID)', 'tracks only', '13.8 mm2 area from the U7 output side to the U1 core vias'),
        ('L4 VCC1V0 jumper beside U2', '0.40 mm', '0.60 mm'),
        ('VCC1V0 drop U7 cannot see (sense pin U7-4 to the 8 core balls)', '23-25 mV/A', '17-19 mV/A (-25 %)'),
        ('U8 (LTC3556) exposed pad: GND columns to L2', '2', '8 (six new, each laser-laser-buried-laser)'),
        ('U8 exposed pad to ambient, still air (board model)', 'about 81 K/W', 'about 73 K/W'),
        ('C113-2', 'no column of its own', 'full GND column to L2'),
        ('C38 (10 nF 0201, bypass of the 12 MHz oscillator Q1)', 'Bottom, 16 mm of plane path from Q1', "Top, beside Q1 (rotation 180): mounting inductance about 2.8 -> 0.3 nH (with the capacitor's ESL 3.05 -> 0.54 nH)"),
        ('Stitching vias', '', '6 Top-L2 lasers, 3 through vias'),
        ('Teardrops', 'none', 'on vias and drilled pads only (809, all layers)'),
        ('Fiducials', 'none', 'FD1-FD3 Top, FD4-FD6 Bottom'),
        ('Tracks / vias', '2564 / 1719', '2562 / 1753'),
        ('Design rules', '72', '87')]
COLS = ((30, 262), (310, 172), (500, 312))   # x and width of the three columns (points)
FS, LEAD, ROW = 10, 14, 26                   # font size (Fab B 10.5; 10 keeps all but one cell on one line), line pitch in a cell, row pitch


def md_rows():
    """the 'What changed' table of docs/finishing_pass.md"""
    s = open(D + 'finishing_pass.md', encoding='utf-8').read().split('## What changed', 1)[1].split('\n## ', 1)[0]
    t = []
    for l in s.splitlines():                     # the first table of the section only (a fiducial table follows further down)
        if l.startswith('|'): t.append(l.strip())
        elif t: break
    return [tuple(c.strip() for c in l.strip('|').split('|')) for l in t[2:]]


def wrap(t, font, width):
    """greedy word wrap of one cell into lines no wider than the column"""
    out, line = [], ''
    for w in t.split():
        if line and F.get_text_length(line + ' ' + w, font, FS) > width: out.append(line); line = w
        else: line = (line + ' ' + w).strip()
    return out + [line] if line else out or ['']


def main():
    if md_rows() != ROWS: sys.exit('finish_pdf.py: ROWS differ from the "What changed" table of docs/finishing_pass.md')
    doc = F.open()
    for s in ('top', 'bottom'):
        pg = doc.new_page(width=W, height=H); im = D + 'rev4_compare/finish_%s.png' % s; x = F.Pixmap(im); w = W - 60; h = w * x.height / x.width
        pg.insert_text((30, 40), TITLE, fontsize=16, fontname='hebo', color=INK)
        pg.insert_image(F.Rect(30, 58, 30 + w, 58 + h), filename=im)
        pg.insert_text((30, 58 + h + 18), 'Copper seen through the green mask, drawn from the saved board file.', fontsize=9, fontname='helv', color=GREY)
    pg = doc.new_page(width=W, height=H); pg.insert_text((30, 40), TITLE, fontsize=16, fontname='hebo', color=INK); y = 76
    for i, r in enumerate([('', 'Before', 'After')] + ROWS):
        cells = [wrap(t, 'hebo' if i == 0 or j == 0 else 'helv', cw) for j, (t, (cx, cw)) in enumerate(zip(r, COLS))]; n = max(map(len, cells))
        for j, (c, (cx, cw)) in enumerate(zip(cells, COLS)):
            for k, t in enumerate(c): pg.insert_text((cx, y + k * LEAD), t, fontsize=FS, fontname='hebo' if i == 0 or j == 0 else 'helv', color=INK)
        yl = y + (n - 1) * LEAD + 8; pg.draw_line((30, yl), (W - 30, yl), color=RULE, width=.6); y += ROW + (n - 1) * LEAD
    pg.insert_text((30, y + 8), 'Resistances and inductances are computed from the layout, not measured on a board.', fontsize=9, fontname='helv', color=GREY)
    doc.set_metadata({'title': TITLE, 'author': '', 'subject': 'Before and after pictures of the Rev 4 finishing pass', 'keywords': '', 'creator': 'finish_pdf.py',
                      'producer': 'PyMuPDF', 'creationDate': '', 'modDate': ''})
    doc.save(D + OUT, garbage=4, deflate=True, deflate_images=True); print(OUT, doc.page_count, 'pages')


if __name__ == '__main__': main()
