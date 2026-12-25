"""ck_block_fill.py -- how much new GND copper the Bottom fill put into the switching-regulator block (U7, U8, L1/L2/L3/L8/L9 and their
caps; window x 0.4-17.0, y 9.0-22.46) and whether it touches each hot-loop GND pad; saved board.

    python -B ck_block_fill.py
"""
import sys

import numpy as np

sys.dont_write_bytecode = True
import ck_common as K  # noqa: E402

g = 0.02
G = K.Grid(0.4, 9.0, 17.0, 22.46, g)
M, R = K.load_model(K.SAVED_MODEL), K.load_regions(K.SAVED_PCB)
F = G.zeros(); G.polys(F, [(r['pts'], r['holes']) for r in R if r['name'] == 'GND_BOTTOM']); fm = F > .5
old = K.layer_copper(G, M, R, 'Bottom Layer', 'GND', exclude_regions=True) > .5
allc = K.layer_copper(G, M, R, 'Bottom Layer', None, exclude_regions=True) > .5
print('block window %.1f mm2: Bottom copper of any net (no fills) %.1f mm2; GND fill %.2f mm2, of it over existing GND copper %.2f mm2, new copper %.2f mm2' % (
    G.nx * G.ny * g * g, allc.sum() * g * g, fm.sum() * g * g, (fm & old).sum() * g * g, (fm & ~old).sum() * g * g))
ep = [p for p in M['pads'] if p['ref'] == 'U8' and p['pad'] == '29'][0]
ii, jj = np.meshgrid(np.arange(G.nx), np.arange(G.ny))
cx, cy = G.x0 + (ii + .5) * g, G.y0 + (jj + .5) * g
inep = (np.abs(cx - ep['x']) <= ep['w'] / 2 + 0.6) & (np.abs(cy - ep['y']) <= ep['h'] / 2 + 0.6)
print('  new fill copper outside U8 EP + 0.6 mm: %.2f mm2' % ((fm & ~old & ~inep).sum() * g * g))
for ref, pn in (('C149', '1'), ('C78', '1'), ('C84', '1'), ('U7', '2'), ('C150', '1'), ('C147', '1'), ('C148', '1'), ('C80', '1'),
                ('C160', '1'), ('C82', '1'), ('C151', '1'), ('C167', '1'), ('C168', '1'), ('C161', '1'), ('U8', '3'), ('U8', '10'),
                ('U8', '13'), ('U8', '16'), ('U8', '27')):
    p = [q for q in M['pads'] if q['ref'] == ref and q['pad'] == pn][0]
    near = (np.abs(cx - p['x']) <= p['w'] / 2 + 0.04) & (np.abs(cy - p['y']) <= p['h'] / 2 + 0.04)
    print('  %-5s-%-2s %-4s touches the Bottom fill: %s' % (ref, pn, p['net'], 'yes' if (near & fm).any() else 'no'))
