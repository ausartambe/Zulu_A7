"""ck_v1_map.py [before]  -- where the VCC1V0 drop sits on the saved board (or before the pass): potential map per layer at 1 A from U7-4 into
the eight U1 VCC1V0 balls, and the drop across each via stack and along each layer, from the same mesh as ck_v1.py.
Writes <scratch>/v1_map_<tag>.png and prints the drop between marked points.
"""
import sys

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402

sys.dont_write_bytecode = True
import ck_common as K  # noqa: E402
from ck_mesh import Mesh  # noqa: E402

tag = 'before' if 'before' in sys.argv[1:] else 'saved'
M = K.load_model(K.BEFORE_MODEL if tag == 'before' else K.SAVED_MODEL)
R = K.load_regions(K.BEFORE_PCB if tag == 'before' else K.SAVED_PCB)
m = Mesh(M, R, 'VCC1V0', (0, 0, K.W, K.H), 0.025)
balls = [p for p in M['pads'] if p['net'] == 'VCC1V0' and p['ref'] == 'U1']
B = (np.concatenate([m.pad_cells(p)[0] for p in balls]), None)
src = [q for q in M['pads'] if q['ref'] == 'U7' and q['pad'] == '4'][0]
r, x, loc = m.resistance(m.pad_cells(src), B)
print(tag, 'U7-4 -> U1 balls %.2f mOhm' % r)
fig, axs = plt.subplots(3, 2, figsize=(16, 12))
for ax, L in zip(axs.ravel(), K.STACK):
    idx, cov = m.lay[L]
    V = np.full(idx.shape, np.nan)
    q = idx >= 0
    k = idx[q]
    vv = np.where(loc[k] >= 0, x[np.maximum(loc[k], 0)], 0.0) * 1000
    V[q] = vv
    im = ax.imshow(V, origin='lower', extent=(0, K.W, 0, K.H), cmap='jet', vmin=0, vmax=r)
    ax.set_title('%s  VCC1V0 potential at 1 A (mV)' % L)
    for v in M['vias']:
        if v['net'] == 'VCC1V0' and L in v['layers']:
            ax.plot(v['x'], v['y'], 'k.', ms=3)
plt.colorbar(im, ax=axs.ravel().tolist())
fig.savefig(K.SCRATCH + '/v1_map_%s.png' % tag, dpi=80)
# drop across each VCC1V0 via stack (top and bottom potential of the stack at 1 A)
S = {}
for v in M['vias']:
    if v['net'] != 'VCC1V0':
        continue
    S.setdefault((round(v['x'], 3), round(v['y'], 3)), set()).update(v['layers'])
for (vx, vy), ls in sorted(S.items()):
    pv = []
    for L in K.STACK:
        if L in ls:
            c = m.cells(L, vx, vy, 0.05)
            if c:
                c = [cc for cc in c if loc[cc] >= 0]
                pv.append((L[:3], round(float(np.mean(x[loc[c]])) * 1000, 2) if c else 0.0))
    print('  via stack (%.3f, %.3f): %s' % (vx, vy, pv))
