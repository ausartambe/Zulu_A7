import json, sys, numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
G = 0.025
d = np.load(sys.argv[1])
rp = json.load(open(sys.argv[2]))
out = sys.argv[3]
win = d['win']
x0, x1, y0, y1 = win[2] * G, win[3] * G, win[0] * G, win[1] * G
col = {'TCK': 'red', 'TMS': 'lime', 'TDI': 'blue', 'TDO': 'magenta'}
fig, axs = plt.subplots(2, 2, figsize=(26, 26 * (y1 - y0) / (x1 - x0)))
for ax, l in zip(axs.flat, ('Top Layer', 'L3-SIG', 'L4-SIG', 'Bottom Layer')):
    ax.imshow(d[l] >= 0.0581, origin='lower', extent=(x0, x1, y0, y1), cmap='gray', interpolation='nearest', alpha=0.6)
    for t in rp['tracks']:
        on = t['layer'] == l
        ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color=col[t['net']], lw=2.2 if on else 0.6, ls='-' if on else ':')
    for v in rp['vias']:
        ax.plot(v['x'], v['y'], 'o', mfc='none', mec=col[v['net']], ms=7)
        ax.text(v['x'] + 0.1, v['y'] + 0.1, '%s-%s' % (v['from'][:2], v['to'][:2]), fontsize=6, color=col[v['net']])
    ax.set_title(l); ax.set_xlim(x0, x1); ax.set_ylim(y0, y1)
    ax.set_xticks(np.arange(int(x0), int(x1) + 1, 1)); ax.tick_params(labelsize=6); ax.grid(alpha=0.3, lw=0.3)
plt.tight_layout(); plt.savefig(out, dpi=60)
