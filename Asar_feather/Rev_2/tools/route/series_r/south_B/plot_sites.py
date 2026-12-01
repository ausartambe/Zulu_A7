import json, sys
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
S = json.load(open('sites.json'))
M = json.load(open('model_rip0.json'))
x0, x1, y0, y1 = 28.5, 37.0, 4.5, 11.0
fig, ax = plt.subplots(figsize=(17, 13))
ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect('equal'); ax.grid(True, lw=0.3)
import numpy as np
ax.set_xticks(np.arange(x0, x1, 0.25)); ax.set_yticks(np.arange(y0, y1, 0.25)); ax.tick_params(labelsize=5)
B = json.load(open('bodies.json'))
for b in B['Top Layer']:
    ax.add_patch(Rectangle((b[0], b[1]), b[2]-b[0], b[3]-b[1], fc='none', ec='purple', ls='--', lw=0.6))
for s in json.load(open('silk.json')):
    ax.add_patch(Rectangle((s[1], s[2]), s[3]-s[1], s[4]-s[2], fc='yellow', alpha=0.5))
for p in M['pads']:
    if (p['drill'] or 'Top Layer' in p['layers']) and x0-1 < p['x'] < x1+1 and y0-1 < p['y'] < y1+1:
        ax.add_patch(Rectangle((p['x']-p['w']/2, p['y']-p['h']/2), p['w'], p['h'], fc='gray', alpha=0.5))
        ax.text(p['x'], p['y'], p['ref']+'-'+p['pad']+'\n'+p['net'], fontsize=4, ha='center')
for t in M['tracks']:
    if t['layer'] == 'Top Layer':
        ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color='k', lw=0.8)
for v in M['vias']:
    if 'Top Layer' in v['span'] and x0 < v['x'] < x1 and y0 < v['y'] < y1:
        thru = v['span'][-1] == 'Bottom Layer'
        ax.add_patch(Circle((v['x'], v['y']), v['size']/2, fc='magenta' if thru else 'cyan', alpha=0.6))
for c in S['cands']:
    col = 'red' if c['o'] == 'h' else 'blue'
    if c['rips']: col = 'orange' if c['o'] == 'h' else 'green'
    ax.plot(c['cx'] + (0.006 if c['o']=='v' else 0), c['cy'], '.', ms=1.2, color=col)
plt.tight_layout(); plt.savefig(sys.argv[1] if len(sys.argv)>1 else 'sites.png', dpi=150)
