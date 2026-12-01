"""Plot a region per layer: python plot2.py model.json comps.json silk.json out.png x0 x1 y0 y1 [--hl NETS] [--layers Top,L3-SIG]"""
import json, sys, os
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
sys.path.insert(0, 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Asar_feather/Rev_2/tools')
import body_check
a = sys.argv[1:]
hl = set(); lay = 'Top,L3-SIG,L4-SIG,Bottom'
if '--hl' in a:
    i = a.index('--hl'); hl = set(a[i+1].split(',')); del a[i:i+2]
if '--layers' in a:
    i = a.index('--layers'); lay = a[i+1]; del a[i:i+2]
M = json.load(open(a[0])); D = json.load(open(a[1])); silk = json.load(open(a[2])); out = a[3]
x0, x1, y0, y1 = map(float, a[4:8])
parts = body_check.build(M, D)
LAY = {'Top': 'Top Layer', 'L3-SIG': 'L3-SIG', 'L4-SIG': 'L4-SIG', 'Bottom': 'Bottom Layer'}
nets = sorted({t['net'] for t in M['tracks']} | {p['net'] for p in M['pads']})
cm = plt.get_cmap('tab20'); col = {n: cm(i % 20) for i, n in enumerate(nets)}
for key in lay.split(','):
    L = LAY[key]
    fig, ax = plt.subplots(1, 1, figsize=(22, 22 * (y1 - y0) / (x1 - x0) + 0.5))
    ax.set_title(L); ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect('equal'); ax.grid(True, lw=0.2)
    ax.set_xticks([x0 + 0.25 * i for i in range(int((x1 - x0) / 0.25) + 1)]); ax.set_yticks([y0 + 0.25 * i for i in range(int((y1 - y0) / 0.25) + 1)]); ax.tick_params(labelsize=5)
    for p in M['pads']:
        ls = p['layers'] or ['Top Layer', 'Bottom Layer']
        if L in ls or p['drill']:
            if not (x0 - 1 < p['x'] < x1 + 1 and y0 - 1 < p['y'] < y1 + 1): continue
            ax.add_patch(Rectangle((p['x'] - p['w'] / 2, p['y'] - p['h'] / 2), p['w'], p['h'], fc=col.get(p['net'], 'grey') if p['net'] else 'lightgrey', alpha=0.5, ec='k', lw=0.3))
            ax.text(p['x'], p['y'], '%s-%s\n%s' % (p['ref'], p['pad'], p['net']), fontsize=4.5, ha='center', va='center', clip_on=True)
    for t in M['tracks']:
        if t['layer'] != L: continue
        if max(t['x1'], t['x2']) < x0 - 1 or min(t['x1'], t['x2']) > x1 + 1 or max(t['y1'], t['y2']) < y0 - 1 or min(t['y1'], t['y2']) > y1 + 1: continue
        lw = t['w'] * 72 / 25.4 * 22 / (x1 - x0) * 1.0 * 100 / 72
        ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color=col[t['net']], lw=max(lw, 0.5), solid_capstyle='round', alpha=0.75)
        ax.text((t['x1'] + t['x2']) / 2, (t['y1'] + t['y2']) / 2, t['net'], fontsize=4, color='k', clip_on=True)
    for v in M['vias']:
        if L not in v['span']: continue
        if not (x0 - 1 < v['x'] < x1 + 1 and y0 - 1 < v['y'] < y1 + 1): continue
        thr = v['span'][0] == 'Top Layer' and v['span'][-1] == 'Bottom Layer'
        ax.add_patch(Circle((v['x'], v['y']), v['size'] / 2, fc=col.get(v['net'], 'grey'), ec='r' if thr else 'k', lw=0.8 if thr else 0.3, alpha=0.8))
        ax.text(v['x'], v['y'], v['net'] + '\n' + v['span'][0][:2] + '-' + v['span'][-1][:2], fontsize=4, ha='center', va='center', clip_on=True)
    side = 'Top' if L == 'Top Layer' else ('Bottom' if L == 'Bottom Layer' else None)
    if side:
        for ref, d in parts[side].items():
            for b in d['body']:
                if b[2] < x0 or b[0] > x1 or b[3] < y0 or b[1] > y1: continue
                ax.add_patch(Rectangle((b[0], b[1]), b[2] - b[0], b[3] - b[1], fill=False, ec='b', lw=0.6, ls=':'))
                ax.text(b[0], b[3], ref, fontsize=6, color='b', clip_on=True)
    if L == 'Top Layer':
        for s in silk:
            b = s['box']
            if s['kind'] == 'track':
                q = s['seg']; ax.plot([q[0], q[2]], [q[1], q[3]], color='orange', lw=1.2)
            else:
                ax.add_patch(Rectangle((b[0], b[1]), b[2] - b[0], b[3] - b[1], fill=False, ec='orange', lw=0.6))
    plt.tight_layout(); plt.savefig(out.replace('.png', '_' + key + '.png'), dpi=110); plt.close(fig)
print('wrote', out)
