"""Render one layer of a model (+ optional plan) in a window with per-net colours and labels.
    python view.py <model.json> <layer> <out.png> [--plan plan.json] [--win x0,x1,y0,y1] [--hl N1,N2] [--silk silk.json]
"""
import argparse
import json

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Circle, Rectangle  # noqa: E402

STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
PAL = ['red', 'blue', 'darkorange', 'purple', 'brown', 'deeppink', 'teal', 'olive', 'navy', 'crimson', 'darkgreen',
       'goldenrod', 'slateblue', 'chocolate', 'darkcyan', 'magenta', 'black', 'indigo', 'firebrick', 'seagreen']


def apply_plan(M, P):
    rm = {}
    for t in P.get('remove', []):
        k = (t['net'], t['layer'], round(t['x1'], 4), round(t['y1'], 4), round(t['x2'], 4), round(t['y2'], 4))
        rm[k] = rm.get(k, 0) + 1
    out = []
    for t in M['tracks']:
        k = (t['net'], t['layer'], round(t['x1'], 4), round(t['y1'], 4), round(t['x2'], 4), round(t['y2'], 4))
        if rm.get(k, 0):
            rm[k] -= 1
            continue
        out.append(t)
    M['tracks'] = out + [dict(t, new=1) for t in P.get('tracks', [])]
    rmv = {}
    for v in P.get('remove_vias', []):
        sp = v.get('span') or STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]
        k = (v['net'], round(v['x'], 4), round(v['y'], 4), sp[0], sp[-1])
        rmv[k] = rmv.get(k, 0) + 1
    vo = []
    for v in M['vias']:
        k = (v['net'], round(v['x'], 4), round(v['y'], 4), v['span'][0], v['span'][-1])
        if rmv.get(k, 0):
            rmv[k] -= 1
            continue
        vo.append(v)
    M['vias'] = vo + [dict(v, span=STACK[STACK.index(v['from']):STACK.index(v['to']) + 1], new=1) for v in P.get('vias', [])]
    return M


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('model')
    ap.add_argument('layer')
    ap.add_argument('out')
    ap.add_argument('--plan', default='')
    ap.add_argument('--win', default='26.5,39.5,12.0,18.0')
    ap.add_argument('--hl', default='D0,D1,D2,D3,D4,D5,D6,D7,A2,A3,BS1,LDQM,RAS#,WE#,SD-CMD,CHAN20,FLASH-D01,A0,A1')
    ap.add_argument('--silk', default='')
    ap.add_argument('--scale', type=float, default=1.6)
    a = ap.parse_args()
    M = json.load(open(a.model))
    if a.plan:
        M = apply_plan(M, json.load(open(a.plan)))
    x0, x1, y0, y1 = [float(v) for v in a.win.split(',')]
    hl = [n for n in a.hl.split(',') if n]
    col = {n: PAL[i % len(PAL)] for i, n in enumerate(hl)}
    for i in range(8):
        col.setdefault('SDRAM-D%d' % i, col.get('D%d' % i, 'red'))

    def c(net):
        if net in col:
            return col[net]
        if net == 'GND':
            return '#7fbf7f'
        if net == 'VCC3V3':
            return '#9fb8ff'
        return '#b0b0b0'
    fw = (x1 - x0) * a.scale
    fh = (y1 - y0) * a.scale
    fig, ax = plt.subplots(1, 1, figsize=(fw, fh))
    ppm = fw * 72 / (x1 - x0) * 0.95
    L = a.layer
    ax.set_title(L)
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    ax.set_aspect('equal')
    import numpy as np
    ax.set_xticks(np.arange(round(x0 * 5) / 5, x1, 0.2))
    ax.set_yticks(np.arange(round(y0 * 5) / 5, y1, 0.2))
    ax.tick_params(labelsize=5)
    plt.setp(ax.get_xticklabels(), rotation=90)
    ax.grid(True, lw=0.15)
    for p in M['pads']:
        ls = p['layers'] or (STACK if p['drill'] else [])
        if L not in ls or not (x0 - 1 < p['x'] < x1 + 1 and y0 - 1 < p['y'] < y1 + 1):
            continue
        if p['shape'] == 'circle':
            ax.add_patch(Circle((p['x'], p['y']), p['w'] / 2, fc=c(p['net']), alpha=0.45, ec='k', lw=0.3))
        else:
            ax.add_patch(Rectangle((p['x'] - p['w'] / 2, p['y'] - p['h'] / 2), p['w'], p['h'], fc=c(p['net']), alpha=0.45,
                                   ec='k', lw=0.3))
        ax.text(p['x'], p['y'], '%s-%s\n%s' % (p['ref'], p['pad'], p['net']), fontsize=3.5, ha='center', va='center')
    for t in M['tracks']:
        if t['layer'] != L:
            continue
        if not (min(t['x1'], t['x2']) < x1 and max(t['x1'], t['x2']) > x0 and min(t['y1'], t['y2']) < y1 and max(t['y1'], t['y2']) > y0):
            continue
        ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color=c(t['net']), lw=max(t['w'] * ppm, 0.5),
                alpha=1 if t.get('new') else 0.75, solid_capstyle='round', zorder=3)
        if t['net'] in col:
            ax.text((t['x1'] + t['x2']) / 2, (t['y1'] + t['y2']) / 2, t['net'], fontsize=3.5, color='k', zorder=5)
    for v in M['vias']:
        if L not in v['span'] or not (x0 < v['x'] < x1 and y0 < v['y'] < y1):
            continue
        ax.add_patch(Circle((v['x'], v['y']), v['size'] / 2, fc=c(v['net']), ec='cyan' if v.get('new') else 'k', lw=0.6,
                            alpha=0.8, zorder=4))
        ax.add_patch(Circle((v['x'], v['y']), v['hole'] / 2, fc='white', ec='none', zorder=4))
        if v['net'] in col or v['net'] not in ('GND', 'VCC3V3'):
            ax.text(v['x'], v['y'] + 0.17, v['net'], fontsize=3, ha='center', zorder=5)
    if a.silk and L == 'Top Layer':
        S = json.load(open(a.silk))
        items = S if isinstance(S, list) else S.get('tracks', [])
        for s in items:
            if 'x1' in s:
                ax.plot([s['x1'], s['x2']], [s['y1'], s['y2']], color='y', lw=1, zorder=6)
    plt.tight_layout()
    plt.savefig(a.out, dpi=160)


if __name__ == '__main__':
    main()
