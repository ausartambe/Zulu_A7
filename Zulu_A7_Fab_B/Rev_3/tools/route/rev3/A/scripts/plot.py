"""plot.py <model.json> x0,y0,x1,y1 <out.png> [highlight nets comma] [extra plan.json]  -- 4 layer panels (Top, L3, L4, Bottom)
of a route_model JSON; vias drawn on every routing layer they reach; an extra plan's tracks/vias drawn bold."""
import json
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle, Circle  # noqa: E402

STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']


def span(v):
    if 'span' in v:
        return v['span']
    return STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]


def main():
    M = json.load(open(sys.argv[1]))
    x0, y0, x1, y1 = map(float, sys.argv[2].split(','))
    out = sys.argv[3]
    hl = set(sys.argv[4].split(',')) if len(sys.argv) > 4 and sys.argv[4] else set()
    extra = json.load(open(sys.argv[5])) if len(sys.argv) > 5 and sys.argv[5] else {'tracks': [], 'vias': []}
    cols = {'Top Layer': 'red', 'L3-SIG': 'green', 'L4-SIG': 'darkorange', 'Bottom Layer': 'blue'}
    panels = ['Top Layer', 'L3-SIG', 'L4-SIG', 'Bottom Layer']
    w = (x1 - x0)
    h = (y1 - y0)
    layers_sel = sys.argv[6].split(',') if len(sys.argv) > 6 else None
    if layers_sel:
        panels = [p for p in panels if p[:2] in layers_sel or p in layers_sel]
    n = len(panels)
    nc = 2 if n > 1 else 1
    nr = (n + 1) // 2 if n > 1 else 1
    pw = 11.0
    fig, axs = plt.subplots(nr, nc, figsize=(pw * nc, pw * h / w * nr + 0.6 * nr), squeeze=False)
    for ax, layer in zip(axs.flat, panels):
        ax.set_xlim(x0, x1)
        ax.set_ylim(y0, y1)
        for p in M['pads']:
            ls = p['layers'] or (STACK if p['drill'] else ['Top Layer'])
            if layer not in ls:
                continue
            if not (x0 - 2 < p['x'] < x1 + 2 and y0 - 2 < p['y'] < y1 + 2):
                continue
            c = 'magenta' if p['net'] in hl else ('k' if p['ref'] == 'KO' else 'gray')
            ax.add_patch(Rectangle((p['x'] - p['w'] / 2, p['y'] - p['h'] / 2), p['w'], p['h'], fc=c, alpha=0.3,
                                   ec='k', lw=0.3))
            if p['ref'] != 'KO':
                ax.text(p['x'], p['y'], '%s-%s\n%s' % (p['ref'], p['pad'], p['net'][:9]), fontsize=5, ha='center',
                        va='center', clip_on=True)
            if p['drill']:
                ax.add_patch(Circle((p['x'], p['y']), p['drill'] / 2, fc='white', ec='k', lw=0.3))
        for src, bold in ((M, False), (extra, True)):
            for t in src['tracks']:
                if t['layer'] != layer:
                    continue
                if max(t['x1'], t['x2']) < x0 - 1 or min(t['x1'], t['x2']) > x1 + 1:
                    continue
                if max(t['y1'], t['y2']) < y0 - 1 or min(t['y1'], t['y2']) > y1 + 1:
                    continue
                c = 'magenta' if t['net'] in hl else cols[layer]
                lw = t['w'] * 72 * pw / w
                ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color=c, lw=lw, alpha=0.85 if bold else 0.45,
                        solid_capstyle='round')
                L = ((t['x2'] - t['x1']) ** 2 + (t['y2'] - t['y1']) ** 2) ** 0.5
                if L > 0.6 or bold:
                    ax.text((t['x1'] + t['x2']) / 2, (t['y1'] + t['y2']) / 2, t['net'][:10], fontsize=5,
                            color='k' if bold else c, clip_on=True)
            for v in src['vias']:
                sp = span(v)
                if not (x0 - 1 < v['x'] < x1 + 1 and y0 - 1 < v['y'] < y1 + 1):
                    continue
                if layer not in sp:
                    continue
                c = 'magenta' if v['net'] in hl else ('k' if not bold else 'purple')
                ax.add_patch(Circle((v['x'], v['y']), v['size'] / 2, fc='none', ec=c, lw=1.2 if bold else 0.6))
                ax.text(v['x'], v['y'] + v['size'] / 2, '%s %s>%s' % (v['net'][:7], sp[0][:2], sp[-1][:2]), fontsize=4.5, clip_on=True)
        ax.set_xlim(x0, x1)
        ax.set_ylim(y0, y1)
        ax.set_aspect('equal')
        ax.grid(lw=0.2)
        ax.set_title(layer)
    plt.tight_layout()
    plt.savefig(out, dpi=90)


if __name__ == '__main__':
    main()
