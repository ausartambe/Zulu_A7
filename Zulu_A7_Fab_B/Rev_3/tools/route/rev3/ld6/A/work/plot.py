"""plot.py -- per-layer copper picture of a model region (scratch, planner A). python -B plot.py model.json out.png [x0 x1 y0 y1] [plan.json]"""
import json, sys, math
sys.dont_write_bytecode = True
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
M = json.load(open(sys.argv[1]))
out = sys.argv[2]
x0, x1, y0, y1 = (float(v) for v in sys.argv[3:7]) if len(sys.argv) >= 7 else (24, 34.5, 17.5, 23.0)
plan = json.load(open(sys.argv[7])) if len(sys.argv) >= 8 else None
def span(v):
    return v['span'] if 'span' in v else STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]
COL = {}
pal = ['tab:blue','tab:orange','tab:green','tab:red','tab:purple','tab:brown','tab:pink','tab:olive','tab:cyan','gold','navy','teal','maroon','lime','coral','slateblue']
def col(n):
    if n in ('FT-RXTX-LED','NetLD6_A'): return 'red'
    if n == 'VCC3V3': return 'magenta'
    if n == 'GND': return 'dimgray'
    if n.startswith('USB_D'): return 'black'
    if n not in COL: COL[n] = pal[len(COL) % len(pal)]
    return COL[n]
lays = ['Top Layer', 'L3-SIG', 'L4-SIG', 'Bottom Layer']
fig, axs = plt.subplots(2, 2, figsize=(22, 13))
for ax, L in zip(axs.flat, lays):
    ax.set_title(L); ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect('equal'); ax.grid(True, lw=0.3)
    ax.set_xticks([x0 + 0.5 * i for i in range(int((x1 - x0) / 0.5) + 1)])
    for p in M['pads']:
        if L not in p['layers'] and not (p['drill'] and L in STACK):
            continue
        if not (x0 - 2 < p['x'] < x1 + 2 and y0 - 2 < p['y'] < y1 + 2): continue
        if p['shape'] == 'circle' or (p['drill'] and abs(p['w'] - p['h']) < 1e-3):
            ax.add_patch(Circle((p['x'], p['y']), p['w'] / 2, fc=col(p['net'] or '?'), alpha=0.35, ec='k', lw=0.5))
        else:
            ax.add_patch(Rectangle((p['x'] - p['w'] / 2, p['y'] - p['h'] / 2), p['w'], p['h'], fc=col(p['net'] or '?'), alpha=0.35, ec='k', lw=0.5))
        ax.text(p['x'], p['y'], '%s-%s\n%s' % (p['ref'], p['pad'], p['net']), fontsize=5, ha='center', va='center')
    seen = set()
    for t in M['tracks']:
        if t['layer'] != L: continue
        if max(t['x1'], t['x2']) < x0 - 1 or min(t['x1'], t['x2']) > x1 + 1 or max(t['y1'], t['y2']) < y0 - 1 or min(t['y1'], t['y2']) > y1 + 1: continue
        lw = t['w'] * 72 * 13 / 25.4 * (1.0 / ((y1 - y0) / 5.5))
        ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color=col(t['net']), lw=max(lw, 0.5), solid_capstyle='round', alpha=0.7)
        if t['net'] not in seen and x0 < (t['x1'] + t['x2']) / 2 < x1 and y0 < (t['y1'] + t['y2']) / 2 < y1:
            seen.add(t['net']); ax.text((t['x1'] + t['x2']) / 2, (t['y1'] + t['y2']) / 2, t['net'], fontsize=6, color=col(t['net']))
    for v in M['vias']:
        s = span(v)
        if L not in s: continue
        if not (x0 - 1 < v['x'] < x1 + 1 and y0 - 1 < v['y'] < y1 + 1): continue
        th = len(s) == 6
        ax.add_patch(Circle((v['x'], v['y']), v['size'] / 2, fc=col(v['net']), alpha=0.5, ec='k' if th else 'w', lw=1.2 if th else 0.4))
        ax.add_patch(Circle((v['x'], v['y']), v['hole'] / 2, fc='w', ec='none'))
    if plan:
        for t in plan.get('tracks', []):
            if t['layer'] == L:
                ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color='lime', lw=2.5, alpha=0.9)
        for v in plan.get('vias', []):
            if L in span(v):
                ax.add_patch(Circle((v['x'], v['y']), v['size'] / 2, fc='lime', alpha=0.9, ec='k'))
plt.tight_layout(); plt.savefig(out, dpi=110)
