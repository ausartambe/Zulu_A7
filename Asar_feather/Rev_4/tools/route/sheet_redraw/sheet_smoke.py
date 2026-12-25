"""Smoke test of the pipeline on Asar sheet 7 of 7 (asar_a7_6): open it with symbols.open_sheet, place nothing, draw the frame and
the title block, save.

    python -B sheet_smoke.py <folder with the seven originals> <out folder>
    python -B render.py <out folder>/asar_a7_6.SchDoc <picture folder>
    python -B check.py <out folder> <folder with the seven originals>

Every part stays where it stood on the old portrait page and loses its wires, so check.py must report a changed netlist and parts
outside the frame; that is expected here.  What must hold: the record comparison passes (only the drawing and the old title-block
part FRAME6 are gone), the file reads back, and the title block reads ASAR A7 / revision 4 / sheet 7 of 7.
"""
from symbols import *


def draw(src):
    s = open_sheet(src, 6)
    gone = [p for p in kit.load(s.path).list if p.lib == 'DOCFIELD' and not p.pins]
    print('removed title-block parts: %s' % ', '.join(p.name for p in gone))
    return s


if __name__ == '__main__':
    run(draw)
