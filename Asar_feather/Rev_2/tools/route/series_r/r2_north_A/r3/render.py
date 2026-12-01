"""Render a window of a route model (plus optional plan / parts) per layer to a PNG, for looking at the zone.
    python render.py <model.json> <out.png> [--plan plan.json] [--win x0,x1,y0,y1] [--hl D0,D1]"""
import argparse
import json

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Circle, Rectangle  # noqa: E402

STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
SHOW = ['Top Layer', 'L3-SIG', 'L4-SIG', 'Bottom Layer']


def color(net, hl):
    if net in hl:
        return 'red'
    if net.startswith('SDRAM-D'):
        return 'magenta'
    if net in ('D%d' % i for i in range(16)):
        return 'orange'
    if net == 'GND':
        return 'green'
    if net == 'VCC3V3':
        return 'blue'
    return 'gray'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('model')
    ap.add_argument('out')
    ap.add_argument('--plan', default='')
    ap.add_argument('--win', default='28,40.5,12.5,19.5')
    ap.add_argument('--hl', default='')
    ap.add_argument('--labels', action='store_true')
    ap.add_argument('--layers', default='')
    ap.add_argument('--size', default='22,14')
    a = ap.parse_args()
    M = json.load(open(a.model))
    x0, x1, y0, y1 = [float(v) for v in a.win.split(',')]
    hl = set(a.hl.split(',')) if a.hl else set()
    newt, newv = [], []
    if a.plan:
        P = json.load(open(a.plan))
        rm = {(t['net'], t['layer'], round(t['x1'], 3), round(t['y1'], 3), round(t['x2'], 3), round(t['y2'], 3))
              for t in P.get('remove', [])}
        M['tracks'] = [t for t in M['tracks'] if (t['net'], t['layer'], round(t['x1'], 3), round(t['y1'], 3),
                                                   round(t['x2'], 3), round(t['y2'], 3)) not in rm]
        rmv = {(v['net'], round(v['x'], 3), round(v['y'], 3)) for v in P.get('remove_vias', [])}
        M['vias'] = [v for v in M['vias'] if (v['net'], round(v['x'], 3), round(v['y'], 3)) not in rmv]
        newt = P['tracks']
        newv = [dict(v, span=STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]) for v in P['vias']]
    show = a.layers.split(',') if a.layers else SHOW
    fw, fh = [float(v) for v in a.size.split(',')]
    if len(show) == 1:
        fig, ax0 = plt.subplots(1, 1, figsize=(fw, fh)); axl = [ax0]
    else:
        fig, axs = plt.subplots(2, 2, figsize=(fw, fh)); axl = list(axs.flat)
    PPM = (fw * 72 * 0.9 / (2 if len(show) > 1 else 1)) / (x1 - x0)
    for ax, L in zip(axl, show):
        ax.set_title(L)
        ax.set_xlim(x0, x1)
        ax.set_ylim(y0, y1)
        ax.set_aspect('equal')
        ax.grid(True, lw=0.2)
        ax.set_xticks([round(x0 + 0.2 * i,2) for i in range(int((x1 - x0) / 0.2) + 1)]); ax.set_yticks([round(y0 + 0.2 * i,2) for i in range(int((y1 - y0) / 0.2) + 1)])
        ax.tick_params(labelsize=6)
        for p in M['pads']:
            ls = p['layers'] or (STACK if p['drill'] else [])
            if L not in ls or not (x0 - 1 < p['x'] < x1 + 1 and y0 - 1 < p['y'] < y1 + 1):
                continue
            c = color(p['net'], hl)
            if p['shape'] == 'circle':
                ax.add_patch(Circle((p['x'], p['y']), p['w'] / 2, fc=c, alpha=0.35, ec='k', lw=0.3))
            else:
                ax.add_patch(Rectangle((p['x'] - p['w'] / 2, p['y'] - p['h'] / 2), p['w'], p['h'], fc=c, alpha=0.35,
                                       ec='k', lw=0.3))
            if a.labels:
                ax.text(p['x'], p['y'], '%s-%s\n%s' % (p['ref'], p['pad'], p['net']), fontsize=7, ha='center')
        for src, lw in ((M['tracks'], 1), (newt, 2)):
            for t in src:
                if t['layer'] != L:
                    continue
                if not (min(t['x1'], t['x2']) < x1 and max(t['x1'], t['x2']) > x0 and min(t['y1'], t['y2']) < y1
                        and max(t['y1'], t['y2']) > y0):
                    continue
                # width in points: 1 mm = fig scale; approximate by linewidth proportional to w
                ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color=color(t['net'], hl), lw=t['w'] * PPM * (1 if lw == 1 else 1),
                        alpha=0.8 if lw == 1 else 1, solid_capstyle='round', zorder=3 if lw == 2 else 2)
        for src, ec in ((M['vias'], 'k'), (newv, 'cyan')):
            for v in src:
                if L not in v['span'] or not (x0 < v['x'] < x1 and y0 < v['y'] < y1):
                    continue
                ax.add_patch(Circle((v['x'], v['y']), v['size'] / 2, fc=color(v['net'], hl), ec=ec, lw=0.6, alpha=0.7))
                ax.add_patch(Circle((v['x'], v['y']), v['hole'] / 2, fc='white', ec='none'))
        if a.labels:
            seen = set()
            for t in M['tracks'] + newt:
                if t['layer'] == L and x0 < t['x1'] < x1 and y0 < t['y1'] < y1:
                    k = (t['net'], round(t['x1']), round(t['y1'] * 2))
                    if k in seen:
                        continue
                    seen.add(k)
                    ax.text((t['x1'] + t['x2']) / 2, (t['y1'] + t['y2']) / 2, t['net'], fontsize=7, color='k')
    plt.tight_layout()
    plt.savefig(a.out, dpi=110)


if __name__ == '__main__':
    main()
