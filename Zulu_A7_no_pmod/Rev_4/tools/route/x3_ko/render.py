"""render.py <model.json> <out.png> [--plan plan.json] [--box x0,y0,x1,y1] [--nets N1,N2] [--layers Top,L3,L4,Bottom]

Per-layer view of a route model around X3 with the keep-out boxes. Highlighted nets in colour, others grey;
a plan's additions are drawn thick-outlined, its removals dashed red."""
import argparse
import json
import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle, Circle  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
LAY = {'Top': 'Top Layer', 'L2': 'L2-GND', 'L3': 'L3-SIG', 'L4': 'L4-SIG', 'L5': 'L5-VCC3V3', 'Bottom': 'Bottom Layer'}
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
PAL = ['#e6194b', '#3cb44b', '#4363d8', '#f58231', '#911eb4', '#42d4f4', '#f032e6', '#bfef45', '#469990', '#9A6324',
       '#800000', '#808000', '#000075', '#a9a9a9', '#fabed4', '#ffd8b1']


def span(v):
    return v['span'] if 'span' in v else STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('model')
    ap.add_argument('out')
    ap.add_argument('--plan', default='')
    ap.add_argument('--box', default='0,4,22,22')
    ap.add_argument('--nets', default='VU,SD-DAT0,SD-DAT1,SD-DAT2,SD-DAT3,SD-CLK,SD-CMD,PWR_CHRG,LD4_A,USB5V0,GND,VCC3V3')
    ap.add_argument('--layers', default='Top,L3,L4,Bottom')
    a = ap.parse_args()
    M = json.load(open(a.model))
    P = json.load(open(a.plan)) if a.plan else {'tracks': [], 'vias': [], 'remove': [], 'remove_vias': []}
    KO = json.load(open(os.path.join(HERE, 'keepouts.json')))['keepouts']
    bx = [float(v) for v in a.box.split(',')]
    nets = a.nets.split(',')
    col = {n: PAL[i % len(PAL)] for i, n in enumerate(nets)}
    lays = [LAY[k] for k in a.layers.split(',')]
    fig, axs = plt.subplots(1, len(lays), figsize=(7 * len(lays), 7 * (bx[3] - bx[1]) / (bx[2] - bx[0]) + 0.6))
    if len(lays) == 1:
        axs = [axs]

    def c(net):
        return col.get(net, '#c8c8c8')
    for ax, L in zip(axs, lays):
        ax.set_title(L)
        ax.set_xlim(bx[0], bx[2])
        ax.set_ylim(bx[1], bx[3])
        ax.set_aspect('equal')
        ax.grid(True, lw=0.2)
        for p in M['pads']:
            if L in p['layers'] or (p['drill'] and True):
                if not (bx[0] - 2 < p['x'] < bx[2] + 2 and bx[1] - 2 < p['y'] < bx[3] + 2):
                    continue
                if L not in p['layers'] and not p['drill']:
                    continue
                ax.add_patch(Rectangle((p['x'] - p['w'] / 2, p['y'] - p['h'] / 2), p['w'], p['h'], fc=c(p['net']),
                                       alpha=0.35, ec='k', lw=0.3))
                if p['w'] > 0.5 or p['h'] > 0.5:
                    ax.text(p['x'], p['y'], '%s-%s' % (p['ref'], p['pad']), fontsize=4, ha='center', va='center')
        for t in M['tracks']:
            if t['layer'] != L:
                continue
            ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color=c(t['net']), lw=max(0.6, t['w'] * 20), alpha=0.8,
                    solid_capstyle='round')
        for v in M['vias']:
            sp = span(v)
            if L not in sp:
                continue
            thr = sp[0] == 'Top Layer' and sp[-1] == 'Bottom Layer'
            ax.add_patch(Circle((v['x'], v['y']), v['size'] / 2, fc=c(v['net']), ec='k' if thr else 'none', lw=0.8,
                                alpha=0.9))
        for t in P.get('remove', []):
            if t['layer'] == L:
                ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], 'r--', lw=0.6)
        for v in P.get('remove_vias', []):
            if L in span(v):
                ax.add_patch(Circle((v['x'], v['y']), v['size'] / 2, fc='none', ec='r', lw=0.6, ls='--'))
        for t in P.get('tracks', []):
            if t['layer'] == L:
                ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color='k', lw=max(0.6, t['w'] * 20) + 1.2, alpha=0.9)
                ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color=c(t['net']), lw=max(0.6, t['w'] * 20), alpha=1)
        for v in P.get('vias', []):
            if L in span(v):
                ax.add_patch(Circle((v['x'], v['y']), v['size'] / 2, fc=c(v['net']), ec='k', lw=1.2))
        for k in KO:
            if L in k['layers'] or (L == 'Top Layer' and k['board_keepout']):
                b = k['box']
                ax.add_patch(Rectangle((b[0], b[1]), b[2] - b[0], b[3] - b[1], fc='none', ec='b', lw=0.6, hatch='///'))
    handles = [plt.Line2D([0], [0], color=col[n], lw=3) for n in nets]
    fig.legend(handles, nets, loc='lower center', ncol=len(nets), fontsize=8)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(a.out, dpi=130)


if __name__ == '__main__':
    main()
