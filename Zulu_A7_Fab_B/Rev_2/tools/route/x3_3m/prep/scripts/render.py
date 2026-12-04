"""Picture of the proposed Fab B Rev 2 west end with the 3M X3 (mouth west): docs/x3_3m_placement.png.

    python tools/route/x3_3m/prep/scripts/render.py

Drawn from the route models (prep/base_new.json for pads, prep/after_rip_noko.json for the copper that stays,
prep/rip.json for the copper to re-route), tools/route/x3_3m/placement.json and prep/keepouts.json.
"""
import json
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle, Circle, FancyArrowPatch  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
PREP = os.path.dirname(HERE)
X3DIR = os.path.dirname(PREP)
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(X3DIR)))
OUT = os.path.join(ROOT, 'docs', 'x3_3m_placement.png')
COL = {'Top Layer': '#c0392b', 'L3-SIG': '#8e7cc3', 'L4-SIG': '#76a5af', 'Bottom Layer': '#3d85c6'}
XLIM, YLIM = (-5.6, 27.0), (-3.2, 26.4)


def main():
    bn = json.load(open(os.path.join(PREP, 'base_new.json')))
    ar = json.load(open(os.path.join(PREP, 'after_rip_noko.json')))
    rip = json.load(open(os.path.join(PREP, 'rip.json')))
    ko = json.load(open(os.path.join(PREP, 'keepouts.json')))['keepouts']
    pl = json.load(open(os.path.join(X3DIR, 'placement.json')))
    old = json.load(open(os.path.join(X3DIR, 'body_mech.pre-x3-3m.json')))['X3']['body']
    x3 = pl['parts'][0]
    btn = pl['parts'][1]
    fig, ax = plt.subplots(figsize=(15, 12), dpi=130)
    ax.set_aspect('equal')
    ax.set_xlim(*XLIM)
    ax.set_ylim(*YLIM)
    ax.set_facecolor('#f7f7f2')
    # board and edge
    ax.add_patch(Rectangle((0, 0), 69.85, 25.4, fc='#e9f2e4', ec='none', zorder=0))
    ax.plot([0, 0], [0, 25.4], color='k', lw=2.5, zorder=9)
    ax.plot([0.40, 0.40], [0, 25.4], color='k', lw=0.6, ls=':', zorder=9)
    ax.text(0.15, 25.55, 'V-scored edge x 0 / 0.40 mm copper limit (dotted)', fontsize=8, va='bottom')
    for y in (0, 25.4):
        ax.plot([0, XLIM[1]], [y, y], color='k', lw=1.5, zorder=9)
    # copper that stays (thin), by layer
    for t in ar['tracks']:
        if max(t['x1'], t['x2']) < XLIM[0] or min(t['x1'], t['x2']) > XLIM[1]:
            continue
        c = COL.get(t['layer'], '#999999')
        a = 0.75 if t['layer'] in ('Top Layer', 'Bottom Layer') else 0.35
        ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color=c, lw=max(0.4, t['w'] * 9), alpha=a,
                solid_capstyle='round', zorder=3 if t['layer'] == 'Top Layer' else 2)
    for v in ar['vias']:
        if v['x'] > XLIM[1]:
            continue
        thr = v['span'][0] == 'Top Layer' and v['span'][-1] == 'Bottom Layer'
        ax.add_patch(Circle((v['x'], v['y']), v['size'] / 2, fc='#222222' if thr else '#9a9a9a', ec='none',
                            alpha=0.9 if thr else 0.6, zorder=4))
    # ripped copper
    for t in rip['remove']:
        ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color='#ff9900', lw=max(0.8, t['w'] * 9), alpha=0.9,
                ls=(0, (2, 1)), zorder=5)
    for v in rip['remove_vias']:
        ax.add_patch(Circle((v['x'], v['y']), v['size'] / 2, fc='none', ec='#ff6600', lw=1.2, zorder=6))
    # pads
    for p in bn['pads']:
        if p['x'] - p['w'] / 2 > XLIM[1]:
            continue
        top = 'Top Layer' in (p['layers'] or ['Top Layer']) or p['drill'] > 0
        if p['ref'] in ('X3', 'BTN'):
            fc, ec, z = '#b03a2e', 'k', 7
        elif top:
            fc, ec, z = '#e6a09a', '#7a2a22', 5
        else:
            fc, ec, z = 'none', '#3d85c6', 1
        if p['shape'] == 'circle' or p['drill'] > 0:
            ax.add_patch(Circle((p['x'], p['y']), min(p['w'], p['h']) / 2, fc=fc, ec=ec, lw=0.6, zorder=z))
        else:
            ax.add_patch(Rectangle((p['x'] - p['w'] / 2, p['y'] - p['h'] / 2), p['w'], p['h'], fc=fc, ec=ec, lw=0.6,
                                   zorder=z, alpha=0.95 if top else 0.6))
        if p['ref'] == 'X3':
            ax.text(p['x'], p['y'], p['pad'], fontsize=7, ha='center', va='center', color='w', zorder=8, weight='bold')
    # keepouts
    for k in ko:
        b = k['box']
        if k['layers'] == ['Top Layer']:
            ax.add_patch(Rectangle((b[0], b[1]), b[2] - b[0], b[3] - b[1], fc='none', ec='#cc0000', hatch='////',
                                   lw=0.8, zorder=6))
        else:
            ax.add_patch(Rectangle((b[0], b[1]), b[2] - b[0], b[3] - b[1], fc='none', ec='#6a1b9a', lw=1.0, ls='--',
                                   zorder=6))
    ax.text(9.8, 20.05, 'copper-prohibition strip (keepout)', fontsize=7, color='#cc0000', va='bottom')
    ax.text(9.45, 9.75, 'contact-spring slots (keepout, Top)', fontsize=7, color='#cc0000', va='top')
    ax.text(-0.2, 4.55, 'G1 ring: no through via < 0.63', fontsize=6.5, color='#6a1b9a', va='top')
    # X3 body + lock housing, old Hirose outline
    b = x3['body_mech13']['main']
    ax.add_patch(Rectangle((b[0], b[1]), b[2] - b[0], b[3] - b[1], fc='none', ec='k', lw=2.0, zorder=8))
    h = x3['body_mech13']['lock_housing']
    ax.add_patch(Rectangle((h[0], h[1]), h[2] - h[0], h[3] - h[1], fc='#555555', ec='k', lw=1.2, alpha=0.5, zorder=8))
    ax.text(h[0] + 0.05, h[3] + 0.15, 'lock\nhousing', fontsize=6.5, va='bottom')
    ax.add_patch(Rectangle((old[0], old[1]), old[2] - old[0], old[3] - old[1], fc='none', ec='#777777', lw=1.0,
                           ls=(0, (6, 3)), zorder=8))
    ax.text(old[2] - 0.1, old[1] + 0.15, 'old DM3D-SF body\n(mouth faced EAST)', fontsize=6.5, color='#555555',
            ha='right', va='bottom')
    ax.text((b[0] + b[2]) / 2, b[1] + 0.2, 'X3  3M 2908-05WB-MG  (8.90, 12.70) rot 90\nbody 14.20 x 14.00 x 1.85',
            fontsize=8, ha='center', va='bottom', weight='bold', zorder=10)
    # card path: band, outer-end positions, mouth
    cw = x3 and pl['card']['width_y']
    ax.add_patch(Rectangle((-4.60, cw[0]), 15.0, cw[1] - cw[0], fc='#ffe599', ec='#b8860b', lw=0.8, alpha=0.25, ls='--',
                           zorder=1))
    for k, (name, xo) in enumerate(sorted(pl['card']['outer_end_x'].items(), key=lambda kv: kv[1])):
        ax.plot([xo, xo], [cw[0] - 0.3, cw[1] + 0.3 + 0.9 * k], color='#b8860b', lw=1.0)
        ax.text(xo, cw[1] + 0.35 + 0.9 * k, 'card end %s %.2f' % (name.replace('_', ' '), xo), fontsize=6.5,
                ha='left', va='bottom', color='#7a5a00')
    ax.add_patch(Rectangle((-0.80, cw[0]), 15.0, cw[1] - cw[0], fc='none', ec='#b8860b', lw=1.0, ls=':', zorder=9))
    ax.text(14.1, cw[0] + 0.1, 'locked card\ninner end', fontsize=6, color='#7a5a00', ha='right', va='bottom', zorder=10)
    ax.add_patch(FancyArrowPatch((-4.2, 13.0), (1.6, 13.0), arrowstyle='-|>', mutation_scale=18, color='#b8860b',
                                 lw=2.0, zorder=10))
    ax.text(-4.2, 13.25, 'card in\n(11.0 wide)', fontsize=8, color='#7a5a00', va='bottom')
    ax.plot([1.80, 1.80], [7.0, 18.3], color='#b8860b', lw=3.0, zorder=9)
    ax.text(1.95, 7.1, 'MOUTH', fontsize=8, color='#7a5a00', rotation=90, va='bottom', weight='bold')
    # BTN old -> new
    bo = btn['pads_before']
    xs = [v[0] for v in bo.values()]
    xo = (min(xs) + max(xs)) / 2
    ax.add_patch(Rectangle((xo - 1.6, 10.82), 3.2, 4.2, fc='none', ec='#777777', lw=0.8, ls=':', zorder=8))
    ax.add_patch(Rectangle((btn['x'] - 1.6, 10.82), 3.2, 4.2, fc='none', ec='k', lw=1.4, zorder=8))
    ax.text(btn['x'], 15.2, 'BTN +0.475 x\n(%.3f, %.2f)' % (btn['x'], btn['y']), fontsize=7, ha='center', va='bottom')
    # legend-ish
    ax.text(XLIM[0] + 0.2, YLIM[0] + 0.15,
            'solid: copper kept (red Top, blue Bottom, faint L3/L4); black dots through vias, grey microvias\n'
            'orange dashed / rings: copper ripped for re-routing (%d tracks, %d vias)    red hatch: Top keepouts    '
            'purple dashed: L5 through-via rings' % (len(rip['remove']), len(rip['remove_vias'])), fontsize=7.5,
            va='bottom', bbox=dict(fc='w', ec='#999999'))
    ax.set_title('Fab B Rev 2 west end, proposed: X3 = 3M 2908-05WB-MG, card mouth WEST (as no-PMOD Rev 4); '
                 'board md5 f3a2a8a8 + placement', fontsize=10)
    ax.set_xlabel('board x (mm)')
    ax.set_ylabel('board y (mm)')
    ax.grid(True, lw=0.3, alpha=0.4)
    fig.tight_layout()
    fig.savefig(OUT)
    print(OUT)


if __name__ == '__main__':
    main()
