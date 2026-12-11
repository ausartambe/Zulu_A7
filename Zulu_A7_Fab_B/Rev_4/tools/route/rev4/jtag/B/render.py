"""render.py -- draw a route model region per layer (planner B scratch viewer).
    python -B render.py <model.json> <out.png> x0 y0 x1 y1 [layers comma] [highlight nets comma] [plan.json]
"""
import json
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Circle, Rectangle  # noqa: E402

STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']


def span(v):
    if 'span' in v:
        return v['span']
    return STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]


def main():
    M = json.load(open(sys.argv[1]))
    out = sys.argv[2]
    x0, y0, x1, y1 = map(float, sys.argv[3:7])
    layers = sys.argv[7].split(',') if len(sys.argv) > 7 and sys.argv[7] else ['Top Layer', 'L3-SIG', 'L4-SIG', 'Bottom Layer']
    layers = [{'T': 'Top Layer', 'B': 'Bottom Layer', '3': 'L3-SIG', '4': 'L4-SIG', '2': 'L2-GND', '5': 'L5-VCC3V3'}.get(l, l) for l in layers]
    hl = set(sys.argv[8].split(',')) if len(sys.argv) > 8 and sys.argv[8] else set()
    plan = json.load(open(sys.argv[9])) if len(sys.argv) > 9 else None
    nets = sorted({t['net'] for t in M['tracks']} | {p['net'] for p in M['pads']})
    cmap = plt.get_cmap('tab20')
    col = {n: cmap(i % 20) for i, n in enumerate(nets)}
    n = len(layers)
    fig, axs = plt.subplots(n, 1, figsize=(16, 7.5 * n * (y1 - y0) / max(x1 - x0, 1) * 1.6 + 1))
    if n == 1:
        axs = [axs]
    for ax, ly in zip(axs, layers):
        ax.set_title(ly)
        ax.set_xlim(x0, x1)
        ax.set_ylim(y0, y1)
        ax.set_aspect('equal')
        ax.grid(True, lw=0.2)
        for p in M['pads']:
            pl = p['layers'] if p['layers'] else STACK
            if ly not in pl:
                continue
            if not (x0 - 2 < p['x'] < x1 + 2 and y0 - 2 < p['y'] < y1 + 2):
                continue
            w, h = p['w'], p['h']
            lw = (p.get('layer_wh') or {}).get(ly)
            if lw:
                w, h = lw
            c = col.get(p['net'], (0.5, 0.5, 0.5, 1))
            if p['ref'] == 'KO':
                ax.add_patch(Rectangle((p['x'] - w / 2, p['y'] - h / 2), w, h, fc='none', ec='red', hatch='//', lw=0.5))
                continue
            if p['shape'] == 'circle':
                ax.add_patch(Circle((p['x'], p['y']), min(w, h) / 2, fc=c, ec='k', lw=0.3, alpha=0.5))
            else:
                ax.add_patch(Rectangle((p['x'] - w / 2, p['y'] - h / 2), w, h, fc=c, ec='k', lw=0.3, alpha=0.5))
            ax.text(p['x'], p['y'], '%s-%s\n%s' % (p['ref'], p['pad'], p['net']), fontsize=4.5, ha='center', va='center')
        for t in M['tracks']:
            if t['layer'] != ly:
                continue
            if max(t['x1'], t['x2']) < x0 - 1 or min(t['x1'], t['x2']) > x1 + 1 or max(t['y1'], t['y2']) < y0 - 1 or min(t['y1'], t['y2']) > y1 + 1:
                continue
            c = col.get(t['net'])
            lwp = max(t["w"] * 16.0 / (x1 - x0) * 72 * 0.75, 0.3)
            ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color=c, lw=lwp, solid_capstyle='round',
                    alpha=1.0 if (not hl or t['net'] in hl) else 0.35)
            if hl and t['net'] in hl:
                ax.text((t['x1'] + t['x2']) / 2, (t['y1'] + t['y2']) / 2, t['net'], fontsize=4, color='k')
        for v in M['vias']:
            s = span(v)
            if ly not in s:
                continue
            if not (x0 - 1 < v['x'] < x1 + 1 and y0 - 1 < v['y'] < y1 + 1):
                continue
            c = col.get(v['net'])
            ax.add_patch(Circle((v['x'], v['y']), v['size'] / 2, fc=c, ec='k', lw=0.4))
            ax.text(v['x'], v['y'] + 0.2, '%s %s-%s' % (v['net'], s[0][:2], s[-1][:2]), fontsize=3.5, ha='center')
        if plan:
            for t in plan.get('tracks', []):
                if t['layer'] == ly:
                    ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color='magenta', lw=0.6, ls='--')
            for t in plan.get('remove', []):
                if t['layer'] == ly:
                    ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color='red', lw=0.6, ls=':')
    plt.tight_layout()
    plt.savefig(out, dpi=130)


if __name__ == '__main__':
    main()
