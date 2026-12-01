"""Zone pictures for the north series-R work (read-only).  python draw.py <model.json> <out_prefix> [plan.json] [x0 x1 y0 y1]"""
import json
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon

STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
M = json.load(open(sys.argv[1]))
pre = sys.argv[2]
args = sys.argv[3:]
if args and args[0].endswith('.json'):
    P = json.load(open(args.pop(0)))
    def k(t):
        return (t['net'], t['layer'], frozenset({(round(t['x1'], 3), round(t['y1'], 3)), (round(t['x2'], 3), round(t['y2'], 3))}))
    rm = {k(t) for t in P.get('remove', [])}
    M['tracks'] = [t for t in M['tracks'] if k(t) not in rm] + [dict(t, new=1) for t in P.get('tracks', [])]
    rv = {(v['net'], round(v['x'], 3), round(v['y'], 3)) for v in P.get('remove_vias', [])}
    M['vias'] = [v for v in M['vias'] if (v['net'], round(v['x'], 3), round(v['y'], 3)) not in rv]
    for v in P.get('vias', []):
        sp = v.get('span') or STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]
        M['vias'].append(dict(v, span=sp, new=1))
X0, X1, Y0, Y1 = [float(a) for a in args] if len(args) == 4 else (28.8, 39.8, 12.6, 18.2)
DQ = {'D%d' % i for i in range(16)} | {'SDRAM-D%d' % i for i in range(16)}
cols = {}
pal = ['#e6194b', '#3cb44b', '#4363d8', '#f58231', '#911eb4', '#42d4f4', '#f032e6', '#9a6324']
for i in range(8):
    cols['D%d' % i] = pal[i]
    cols['SDRAM-D%d' % i] = pal[i]


def colr(net):
    return cols.get(net, '#999999')


for L in ['Top Layer', 'L3-SIG', 'L4-SIG', 'Bottom Layer']:
    fig, ax = plt.subplots(figsize=(22, 12))
    for p in M['pads']:
        on = (p['layers'] or STACK) if not p['drill'] else STACK
        if L not in on or not (X0 - 1 < p['x'] < X1 + 1 and Y0 - 1 < p['y'] < Y1 + 1):
            continue
        c = colr(p['net'])
        if p['shape'] == 'circle':
            ax.add_patch(Circle((p['x'], p['y']), p['w'] / 2, fc=c, ec='k', alpha=0.6, lw=0.5))
        else:
            ax.add_patch(Rectangle((p['x'] - p['w'] / 2, p['y'] - p['h'] / 2), p['w'], p['h'], fc=c, ec='k', alpha=0.6, lw=0.5))
        ax.text(p['x'], p['y'], '%s-%s\n%s' % (p['ref'], p['pad'], p['net'][:10]), fontsize=5, ha='center', va='center')
    for t in M['tracks']:
        if t['layer'] != L:
            continue
        if not (X0 - 1 < min(t['x1'], t['x2']) < X1 + 1 or X0 - 1 < max(t['x1'], t['x2']) < X1 + 1):
            continue
        if not (Y0 - 1 < min(t['y1'], t['y2']) < Y1 + 1 or Y0 - 1 < max(t['y1'], t['y2']) < Y1 + 1):
            continue
        lw = t['w'] * 72 * 12 / (Y1 - Y0) / 25.4 * 25.4 / 1.0 * 0.95
        ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color=colr(t['net']), lw=lw, solid_capstyle='round',
                alpha=0.9 if t.get('new') else 0.55)
        if t['net'] in DQ or t['net'] not in ('GND', 'VCC3V3'):
            ax.text((t['x1'] + t['x2']) / 2, (t['y1'] + t['y2']) / 2, t['net'][:9], fontsize=4, color='k')
    for v in M['vias']:
        if L not in v['span'] or not (X0 - 1 < v['x'] < X1 + 1 and Y0 - 1 < v['y'] < Y1 + 1):
            continue
        thru = v['span'][0] == 'Top Layer' and v['span'][-1] == 'Bottom Layer'
        ax.add_patch(Circle((v['x'], v['y']), v['size'] / 2, fc=colr(v['net']), ec='r' if thru else 'k', lw=1.2 if thru else 0.4, alpha=0.8))
        ax.text(v['x'], v['y'] + 0.17, '%s %s' % (v['net'][:8], v['span'][0][:2] + v['span'][-1][:2]), fontsize=4, ha='center')
    ax.add_patch(Rectangle((31.0, 7.43), 8.0, 8.0, fill=False, ec='b', ls='--', lw=1))
    ax.add_patch(Rectangle((19.4, 6.43), 10.0, 10.0, fill=False, ec='b', ls='--', lw=1))
    ax.set_xlim(X0, X1)
    ax.set_ylim(Y0, Y1)
    ax.set_aspect('equal')
    ax.grid(True, lw=0.2)
    import numpy as np
    ax.set_xticks(np.arange(round(X0 * 2) / 2, X1, 0.5))
    ax.set_yticks(np.arange(round(Y0 * 2) / 2, Y1, 0.25))
    ax.tick_params(labelsize=6)
    ax.set_title(L)
    fig.savefig('%s_%s.png' % (pre, L.split()[0].split('-')[0]), dpi=110, bbox_inches='tight')
    plt.close(fig)
