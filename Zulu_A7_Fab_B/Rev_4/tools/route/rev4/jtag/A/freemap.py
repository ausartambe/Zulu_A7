"""free-space map for a 0.0762 signal of net NET on the 4 routing layers (router.py's raster + distance field)."""
import json, sys, os
sys.dont_write_bytecode = True
sys.path.insert(0, 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Zulu_A7_Fab_B/Rev_4/tools')
import numpy as np
import router as R
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
M = json.load(open(sys.argv[1])); net = sys.argv[2]; out = sys.argv[3]
x0, y0, x1, y1 = [float(v) for v in sys.argv[4].split(',')] if len(sys.argv) > 4 else (0, 0, 32, 25.4)
B = R.Board(M); Rt = R.Router(B, 10)
G = R.G
win = (int(y0 / G), int(y1 / G), int(x0 / G), int(x1 / G))
D = Rt.dist(net, win, False)
fig, axs = plt.subplots(2, 2, figsize=(22, 22 * (y1 - y0) / (x1 - x0) + 1))
for ax, l in zip(axs.flat, R.ROUTE):
    need = R.width(net, l) / 2 + R.MARGIN
    f = D[l] >= need
    own = B.r[l][win[0]:win[1], win[2]:win[3]] == B.nid.get(net, -99)
    img = np.zeros(f.shape + (3,)); img[f] = (1, 1, 1); img[own] = (1, 0, 0)
    ax.imshow(img, origin='lower', extent=(x0, x1, y0, y1)); ax.set_title(l); ax.grid(True, lw=0.3, color='b')
    ax.set_xticks(np.arange(x0, x1 + 0.1, 1)); ax.set_yticks(np.arange(y0, y1 + 0.1, 1)); ax.tick_params(labelsize=6)
plt.tight_layout(); plt.savefig(out, dpi=100); print('wrote', out)
