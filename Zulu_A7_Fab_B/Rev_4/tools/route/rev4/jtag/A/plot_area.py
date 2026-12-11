"""plot copper of a route model per layer in a window (analysis helper).  python -B plot_area.py model.json x0,y0,x1,y1 out.png [plan.json] [hl_nets]"""
import json, sys, math
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon
M = json.load(open(sys.argv[1]))
x0, y0, x1, y1 = [float(v) for v in sys.argv[2].split(',')]
out = sys.argv[3]
P = json.load(open(sys.argv[4])) if len(sys.argv) > 4 and sys.argv[4] != '-' else None
HL = set(sys.argv[5].split(',')) if len(sys.argv) > 5 else set()
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
LAY = ['Top Layer', 'L3-SIG', 'L4-SIG', 'Bottom Layer']
def tk(t): return (t['net'], t['layer'], round(t['w'], 4), tuple(sorted([(round(t['x1'], 3), round(t['y1'], 3)), (round(t['x2'], 3), round(t['y2'], 3))])))
def vk(v): return (v['net'], round(v['x'], 3), round(v['y'], 3), v['span'][0] if 'span' in v else v['from'], v['span'][-1] if 'span' in v else v['to'])
tracks = list(M['tracks']); vias = [dict(v) for v in M['vias']]
newt, newv = [], []
if P:
    rt = {tk(t) for t in P['remove']}; rv = {vk(v) for v in P['remove_vias']}
    tracks = [t for t in tracks if tk(t) not in rt]; vias = [v for v in vias if vk(v) not in rv]
    newt = P['tracks']; newv = [dict(v, span=STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]) for v in P['vias']]
nets = sorted({o['net'] for o in M['pads'] + tracks + vias + newt})
cm = plt.get_cmap('tab20')
col = {n: cm(i % 20) for i, n in enumerate(nets)}
fig, axs = plt.subplots(2, 2, figsize=(22, 22 * (y1 - y0) / (x1 - x0) + 1))
for ax, l in zip(axs.flat, LAY):
    ax.set_title(l); ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect('equal'); ax.grid(True, lw=0.2)
    for p in M['pads']:
        if not (p['drill'] or l in p['layers']): continue
        if not (x0 - 2 < p['x'] < x1 + 2 and y0 - 2 < p['y'] < y1 + 2): continue
        c = 'red' if p['net'] in HL else col.get(p['net'], 'grey')
        if p.get('ref') == 'KO':
            ax.add_patch(Rectangle((p['x'] - p['w'] / 2, p['y'] - p['h'] / 2), p['w'], p['h'], fc='none', ec='k', hatch='//', lw=0.5)); continue
        ax.add_patch(Rectangle((p['x'] - p['w'] / 2, p['y'] - p['h'] / 2), p['w'], p['h'], fc=c, alpha=0.45, ec='k', lw=0.3))
        ax.text(p['x'], p['y'], '%s-%s\n%s' % (p['ref'], p['pad'], p['net']), fontsize=5, ha='center', va='center')
    for t, new in [(t, False) for t in tracks] + [(t, True) for t in newt]:
        if t['layer'] != l: continue
        if not (min(t['x1'], t['x2']) < x1 + 1 and max(t['x1'], t['x2']) > x0 - 1 and min(t['y1'], t['y2']) < y1 + 1 and max(t['y1'], t['y2']) > y0 - 1): continue
        c = 'red' if t['net'] in HL else col.get(t['net'], 'grey')
        lw = max(t['w'] * 72 * 22 / (x1 - x0) / 25.4 * 25.4 * 0.9, 0.5)
        ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color=c, lw=lw, solid_capstyle='round', alpha=0.9 if new else 0.6, ls='-' if not new else '-')
        if new: ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color='k', lw=0.4, ls=':')
        if (abs(t['x2']-t['x1'])+abs(t['y2']-t['y1'])) > 0.8:
            ax.text((t['x1'] + t['x2']) / 2, (t['y1'] + t['y2']) / 2, t['net'], fontsize=4.5, color='k')
    for v, new in [(v, False) for v in vias] + [(v, True) for v in newv]:
        if l not in v['span'] and not (l in ('L3-SIG','L4-SIG') and False): continue
        if not (x0 - 1 < v['x'] < x1 + 1 and y0 - 1 < v['y'] < y1 + 1): continue
        c = 'red' if v['net'] in HL else col.get(v['net'], 'grey')
        thr = v['span'][0] == 'Top Layer' and v['span'][-1] == 'Bottom Layer'
        ax.add_patch(Circle((v['x'], v['y']), v['size'] / 2, fc=c, ec='k' if not thr else 'm', lw=0.3 if not thr else 1.0, alpha=0.8))
        if new: ax.add_patch(Circle((v['x'], v['y']), v['size'] / 2 + 0.05, fc='none', ec='k', lw=0.6, ls=':'))
    # vias not on this layer but through holes: show as small x
plt.tight_layout(); plt.savefig(out, dpi=110)
print('wrote', out)
