"""plot.py model.json out.png [x0 x1 y0 y1] [comps.json] -- 6 layer panels of the region"""
# 2026-12-02 privacy fix (public repository): the local absolute paths are computed at run time, not written.
import os as _os
_ASAR = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', '..', '..')).replace(chr(92), '/') + '/'   # Asar_feather/
import json, sys, math, os
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
sys.path.insert(0, _ASAR + 'Rev_2/tools')
import body_check as BC
m = json.load(open(sys.argv[1])); out = sys.argv[2]
X0, X1, Y0, Y1 = [float(a) for a in sys.argv[3:7]] if len(sys.argv) > 6 else (0, 11, 12.5, 22.86)
comps = sys.argv[7] if len(sys.argv) > 7 else _ASAR + 'Rev_2/tools/route/body_gate/comps.json'
parts = BC.build(m, json.load(open(comps)))
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
cols = {}
def col(n):
    if n not in cols:
        import hashlib
        h = int(hashlib.md5(n.encode()).hexdigest()[:6], 16)
        cols[n] = ((h >> 16 & 255) / 300 + .1, (h >> 8 & 255) / 300 + .1, (h & 255) / 300 + .1)
    return cols[n]
fig, axs = plt.subplots(2, 3, figsize=(30, 20))
for ax, L in zip(axs.flat, STACK):
    ax.set_title(L); ax.set_xlim(X0, X1); ax.set_ylim(Y0, Y1); ax.set_aspect('equal'); ax.grid(True, lw=.3)
    ax.set_xticks([x * 0.5 for x in range(int(X0 * 2), int(X1 * 2) + 1)])
    ax.set_yticks([y * 0.5 for y in range(int(Y0 * 2), int(Y1 * 2) + 1)])
    ax.tick_params(labelsize=6)
    for r in (1.25, 2.5, 2.9): ax.add_patch(Circle((2.54, 20.32), r, fill=False, ls=':' if r > 2 else '-', color='b'))
    for p in m['pads']:
        if L in p['layers'] and X0 - 2 < p['x'] < X1 + 2 and Y0 - 2 < p['y'] < Y1 + 2:
            ax.add_patch(Rectangle((p['x'] - p['w'] / 2, p['y'] - p['h'] / 2), p['w'], p['h'], color=col(p['net'] or '-'), alpha=.6))
            ax.text(p['x'], p['y'], '%s-%s\n%s' % (p['ref'], p['pad'], p['net']), fontsize=5, ha='center', va='center')
    for t in m['tracks']:
        if t['layer'] == L and (X0 - 3 < t['x1'] < X1 + 3) and (Y0 - 3 < t['y1'] < Y1 + 3):
            ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], lw=max(t['w'] * 72 / 25.4 * 20 * 0.9, .5), color=col(t['net']), alpha=.7, solid_capstyle='round')
            ax.text((t['x1'] + t['x2']) / 2, (t['y1'] + t['y2']) / 2, t['net'], fontsize=4)
    for v in m['vias']:
        if L in v['span'] and X0 - 1 < v['x'] < X1 + 1 and Y0 - 1 < v['y'] < Y1 + 1:
            ax.add_patch(Circle((v['x'], v['y']), v['size'] / 2, color=col(v['net']), alpha=.8, ec='k', lw=.5))
            ax.add_patch(Circle((v['x'], v['y']), v['hole'] / 2, color='w'))
            ax.text(v['x'], v['y'] - .2, '%s %s-%s' % (v['net'], v['span'][0][:3], v['span'][-1][:3]), fontsize=4, color='r', ha='center')
    side = 'Top' if L == 'Top Layer' else 'Bottom' if L == 'Bottom Layer' else None
    if side:
        for ref, P in parts[side].items():
            for b in P['body']:
                ax.add_patch(Rectangle((b[0], b[1]), b[2] - b[0], b[3] - b[1], fill=False, ec='m', ls='--', lw=.8))
                if X0 < (b[0] + b[2]) / 2 < X1 and Y0 < (b[1] + b[3]) / 2 < Y1:
                    ax.text(b[0], b[3], ref, color='m', fontsize=6)
            for b in P['bodyt']:
                ax.add_patch(Rectangle((b[0], b[1]), b[2] - b[0], b[3] - b[1], fill=False, ec='m', ls=':', lw=.5))
    ax.plot([0, 50.8, 50.8, 0, 0], [0, 0, 22.86, 22.86, 0], 'k-')
plt.tight_layout(); plt.savefig(out, dpi=70)
