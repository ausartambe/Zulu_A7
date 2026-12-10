"""render.py MODEL.json OUT.png x0 y0 x1 y1 [--layers Top,L3,...] [--hl NET1,NET2] [--plan PLAN.json] [--labels]
Draws a window of a route model (pads, tracks, vias) per layer for inspection. --plan overlays a plan's new copper
(thick outline) on the model. Read-only; writes only OUT.png."""
import json
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon
import math

STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
ALIAS = {'Top': 'Top Layer', 'L2': 'L2-GND', 'L3': 'L3-SIG', 'L4': 'L4-SIG', 'L5': 'L5-VCC3V3', 'Bot': 'Bottom Layer',
         'Bottom': 'Bottom Layer'}
COL = {'Top Layer': '#d62728', 'L2-GND': '#7f7f7f', 'L3-SIG': '#2ca02c', 'L4-SIG': '#9467bd', 'L5-VCC3V3': '#8c564b',
       'Bottom Layer': '#1f77b4'}


def span(v):
    if 'span' in v:
        return v['span']
    return STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]


def main():
    a = sys.argv[1:]
    model, out = a[0], a[1]
    x0, y0, x1, y1 = map(float, a[2:6])
    layers = ['Top Layer', 'L3-SIG', 'L4-SIG', 'Bottom Layer']
    hl = set()
    plan = None
    labels = False
    i = 6
    while i < len(a):
        if a[i] == '--layers':
            layers = [ALIAS.get(s, s) for s in a[i + 1].split(',')]
            i += 2
        elif a[i] == '--hl':
            hl = set(a[i + 1].split(','))
            i += 2
        elif a[i] == '--plan':
            plan = json.load(open(a[i + 1]))
            i += 2
        elif a[i] == '--labels':
            labels = True
            i += 1
        else:
            raise SystemExit('bad arg ' + a[i])
    M = json.load(open(model))
    n = len(layers)
    cols = min(n, 2)
    rows = (n + cols - 1) // cols
    sc = 9.0 / max(x1 - x0, y1 - y0)
    fig, axs = plt.subplots(rows, cols, figsize=(cols * (x1 - x0) * sc + 0.5, rows * (y1 - y0) * sc + 0.6), squeeze=False)

    def inwin(bx):
        return not (bx[2] < x0 or bx[0] > x1 or bx[3] < y0 or bx[1] > y1)

    newkeys = set()
    if plan:
        rk = {(t['net'], t['layer'], round(t['x1'], 3), round(t['y1'], 3), round(t['x2'], 3), round(t['y2'], 3))
              for t in plan.get('remove', [])}
        M['tracks'] = [t for t in M['tracks'] if (t['net'], t['layer'], round(t['x1'], 3), round(t['y1'], 3),
                                                   round(t['x2'], 3), round(t['y2'], 3)) not in rk]
        rv = {(v['net'], round(v['x'], 3), round(v['y'], 3)) for v in plan.get('remove_vias', [])}
        M['vias'] = [v for v in M['vias'] if (v['net'], round(v['x'], 3), round(v['y'], 3)) not in rv]
        for t in plan['tracks']:
            t = dict(t, _new=True)
            M['tracks'].append(t)
        for v in plan['vias']:
            M['vias'].append(dict(v, span=span(v), _new=True))
    for k, L in enumerate(layers):
        ax = axs[k // cols][k % cols]
        ax.set_xlim(x0, x1)
        ax.set_ylim(y0, y1)
        ax.set_aspect('equal')
        ax.set_title(L, fontsize=9)
        ax.tick_params(labelsize=6)
        ax.grid(True, lw=0.2)
        txt = set()
        for p in M['pads']:
            pl = p['layers'] or (STACK if p['drill'] > 0 else [])
            if L not in pl:
                continue
            bx = (p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2)
            if not inwin(bx):
                continue
            c = 'orange' if p['net'] in hl else ('#bbbbbb' if p['net'] else '#eeeeee')
            if p['shape'] == 'circle' or p['ref'] == 'U1':
                ax.add_patch(Circle((p['x'], p['y']), min(p['w'], p['h']) / 2, fc=c, ec='k', lw=0.3, alpha=0.8))
            else:
                ax.add_patch(Rectangle((bx[0], bx[1]), p['w'], p['h'], fc=c, ec='k', lw=0.3, alpha=0.8))
            if p['drill'] > 0:
                ax.add_patch(Circle((p['x'], p['y']), p['drill'] / 2, fc='white', ec='k', lw=0.3))
            if labels:
                ax.text(p['x'], p['y'], '%s-%s\n%s' % (p['ref'], p['pad'], p['net']), fontsize=3.5, ha='center',
                        va='center', clip_on=True)
        for t in M['tracks']:
            if t['layer'] != L:
                continue
            bx = (min(t['x1'], t['x2']), min(t['y1'], t['y2']), max(t['x1'], t['x2']), max(t['y1'], t['y2']))
            if not inwin(bx):
                continue
            c = 'orange' if t['net'] in hl else COL[L]
            lw = t['w'] * 72 * sc
            ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color=c, lw=lw, solid_capstyle='round', alpha=0.55)
            if t.get('_new'):
                ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color='k', lw=0.6, ls='--')
            if labels and (t['net'], L) not in txt:
                txt.add((t['net'], L))
                ax.text((t['x1'] + t['x2']) / 2, (t['y1'] + t['y2']) / 2, t['net'], fontsize=3.5, color='k', clip_on=True)
        for v in M['vias']:
            sp = v['span']
            if L not in sp:
                continue
            if not (x0 - 1 < v['x'] < x1 + 1 and y0 - 1 < v['y'] < y1 + 1):
                continue
            c = 'orange' if v['net'] in hl else ('#444444' if sp == STACK else '#00aaaa')
            ax.add_patch(Circle((v['x'], v['y']), v['size'] / 2, fc=c, ec='k' if not v.get('_new') else 'magenta',
                                lw=0.3 if not v.get('_new') else 1.0, alpha=0.7))
            if labels:
                ax.text(v['x'], v['y'] + v['size'] / 2, '%s %s-%s' % (v['net'], sp[0][:3], sp[-1][:3]), fontsize=3,
                        ha='center', clip_on=True)
    for k in range(n, rows * cols):
        axs[k // cols][k % cols].axis('off')
    plt.tight_layout()
    plt.savefig(out, dpi=170)


if __name__ == '__main__':
    main()
