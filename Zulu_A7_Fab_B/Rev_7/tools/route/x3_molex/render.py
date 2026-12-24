"""One PNG per copper layer of a judged plan:  python -B render.py PLANDIR [--window X0 Y0 X1 Y1]   (default -1 0 24 25.4)

Needs PLANDIR/model_placed.json (run harness.py first).  Writes PLANDIR/layer_{1_Top,2_L2,3_L3,4_L4,5_L5,6_Bottom}.png, seen from the
Top on every layer.  Kept copper grey, copper the plan takes away as a dashed red line, added copper in one colour per net, pads of
the layer dark grey, Molex no-copper areas hatched, X3 pads and housing outlined.  On L2 and L5 the modelled pour is shaded: white
inside the board is a void.
"""
import collections
import json
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/')
for _p in (HERE, HERE + '/lib'):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import matplotlib  # noqa: E402

matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.collections import LineCollection, PatchCollection  # noqa: E402
from matplotlib.colors import ListedColormap  # noqa: E402
from matplotlib.patches import Circle, Patch, Rectangle  # noqa: E402
import geo as G  # noqa: E402
import planes as PL  # noqa: E402

FILES = dict(zip(G.STACK, ('1_Top', '2_L2', '3_L3', '4_L4', '5_L5', '6_Bottom')))
NETCOL = {'VU': '#d95f02', 'USB5V0': '#c2185b', 'VBATT': '#8d5a00', 'GND': '#2e7d32', 'VCC3V3': '#b8860b', 'SD-CLK': '#0b3d91',
          'SD-CMD': '#1f9bcf', 'SD-DAT0': '#6a1b9a', 'SD-DAT1': '#00897b', 'SD-DAT2': '#5c6bc0', 'SD-DAT3': '#7cb342', 'TDI': '#4e342e',
          'TCK': '#e65100', 'LD4_A': '#ad1457'}
SPARE = ('#455a64', '#00838f', '#9e9d24', '#6d4c41', '#283593', '#558b2f')


def tracks(ax, objs, color, z, ppm, **kw):
    """tracks at their true width (points per mm known), round ends"""
    by = collections.defaultdict(list)
    for t in objs:
        by[t['w']].append([(t['x1'], t['y1']), (t['x2'], t['y2'])])
    for w, segs in by.items():
        ax.add_collection(LineCollection(segs, colors=color, linewidths=max(w * ppm, 0.5), capstyle='round', zorder=z, **kw))


def draw(d, layer, B, M, KO, win, pour):
    x0, y0, x1, y1 = win
    scale = 0.5                                                                # inch per mm
    fig = plt.figure(figsize=((x1 - x0) * scale + 2.6, (y1 - y0) * scale + 0.9), dpi=110)
    W, H = fig.get_size_inches()
    ax = fig.add_axes([0.45 / W, 0.4 / H, (x1 - x0) * scale / W, (y1 - y0) * scale / H])
    ppm = scale * 72
    seen = lambda k, o: (lambda b: b[2] > x0 and b[0] < x1 and b[3] > y0 and b[1] < y1)(G.bbox(k, o))
    if pour is not None:
        ax.imshow(pour, origin='lower', extent=(-PL.CELL / 2, (pour.shape[1] - 0.5) * PL.CELL, -PL.CELL / 2, (pour.shape[0] - 0.5) * PL.CELL),
                  cmap=ListedColormap(['#ffffff', '#e8eee4']), interpolation='nearest', zorder=0)
    bt, rt = collections.Counter(G.tk(t) for t in B['tracks']), collections.Counter(G.tk(t) for t in M['tracks'])
    bv, rv = {G.vk(v) for v in B['vias']}, {G.vk(v) for v in M['vias']}
    on = lambda objs, k: [o for o in objs if layer in G.layers_of(k, o) and seen(k, o)]
    T, V = on(M['tracks'], 't'), on(M['vias'], 'v')
    tracks(ax, [t for t in T if G.tk(t) in bt], '#b9bdc1', 2, ppm)
    ax.add_collection(PatchCollection([Circle((v['x'], v['y']), v['size'] / 2) for v in V if G.vk(v) in bv], facecolor='#9aa0a6',
                                      edgecolor='none', zorder=3))
    mine = lambda p: p['ref'] == 'X3'
    shape = lambda p: Circle((p['x'], p['y']), p['w'] / 2) if G.C.pad_round(p) else Rectangle((p['x'] - p['w'] / 2, p['y'] - p['h'] / 2), p['w'], p['h'])
    pads = on(M['pads'], 'p')
    ax.add_collection(PatchCollection([shape(p) for p in pads if not mine(p)], facecolor='#767c82', edgecolor='none', zorder=4))
    gone = [t for t in on(B['tracks'], 't') if G.tk(t) not in rt]
    ax.add_collection(LineCollection([[(t['x1'], t['y1']), (t['x2'], t['y2'])] for t in gone], colors='#d32f2f', linewidths=0.8,
                                     linestyles=(0, (3, 2)), zorder=8))
    for v in on(B['vias'], 'v'):
        if G.vk(v) not in rv:
            ax.add_patch(Circle((v['x'], v['y']), v['size'] / 2, fill=False, ec='#d32f2f', lw=0.8, ls=(0, (3, 2)), zorder=8))
    nt, nv = [t for t in T if G.tk(t) not in bt], [v for v in V if G.vk(v) not in bv]
    nets = sorted({o['net'] for o in nt + nv})
    col = {n: NETCOL.get(n) or SPARE[i % len(SPARE)] for i, n in enumerate(nets)}
    for n in nets:
        tracks(ax, [t for t in nt if t['net'] == n], col[n], 5, ppm, alpha=0.9)
        for v in nv:
            if v['net'] == n:
                ax.add_patch(Circle((v['x'], v['y']), v['size'] / 2, fc=col[n], ec='white', lw=0.5, zorder=6))
                ax.add_patch(Circle((v['x'], v['y']), v['hole'] / 2, fc='white', ec='none', zorder=7))
    top = layer == 'Top Layer'
    for p in M['pads']:
        if mine(p):
            ax.add_patch(Rectangle((p['x'] - p['w'] / 2, p['y'] - p['h'] / 2), p['w'], p['h'], fc='#5f6f7f' if top else 'none',
                                   ec='#263238', lw=0.9, alpha=0.75 if top else 0.5, zorder=4.5))
            if top:
                ax.text(p['x'], p['y'], p['pad'], ha='center', va='center', fontsize=6, color='white', zorder=9)
    if KO:
        for b in KO['areas']:
            ax.add_patch(Rectangle((b[0], b[1]), b[2] - b[0], b[3] - b[1], fill=False, hatch='////' if top else None, ec='#e0a030', lw=0.7,
                                   alpha=0.8 if top else 0.4, zorder=1.5))
        for key, st in (('body', '-'), ('body_max', ':')):
            b = KO[key]
            ax.add_patch(Rectangle((b[0], b[1]), b[2] - b[0], b[3] - b[1], fill=False, ec='#263238', lw=1.0, ls=st, zorder=8))
    ext = collections.defaultdict(list)
    for p in pads:
        if not mine(p):
            ext[p['ref']].append(p)
    for ref, ps in ext.items():
        if len(ps) >= (1 if layer in G.OUTER else 99):
            x, y = sum(p['x'] for p in ps) / len(ps), sum(p['y'] for p in ps) / len(ps)
            if x0 < x < x1 and y0 < y < y1:
                ax.text(x, y, ref, ha='center', va='center', fontsize=6.5, color='#111111', zorder=10,
                        bbox=dict(boxstyle='round,pad=0.1', fc='white', ec='none', alpha=0.6))
    ax.add_patch(Rectangle((0, 0), M['board']['w'], M['board']['h'], fill=False, ec='black', lw=1.2, zorder=9))
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    ax.set_xticks(range(int(x0), int(x1) + 1))
    ax.set_yticks(range(int(y0), int(y1) + 1))
    ax.tick_params(labelsize=7)
    ax.grid(color='#000000', alpha=0.07, lw=0.5)
    ax.set_title('%s: %s, seen from the Top (mm)   new %d tracks, %d vias; removed %d tracks' % (os.path.basename(d), layer, len(nt), len(nv), len(gone)),
                 fontsize=9, loc='left')
    h = [Patch(color=col[n], label=n) for n in nets] + [Patch(color='#b9bdc1', label='kept copper'), Patch(color='#767c82', label='pads')]
    h.append(plt.Line2D([], [], color='#d32f2f', lw=0.8, ls=(0, (3, 2)), label='removed'))
    if KO:
        h += [Patch(fill=False, ec='#e0a030', hatch='////' if top else None, label='Molex no-copper area (Top)'),
              plt.Line2D([], [], color='#263238', lw=1, label='X3 housing (dotted: maximum)')]
    ax.legend(handles=h, loc='upper left', bbox_to_anchor=(1.005, 1.0), fontsize=7, frameon=False)
    out = '%s/layer_%s.png' % (d, FILES[layer])
    fig.savefig(out)
    plt.close(fig)
    return out


def main():
    av = sys.argv[1:]
    if not av or not os.path.exists(av[0] + '/model_placed.json'):
        print(__doc__)
        return 2
    d = os.path.abspath(av[0]).replace(chr(92), '/')
    win = [float(v) for v in av[av.index('--window') + 1:av.index('--window') + 5]] if '--window' in av else [-1.0, 0.0, 24.0, 25.4]
    with open(HERE + '/model_base.json') as f:
        B = json.load(f)
    with open(d + '/model_placed.json') as f:
        M = json.load(f)
    KO = None
    if os.path.exists(d + '/keepouts.json'):
        with open(d + '/keepouts.json') as f:
            KO = json.load(f)
    pour = {l: PL.raster(M, l, n)[0] for l, n in PL.PLANES}
    for l in G.STACK:
        print(draw(d, l, B, M, KO, win, pour.get(l)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
