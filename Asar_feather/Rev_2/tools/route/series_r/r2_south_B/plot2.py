"""Plot one layer of a model region with net labels.
python plot2.py model.json out.png LAYER x0 x1 y0 y1 [--plan plan.json] [--silk silk.json] [--hl N1,N2]"""
import json, sys, os, math
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, '..', '..', '..')))
import body_check
a = sys.argv[1:]
def opt(name, default=None):
    if name in a:
        i = a.index(name); v = a[i + 1]; del a[i:i + 2]; return v
    return default
planf = opt('--plan'); silkf = opt('--silk', os.path.join(HERE, 'silk.json')); hl = set((opt('--hl') or '').split(','))
compsf = opt('--comps', os.path.join(HERE, 'comps_base.json'))
M = json.load(open(a[0])); out = a[1]; L = a[2]; x0, x1, y0, y1 = map(float, a[3:7])
ST = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
if planf:
    sys.path.insert(0, HERE)
    from apply_plan import apply
    plan = json.load(open(planf))
    newt = {(t['net'], t['layer'], round(t['x1'], 3), round(t['y1'], 3), round(t['x2'], 3), round(t['y2'], 3)) for t in plan['tracks']}
    M = apply(M, plan)
    for t in M['tracks']:
        if (t['net'], t['layer'], round(t['x1'], 3), round(t['y1'], 3), round(t['x2'], 3), round(t['y2'], 3)) in newt: t['new'] = 1
nets = sorted({t['net'] for t in M['tracks']} | {p['net'] for p in M['pads']} | {v['net'] for v in M['vias']})
cm = plt.get_cmap('tab20'); col = {n: cm(i % 20) for i, n in enumerate(nets)}
fig, ax = plt.subplots(figsize=(22, 22 * (y1 - y0) / (x1 - x0) + 0.6))
ax.set_title(L); ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect('equal')
ax.set_xticks([round(x0 + 0.2 * i, 2) for i in range(int((x1 - x0) / 0.2) + 1)]); ax.set_yticks([round(y0 + 0.2 * i, 2) for i in range(int((y1 - y0) / 0.2) + 1)])
ax.tick_params(labelsize=5); ax.grid(True, lw=0.2)
scale = 22 * 72 / (x1 - x0)   # points per mm
for p in M['pads']:
    ls = p['layers'] or ST
    if not (L in ls or p['drill']): continue
    if not (x0 - 1 < p['x'] < x1 + 1 and y0 - 1 < p['y'] < y1 + 1): continue
    c = col.get(p['net'], 'lightgrey')
    if p['shape'] == 'circle':
        ax.add_patch(Circle((p['x'], p['y']), p['w'] / 2, fc=c, alpha=0.5, ec='k', lw=0.3))
    else:
        ax.add_patch(Rectangle((p['x'] - p['w'] / 2, p['y'] - p['h'] / 2), p['w'], p['h'], fc=c, alpha=0.5, ec='k', lw=0.3))
    ax.text(p['x'], p['y'], '%s-%s\n%s' % (p['ref'], p['pad'], p['net']), fontsize=4.5, ha='center', va='center', clip_on=True)
seen = set()
for t in M['tracks']:
    if t['layer'] != L: continue
    if not (min(t['x1'], t['x2']) < x1 + 1 and max(t['x1'], t['x2']) > x0 - 1 and min(t['y1'], t['y2']) < y1 + 1 and max(t['y1'], t['y2']) > y0 - 1): continue
    ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color=col[t['net']], lw=t['w'] * scale, solid_capstyle='round', alpha=0.75)
    if t.get('new'): ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color='k', lw=0.4, ls='--')
    mx, my = (t['x1'] + t['x2']) / 2, (t['y1'] + t['y2']) / 2
    key = (t['net'], round(mx / 0.8), round(my / 0.8))
    if key not in seen and x0 < mx < x1 and y0 < my < y1:
        seen.add(key); ax.text(mx, my, t['net'], fontsize=5, color='k', clip_on=True)
for v in M['vias']:
    if L not in v['span']: continue
    if not (x0 - 1 < v['x'] < x1 + 1 and y0 - 1 < v['y'] < y1 + 1): continue
    thr = v['span'][0] == 'Top Layer' and v['span'][-1] == 'Bottom Layer'
    ax.add_patch(Circle((v['x'], v['y']), v['size'] / 2, fc=col.get(v['net'], 'grey'), alpha=0.6, ec='r' if thr else 'k', lw=0.8 if thr else 0.3))
    ax.text(v['x'], v['y'], v['net'] + '\n' + v['span'][0][:2] + '-' + v['span'][-1][:2], fontsize=4, ha='center', va='center', clip_on=True)
side = 'Top' if L == 'Top Layer' else ('Bottom' if L == 'Bottom Layer' else None)
if side:
    try:
        parts = body_check.build(M, json.load(open(compsf)))
        for ref, d in parts[side].items():
            for b in d['body']:
                if b[2] < x0 or b[0] > x1 or b[3] < y0 or b[1] > y1: continue
                ax.add_patch(Rectangle((b[0], b[1]), b[2] - b[0], b[3] - b[1], fill=False, ec='b', lw=0.6, ls=':'))
                ax.text(b[0], b[3], ref, fontsize=6, color='b', clip_on=True)
    except Exception as e:
        print('bodies:', e)
if L == 'Top Layer' and os.path.exists(silkf):
    for s in json.load(open(silkf)):
        b = s['box']
        if s['kind'] == 'track':
            X1, Y1, X2, Y2, w = s['seg']; ax.plot([X1, X2], [Y1, Y2], color='orange', lw=w * scale, alpha=0.6)
        else:
            ax.add_patch(Rectangle((b[0], b[1]), b[2] - b[0], b[3] - b[1], fill=False, ec='orange', lw=0.8))
plt.tight_layout(); plt.savefig(out, dpi=110); plt.close(fig); print('wrote', out)
