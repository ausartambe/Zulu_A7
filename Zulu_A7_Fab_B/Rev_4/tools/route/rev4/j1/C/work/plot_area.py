"""plot copper of a model in a box, one panel per layer (planner C helper; read-only on the project)
python -B plot_area.py model.json x0,y0,x1,y1 out.png [plan.json]"""
import json, sys, math
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle, Polygon
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
M = json.load(open(sys.argv[1]))
x0, y0, x1, y1 = [float(v) for v in sys.argv[2].split(',')]
out = sys.argv[3]
P = json.load(open(sys.argv[4])) if len(sys.argv) > 4 and sys.argv[4] else None
def span(v):
    return v['span'] if 'span' in v else STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]
nets = sorted({p['net'] for p in M['pads']} | {t['net'] for t in M['tracks']} | {v['net'] for v in M['vias']})
cm = plt.get_cmap('tab20')
col = {n: cm(i % 20) for i, n in enumerate(nets)}
fixed = {'GND': (0.3, 0.3, 0.3, 1), 'VCC3V3': (0.9, 0.1, 0.1, 1), 'TCK': (0, 0.6, 0, 1), 'TMS': (0, 0, 0.9, 1),
         'TDI': (0.9, 0.5, 0, 1), 'TDO': (0.6, 0, 0.6, 1), '': (0.5, 0.5, 0.5, 0.5)}
col.update(fixed)
rem = set()
if P:
    for r in P.get('remove', []):
        rem.add(('t', r['net'], r['layer'], round(r['w'], 4), tuple(sorted(((round(r['x1'], 4), round(r['y1'], 4)), (round(r['x2'], 4), round(r['y2'], 4)))))))
    for r in P.get('remove_vias', []):
        rem.add(('v', r['net'], round(r['x'], 4), round(r['y'], 4), tuple(span(r))))
def seg(ax, t, c, a, ec):
    dx, dy = t['x2'] - t['x1'], t['y2'] - t['y1']
    n = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / n * t['w'] / 2, dx / n * t['w'] / 2
    ax.add_patch(Polygon([(t['x1'] + nx, t['y1'] + ny), (t['x2'] + nx, t['y2'] + ny), (t['x2'] - nx, t['y2'] - ny), (t['x1'] - nx, t['y1'] - ny)],
                         fc=c, alpha=a, ec=ec or 'none', lw=0.4))
    for x, y in ((t['x1'], t['y1']), (t['x2'], t['y2'])):
        ax.add_patch(Circle((x, y), t['w'] / 2, fc=c, alpha=a, ec='none'))
LAYS = sys.argv[5].split(',') if len(sys.argv) > 5 else STACK
LAYS = [l for l in STACK if any(l.startswith(q) for q in LAYS)]
FW = float(__import__("os").environ.get("FW", "16")); fig, axs = plt.subplots(len(LAYS), 1, figsize=(FW, FW * (y1 - y0) / (x1 - x0) * 1.05 * len(LAYS)))
import numpy as _np
axs = _np.atleast_1d(axs)
for ax, L in zip(axs.flat, LAYS):
    ax.set_title(L)
    ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect('equal'); ax.grid(True, lw=0.3)
    def inb(x, y):
        return x0 - 1 <= x <= x1 + 1 and y0 - 1 <= y <= y1 + 1
    for p in M['pads']:
        lay = p['layers'] if p['layers'] else (STACK if p['drill'] > 0 else [])
        if L not in lay or not inb(p['x'], p['y']):
            continue
        w, h = p['w'], p['h']
        if p.get('layer_wh', {}).get(L):
            w, h = p['layer_wh'][L]
        c = col.get(p['net'], 'k')
        if p['ref'] == 'KO':
            ax.add_patch(Rectangle((p['x'] - w / 2, p['y'] - h / 2), w, h, fc='none', ec='m', hatch='//', lw=0.5))
            continue
        if p['shape'] in ('circle', 'round') or (p['shape'] != 'rect' and abs(w - h) < 1e-6):
            ax.add_patch(Circle((p['x'], p['y']), min(w, h) / 2, fc=c, alpha=0.45, ec='k', lw=0.5))
        else:
            ax.add_patch(Rectangle((p['x'] - w / 2, p['y'] - h / 2), w, h, fc=c, alpha=0.45, ec='k', lw=0.5))
        if p['drill'] > 0:
            ax.add_patch(Circle((p['x'], p['y']), p['drill'] / 2, fc='w', ec='k', lw=0.3))
        ax.text(p['x'], p['y'], '%s-%s\n%s' % (p['ref'], p['pad'], p['net']), fontsize=5, ha='center', va='center')
    for t in M['tracks']:
        if t['layer'] != L or not (inb(t['x1'], t['y1']) or inb(t['x2'], t['y2'])):
            continue
        k = ('t', t['net'], t['layer'], round(t['w'], 4), tuple(sorted(((round(t['x1'], 4), round(t['y1'], 4)), (round(t['x2'], 4), round(t['y2'], 4))))))
        c = col.get(t['net'], 'k')
        seg(ax, t, c, 0.15 if k in rem else 0.7, 'k' if k in rem else None)
        mx, my = (t['x1'] + t['x2']) / 2, (t['y1'] + t['y2']) / 2
        if math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) > 0.8:
            ax.text(mx, my, t['net'], fontsize=4.5, color='k')
    for v in M['vias']:
        s = span(v)
        if L not in s or not inb(v['x'], v['y']):
            continue
        k = ('v', v['net'], round(v['x'], 4), round(v['y'], 4), tuple(s))
        c = col.get(v['net'], 'k')
        ax.add_patch(Circle((v['x'], v['y']), v['size'] / 2, fc=c, ec='k', lw=0.6 if len(s) < 6 else 1.5, alpha=0.2 if k in rem else 0.9,
                            ls=':' if k in rem else '-'))
        ax.text(v['x'], v['y'] + 0.2, '%s %s' % (v['net'], 'TH' if len(s) == 6 else s[0][:2] + s[-1][:2]), fontsize=4, ha='center')
    if P:
        for t in P.get('tracks', []):
            if t['layer'] == L:
                seg(ax, t, col.get(t['net'], 'k'), 0.9, 'y')
        for v in P.get('vias', []):
            if L in span(v):
                ax.add_patch(Circle((v['x'], v['y']), v['size'] / 2, fc=col.get(v['net'], 'k'), ec='y', lw=1.2))
    ax.plot([0, 68.58, 68.58, 0, 0], [0, 0, 25.4, 25.4, 0], 'k-', lw=1)
plt.tight_layout()
plt.savefig(out, dpi=110)
