"""Before/after picture of one board window from two route models (2026-11-27 clean-up record).
    python tools/route/gloss/before_after.py <before.json> <after.json> <x0> <y0> <x1> <y1> <out.png> [net,net]"""
import json, sys
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
A, B = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
x0, y0, x1, y1 = map(float, sys.argv[3:7]); out = sys.argv[7]
hi = set(sys.argv[8].split(',')) if len(sys.argv) > 8 else set()
COL = {'Top Layer': '#c8102e', 'L3-SIG': '#2e8b57', 'L4-SIG': '#d4a017', 'Bottom Layer': '#1f4fd1'}
fig, axs = plt.subplots(1, 2, figsize=(13, 13 * (y1 - y0) / (2 * (x1 - x0)) + 0.8), dpi=140)
for ax, M, title in ((axs[0], A, 'Before'), (axs[1], B, 'After')):
    ax.set_facecolor('#111'); ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect('equal'); ax.set_title(title)
    for p in M['pads']:
        if x0 - 1 < p['x'] < x1 + 1 and y0 - 1 < p['y'] < y1 + 1 and ('Top Layer' in p['layers'] or p['drill']):
            ax.add_patch(Rectangle((p['x'] - p['w'] / 2, p['y'] - p['h'] / 2), p['w'], p['h'], color='#777', zorder=1))
    for lay in ('Bottom Layer', 'L4-SIG', 'L3-SIG', 'Top Layer'):
        for t in M['tracks']:
            if t['layer'] != lay or not (min(t['x1'], t['x2']) < x1 and max(t['x1'], t['x2']) > x0 and min(t['y1'], t['y2']) < y1 and max(t['y1'], t['y2']) > y0):
                continue
            a = 1.0 if (not hi or t['net'] in hi) else 0.25
            ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color=COL[lay], lw=max(t['w'], 0.0762) * 40, alpha=a,
                    solid_capstyle='round', zorder=2 + (lay == 'Top Layer'))
    for v in M['vias']:
        if x0 < v['x'] < x1 and y0 < v['y'] < y1:
            a = 1.0 if (not hi or v['net'] in hi) else 0.3
            ax.add_patch(Circle((v['x'], v['y']), v['size'] / 2, color='#bbb', alpha=a, zorder=4))
            ax.add_patch(Circle((v['x'], v['y']), v['hole'] / 2, color='#111', zorder=5))
fig.text(0.5, 0.01, 'red Top, green L3, gold L4, blue Bottom' + ('; highlighted: ' + ', '.join(sorted(hi)) if hi else ''),
         ha='center', color='#333')
plt.tight_layout(rect=(0, 0.03, 1, 1)); plt.savefig(out); print(out)
