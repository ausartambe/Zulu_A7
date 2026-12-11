"""plot model objects per layer in a box (read-only): python -B plot_area.py model.json out.png x0 y0 x1 y1 [plan.json]"""
import json, sys, math
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon
M = json.load(open(sys.argv[1]))
out = sys.argv[2]
x0, y0, x1, y1 = map(float, sys.argv[3:7])
plan = json.load(open(sys.argv[7])) if len(sys.argv) > 7 else None
STK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
def _sp(v):
    return v['span'] if 'span' in v else STK[STK.index(v['from']):STK.index(v['to']) + 1]
for v in M['vias']:
    v['span'] = _sp(v)
if plan:
    for v in plan['vias']:
        v['span'] = _sp(v)
LAY = ['Top Layer', 'L3-SIG', 'L4-SIG', 'Bottom Layer']
fig, axs = plt.subplots(2, 2, figsize=(22, 14))
def col(net):
    h = abs(hash(net)) % 10
    return plt.cm.tab10(h)
for ax, L in zip(axs.flat, LAY):
    ax.set_title(L)
    ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect('equal'); ax.grid(True, lw=0.3)
    for p in M['pads']:
        if L not in p['layers']:
            continue
        if not (x0 - 2 < p['x'] < x1 + 2 and y0 - 2 < p['y'] < y1 + 2):
            continue
        c = col(p['net'])
        if p['shape'] == 'circle' or (p['drill'] and abs(p['w'] - p['h']) < 1e-6):
            ax.add_patch(Circle((p['x'], p['y']), p['w'] / 2, fc=c, alpha=0.4, ec='k', lw=0.5))
        else:
            ax.add_patch(Rectangle((p['x'] - p['w'] / 2, p['y'] - p['h'] / 2), p['w'], p['h'], fc=c, alpha=0.4, ec='k', lw=0.5))
        ax.text(p['x'], p['y'], '%s-%s\n%s' % (p['ref'], p['pad'], p['net']), fontsize=5, ha='center', va='center')
    for t in M['tracks']:
        if t['layer'] != L:
            continue
        if max(t['x1'], t['x2']) < x0 - 1 or min(t['x1'], t['x2']) > x1 + 1 or max(t['y1'], t['y2']) < y0 - 1 or min(t['y1'], t['y2']) > y1 + 1:
            continue
        lw = t['w'] * 72 / 25.4 * 14 / (x1 - x0) * 22 / 1.0
        ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], '-', color=col(t['net']), lw=max(lw, 0.5), alpha=0.7, solid_capstyle='round')
        mx, my = (t['x1'] + t['x2']) / 2, (t['y1'] + t['y2']) / 2
        if math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) > 0.6 and x0 < mx < x1 and y0 < my < y1:
            ax.text(mx, my, t['net'], fontsize=5)
    for v in M['vias']:
        if L not in v['span']:
            continue
        if not (x0 - 1 < v['x'] < x1 + 1 and y0 - 1 < v['y'] < y1 + 1):
            continue
        ax.add_patch(Circle((v['x'], v['y']), v['size'] / 2, fc='none', ec=col(v['net']), lw=0.8))
        ax.text(v['x'], v['y'] - 0.18, v['net'], fontsize=4, ha='center')
    if plan:
        for t in plan['tracks']:
            if t['layer'] == L:
                ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], '-', color='red', lw=2)
        for v in plan['vias']:
            if L in v['span']:
                ax.add_patch(Circle((v['x'], v['y']), v['size'] / 2, fc='none', ec='red', lw=1.5))
plt.tight_layout()
plt.savefig(out, dpi=110)
