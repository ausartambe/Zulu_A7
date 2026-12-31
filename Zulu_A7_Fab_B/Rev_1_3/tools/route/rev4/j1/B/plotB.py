"""plot the east end of a model (optionally with the B rip set removed and extra routes drawn) per layer, big.
python -B plotB.py <model.json> <out.png> [--rip] [--routes routes.json] [--x0 57] [--hide R26,R29]"""
import json, sys, argparse
sys.dont_write_bytecode = True
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
import blib as B
ap = argparse.ArgumentParser()
ap.add_argument('model'); ap.add_argument('out'); ap.add_argument('--rip', action='store_true')
ap.add_argument('--routes'); ap.add_argument('--x0', type=float, default=57.0); ap.add_argument('--hide', default='')
ap.add_argument('--layers', default='')
a = ap.parse_args()
M = B.load(a.model)
M['pads'] = [p for p in M['pads'] if p['ref'] != 'KO']
if a.rip and not a.routes:
    rt, rv = B.rip_set(M)
    M = B.without(M, rt, rv)
R = json.load(open(a.routes)) if a.routes else {'tracks': [], 'vias': []}
if a.routes:
    ids_t = set((t['net'], t['layer'], t['x1'], t['y1'], t['x2'], t['y2']) for t in R['rip_t'])
    ids_v = set((v['net'], v['x'], v['y'], tuple(B.span(v))) for v in R['rip_v'])
    M['tracks'] = [t for t in M['tracks'] if (t['net'], t['layer'], t['x1'], t['y1'], t['x2'], t['y2']) not in ids_t]
    M['vias'] = [v for v in M['vias'] if (v['net'], v['x'], v['y'], tuple(B.span(v))) not in ids_v]
    R = {'tracks': R['tracks'] + R['manual']['tracks'], 'vias': R['vias'] + R['manual']['vias']}
hide = set(a.hide.split(',')) if a.hide else set()
x0, x1 = a.x0, 68.9
layers = a.layers.split(',') if a.layers else B.STACK
fig, axs = plt.subplots(1, len(layers), figsize=(11 * len(layers), 22))
if len(layers) == 1:
    axs = [axs]
for ax, layer in zip(axs, layers):
    ax.set_title(layer); ax.set_xlim(x0, x1); ax.set_ylim(-0.2, 25.6); ax.set_aspect('equal')
    ax.axvline(M['board']['w'], color='r', ls='--'); ax.axhline(0, color='k'); ax.axhline(25.4, color='k')
    for p in M['pads']:
        ls = p['layers'] or (B.STACK if p['drill'] else [])
        if layer not in ls or p['x'] < x0 - 1 or p['ref'] in hide: continue
        c = 'tab:orange' if p['drill'] else ('tab:blue' if layer == 'Top Layer' else 'tab:green')
        ax.add_patch(Rectangle((p['x'] - p['w'] / 2, p['y'] - p['h'] / 2), p['w'], p['h'], color=c, alpha=0.5))
        ax.text(p['x'], p['y'], '%s-%s\n%s' % (p['ref'], p['pad'], p['net']), fontsize=4, ha='center', va='center')
    for src, col in ((M, 'tab:purple'), (R, 'tab:red')):
        for t in src['tracks']:
            if t['layer'] != layer or max(t['x1'], t['x2']) < x0 - 1: continue
            ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], lw=max(0.6, t['w'] * 30), color=col, alpha=0.6, solid_capstyle='round')
            if abs(t['x1'] - t['x2']) + abs(t['y1'] - t['y2']) > 0.6:
                ax.text((t['x1'] + t['x2']) / 2, (t['y1'] + t['y2']) / 2, t['net'], fontsize=4.5, color=col)
        for v in src['vias']:
            sp = B.span(v)
            if layer not in sp or v['x'] < x0 - 1: continue
            colv = 'red' if sp == B.STACK else ('black' if col == 'tab:purple' else 'magenta')
            ax.add_patch(Circle((v['x'], v['y']), v['size'] / 2, fill=False, color=colv, lw=0.8))
            ax.text(v['x'], v['y'] + 0.2, v['net'], fontsize=4, color=colv)
    ax.set_xticks([x for x in range(int(x0), 69)]); ax.set_yticks(range(0, 26))
    ax.grid(True, lw=0.2)
plt.tight_layout(); plt.savefig(a.out, dpi=75)
print('wrote', a.out)
