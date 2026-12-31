"""study_plot.py -- picture of the east end of a model, every copper layer, J1 old (dashed) / new (red) and the new edge
(read-only).  python -B tools/route/rev4/j1/study_plot.py <model.json> <out.png> [x0 x1]"""
import json, sys
sys.dont_write_bytecode = True
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
M = json.load(open(sys.argv[1]))
x0, x1 = (float(sys.argv[3]), float(sys.argv[4])) if len(sys.argv) > 4 else (55.0, 70.2)
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
def span(v):
    return v.get('span') or STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]
fig, axs = plt.subplots(3, 2, figsize=(22, 24))
for ax, layer in zip(axs.flat, STACK):
    ax.set_title(layer); ax.set_xlim(x0, x1); ax.set_ylim(-0.3, 25.7); ax.set_aspect('equal')
    ax.axvline(69.85, color='k'); ax.axvline(68.58, color='r', ls='--'); ax.axhline(0, color='k'); ax.axhline(25.4, color='k')
    for p in M['pads']:
        ls = p['layers'] or (STACK if p['drill'] else [])
        if layer not in ls or p['x'] < x0 - 1: continue
        c = 'tab:orange' if p['drill'] else ('tab:blue' if layer == 'Top Layer' else 'tab:green')
        ax.add_patch(Rectangle((p['x'] - p['w'] / 2, p['y'] - p['h'] / 2), p['w'], p['h'], color=c, alpha=0.6))
        if p['ref'] != 'KO' and (p['pad'] in ('1',) or p['drill'] == 0):
            ax.text(p['x'], p['y'], '%s-%s' % (p['ref'], p['pad']), fontsize=5, ha='center', va='center')
    for t in M['tracks']:
        if t['layer'] != layer or max(t['x1'], t['x2']) < x0 - 1: continue
        ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], lw=max(0.5, t['w'] * 40), color='tab:purple', alpha=0.6, solid_capstyle='round')
        if t['net'] and abs(t['x1'] - t['x2']) + abs(t['y1'] - t['y2']) > 1.0:
            ax.text((t['x1'] + t['x2']) / 2, (t['y1'] + t['y2']) / 2, t['net'], fontsize=4, color='purple')
    for v in M['vias']:
        if layer not in span(v) or v['x'] < x0 - 1: continue
        col = 'red' if span(v) == STACK else 'black'
        ax.add_patch(Circle((v['x'], v['y']), v['size'] / 2, fill=False, color=col, lw=0.8))
        ax.text(v['x'], v['y'] + 0.2, v['net'], fontsize=3.5, color=col)
    for xc in (63.86, 66.40):
        for k in range(6):
            ax.add_patch(Rectangle((xc - 0.94, 6.35 + 2.54 * k - 0.94), 1.88, 1.88, fill=False, color='red', lw=1))
    ax.grid(True, lw=0.2)
plt.tight_layout(); plt.savefig(sys.argv[2], dpi=110)
print('wrote', sys.argv[2])
