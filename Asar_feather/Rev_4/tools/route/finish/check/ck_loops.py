"""ck_loops.py -- the switching-regulator GND returns on the Bottom side (U7 SC189A, U8 LTC3556), before the pass and on the saved board.
For each loop: is the capacitor's GND pad joined to the IC's GND on the Bottom copper alone (tracks, pads, fill), the Bottom-only DC
resistance when it is, and the full 6-layer DC resistance (window x 0-22, y 6-23, 0.05 mm grid; L2 plane, inner islands and every via of
GND counted).  Also pad-to-L2 resistances of U8-29 (exposed pad), C113-2 and C38-1.

    python -B ck_loops.py           prints, and writes <scratch>/ck_loops.json
"""
import sys

import numpy as np

sys.dont_write_bytecode = True
import ck_common as K  # noqa: E402
from ck_mesh import Mesh  # noqa: E402

WIN = (0.0, 6.0, 22.0, 23.0)
LOOPS = [('U7 input  C149-1 -> U7-2', ('C149', '1'), [('U7', '2')]),
         ('U7 output C84-1 -> U7-2', ('C84', '1'), [('U7', '2')]),
         ('U7 bulk   C78-1 -> U7-2', ('C78', '1'), [('U7', '2')]),
         ('U8 VBUS   C150-1 -> U8 GND', ('C150', '1'), 'U8'),
         ('U8 VOUT   C147-1 -> U8 GND', ('C147', '1'), 'U8'),
         ('U8 VIN3   C148-1 -> U8 GND', ('C148', '1'), 'U8'),
         ('U8 VOUT3  C80-1 -> U8 GND', ('C80', '1'), 'U8'),
         ('U8 VIN2   C160-1 -> U8 GND', ('C160', '1'), 'U8'),
         ('U8 VOUT2  C82-1 -> U8 GND', ('C82', '1'), 'U8'),
         ('U8 BAT    C151-1 -> U8 GND', ('C151', '1'), 'U8'),
         ('U8 VIN1   C167-1 -> U8 GND', ('C167', '1'), 'U8')]


def pads(M, ref, name=None):
    return [p for p in M['pads'] if p['ref'] == ref and (name is None or p['pad'] == name)]


def run(tag, M, R):
    res = {}
    mb = Mesh(M, R, 'GND', WIN, 0.025, layers=['Bottom Layer'])
    m3 = Mesh(M, R, 'GND', WIN, 0.05)
    l2 = m3.lay['L2-GND'][0]
    L2cells = (l2[l2 >= 0], None)
    for name, a, b in LOOPS:
        pa = pads(M, *a)[0]
        pb = [p for p in M['pads'] if p['ref'] == 'U8' and p['net'] == 'GND'] if b == 'U8' else [pads(M, *x)[0] for x in b]
        A1 = mb.pad_cells(pa)
        B1 = np.concatenate([mb.pad_cells(p)[0] for p in pb])
        r1, x, loc = mb.resistance(A1, (B1, None))
        A3 = m3.pad_cells(pa)
        B3 = np.concatenate([m3.pad_cells(p)[0] for p in pb])
        r3, _, _ = m3.resistance(A3, (B3, None))
        r1s = 'open' if r1 > 1e5 else '%.2f' % r1
        print('%-7s %-30s Bottom-only %10s mOhm   6-layer %7.2f mOhm' % (tag, name, r1s, r3))
        res[name] = dict(bottom_only=None if r1 > 1e5 else round(r1, 3), six_layer=round(r3, 3))
    for ref, pn in (('U8', '29'), ('C113', '2'), ('C38', '1'), ('U7', '2'), ('C149', '1'), ('C148', '1'), ('C80', '1')):
        p = pads(M, ref, pn)
        if not p:
            continue
        p = p[0]
        if not (WIN[0] <= p['x'] <= WIN[2] and WIN[1] <= p['y'] <= WIN[3]):
            mm = Mesh(M, R, 'GND', (p['x'] - 6, p['y'] - 6, p['x'] + 6, p['y'] + 6), 0.05)
        else:
            mm = m3
        l2 = mm.lay['L2-GND'][0]
        L = 'Bottom Layer' if p['layers'] == ['Bottom Layer'] else 'Top Layer'
        r, _, _ = mm.resistance(mm.pad_cells(p, L), (l2[l2 >= 0], None))
        print('%-7s %s-%s to the L2 plane (all L2 cells of a 12 mm window grounded): %.3f mOhm' % (tag, ref, pn, r))
        res['%s-%s to L2' % (ref, pn)] = round(r, 3)
    return res


out = {}
for tag, mp, pp in (('before', K.BEFORE_MODEL, K.BEFORE_PCB), ('saved', K.SAVED_MODEL, K.SAVED_PCB)):
    out[tag] = run(tag, K.load_model(mp), K.load_regions(pp))
K.dump('ck_loops.json', out)
