"""ck_render.py LAYER X0 Y0 X1 Y1 OUT.png [--before] [--scale PX_PER_MM]   -- picture of one layer's copper of the saved board (or the
board before the pass) in a window: GND fill pieces light green, GND tracks/pads/vias dark green, VCC1V0 orange, VCC3V3 plane / other
supply nets blue, signals grey, via lands black rings, pad names.  For eyes only; every number in the review comes from the other scripts.
"""
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Polygon, Rectangle, Circle  # noqa: E402

sys.dont_write_bytecode = True
import ck_common as K  # noqa: E402

a = sys.argv[1:]
before = '--before' in a
a = [x for x in a if x != '--before']
scale = 40
if '--scale' in a:
    i = a.index('--scale'); scale = float(a[i + 1]); del a[i:i + 2]
L, x0, y0, x1, y1, out = a[0], float(a[1]), float(a[2]), float(a[3]), float(a[4]), a[5]
M = K.load_model(K.BEFORE_MODEL if before else K.SAVED_MODEL)
R = K.load_regions(K.BEFORE_PCB if before else K.SAVED_PCB)
col = lambda n: '#1b7a1b' if n == 'GND' else '#e08000' if n == 'VCC1V0' else '#3050d0' if n in ('VCC3V3', 'VU', 'VCC1V8', 'USB5V0', 'VBATT') else '#c03030' if n.startswith('PWR_SW') or n in ('NetL3_1',) else '#808080'
fig = plt.figure(figsize=((x1 - x0) * scale / 100, (y1 - y0) * scale / 100), dpi=100)
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect('equal'); ax.axis('off')
for r in R:
    if r['layer'] != L:
        continue
    fc = '#a8e6a8' if r['net'] == 'GND' else '#ffd090' if r['net'] == 'VCC1V0' else '#c8d0ff' if r['net'] == 'VCC3V3' else '#dddddd'
    ax.add_patch(Polygon(r['pts'], closed=True, fc=fc, ec='none', zorder=1))
    for h in r['holes']:
        ax.add_patch(Polygon(h, closed=True, fc='white', ec='none', zorder=1.5))
for t in M['tracks']:
    if t['layer'] == L:
        ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color=col(t['net']), lw=t['w'] * scale * 72 / 100, solid_capstyle='round', zorder=3)
for p in M['pads']:
    if L in p['layers']:
        c = col(p['net'])
        if p['shape'] == 'circle':
            ax.add_patch(Circle((p['x'], p['y']), min(p['w'], p['h']) / 2, fc=c, ec='k', lw=.3, zorder=4))
        else:
            ax.add_patch(Rectangle((p['x'] - p['w'] / 2, p['y'] - p['h'] / 2), p['w'], p['h'], fc=c, ec='k', lw=.3, zorder=4))
        if x0 < p['x'] < x1 and y0 < p['y'] < y1:
            ax.text(p['x'], p['y'], '%s-%s' % (p['ref'], p['pad']), fontsize=4, ha='center', va='center', zorder=6, color='w')
for v in M['vias']:
    if L in v['layers']:
        ax.add_patch(Circle((v['x'], v['y']), v['size'] / 2, fc=col(v['net']), ec='k', lw=.4, zorder=5))
        ax.add_patch(Circle((v['x'], v['y']), v['hole'] / 2, fc='w' if len(v['layers']) == 6 else 'k', ec='none', zorder=5.5))
fig.savefig(out)
print('wrote', out)
