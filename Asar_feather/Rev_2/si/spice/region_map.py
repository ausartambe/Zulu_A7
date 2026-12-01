"""Picture of the U1-U3 SDRAM region of the Asar board, one panel per layer, DQ nets coloured, from ../board/model.json.
Read-only. -> ../results/region_map.png"""
import json, os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle

HERE = os.path.dirname(os.path.abspath(__file__))
SI = os.path.dirname(HERE)
M = json.load(open(os.path.join(SI, 'board', 'model.json')))
X0, X1, Y0, Y1 = 26.5, 42.0, 5.0, 18.0
LAYERS = ['Top Layer', 'L3-SIG', 'L4-SIG', 'Bottom Layer']
DQ = ['D%d' % i for i in range(16)]
cmap = plt.get_cmap('tab20')


def col(net):
    return cmap(DQ.index(net) % 20) if net in DQ else (0.6, 0.6, 0.6, 0.5)


fig, axs = plt.subplots(2, 2, figsize=(16, 13))
for ax, L in zip(axs.ravel(), LAYERS):
    for p in M['pads']:
        if L not in p['layers'] or not (X0 - 1 < p['x'] < X1 + 1 and Y0 - 1 < p['y'] < Y1 + 1):
            continue
        fc = col(p['net']) if p['net'] in DQ else ((0.85, 0.7, 0.2, 0.6) if p['ref'][0] in 'RCL' else (0.75, 0.75, 0.75, 0.6))
        if p['shape'] == 'circle':
            ax.add_patch(Circle((p['x'], p['y']), p['w'] / 2, fc=fc, ec='k', lw=0.3))
        else:
            ax.add_patch(Rectangle((p['x'] - p['w'] / 2, p['y'] - p['h'] / 2), p['w'], p['h'], fc=fc, ec='k', lw=0.3))
        if p['ref'][0] in 'RCLX' and p['pad'] == '1':
            ax.text(p['x'], p['y'] + 0.35, p['ref'], fontsize=6, ha='center')
    for t in M['tracks']:
        if t['layer'] != L:
            continue
        if not (X0 - 1 < min(t['x1'], t['x2']) and max(t['x1'], t['x2']) < X1 + 1 and Y0 - 1 < min(t['y1'], t['y2']) and max(t['y1'], t['y2']) < Y1 + 1):
            continue
        dq = t['net'] in DQ
        ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color=col(t['net']), lw=(2.2 if dq else 0.8), solid_capstyle='round', zorder=3 if dq else 2)
    for v in M['vias']:
        if L not in v['span'] or not (X0 < v['x'] < X1 and Y0 < v['y'] < Y1):
            continue
        ax.add_patch(Circle((v['x'], v['y']), v['size'] / 2, fc='none', ec=col(v['net']) if v['net'] in DQ else 'k', lw=0.6, zorder=4))
    for n in DQ:
        p = [q for q in M['pads'] if q['net'] == n and q['ref'] == 'U3'][0]
        if L == 'Top Layer':
            ax.text(p['x'], p['y'], n[1:], fontsize=6, ha='center', va='center', zorder=5)
    ax.set_xlim(X0, X1)
    ax.set_ylim(Y0, Y1)
    ax.set_aspect('equal')
    ax.set_title('%s (Bottom seen from TOP, not mirrored)' % L if L == 'Bottom Layer' else L)
    ax.grid(alpha=0.2)
fig.suptitle('Asar Feather Rev_1, U1 (west) - U3 (east) SDRAM region, PcbDoc 6169774b; DQ nets coloured, U3 balls numbered by DQ bit')
fig.tight_layout()
fig.savefig(os.path.join(SI, 'results', 'region_map.png'), dpi=110)
print('ok')
