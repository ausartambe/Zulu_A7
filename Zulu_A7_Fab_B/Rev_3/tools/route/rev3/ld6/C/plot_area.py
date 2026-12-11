"""plot_area.py -- draw one or more layers of a route model in a window (planner C scratch, read-only).
python -B plot_area.py model.json out.png x0 y0 x1 y1 Layer[,Layer] [plan.json]"""
import json, sys
sys.dont_write_bytecode = True
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon
M = json.load(open(sys.argv[1]))
out = sys.argv[2]
x0, y0, x1, y1 = map(float, sys.argv[3:7])
layers = sys.argv[7].split(',')
plan = json.load(open(sys.argv[8])) if len(sys.argv) > 8 else None
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
def span(v):
    return v['span'] if 'span' in v else STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]
cols = {}
pal = ['tab:blue', 'tab:orange', 'tab:green', 'tab:red', 'tab:purple', 'tab:brown', 'tab:pink', 'tab:olive', 'tab:cyan', 'gold', 'navy', 'lime', 'teal', 'coral']
def col(n):
    if n not in cols:
        cols[n] = pal[len(cols) % len(pal)]
    return cols[n]
fig, ax = plt.subplots(figsize=(16, 16 * (y1 - y0) / (x1 - x0)))
def inw(x, y, m=0.6):
    return x0 - m <= x <= x1 + m and y0 - m <= y <= y1 + m
for p in M['pads']:
    if not set(p['layers']) & set(layers) or not inw(p['x'], p['y'], 1.0):
        continue
    c = 'lightgray' if not p['net'] else col(p['net'])
    if p['shape'] == 'circle' or (p['drill'] and abs(p['w'] - p['h']) < 1e-6):
        ax.add_patch(Circle((p['x'], p['y']), p['w'] / 2, fc=c, ec='k', alpha=0.5))
    else:
        ax.add_patch(Rectangle((p['x'] - p['w'] / 2, p['y'] - p['h'] / 2), p['w'], p['h'], fc=c, ec='k', alpha=0.5))
    ax.text(p['x'], p['y'], '%s-%s\n%s' % (p['ref'], p['pad'], p['net']), fontsize=6, ha='center', va='center')
def draw_t(t, ls='-', a=0.7):
    import math
    dx, dy = t['x2'] - t['x1'], t['y2'] - t['y1']
    L = math.hypot(dx, dy) or 1e-9
    nx, ny = -dy / L * t['w'] / 2, dx / L * t['w'] / 2
    ax.add_patch(Polygon([(t['x1'] + nx, t['y1'] + ny), (t['x2'] + nx, t['y2'] + ny), (t['x2'] - nx, t['y2'] - ny), (t['x1'] - nx, t['y1'] - ny)],
                         fc=col(t['net']), ec='none', alpha=a, ls=ls))
    for (x, y) in ((t['x1'], t['y1']), (t['x2'], t['y2'])):
        ax.add_patch(Circle((x, y), t['w'] / 2, fc=col(t['net']), ec='none', alpha=a))
labelled = set()
for t in M['tracks']:
    if t['layer'] not in layers or not (inw(t['x1'], t['y1'], 3) or inw(t['x2'], t['y2'], 3)):
        continue
    draw_t(t)
    k = (t['net'], t['layer'])
    if k not in labelled and inw((t['x1'] + t['x2']) / 2, (t['y1'] + t['y2']) / 2, 0):
        labelled.add(k)
        ax.text((t['x1'] + t['x2']) / 2, (t['y1'] + t['y2']) / 2, t['net'] + ('' if len(layers) == 1 else ' ' + t['layer'][:3]), fontsize=6, color='k')
for v in M['vias']:
    sp = span(v)
    if not set(sp) & set(layers) or not inw(v['x'], v['y']):
        continue
    ax.add_patch(Circle((v['x'], v['y']), v['size'] / 2, fc=col(v['net']), ec='k', lw=0.5, alpha=0.8))
    ax.add_patch(Circle((v['x'], v['y']), v['hole'] / 2, fc='white', ec='none'))
    ax.text(v['x'], v['y'] - 0.22, '%s %s-%s' % (v['net'][:10], sp[0][:2], sp[-1][:2]), fontsize=5, ha='center')
if plan:
    for t in plan.get('tracks', []):
        if t['layer'] in layers:
            draw_t(t, a=1.0)
            ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], 'k:', lw=0.5)
    for v in plan.get('vias', []):
        if set(span(v)) & set(layers):
            ax.add_patch(Circle((v['x'], v['y']), v['size'] / 2, fc='none', ec='r', lw=1.5))
ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect('equal')
ax.grid(True, lw=0.3)
import numpy as np
ax.set_xticks(np.arange(round(x0), x1, 0.5)); ax.set_yticks(np.arange(round(y0), y1, 0.5))
ax.tick_params(labelsize=6)
ax.set_title('%s  %s' % (sys.argv[1][-40:], ','.join(layers)))
plt.savefig(out, dpi=110, bbox_inches='tight')
print('wrote', out)
