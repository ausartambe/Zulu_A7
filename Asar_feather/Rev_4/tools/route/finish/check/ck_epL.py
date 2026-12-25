"""ck_epL.py -- vertical return path of U8's exposed pad (Bottom) to the L2 GND plane, before the pass and on the saved board: every
GND via path inside the EP that reaches L2 without outer-layer copper (same-xy stacks and staggered stacks joined on L3 / L4 / L5),
modelled as parallel vertical wires 1.33 mm long (Bottom surface to L2) at their xy, partial self and mutual inductance (Grover):
  L_self = 0.2 l (ln(2l/r) - 0.75) nH,  M = 0.2 l (ln(2l/s + sqrt(1 + (2l/s)^2)/... ) simplified to 0.2 l (ln(2l/s) - 1 + s/l) for s < l,
  else the exact Grover form 0.2 l (asinh(l/s) - sqrt(1 + (s/l)^2) + s/l);  L_eff = 1 / (1' L^-1 1)  (all wires shorted at both ends).
Also the per-column thermal resistance (copper 385 W/mK, lasers filled, the L3-L4 core via a 20 um barrel).
"""
import math
import sys

import numpy as np
from scipy import ndimage

sys.dont_write_bytecode = True
import ck_common as K  # noqa: E402

LEN = 0.035 / 2 + 0.071 + 0.018 + 0.0711 + 0.015 + 1.065 + 0.015 + 0.0714 + 0.018 / 2


def m_wire(l, s):
    return 0.2 * l * (math.asinh(l / s) - math.sqrt(1 + (s / l) ** 2) + s / l)


def l_self(l, r):
    return 0.2 * l * (math.log(2 * l / r) - 0.75)


def columns(M, R):
    ep = [p for p in M['pads'] if p['ref'] == 'U8' and p['pad'] == '29'][0]
    inside = lambda x, y: abs(x - ep['x']) <= ep['w'] / 2 and abs(y - ep['y']) <= ep['h'] / 2
    G = K.Grid(ep['x'] - 3, ep['y'] - 3, ep['x'] + 3, ep['y'] + 3, 0.02)
    labs = {Li: ndimage.label(K.layer_copper(G, M, R, Li, 'GND') > .5, structure=np.ones((3, 3)))[0] for Li in ('L3-SIG', 'L4-SIG', 'L5-VCC3V3')}
    par = {}

    def find(a):
        par.setdefault(a, a)
        while par[a] != a:
            par[a] = par[par[a]]; a = par[a]
        return a
    gv = [v for v in M['vias'] if v['net'] == 'GND' and abs(v['x'] - ep['x']) < 3 and abs(v['y'] - ep['y']) < 3]
    for k, v in enumerate(gv):
        if 'L2-GND' in v['layers']:
            par[find(('V', k))] = find('L2')
        for Li, lab in labs.items():
            if Li in v['layers']:
                i, j = G.ij(v['x'], v['y'])
                if lab[j, i]:
                    par[find(('V', k))] = find((Li, int(lab[j, i])))
    cols = {}
    for k, v in enumerate(gv):
        if 'Bottom Layer' in v['layers'] and inside(v['x'], v['y']) and find(('V', k)) == find('L2'):
            cols[(round(v['x'], 3), round(v['y'], 3))] = v
    return list(cols.values())


for tag, mp, pp in (('before', K.BEFORE_MODEL, K.BEFORE_PCB), ('saved', K.SAVED_MODEL, K.SAVED_PCB)):
    M, R = K.load_model(mp), K.load_regions(pp)
    cs = columns(M, R)
    n = len(cs)
    Lm = np.zeros((n, n))
    for i, a in enumerate(cs):
        for j, b in enumerate(cs):
            Lm[i, j] = l_self(LEN, a['hole'] / 2) if i == j else m_wire(LEN, math.hypot(a['x'] - b['x'], a['y'] - b['y']))
    Leff = 1 / np.sum(np.linalg.inv(Lm))
    # thermal: laser 0.071 mm filled x3 + core barrel 1.065 mm (0.15 drill, 20 um plating)
    rl = 0.071e-3 / (385 * math.pi * (0.075e-3) ** 2)
    rb = 1.065e-3 / (385 * math.pi * (0.15e-3 - 0.02e-3) * 0.02e-3)
    print('%-7s EP L2-reaching via paths from the Bottom: %d at %s' % (tag, n, [(c['x'], c['y']) for c in cs]))
    print('        vertical return inductance (parallel wires, %.2f mm): L_self %.3f nH each, L_eff %.3f nH' % (LEN, l_self(LEN, 0.075), Leff))
    print('        thermal per full column: 3 lasers %.1f K/W + core barrel %.0f K/W = %.0f K/W; %d in parallel %.0f K/W '
          '(compare: EP area through 0.071 mm prepreg to L5 at 0.30 W/mK: %.1f K/W)' % (
              3 * rl, rb, 3 * rl + rb, n, (3 * rl + rb) / max(n, 1), 0.071e-3 / (0.30 * 2.65e-3 * 3.65e-3)))
