"""Render a window of a router model per layer (debug aid for the south_B series-R job).
    python render.py <model.json> <out.png> [x0 x1 y0 y1] [--plan plan.json] [--parts parts.json] [--layers T,3,4,B]
"""
import json
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle, Circle  # noqa: E402

HL = set(['D%d' % i for i in range(8, 16)] + ['SDRAM-D%d' % i for i in range(8, 16)])
LAY = {'T': 'Top Layer', '3': 'L3-SIG', '4': 'L4-SIG', 'B': 'Bottom Layer'}


def main():
    a = sys.argv[1:]
    opts = {}
    for k in ('--plan', '--parts', '--layers', '--bodies'):
        if k in a:
            i = a.index(k)
            opts[k] = a[i + 1]
            del a[i:i + 2]
    M = json.load(open(a[0]))
    out = a[1]
    x0, x1, y0, y1 = [float(v) for v in a[2:6]] if len(a) >= 6 else (26.0, 40.0, 4.0, 12.0)
    if '--plan' in opts:
        P = json.load(open(opts['--plan']))
        STK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
        for t in P['tracks']:
            t = dict(t, new=True)
            M['tracks'].append(t)
        for v in P['vias']:
            sp = v.get('span') or STK[STK.index(v['from']):STK.index(v['to']) + 1]
            M['vias'].append(dict(v, span=sp, new=True))
    layers = [LAY[c] for c in opts.get('--layers', 'T,3,4,B').split(',')]
    fig, axs = plt.subplots(len(layers), 1, figsize=(16, 9.5 * len(layers) * (y1 - y0) / (x1 - x0) + 1))
    if len(layers) == 1:
        axs = [axs]
    for ax, L in zip(axs, layers):
        ax.set_title(L)
        ax.set_xlim(x0, x1)
        ax.set_ylim(y0, y1)
        ax.set_aspect('equal')
        ax.grid(True, lw=0.3)
        import numpy as np
        ax.set_xticks(np.arange(x0, x1 + 0.01, 0.5))
        ax.set_yticks(np.arange(y0, y1 + 0.01, 0.5))
        ax.tick_params(labelsize=6)
        for p in M['pads']:
            ls = p['layers'] or (['Top Layer', 'Bottom Layer', 'L3-SIG', 'L4-SIG'] if p['drill'] else [])
            if L not in ls or not (x0 - 1 < p['x'] < x1 + 1 and y0 - 1 < p['y'] < y1 + 1):
                continue
            c = 'red' if p['net'] in HL else ('green' if p['net'] == 'GND' else ('orange' if p['net'] == 'VCC3V3' else 'gray'))
            ax.add_patch(Rectangle((p['x'] - p['w'] / 2, p['y'] - p['h'] / 2), p['w'], p['h'], fc=c, alpha=0.5, ec='k', lw=0.3))
            ax.text(p['x'], p['y'], '%s-%s\n%s' % (p['ref'], p['pad'], p['net']), fontsize=3.5, ha='center', va='center')
        for t in M['tracks']:
            if t['layer'] != L:
                continue
            if max(t['x1'], t['x2']) < x0 - 1 or min(t['x1'], t['x2']) > x1 + 1 or max(t['y1'], t['y2']) < y0 - 1 or min(t['y1'], t['y2']) > y1 + 1:
                continue
            c = 'blue' if t.get('new') else ('red' if t['net'] in HL else 'gray')
            lw = t['w'] * 72 / (x1 - x0) * 16 * 0.9
            ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color=c, lw=lw, solid_capstyle='round', alpha=0.7)
            mx, my = (t['x1'] + t['x2']) / 2, (t['y1'] + t['y2']) / 2
            if ((t['x1'] - t['x2']) ** 2 + (t['y1'] - t['y2']) ** 2) > 0.09:
                ax.text(mx, my, t['net'], fontsize=3.5, color='k')
        for v in M['vias']:
            if L not in v['span'] or not (x0 - 1 < v['x'] < x1 + 1 and y0 - 1 < v['y'] < y1 + 1):
                continue
            thru = v['span'][0] == 'Top Layer' and v['span'][-1] == 'Bottom Layer'
            c = 'magenta' if thru else ('blue' if v.get('new') else 'black')
            ax.add_patch(Circle((v['x'], v['y']), v['size'] / 2, fc='none', ec=c, lw=0.6))
            ax.add_patch(Circle((v['x'], v['y']), v['hole'] / 2, fc=c, alpha=0.4))
            ax.text(v['x'], v['y'] + 0.17, v['net'], fontsize=3, ha='center', color=c)
        if '--bodies' in opts and L in ('Top Layer', 'Bottom Layer'):
            B = json.load(open(opts['--bodies']))
            for b in B.get(L, []):
                ax.add_patch(Rectangle((b[0], b[1]), b[2] - b[0], b[3] - b[1], fc='none', ec='purple', lw=0.5, ls='--'))
    plt.tight_layout()
    plt.savefig(out, dpi=170)


if __name__ == '__main__':
    main()
