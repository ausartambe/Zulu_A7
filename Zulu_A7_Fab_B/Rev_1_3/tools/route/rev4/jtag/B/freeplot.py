import json, sys, numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
G = 0.025
d = np.load(sys.argv[1])
M = json.load(open(sys.argv[2]))
win = d['win']
x0, x1, y0, y1 = win[2] * G, win[3] * G, win[0] * G, win[1] * G
need = 0.0381 + 0.02
for l in ('Top Layer', 'L3-SIG', 'L4-SIG', 'Bottom Layer'):
    f = d[l] >= need
    fig, ax = plt.subplots(figsize=(18, 18 * (y1 - y0) / (x1 - x0)))
    ax.imshow(f, origin='lower', extent=(x0, x1, y0, y1), cmap='gray', interpolation='nearest')
    for p in M['pads']:
        if p['net'] in ('TCK', 'TMS', 'TDI', 'TDO') and x0 <= p['x'] <= x1:
            ax.text(p['x'], p['y'], '%s-%s %s' % (p['ref'], p['pad'], p['net']), color='red', fontsize=7)
    for t in M['tracks']:
        if t['net'] in ('TCK', 'TMS', 'TDI', 'TDO') and min(t['x1'], t['x2']) < x1:
            ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color={'TCK': 'r', 'TMS': 'g', 'TDI': 'b', 'TDO': 'm'}[t['net']],
                    lw=1.2 if t['layer'] == l else 0.4, alpha=1 if t['layer'] == l else 0.5)
    ax.set_xlim(x0, x1); ax.set_ylim(y0, y1)
    ax.set_xticks(np.arange(int(x0), int(x1) + 1, 1)); ax.set_yticks(np.arange(int(y0), int(y1) + 1, 1))
    ax.tick_params(labelsize=7); ax.grid(alpha=0.5, color='cyan', lw=0.3)
    ax.set_title(l)
    plt.tight_layout(); plt.savefig(sys.argv[3] + '_' + l.split()[0] + '.png', dpi=80); plt.close()
