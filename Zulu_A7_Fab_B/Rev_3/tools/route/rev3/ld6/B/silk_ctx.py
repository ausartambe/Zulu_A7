"""plot the Top silk context of a gate run (read-only): python -B silk_ctx.py <gate_dir> out.png x0 y0 x1 y1"""
import json, sys
sys.dont_write_bytecode = True
sys.path.insert(0, 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Zulu_A7_Fab_B/Rev_3/tools/route/rev3/ld6/harness')
import ld6lib as L
import silk_ld6 as SK
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
d, out = sys.argv[1], sys.argv[2]
x0, y0, x1, y1 = map(float, sys.argv[3:7])
Bc = json.load(open(L.CURRENT)); Res = json.load(open(d + '/result_model.json'))
cur, new = L.derive(Bc), L.derive(Res)
P0 = SK.SL.read_pcb(L.PCB); Pn = SK.patch_pcb(P0, cur, new)
G = json.load(open(d + '/geom_res.json'))
for p in G['pads']:
    p['cu'] = [p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2]
SK.set_mask(G, Pn)
SK.apply_moves(G, cur, new, None, None)
fig, ax = plt.subplots(figsize=(20, 10))
ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect('equal'); ax.grid(True, lw=0.3)
ax.set_xticks([x0 + 0.5 * i for i in range(int((x1 - x0) / 0.5) + 1)])
for p in G['pads']:
    if p['side'] != 'Top':
        continue
    m = p['mask']
    ax.add_patch(Rectangle((m[0], m[1]), m[2] - m[0], m[3] - m[1], fc='orange', alpha=0.5, ec='r', lw=0.5))
    ax.text(p['x'], p['y'], '%s-%s' % (p['ref'], p['pad']), fontsize=6, ha='center')
for r, bs in G['bodies'].get('Top', {}).items():
    for b in bs:
        ax.add_patch(Rectangle((b[0], b[1]), b[2] - b[0], b[3] - b[1], fc='none', ec='b', lw=1, ls='--'))
        ax.text(b[0], b[1], r, fontsize=7, color='b')
import rev3_silk as S
for t in S.shown_texts(G, {}):
    if t['layer'] != L.TOP:
        continue
    b = S.box_of(t)
    ax.add_patch(Rectangle((b[0], b[1]), b[2] - b[0], b[3] - b[1], fc='green', alpha=0.3, ec='g'))
    ax.text(b[0], b[1], t['text'], fontsize=8, color='g')
for a in G['arcs']:
    if a['layer'] == L.TOP:
        ax.add_patch(Circle((a['cx'], a['cy']), a['r'] + a.get('w', 0.2) / 2, fc='purple', alpha=0.5))
for s in G['tracks']:
    if s['layer'] == L.TOP:
        ax.plot([s['x1'], s['x2']], [s['y1'], s['y2']], 'm-', lw=1)
plt.savefig(out, dpi=100)
