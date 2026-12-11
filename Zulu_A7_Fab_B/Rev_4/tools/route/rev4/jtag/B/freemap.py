"""freemap.py -- planner B scratch: per-layer free space for a 0.0762 JTAG track (router raster, clearance 0.10)."""
import json, sys, os
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blib  # noqa
import router as R
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
R.CLEAR = 0.10
R.EDGE = 0.40
M = json.load(open(sys.argv[1]))
out = sys.argv[2]
x0, y0, x1, y1 = [float(v) for v in sys.argv[3:7]]
B = R.Board(M)
Rt = R.Router(B)
win = R.window(B, [(x0, y0, x1, y1)], 0)
D = Rt.dist('TCK', win)
np.savez_compressed(out + '.npz', **{l: D[l] for l in R.ROUTE}, win=np.array(win))
fig, axs = plt.subplots(4, 1, figsize=(16, 4 * 16 * (y1 - y0) / (x1 - x0) + 2))
for ax, l in zip(axs, R.ROUTE):
    f = D[l] >= R.width('TCK', l) / 2 + R.MARGIN
    ax.imshow(f, origin='lower', extent=(win[2] * R.G, win[3] * R.G, win[0] * R.G, win[1] * R.G), cmap='gray')
    ax.set_title(l)
    for p in M['pads']:
        if p['net'] in ('TCK', 'TMS', 'TDI', 'TDO'):
            ax.text(p['x'], p['y'], '%s-%s\n%s' % (p['ref'], p['pad'], p['net']), color='red', fontsize=6)
    ax.set_xticks(np.arange(int(x0), int(x1) + 1, 1)); ax.set_yticks(np.arange(int(y0), int(y1) + 1, 1))
    ax.tick_params(labelsize=5); ax.grid(alpha=0.3, color='cyan', lw=0.3)
plt.tight_layout(); plt.savefig(out, dpi=110)
