"""render a window: highlighted nets coloured + labelled, the rest grey. python rend.py model out.png --win x0,x1,y0,y1 --hl n1,n2 --layers L,L [--plan plan.json]"""
import argparse, json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
PAL = ['#e6194b','#3cb44b','#4363d8','#f58231','#911eb4','#42d4f4','#f032e6','#9A6324','#800000','#808000','#000075','#bfef45','#469990','#dcbeff','#aaffc3','#ffd8b1','#fabed4','#a9a9a9']
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('model'); ap.add_argument('out')
    ap.add_argument('--plan', default=''); ap.add_argument('--win', default='28.5,37,13,18')
    ap.add_argument('--hl', default=''); ap.add_argument('--layers', default='Top Layer,L3-SIG,L4-SIG,Bottom Layer')
    ap.add_argument('--scale', type=float, default=1.6); ap.add_argument('--fixedonly', action='store_true')
    a = ap.parse_args()
    M = json.load(open(a.model))
    x0, x1, y0, y1 = [float(v) for v in a.win.split(',')]
    hl = [n for n in a.hl.split(',') if n]
    col = {n: PAL[i % len(PAL)] for i, n in enumerate(hl)}
    if a.plan:
        P = json.load(open(a.plan))
        key = lambda t: (t['net'], t['layer'], frozenset([(round(t['x1'], 3), round(t['y1'], 3)), (round(t['x2'], 3), round(t['y2'], 3))]))
        rm = {key(t) for t in P.get('remove', [])}
        M['tracks'] = [t for t in M['tracks'] if key(t) not in rm] + P['tracks']
        rmv = {(v['net'], round(v['x'], 3), round(v['y'], 3)) for v in P.get('remove_vias', [])}
        M['vias'] = [v for v in M['vias'] if (v['net'], round(v['x'], 3), round(v['y'], 3)) not in rmv] + \
            [dict(v, span=STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]) for v in P['vias']]
    layers = a.layers.split(',')
    n = len(layers)
    W = (x1 - x0) * a.scale; H = (y1 - y0) * a.scale
    fig, axs = plt.subplots(n, 1, figsize=(W, H * n + 0.4 * n))
    if n == 1: axs = [axs]
    for ax, L in zip(axs, layers):
        ax.set_title(L, fontsize=9); ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect('equal')
        import numpy as np
        ax.set_xticks(np.arange(round(x0*10)/10, x1, 0.1), minor=True); ax.set_yticks(np.arange(round(y0*10)/10, y1, 0.1), minor=True)
        ax.set_xticks(np.arange(round(x0*2)/2, x1, 0.5)); ax.set_yticks(np.arange(round(y0*2)/2, y1, 0.5))
        ax.grid(True, which='minor', lw=0.15, color='#ccc'); ax.grid(True, which='major', lw=0.4, color='#999')
        ax.tick_params(labelsize=6)
        ppm = 72 * a.scale
        def c(net):
            return col.get(net, '#bbbbbb' if net not in ('GND', 'VCC3V3') else ('#88cc88' if net == 'GND' else '#8888ee'))
        for p in M['pads']:
            ls = p['layers'] or (STACK if p['drill'] else [])
            if L not in ls or not (x0 - 1 < p['x'] < x1 + 1 and y0 - 1 < p['y'] < y1 + 1): continue
            if p['shape'] == 'circle' or p['ref'] in ('U1', 'U3'):
                ax.add_patch(Circle((p['x'], p['y']), min(p['w'], p['h']) / 2, fc=c(p['net']), alpha=0.6, ec='k', lw=0.3))
            else:
                ax.add_patch(Rectangle((p['x'] - p['w'] / 2, p['y'] - p['h'] / 2), p['w'], p['h'], fc=c(p['net']), alpha=0.6, ec='k', lw=0.3))
            ax.text(p['x'], p['y'], '%s-%s\n%s' % (p['ref'], p['pad'], p['net']), fontsize=3.5, ha='center', va='center')
        for t in M['tracks']:
            if t['layer'] != L: continue
            if not (min(t['x1'], t['x2']) < x1 and max(t['x1'], t['x2']) > x0 and min(t['y1'], t['y2']) < y1 and max(t['y1'], t['y2']) > y0): continue
            ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color=c(t['net']), lw=t['w'] * ppm, solid_capstyle='round', alpha=0.85)
        for v in M['vias']:
            if L not in v['span'] or not (x0 < v['x'] < x1 and y0 < v['y'] < y1): continue
            ax.add_patch(Circle((v['x'], v['y']), v['size'] / 2, fc=c(v['net']), ec='k', lw=0.4, alpha=0.85))
            ax.add_patch(Circle((v['x'], v['y']), v['hole'] / 2, fc='white', ec='none'))
        seen = set()
        for t in M['tracks']:
            if t['layer'] == L and (t['net'] in col or not hl) and x0 < (t['x1']+t['x2'])/2 < x1 and y0 < (t['y1']+t['y2'])/2 < y1:
                k = (t['net'], round(t['x1'] * 2), round(t['y1'] * 3))
                if k in seen: continue
                seen.add(k)
                ax.text((t['x1'] + t['x2']) / 2, (t['y1'] + t['y2']) / 2, t['net'], fontsize=4.5, color='k')
        for v in M['vias']:
            if L in v['span'] and v['net'] not in ('GND','VCC3V3') and x0 < v['x'] < x1 and y0 < v['y'] < y1:
                ax.text(v['x'], v['y'] + 0.12, v['net'], fontsize=3.5, color='b', ha='center')
    plt.tight_layout(); plt.savefig(a.out, dpi=130)
main()
