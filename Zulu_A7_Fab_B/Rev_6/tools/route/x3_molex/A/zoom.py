"""Net-labelled zoom of one layer:  python -B zoom.py MODEL.json LAYER X0 Y0 X1 Y1 OUT.png   (layer T, L2, L3, L4, L5, B)
Every net has its own colour; vias carry the layers they span; the Molex no-copper areas are hatched on Top."""
import json, os, sys, hashlib, colorsys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/')
sys.path[:0] = [os.path.dirname(HERE), os.path.dirname(HERE) + '/lib']
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle
import geo as G

L = dict(T='Top Layer', L2='L2-GND', L3='L3-SIG', L4='L4-SIG', L5='L5-VCC3V3', B='Bottom Layer')
FIX = {'GND': '#7fbf7f', 'VU': '#ff9d5c', 'USB5V0': '#f06fa8', 'VBATT': '#c9a36a', 'VCC3V3': '#e8d060'}


def col(n):
    if n in FIX:
        return FIX[n]
    h = int(hashlib.md5(n.encode()).hexdigest()[:8], 16)
    return colorsys.hls_to_rgb((h % 360) / 360.0, 0.72, 0.65)


def main():
    m, lay, x0, y0, x1, y1, out = sys.argv[1], L[sys.argv[2]], *map(float, sys.argv[3:7]), sys.argv[7]
    M = json.load(open(m))
    s = 14.0 / max(x1 - x0, y1 - y0)
    fig = plt.figure(figsize=((x1 - x0) * s + 0.8, (y1 - y0) * s + 0.6), dpi=100)
    W, H = fig.get_size_inches()
    ax = fig.add_axes([0.5 / W, 0.3 / H, (x1 - x0) * s / W, (y1 - y0) * s / H])
    ppm = s * 72
    vis = lambda k, o: (lambda b: b[2] > x0 and b[0] < x1 and b[3] > y0 and b[1] < y1)(G.bbox(k, o))
    inside = lambda x, y: x0 < x < x1 and y0 < y < y1
    short = lambda n: n.replace('PWR_', '').replace('CHAN-', 'C-')
    for p in M['pads']:
        if lay in G.pad_layers(p) and vis('p', p):
            b = G.pbox(p)
            a = Circle((p['x'], p['y']), p['w'] / 2, fc=col(p['net'] or '-'), ec='k', lw=0.8, zorder=2) if G.C.pad_round(p) else \
                Rectangle((b[0], b[1]), p['w'], p['h'], fc=col(p['net'] or '-'), ec='k', lw=0.8, zorder=2)
            ax.add_patch(a)
            if inside(p['x'], p['y']):
                ax.text(p['x'], p['y'], '%s-%s\n%s' % (p['ref'], p['pad'], short(p['net'])), ha='center', va='center', fontsize=6, zorder=9)
    for t in M['tracks']:
        if t['layer'] == lay and vis('t', t):
            ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color=col(t['net']), lw=t['w'] * ppm, solid_capstyle='round', zorder=3, alpha=0.85)
            ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color='k', lw=0.3, zorder=4, alpha=0.6)
            mx, my = (t['x1'] + t['x2']) / 2, (t['y1'] + t['y2']) / 2
            if G.tlen(t) > 0.8 and inside(mx, my):
                ax.text(mx, my, short(t['net']), fontsize=6, color='#00008b', zorder=10)
    ix = {n: str(i + 1) for i, n in enumerate(G.STACK)}
    for v in M['vias']:
        if vis('v', v):
            on = lay in v['span']
            ax.add_patch(Circle((v['x'], v['y']), v['size'] / 2, fc=col(v['net']) if on else 'none', ec='k' if on else '#999999', lw=0.7 if on else 0.4,
                                ls='-' if on else ':', zorder=5))
            if inside(v['x'], v['y']) and on:
                ax.text(v['x'], v['y'], short(v['net']) + '\n' + ix[v['span'][0]] + ix[v['span'][-1]], ha='center', va='center', fontsize=5.5, zorder=11)
    ko = os.path.dirname(os.path.abspath(m)) + '/keepouts.json'
    if os.path.exists(ko):
        K = json.load(open(ko))
        for b in K['areas']:
            ax.add_patch(Rectangle((b[0], b[1]), b[2] - b[0], b[3] - b[1], fill=False, hatch='///' if lay == 'Top Layer' else None, ec='#e0a030', lw=0.5, zorder=1))
    ax.set_xlim(x0, x1); ax.set_ylim(y0, y1)
    n = int(round((x1 - x0) * 2)), int(round((y1 - y0) * 2))
    ax.set_xticks([x0 + i * 0.5 for i in range(n[0] + 1)]); ax.set_yticks([y0 + i * 0.5 for i in range(n[1] + 1)])
    ax.tick_params(labelsize=6); ax.grid(alpha=0.25, lw=0.4)
    ax.set_title('%s  %s' % (lay, os.path.basename(os.path.dirname(os.path.abspath(m)))), fontsize=8)
    fig.savefig(out); plt.close(fig)


main()
