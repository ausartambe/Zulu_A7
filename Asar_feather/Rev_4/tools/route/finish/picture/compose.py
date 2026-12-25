"""compose.py [SINGLES_DIR] -- docs/rev4_compare/finish_top.png and finish_bottom.png: each side of the board before the finishing pass
(the backup in backups/pre-finish_2026-12-24/, not in git) above the same side after it (the saved board), drawn by picture.py from the board
file and its route model.  Same arrangement and labels as Fab B Rev 7 docs/rev7_compare/finish_*.png: white page, 20 px margins, the label in
Segoe UI Bold 34 above each picture, the board 1920 px wide.  Bottom is mirrored, as seen from below.
SINGLES_DIR (optional): also save the four single pictures there.  Read-only on the boards.
    python -B compose.py"""
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/')
sys.path.insert(0, HERE)
import picture                                    # noqa: E402
import sk                                         # noqa: E402
from PIL import Image, ImageDraw, ImageFont       # noqa: E402

ROOT = os.path.abspath(HERE + '/../../../..').replace(chr(92), '/')
BOARDS = {'before': (ROOT + '/backups/pre-finish_2026-12-24/asar_feather.PcbDoc', ROOT + '/tools/route/human_route/saved_model.json'),
          'after': (ROOT + '/Asar_feather.PrjPcb/asar_feather.PcbDoc', ROOT + '/tools/route/finish/after/saved_model.json')}
OUT = ROOT + '/docs/rev4_compare'
K = 1920 / sk.W                                   # px per mm: the board 1920 px wide, as on Fab B
LABEL = {('Top', 'before'): 'Top side before', ('Top', 'after'): 'Top side after the finishing pass',
         ('Bottom', 'before'): 'Bottom side before, seen from below', ('Bottom', 'after'): 'Bottom side after the finishing pass, seen from below'}
FONT = ImageFont.truetype('segoeuib.ttf', 34)     # found in the system font folder
INK, M, LAB, GAP, FOOT = (20, 20, 20), 20, 50, 20, 28   # label 50 px above its picture, 20 px between the pictures, 28 px below


def main():
    singles = sys.argv[1] if len(sys.argv) > 1 else None; os.makedirs(OUT, exist_ok=True)
    for side in ('Top', 'Bottom'):
        P = {}
        for st in ('before', 'after'):
            P[st] = picture.draw(*BOARDS[st], side, K)
            if singles: P[st].save('%s/%s_%s.png' % (singles, st, side.lower()))
        w, h = P['before'].size
        im = Image.new('RGB', (w + 2 * M, 12 + 2 * (LAB + h) + GAP + FOOT), (255, 255, 255)); d = ImageDraw.Draw(im); y = 12
        for st in ('before', 'after'):
            d.text((M, y), LABEL[side, st], font=FONT, fill=INK); im.paste(P[st], (M, y + LAB)); y += LAB + h + GAP
        im.save('%s/finish_%s.png' % (OUT, side.lower())); print('%s/finish_%s.png' % (OUT, side.lower()), im.size)


if __name__ == '__main__': main()
