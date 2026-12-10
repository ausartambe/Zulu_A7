"""render.py <model.json> x0,y0,x1,y1 <out.png> [highlight nets,comma] [--extra plan.json] [--layers Top,L3,...]

Four panels (Top / L3 / L4 / Bottom) of a route model window, every pad / track / via labelled with its net; vias show
their span. L2 / L5-only vias (plane ties) are drawn dashed on every panel. --extra draws a plan's tracks / vias in
magenta over the model (not merged)."""
import json
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle, Circle  # noqa: E402

STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
COL = {'Top Layer': 'red', 'L3-SIG': 'green', 'L4-SIG': 'darkorange', 'Bottom Layer': 'blue'}


def span(v):
    return v['span'] if 'span' in v else STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]


def main():
    args = sys.argv[1:]
    extra = None
    layers = ['Top Layer', 'L3-SIG', 'L4-SIG', 'Bottom Layer']
    if '--extra' in args:
        k = args.index('--extra')
        extra = json.load(open(args[k + 1]))
        del args[k:k + 2]
    if '--layers' in args:
        k = args.index('--layers')
        m = {'Top': 'Top Layer', 'L3': 'L3-SIG', 'L4': 'L4-SIG', 'Bot': 'Bottom Layer', 'L2': 'L2-GND', 'L5': 'L5-VCC3V3'}
        layers = [m[s] for s in args[k + 1].split(',')]
        del args[k:k + 2]
    M = json.load(open(args[0]))
    x0, y0, x1, y1 = map(float, args[1].split(','))
    out = args[2]
    hl = set(args[3].split(',')) if len(args) > 3 and args[3] else set()
    n = len(layers)
    cols = 2 if n > 1 else 1
    rows = (n + 1) // 2
    sc = float(__import__('os').environ.get('RSC', '1.0'))
    fig, axs = plt.subplots(rows, cols, figsize=(cols * (x1 - x0) * sc + 1, rows * (y1 - y0) * sc + 1), squeeze=False)
    axs = [a for r in axs for a in r]
    for ax, l in zip(axs, layers):
        for p in M['pads']:
            ls = p['layers'] or (STACK if p['drill'] > 0 else [])
            if l not in ls:
                continue
            if not (x0 - 2 < p['x'] < x1 + 2 and y0 - 2 < p['y'] < y1 + 2):
                continue
            c = 'magenta' if p['net'] in hl else ('k' if p['ref'] == 'KO' else 'gray')
            if p['shape'] in ('round',) or (p['drill'] and p['w'] == p['h']):
                ax.add_patch(Circle((p['x'], p['y']), min(p['w'], p['h']) / 2, fc=c, alpha=0.3, ec='k', lw=0.3))
            else:
                ax.add_patch(Rectangle((p['x'] - p['w'] / 2, p['y'] - p['h'] / 2), p['w'], p['h'], fc=c,
                                       alpha=0.12 if p['ref'] == 'KO' else 0.3, ec='k', lw=0.3))
            if p['drill']:
                ax.add_patch(Circle((p['x'], p['y']), p['drill'] / 2, fc='white', ec='k', lw=0.3))
            if p['ref'] != 'KO':
                ax.text(p['x'], p['y'], '%s-%s\n%s' % (p['ref'], p['pad'], (p['net'] or '')[:10]), fontsize=4.5,
                        ha='center', va='center', clip_on=True)
        for src, isx in ((M, False), (extra or {'tracks': [], 'vias': []}, True)):
            for t in src['tracks']:
                if t['layer'] != l:
                    continue
                if max(t['x1'], t['x2']) < x0 - 1 or min(t['x1'], t['x2']) > x1 + 1:
                    continue
                if max(t['y1'], t['y2']) < y0 - 1 or min(t['y1'], t['y2']) > y1 + 1:
                    continue
                c = 'magenta' if (isx or t['net'] in hl) else COL[l]
                lw = max(0.4, t['w'] * 72 * sc)
                ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color=c, lw=lw, alpha=0.45 if not isx else 0.7,
                        solid_capstyle='round')
                ax.text((t['x1'] + t['x2']) / 2, (t['y1'] + t['y2']) / 2, t['net'][:10], fontsize=4, color='k', clip_on=True)
            for v in src['vias']:
                sp = span(v)
                if not (x0 - 1 < v['x'] < x1 + 1 and y0 - 1 < v['y'] < y1 + 1):
                    continue
                on = l in sp
                plane_only = all(s in ('L2-GND', 'L5-VCC3V3', 'Top Layer', 'Bottom Layer') for s in sp) and \
                    len(sp) == 2
                if not on and not plane_only:
                    continue
                c = 'magenta' if (isx or v['net'] in hl) else 'k'
                ax.add_patch(Circle((v['x'], v['y']), v['size'] / 2, fc='none', ec=c, lw=0.7,
                                    ls='-' if on else ':'))
                if on:
                    ax.text(v['x'], v['y'] - 0.05, '%s\n%s-%s' % (v['net'][:8], sp[0][:2], sp[-1][:2]), fontsize=3.5,
                            ha='center', va='center', color='purple', clip_on=True)
        ax.set_xlim(x0, x1)
        ax.set_ylim(y0, y1)
        ax.set_aspect('equal')
        ax.grid(lw=0.2)
        import numpy as np
        ax.set_xticks(np.arange(round(x0), x1 + 0.01, 0.5))
        ax.set_yticks(np.arange(round(y0), y1 + 0.01, 0.5))
        ax.tick_params(labelsize=5)
        ax.set_title(l)
    plt.tight_layout()
    plt.savefig(out, dpi=150)


if __name__ == '__main__':
    main()
