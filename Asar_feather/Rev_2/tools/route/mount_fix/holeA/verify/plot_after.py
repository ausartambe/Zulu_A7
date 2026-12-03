"""Picture of my after-world (Top, L3, L5, Bottom) in the hole-A corner; changed objects outlined red."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MP, Circle
from geo import Cap
import world as W
after, holes, _ = W.build(True)
fig, axs = plt.subplots(1, 4, figsize=(24, 6.5))
for ax, L in zip(axs, ('Top Layer', 'L3-SIG', 'L5-VCC3V3', 'Bottom Layer')):
    for o in after:
        if o.layer != L or o.bb[0] > 10 or o.bb[1] > 8.5:
            continue
        col = 'red' if o.changed else 'grey'
        if isinstance(o, Cap):
            if o.a == o.b:
                ax.add_patch(Circle(o.a, o.r, fc='none', ec=col, lw=1.2))
            else:
                ax.plot([o.a[0], o.b[0]], [o.a[1], o.b[1]], color=col, lw=max(0.6, o.r * 2 * 72 / 0.9 / 3), solid_capstyle='round', alpha=0.7)
        else:
            ax.add_patch(MP(o.outline, closed=True, fc=('salmon' if o.changed else 'lightgrey'), ec=col, alpha=0.6))
            ax.text(o.pos[0], o.pos[1], '%s-%s\n%s' % (o.ref, o.pad, o.net), fontsize=5, ha='center', va='center')
    for h in holes:
        if h['kind'] == 'npth' and h['x'] < 10 and h['y'] < 8.5:
            ax.add_patch(Circle((h['x'], h['y']), h['r'], fc='k', alpha=0.3))
    ax.add_patch(Circle(W.HOLE_A, 2.5, fc='none', ec='b', ls='--'))
    ax.set_xlim(0, 10); ax.set_ylim(0, 8.5); ax.set_aspect('equal'); ax.set_title(L + ' (after; red = changed)'); ax.grid(alpha=0.3)
plt.tight_layout(); plt.savefig('after_corner.png', dpi=80)
