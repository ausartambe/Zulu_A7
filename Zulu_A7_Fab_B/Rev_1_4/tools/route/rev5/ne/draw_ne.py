"""draw_ne.py <model.json> <out.png> [x0,y0,x1,y1] [net,net,...highlight] -- the four signal layers of a model (base_moved.json,
model.json, result_model.json) side by side; net names on pads and on long tracks.  Put <out.png> in scratch."""
import math
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.collections import LineCollection, PatchCollection  # noqa: E402
from matplotlib.patches import Circle, Rectangle  # noqa: E402
M = __import__('json').load(open(sys.argv[1]))
bx = [float(v) for v in (sys.argv[3] if len(sys.argv) > 3 else '48,6,68.58,25.4').split(',')]
hi = set(sys.argv[4].split(',')) if len(sys.argv) > 4 else set()
LAY = ['Top Layer', 'L3-SIG', 'L4-SIG', 'Bottom Layer']
ST = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
k = (bx[2] - bx[0]) / (bx[3] - bx[1])
fig, axs = plt.subplots(2, 2, figsize=(22, 22 / k))
inb = lambda x, y, m=0: bx[0] - m < x < bx[2] + m and bx[1] - m < y < bx[3] + m  # noqa: E731
pal = plt.get_cmap('tab20').colors
col = lambda n: 'red' if n in hi else '#bbbbbb' if n == 'GND' else '#e8b080' if n.startswith('VCC') else pal[sum(map(ord, n)) * 7 % 20]  # noqa: E731
for ax, l in zip(axs.ravel(), LAY):
    ppm = 22 / 2 * 72 / (bx[2] - bx[0]) * .93
    for t in M['tracks']:
        if t['layer'] == l and (inb(t['x1'], t['y1'], 5) or inb(t['x2'], t['y2'], 5)):
            ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color=col(t['net']), lw=t['w'] * ppm, solid_capstyle='round')
            if math.hypot(t['x1'] - t['x2'], t['y1'] - t['y2']) > 1.0 and not t['net'].startswith(('GND', 'VCC')):
                x, y = (t['x1'] + t['x2']) / 2, (t['y1'] + t['y2']) / 2
                if inb(x, y):
                    a = math.degrees(math.atan2(t['y2'] - t['y1'], t['x2'] - t['x1']))
                    ax.text(x, y, t['net'], fontsize=5.5, rotation=(a + 90) % 180 - 90, ha='center', va='center', rotation_mode='anchor')
    for p in M['pads']:
        if inb(p['x'], p['y'], 2) and l in (p['layers'] or ST):
            ax.add_patch(Rectangle((p['x'] - p['w'] / 2, p['y'] - p['h'] / 2), p['w'], p['h'], fc=col(p['net']), ec='k', lw=.4, alpha=.55))
            if inb(p['x'], p['y']) and p['ref'] != 'U1':
                ax.text(p['x'], p['y'], p['ref'] + '-' + p['pad'], fontsize=4.5, ha='center', va='center')
            elif inb(p['x'], p['y']):
                ax.text(p['x'], p['y'], p['pad'], fontsize=4.5, ha='center', va='center')
    for v in M['vias']:
        s = v.get('span') or ST[ST.index(v['from']):ST.index(v['to']) + 1]
        if l in s and inb(v['x'], v['y'], 1):
            ax.add_patch(Circle((v['x'], v['y']), v['size'] / 2, fc=col(v['net']), ec='k' if len(s) < 6 else 'b', lw=.6))
    ax.set_xlim(bx[0], bx[2]); ax.set_ylim(bx[1], bx[3]); ax.set_aspect('equal'); ax.set_title(l, fontsize=8)
    ax.set_xticks(range(int(bx[0]), int(bx[2]) + 1)); ax.set_yticks(range(int(bx[1]), int(bx[3]) + 1)); ax.grid(lw=.2); ax.tick_params(labelsize=6)
plt.tight_layout()
plt.savefig(sys.argv[2], dpi=110)
