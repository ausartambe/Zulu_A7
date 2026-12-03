"""Six-layer plot of the hole-A corner from a router model (+ optional plan overlay). Read-only.
    python plot.py model.json out.png [x0 x1 y0 y1]"""
import sys, json, math
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
M = json.load(open(sys.argv[1])); out = sys.argv[2]
x0, x1, y0, y1 = (float(v) for v in sys.argv[3:7]) if len(sys.argv) > 6 else (0, 10.5, 0, 9.5)
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
pal = ['tab:red', 'tab:blue', 'tab:green', 'tab:orange', 'tab:purple', 'tab:brown', 'tab:pink', 'tab:olive', 'tab:cyan', 'magenta', 'navy', 'teal', 'gold', 'lime']
cols = {}
def col(n):
    if n == 'GND': return 'gray'
    if n == 'VCC3V3': return 'darkred'
    if n not in cols: cols[n] = pal[len(cols) % len(pal)]
    return cols[n]
fig, axs = plt.subplots(2, 3, figsize=(27, 17))
for ax, L in zip(axs.flat, STACK):
    ax.set_title(L); ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect('equal'); ax.grid(True, lw=0.3)
    ax.set_xticks([x0 + 0.5 * i for i in range(int((x1 - x0) / 0.5) + 1)])
    for r in (1.25, 2.5, 2.6, 2.9):
        ax.add_patch(Circle((2.54, 2.54), r, fill=False, ls='--', color='k', lw=0.6))
    for p in M['pads']:
        if L not in (p['layers'] or STACK) and not p['drill']: continue
        if not (x0 - 2 < p['x'] < x1 + 2 and y0 - 2 < p['y'] < y1 + 2): continue
        c = col(p['net'])
        if p['shape'] == 'circle':
            ax.add_patch(Circle((p['x'], p['y']), p['w'] / 2, color=c, alpha=0.35))
        else:
            ax.add_patch(Rectangle((p['x'] - p['w'] / 2, p['y'] - p['h'] / 2), p['w'], p['h'], color=c, alpha=0.35))
        ax.text(p['x'], p['y'], '%s-%s\n%s' % (p['ref'], p['pad'], p['net'][:10]), fontsize=5, ha='center', va='center')
    for t in M['tracks']:
        if t['layer'] != L: continue
        if max(t['x1'], t['x2']) < x0 - 1 or min(t['x1'], t['x2']) > x1 + 1 or max(t['y1'], t['y2']) < y0 - 1 or min(t['y1'], t['y2']) > y1 + 1: continue
        lw = max(t['w'] * 72 * 27 / (x1 - x0) / 25.4 * 0.7, 0.6)
        ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], '-', color=col(t['net']), lw=lw, alpha=0.7, solid_capstyle='round')
        if t.get('new'):
            ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], '-', color='k', lw=0.4)
    for v in M['vias']:
        if L not in v['span']: continue
        if not (x0 - 1 < v['x'] < x1 + 1 and y0 - 1 < v['y'] < y1 + 1): continue
        ax.add_patch(Circle((v['x'], v['y']), v['size'] / 2, fill=False, color=col(v['net']), lw=2.0 if v.get('new') else 1.0))
        ax.add_patch(Circle((v['x'], v['y']), v['hole'] / 2, fill=False, color=col(v['net']), lw=0.5))
        if L in ('Top Layer', 'Bottom Layer') or v['span'][0] == L:
            ax.text(v['x'], v['y'] + v['size'] / 2, v['net'][:8] + ' ' + v['span'][0][:2] + '-' + v['span'][-1][:2], fontsize=4.5, ha='center', va='bottom')
fig.savefig(out, dpi=110, bbox_inches='tight')
print('wrote', out)
