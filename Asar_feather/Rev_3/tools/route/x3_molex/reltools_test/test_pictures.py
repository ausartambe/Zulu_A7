"""board_pictures.py with the Molex socket on the Rev 2 picture dump (2026-12-16): X3 redrawn from pattern.py, its body from
the Mechanical 3 outline the new footprint carries; the four parts the plans move are left out. Writes two PNGs into out/
(pictures of a synthetic board, not documents).      python -B test_pictures.py
"""
import contextlib
import io
import json
import os
import sys

from synth import ASIDE, OUT, TOOLS, P, XF, YC

import board_pictures as BP  # noqa: E402

os.makedirs(OUT, exist_ok=True)
D = json.load(open(os.path.join(TOOLS, 'picture_dump.json')))
BP.OUT_TOP, BP.OUT_BOTTOM = (os.path.join(OUT, 'synthetic_%s.png' % s) for s in ('top', 'bottom'))
DUMP = os.path.join(OUT, 'picture_dump_synthetic.json')
for p in (BP.OUT_TOP, BP.OUT_BOTTOM):
    if os.path.exists(p):
        os.remove(p)


def run(D):
    with open(DUMP, 'w', newline='\n') as f:
        json.dump(D, f)
    sys.argv = ['board_pictures.py', '--dump', DUMP]
    text = io.StringIO()
    try:
        with contextlib.redirect_stdout(text):
            BP.main()
        return None
    except SystemExit as e:
        return str(e)
    finally:
        os.remove(DUMP)
        print(text.getvalue().replace(OUT + os.sep, 'out/'), end='')


bad = run(D)
print('Rev 2 board (Hirose body):', bad)
ok1 = bad is not None and bad.startswith('FAIL: X3') and not os.path.exists(BP.OUT_BOTTOM)
pads = P.board(XF, YC)['pads']
D['pads'] = [p for p in D['pads'] if p['ref'] not in ASIDE]
for p in D['pads']:
    if p['ref'] == 'X3':
        x0, y0, x1, y1 = pads[p['pad']]
        p.update(x=(x0 + x1) / 2, y=(y0 + y1) / 2, poly=[[[x1, y1], [x1, y0], [x0, y0], [x0, y1]]])
x0, x1, y0, y1 = XF - 14.05, XF, YC - 6.55, YC + 6.55
c = next(c for c in D['parts'] if c['ref'] == 'X3')
c.update(footprint='MOLEX-503398-1892', value='503398-1892', x=XF - 7.025, y=YC, body=[x0 - .0635, x1 + .0635, y0 - .0635, y1 + .0635],
         body_poly=[[x0, y1], [x1, y1], [x1, y0], [x0, y0]])
bad = run(D)
ok2 = bad is None and os.path.exists(BP.OUT_BOTTOM)
print('PICTURE TEST', 'PASS' if ok1 and ok2 else 'FAILED %s' % bad)
sys.exit(0 if ok1 and ok2 else 1)
