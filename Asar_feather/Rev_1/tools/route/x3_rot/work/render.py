"""Picture of the X3 region per layer (working aid, read-only on the models).
    python -B work/render.py MODEL.json OUT.png [PLAN.json] [x0 x1 y0 y1]
Pads grey (X3 pads outlined), tracks/vias coloured by net (SD nets bright), the plan's removals dashed red, the
plan's additions bold, Hirose keep-outs hatched, r 2.50 hole circles."""
import json
import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Circle, Rectangle  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
X3R = os.path.dirname(HERE)
LAYERS = ['Top Layer', 'L3-SIG', 'L4-SIG', 'Bottom Layer']
COL = {'SD-DAT0': '#e41a1c', 'SD-DAT1': '#ff7f00', 'SD-DAT2': '#984ea3', 'SD-DAT3': '#a65628', 'SD-CMD': '#377eb8',
       'SD-CLK': '#4daf4a', 'GND': '#555555', 'VCC3V3': '#f781bf', 'ANALOG-IO0': '#00ced1', 'ANALOG-IO1': '#00ced1',
       'CHAN-CLK': '#999900', 'FLASH-D00': '#8b4513'}


def main():
    M = json.load(open(sys.argv[1]))
    out = sys.argv[2]
    P = json.load(open(sys.argv[3])) if len(sys.argv) > 3 and sys.argv[3].endswith('.json') else None
    rest = [float(v) for v in sys.argv[4 if P else 3:]] or [33.0, 51.0, 0.0, 22.86]
    x0, x1, y0, y1 = rest
    KO = json.load(open(os.path.join(X3R, 'keepouts.json')))
    rmt, rmv = [], []
    if P:
        rmt, rmv = P.get('remove', []), P.get('remove_vias', [])
    fig, axs = plt.subplots(2, 2, figsize=(22, 14))
    for ax, l in zip(axs.flat, LAYERS):
        ax.set_title(l)
        ax.set_xlim(x0, x1)
        ax.set_ylim(y0, y1)
        ax.set_aspect('equal')
        ax.grid(True, lw=0.2)
        for h in KO['holes'].values():
            ax.add_patch(Circle(h, 1.25, fc='k', ec='none'))
            if l in ('Top Layer', 'Bottom Layer'):
                ax.add_patch(Circle(h, KO['level1'], fc='none', ec='r', lw=0.6, ls='--'))
        if l == 'Bottom Layer':
            for k in KO['keepouts']:
                b = k['box']
                ax.add_patch(Rectangle((b[0], b[1]), b[2] - b[0], b[3] - b[1], fc='none', ec='m', hatch='//', lw=0.8))
        for p in M['pads']:
            ls = p['layers'] or (LAYERS if p['drill'] else [])
            if l not in ls:
                continue
            fc = '#cccccc' if p['ref'] != 'X3' else '#ffe080'
            ax.add_patch(Rectangle((p['x'] - p['w'] / 2, p['y'] - p['h'] / 2), p['w'], p['h'], fc=fc, ec='k', lw=0.3))
            if x0 <= p['x'] <= x1 and y0 <= p['y'] <= y1 and (p['ref'] in ('X3', 'R80', 'C3', 'C11', 'X5', 'R81', 'C12', 'R82')):
                ax.text(p['x'], p['y'], '%s-%s' % (p['ref'], p['pad']), fontsize=5, ha='center', va='center')
        for t in M['tracks']:
            if t['layer'] != l:
                continue
            if max(t['x1'], t['x2']) < x0 - 1 or min(t['x1'], t['x2']) > x1 + 1:
                continue
            c = COL.get(t['net'], '#88aacc')
            ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color=c, lw=max(0.6, t['w'] * 30), solid_capstyle='round',
                    alpha=0.8)
        for v in M['vias']:
            if l not in v['span'] and not (l in ('L3-SIG', 'L4-SIG') and False):
                continue
            c = COL.get(v['net'], '#88aacc')
            ax.add_patch(Circle((v['x'], v['y']), v['size'] / 2, fc=c, ec='k', lw=0.3, alpha=0.8))
        for t in rmt:
            if t['layer'] == l:
                ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color='r', lw=1.2, ls='--')
        for v in rmv:
            sp = v.get('span') or [v['from'], v['to']]
            if l in sp:
                ax.add_patch(Circle((v['x'], v['y']), v['size'] / 2 + 0.05, fc='none', ec='r', lw=1.0, ls='--'))
        if P:
            for t in P['tracks']:
                if t['layer'] == l:
                    ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color=COL.get(t['net'], 'b'), lw=2.2,
                            solid_capstyle='round')
            for v in P['vias']:
                ST = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
                sp = ST[ST.index(v['from']):ST.index(v['to']) + 1]
                if l in sp:
                    ax.add_patch(Circle((v['x'], v['y']), v['size'] / 2, fc=COL.get(v['net'], 'b'), ec='k', lw=1.0))
    plt.tight_layout()
    plt.savefig(out, dpi=110)
    print('wrote', out)


if __name__ == '__main__':
    main()
