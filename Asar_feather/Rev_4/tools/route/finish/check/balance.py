"""balance.py -- copper coverage per layer, before vs after the finishing pass (raster 0.01 mm, union of tracks, via lands,
pads and copper regions: polygon pieces, planes, teardrops; cut-outs and keep-outs excluded).  Read-only.

    python -B balance.py
Prints mm2 and % of the board area inside the routed outline (holes removed) for each layer, and the symmetric pairs about
the core (Top/Bottom, L2/L5, L3/L4).  Also the Top and Bottom coverage in eight 6.35 mm wide strips (local imbalance = bow).
"""
import sys

import numpy as np

sys.dont_write_bytecode = True
import rd  # noqa: E402

R = rd.Raster(0.01)
OUT = rd.outline_mask(R)
A = OUT.sum() * R.c ** 2
print('board area inside the outline, holes removed: %.2f mm2' % A)
res = {}
for tag, path in (('before', rd.BEFORE), ('after', rd.SAVED)):
    B = rd.load(path)
    res[tag] = {}
    for L in rd.STACK:
        m = rd.layer_copper(B, L, R) & OUT
        res[tag][L] = m
        print('%-6s %-13s %8.2f mm2  %5.1f %%' % (tag, L, m.sum() * R.c ** 2, 100 * m.sum() / OUT.sum()))
pc = lambda t, L: 100 * res[t][L].sum() / OUT.sum()
for t in ('before', 'after'):
    print(t, 'pairs:', '  '.join('%s/%s %.1f/%.1f (diff %.1f pts)' % (a[:3], b[:3], pc(t, a), pc(t, b), pc(t, a) - pc(t, b))
                                for a, b in (('Top Layer', 'Bottom Layer'), ('L2-GND', 'L5-VCC3V3'), ('L3-SIG', 'L4-SIG'))))
    top = sum(pc(t, L) for L in rd.STACK[:3]) / 3
    bot = sum(pc(t, L) for L in rd.STACK[3:]) / 3
    print(t, 'upper half (Top, L2, L3) mean %.1f %%, lower half (L4, L5, Bot) mean %.1f %%' % (top, bot))
# strips along the length: where the outer-layer copper differs most
nx = R.nx // 8
for t in ('before', 'after'):
    row = []
    for k in range(8):
        sl = slice(k * nx, (k + 1) * nx)
        o = OUT[:, sl].sum()
        row.append('%2d-%2d mm T%3.0f/B%3.0f' % (k * 6.35, (k + 1) * 6.35, 100 * res[t]['Top Layer'][:, sl].sum() / o,
                                                 100 * res[t]['Bottom Layer'][:, sl].sum() / o))
    print(t, 'strips:', ' | '.join(row))
np.save(rd.SCR + 'cu_top_after.npy', res['after']['Top Layer'])
np.save(rd.SCR + 'cu_bot_after.npy', res['after']['Bottom Layer'])
