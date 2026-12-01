"""Plot the board region per layer: python plot.py model.json out.png [x0 x1 y0 y1] [--plan plan.json] [--hl NET,NET]"""
import json, sys, os, math
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..')))
import body_check
args = sys.argv[1:]
plan = None; hl = set()
if '--plan' in args:
    i = args.index('--plan'); plan = json.load(open(args[i+1])); del args[i:i+2]
if '--hl' in args:
    i = args.index('--hl'); hl = set(args[i+1].split(',')); del args[i:i+2]
M = json.load(open(args[0])); out = args[1]
x0, x1, y0, y1 = [float(v) for v in args[2:6]] if len(args) >= 6 else (28.5, 39.5, 3.5, 11.5)
if plan:
    def k(t): return (t['net'], t['layer'], frozenset([(round(t['x1'],3),round(t['y1'],3)),(round(t['x2'],3),round(t['y2'],3))]))
    rm = {k(t) for t in plan.get('remove', [])}
    M['tracks'] = [t for t in M['tracks'] if k(t) not in rm] + [dict(t, new=1) for t in plan['tracks']]
    rv = {(v['net'], round(v['x'],3), round(v['y'],3)) for v in plan.get('remove_vias', [])}
    ST = ['Top Layer','L2-GND','L3-SIG','L4-SIG','L5-VCC3V3','Bottom Layer']
    M['vias'] = [v for v in M['vias'] if (v['net'], round(v['x'],3), round(v['y'],3)) not in rv] + \
        [dict(v, span=v.get('span') or ST[ST.index(v['from']):ST.index(v['to'])+1], new=1) for v in plan['vias']]
silk = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'silk.json')))
try:
    parts = body_check.build(M, json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'comps.json'))))
except Exception:
    parts = body_check.load(args[0])
LAY = ['Top Layer', 'L3-SIG', 'L4-SIG', 'Bottom Layer']
nets = sorted({t['net'] for t in M['tracks']} | {p['net'] for p in M['pads']})
cm = plt.get_cmap('tab20')
col = {n: cm(i % 20) for i, n in enumerate(nets)}
only = [l for l in LAY if l.split()[0] in os.environ.get('LAYERS', 'Top L3-SIG L4-SIG Bottom').split()]
for L in only:
    fig, ax = plt.subplots(1, 1, figsize=(20, 20 * (y1 - y0) / (x1 - x0) + 0.5))
    ax.set_title(L); ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect('equal'); ax.grid(True, lw=0.2)
    ax.set_xticks([x0 + 0.5 * i for i in range(int((x1 - x0) / 0.5) + 1)]); ax.tick_params(labelsize=6)
    side = 'Top' if L == 'Top Layer' else ('Bottom' if L == 'Bottom Layer' else None)
    for p in M['pads']:
        ls = p['layers'] or ['Top Layer', 'Bottom Layer']
        if L in ls or (p['drill'] and L in LAY):
            if not (x0 - 1 < p['x'] < x1 + 1 and y0 - 1 < p['y'] < y1 + 1): continue
            ax.add_patch(Rectangle((p['x'] - p['w'] / 2, p['y'] - p['h'] / 2), p['w'], p['h'], fc=col.get(p['net'], 'grey') if p['net'] else 'lightgrey', alpha=0.5, ec='k', lw=0.3))
            ax.text(p['x'], p['y'], '%s-%s\n%s' % (p['ref'], p['pad'], p['net']), fontsize=5, ha='center', va='center', clip_on=True)
    for t in M['tracks']:
        if t['layer'] != L: continue
        if not (x0 - 2 < t['x1'] < x1 + 2 and y0 - 2 < t['y1'] < y1 + 2): continue
        lw = t['w'] * 72 / 25.4 * 16 / (x1 - x0) * 1.3
        ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color=col[t['net']], lw=max(lw, 0.5), solid_capstyle='round', alpha=0.9 if t.get('new') else 0.7)
        if t.get('new'): ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color='k', lw=0.3, ls='--')
        if t['net'] in hl or t.get('new'):
            ax.text((t['x1'] + t['x2']) / 2, (t['y1'] + t['y2']) / 2, t['net'], fontsize=5, color='k', clip_on=True)
    for v in M['vias']:
        if L not in v['span'] and not (L == 'Top Layer' and 'Top Layer' in v['span']): continue
        if not (x0 - 1 < v['x'] < x1 + 1 and y0 - 1 < v['y'] < y1 + 1): continue
        thr = v['span'][0] == 'Top Layer' and v['span'][-1] == 'Bottom Layer'
        ax.add_patch(Circle((v['x'], v['y']), v['size'] / 2, fc=col.get(v['net'], 'grey'), ec='r' if thr else ('m' if v.get('new') else 'k'), lw=0.8 if thr or v.get('new') else 0.3))
        ax.text(v['x'], v['y'], v['net'] + ('\n' + v['span'][0][:2] + '-' + v['span'][-1][:2]), fontsize=4.5, ha='center', va='center', clip_on=True)
    if side:
        for ref, d in parts[side].items():
            for b in d['body']:
                if b[2] < x0 or b[0] > x1 or b[3] < y0 or b[1] > y1: continue
                ax.add_patch(Rectangle((b[0], b[1]), b[2] - b[0], b[3] - b[1], fill=False, ec='b', lw=0.6, ls=':'))
                ax.text(b[0], b[3], ref, fontsize=7, color='b', clip_on=True)
    if L == 'Top Layer':
        for s in silk:
            b = s['box']
            if s['kind'] == 'track':
                x1_, y1_, x2_, y2_, w = s['seg']; ax.plot([x1_, x2_], [y1_, y2_], color='orange', lw=1)
            else:
                ax.add_patch(Rectangle((b[0], b[1]), b[2] - b[0], b[3] - b[1], fill=False, ec='orange', lw=0.6))
    plt.tight_layout(); plt.savefig(out.replace('.png', '_' + L.split()[0] + '.png'), dpi=100); plt.close(fig)
print('wrote', out)
