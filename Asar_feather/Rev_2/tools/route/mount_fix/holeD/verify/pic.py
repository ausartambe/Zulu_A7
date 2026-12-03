"""Pictures of the hole-D region, base vs placed (my rebuild), Top and Bottom + inner layers of the changed nets."""
import json, os, sys
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon
HERE = os.path.dirname(os.path.abspath(__file__))
base = json.load(open(os.path.join(HERE, '..', '..', 'model_base.json')))
placed = json.load(open(os.path.join(HERE, 'my_placed.json')))
COL = {'Top Layer': 'red', 'Bottom Layer': 'blue', 'L3-SIG': 'green', 'L4-SIG': 'orange', 'L2-GND': 'gray', 'L5-VCC3V3': 'purple'}
def draw(ax, M, layers, title, box):
    x0, y0, x1, y1 = box
    for t in M['tracks']:
        if t['layer'] not in layers: continue
        if max(t['x1'], t['x2']) < x0 or min(t['x1'], t['x2']) > x1 or max(t['y1'], t['y2']) < y0 or min(t['y1'], t['y2']) > y1: continue
        ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color=COL[t['layer']], lw=max(0.5, t['w'] * 40), alpha=0.6, solid_capstyle='round')
    for p in M['pads']:
        if not (set(p['layers']) & set(layers)) and p['layers']: continue
        if not (x0 - 1 < p['x'] < x1 + 1 and y0 - 1 < p['y'] < y1 + 1): continue
        c = COL[[l for l in layers if l in p['layers']][0]] if p['layers'] else 'k'
        if p['shape'] == 'circle':
            ax.add_patch(Circle((p['x'], p['y']), p['w'] / 2, fc='none', ec=c, lw=1))
        else:
            ax.add_patch(Rectangle((p['x'] - p['w'] / 2, p['y'] - p['h'] / 2), p['w'], p['h'], fc='none', ec=c, lw=1))
        ax.text(p['x'], p['y'], '%s-%s\n%s' % (p['ref'], p['pad'], p['net'][:8]), fontsize=4, ha='center', va='center')
    for v in M['vias']:
        if not (set(v['span']) & set(layers)): continue
        if not (x0 < v['x'] < x1 and y0 < v['y'] < y1): continue
        ax.add_patch(Circle((v['x'], v['y']), v['size'] / 2, fc='none', ec='k', lw=0.6))
        ax.add_patch(Circle((v['x'], v['y']), v['hole'] / 2, fc='k', ec='none', alpha=0.5))
        ax.text(v['x'], v['y'] + 0.2, v['net'][:7] + ' ' + v['span'][0][:2] + v['span'][-1][:2], fontsize=3, ha='center')
    ax.add_patch(Circle((48.26, 20.32), 1.25, fc='none', ec='k', lw=1))
    ax.add_patch(Circle((48.26, 20.32), 2.5, fc='none', ec='m', lw=0.8, ls='--'))
    ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect('equal'); ax.set_title(title, fontsize=8); ax.grid(lw=0.2)
box = (38.0, 11.5, 50.8, 22.86)
for name, layers in (('top', ['Top Layer']), ('bottom', ['Bottom Layer']), ('inner', ['L3-SIG', 'L4-SIG'])):
    fig, axs = plt.subplots(1, 2, figsize=(22, 10))
    draw(axs[0], base, layers, 'BASE ' + name, box)
    draw(axs[1], placed, layers, 'PLACED ' + name, box)
    fig.tight_layout(); fig.savefig(os.path.join(HERE, 'pic_%s.png' % name), dpi=110); plt.close(fig)
print('ok')
