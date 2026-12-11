"""render_nets.py -- draw selected nets (all layers, colour = layer) of one or two models side by side.
    python -B render_nets.py <out.png> x0 y0 x1 y1 NET[,NET..] <modelA.json> [<modelB.json>] [--plan planA.json]
"""
import json
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Circle, Rectangle  # noqa: E402

LC = {'Top Layer': 'red', 'L3-SIG': 'orange', 'L4-SIG': 'green', 'Bottom Layer': 'blue', 'L2-GND': 'gray', 'L5-VCC3V3': 'purple'}
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']


def span(v):
    return v['span'] if 'span' in v else STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]


def draw(ax, M, box, nets, title):
    x0, y0, x1, y1 = box
    ax.set_title(title, fontsize=8)
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    ax.set_aspect('equal')
    ax.grid(True, lw=0.2)
    sc = 16.0 / (x1 - x0) * 72 * 0.75
    for p in M['pads']:
        if not (x0 - 2 < p['x'] < x1 + 2 and y0 - 2 < p['y'] < y1 + 2):
            continue
        on = p['net'] in nets
        fc = 'yellow' if on else ('none' if p['ref'] == 'KO' else '0.85')
        ec = 'red' if p['ref'] == 'KO' else 'k'
        if p['shape'] == 'circle':
            ax.add_patch(Circle((p['x'], p['y']), min(p['w'], p['h']) / 2, fc=fc, ec=ec, lw=0.3, alpha=0.6))
        else:
            ax.add_patch(Rectangle((p['x'] - p['w'] / 2, p['y'] - p['h'] / 2), p['w'], p['h'], fc=fc, ec=ec, lw=0.3, alpha=0.6))
        if p['ref'] != 'KO':
            ax.text(p['x'], p['y'], '%s-%s\n%s' % (p['ref'], p['pad'], p['net']), fontsize=3.5, ha='center', va='center')
    for t in M['tracks']:
        if t['net'] not in nets:
            continue
        ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color=LC[t['layer']], lw=max(t['w'] * sc, 0.6), alpha=0.7,
                solid_capstyle='round')
    for v in M['vias']:
        if v['net'] not in nets:
            continue
        s = span(v)
        ax.add_patch(Circle((v['x'], v['y']), v['size'] / 2, fc='none', ec='k', lw=0.6))
        ax.text(v['x'], v['y'] - 0.25, '%s-%s' % (s[0][:2], s[-1][:2]), fontsize=3.5, ha='center')


def main():
    out = sys.argv[1]
    box = tuple(map(float, sys.argv[2:6]))
    nets = set(sys.argv[6].split(','))
    rest = sys.argv[7:]
    models = [a for a in rest if a.endswith('.json')]
    fig, axs = plt.subplots(len(models), 1, figsize=(16, 16.0 * (box[3] - box[1]) / (box[2] - box[0]) * len(models) + 1))
    if len(models) == 1:
        axs = [axs]
    for ax, m in zip(axs, models):
        draw(ax, json.load(open(m)), box, nets, '%s  nets %s  (red Top, orange L3, green L4, blue Bottom)' % (m, sorted(nets)))
    plt.tight_layout()
    plt.savefig(out, dpi=120)


if __name__ == '__main__':
    main()
