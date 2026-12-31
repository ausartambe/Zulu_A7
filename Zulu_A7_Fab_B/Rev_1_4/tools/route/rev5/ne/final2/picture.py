"""picture.py <gate result_model.json> <out.png> -- annotated Top view of the east half for docs/stemma_ne_study.md"""
import json
import math
import os
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Circle, Rectangle  # noqa: E402
M = json.load(open(sys.argv[1]))
NE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = json.load(open(os.path.join(NE, 'base.json')))
W, H, X0 = 68.58, 25.4, 40.6
fig, ax = plt.subplots(figsize=(16, 12.2))
ax.set_xlim(X0 - .3, 75.8)
ax.set_ylim(-3.6, 28.2)
ax.set_aspect('equal')
ax.axis('off')
fig.subplots_adjust(0.005, 0.005, .995, .995)
fig.canvas.draw()
PT = ax.transData.transform((1, 0))[0] - ax.transData.transform((0, 0))[0]
PT *= 72 / fig.dpi                                                                     # points per mm
SDA, SCL, PM, GR, RED = '#1646d0', '#d0600a', '#7a2fa0', '#0b7d3b', '#c01010'
ax.add_patch(Rectangle((X0 - 2, 0), W - X0 + 2, H, fc='#f3f7f4', ec='none'))
ax.plot([X0 - 2, W, W, X0 - 2], [0, 0, H, H], color='k', lw=2)
for t in M['tracks']:                                                                  # all other Top copper, faint
    if t['layer'] == 'Top Layer' and max(t['x1'], t['x2']) > X0 and not t['net'].startswith('I2C'):
        ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color='#cfdcd2', lw=max(t['w'] * PT, 1), solid_capstyle='round', zorder=1)
NEW = {'X5', 'R137', 'R138', 'C169'}
for p in M['pads']:
    if p['x'] < X0 or 'Top Layer' not in (p['layers'] or ['Top Layer']):
        continue
    if p['drill']:
        j = p['ref'] == 'J1'
        ax.add_patch(Circle((p['x'], p['y']), max(p['w'], p['h']) / 2, fc='#dcb850' if j else '#eae3cb', ec='#777', lw=.6, zorder=3))
        ax.add_patch(Circle((p['x'], p['y']), p['drill'] / 2, fc='w', ec='#777', lw=.6, zorder=3))
        if j:
            ax.text(p['x'], p['y'], p['pad'], ha='center', va='center', fontsize=10, zorder=6)
        continue
    c = '#e2a050' if p['ref'] in NEW else '#e6dcd0'
    ax.add_patch(Rectangle((p['x'] - p['w'] / 2, p['y'] - p['h'] / 2), p['w'], p['h'], fc=c, ec='#aaa', lw=.4, zorder=4 if p['ref'] in NEW else 2))
ax.add_patch(Rectangle((41.79, 7.29), 9.22, 9.22, fill=False, ec='#333', lw=2.4, zorder=5))
ax.text(46.4, 12.6, 'U1  FPGA\nXC7A35T', ha='center', va='center', fontsize=14, weight='bold', zorder=6, bbox=dict(fc='w', ec='none', alpha=.9))
ax.text(59.2, 18.4, 'R4', fontsize=9, color='#666', ha='center', va='center')
for x, y in ((59.69, 24.13), (59.69, 1.27)):
    ax.text(x, y, 'X2', fontsize=9, color='#666', ha='center', va='center', weight='bold', zorder=6)
# moved connector outlines
ax.add_patch(Rectangle((62.59, 5.08), 5.08, 15.24, fill=False, ec=RED, lw=1.8, ls=(0, (5, 3)), zorder=7))
ax.add_patch(Rectangle((62.59, 2.54), 5.08, 15.24, fill=False, ec='k', lw=2.8, zorder=7))
ax.add_patch(Rectangle((63.73, 18.6), 4.25, 6.0, fill=False, ec=GR, lw=2.8, zorder=7))
ax.add_patch(Rectangle((67.98, 19.1), 2.0, 5.0, fc='#cfe6d7', ec=GR, lw=1, ls='--', alpha=.6, zorder=0))
for y, s, c in ((20.1, '1 GND', 'k'), (21.1, '2 3V3', 'k'), (22.1, '3 SDA', SDA), (23.1, '4 SCL', SCL)):
    ax.text(64.35, y, s, fontsize=12, weight='bold', color=c, va='center', zorder=8)
# Pmod signals that moved to L4
for n in ('PMOD-4', 'PMOD-10'):
    for t in M['tracks']:
        if t['net'] == n and t['layer'] in ('L4-SIG', 'Bottom Layer'):
            ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color=PM, lw=1.5, ls=(0, (3, 1.5)) if t['layer'] == 'L4-SIG' else (0, (1, 1)), zorder=5)
    for v in M['vias']:
        if v['net'] == n:
            ax.add_patch(Circle((v['x'], v['y']), .17, fc='w', ec=PM, lw=1.5, zorder=6))
for r, o in (('R29', (61.10, 9.85)), ('R33', (59.05, 14.17))):
    q = [p for p in M['pads'] if p['ref'] == r]
    b = [p for p in BASE['pads'] if p['ref'] == r]
    for p in q:
        ax.add_patch(Rectangle((p['x'] - p['w'] / 2, p['y'] - p['h'] / 2), p['w'], p['h'], fc='#c9a3e0', ec=PM, lw=1.3, zorder=6))
    for p in b:
        ax.add_patch(Rectangle((p['x'] - p['w'] / 2, p['y'] - p['h'] / 2), p['w'], p['h'], fc='none', ec=PM, lw=1.2, ls=':', zorder=6))
    assert math.hypot(sum(p['x'] for p in b) / 2 - o[0], sum(p['y'] for p in b) / 2 - o[1]) < .01
L = {}
for n, c in (('I2C-SDA', SDA), ('I2C-SCL', SCL)):
    q = [t for t in M['tracks'] if t['net'] == n]
    assert {t['layer'] for t in q} == {'Top Layer'} and not any(v['net'] == n for v in M['vias'])
    L[n] = sum(math.hypot(t['x1'] - t['x2'], t['y1'] - t['y2']) for t in q)
    for t in q:
        ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color=c, lw=3.2, solid_capstyle='round', zorder=9)


def note(s, at, to, c='k', **k):
    ax.annotate(s, xy=to, xytext=at, fontsize=11, color=c, va='center', zorder=12, bbox=dict(boxstyle='round,pad=.3', fc='w', ec=c, lw=1.2),
                arrowprops=dict(arrowstyle='-|>', color=c, lw=1.4, shrinkA=0, shrinkB=1), **k)


note('SCL = ball M19', (51.7, 13.4), (50.95, 10.95), SCL)
note('SDA = ball P19', (51.15, 6.4), (50.95, 9.85), SDA)
note('LED2 = ball M18\nbutton = ball N19\n(as on the board today)', (42.3, 5.2), (50.35, 10.85), '#555')
note('R29 (Bottom)\nfrom (61.10, 9.85)\nto (54.45, 9.55)', (53.6, 3.4), (54.45, 9.35), PM)
note('R33 (Bottom)\nfrom (59.05, 14.17)\nto (56.05, 9.80)', (57.9, 3.4), (56.1, 9.6), PM)
note('R138 4.7K\nSCL pull-up', (63.3, 27.0), (62.0, 23.75), ha='center')
note('R137 4.7K\nSDA pull-up', (59.6, 27.0), (61.5, 22.2), ha='center')
note('C169 100 nF', (54.9, 22.2), (61.95, 21.25))
note('X5  STEMMA QT\nSM04B-SRSS-TB\n(65.80, 21.60) rot 90\ntoday (65.80, 3.80)', (70.4, 25.3), (68.0, 24.3), GR)
ax.text(70.2, 21.6, 'plug and cable\nleave EAST', fontsize=11, color=GR, va='center')
note('J1 Rev 4 body (dashed)\n(65.13, 12.70), y 5.08 - 20.32', (69.6, 18.4), (67.67, 18.6), RED)
note('J1 NEW position\n(65.13, 10.16)\nbody y 2.54 - 17.78\ntoday (65.13, 15.24)', (70.4, 12.6), (67.67, 12.0))
ax.annotate('', xy=(68.15, 6.2), xytext=(68.15, 8.74), arrowprops=dict(arrowstyle='-|>', color='k', lw=3), zorder=12)
ax.text(69.0, 7.5, '2.54 mm south of Rev 4\n(one pin pitch)\nPmod module flush with\nthe south edge', fontsize=11, weight='bold', va='center')
h = [Line2D([], [], color=SDA, lw=3.2, label='I2C-SDA  %.1f mm, Top only' % L['I2C-SDA']),
     Line2D([], [], color=SCL, lw=3.2, label='I2C-SCL  %.1f mm, Top only' % L['I2C-SCL']),
     Line2D([], [], color='w', lw=0, label='I2C vias: none'),
     Line2D([], [], color=PM, lw=1.5, ls=(0, (3, 1.5)), label='PMOD-4 and PMOD-10, now on L4'),
     Line2D([], [], color=PM, lw=1.5, ls=(0, (1, 1)), label='the same on Bottom; dotted boxes = old R29 / R33'),
     Line2D([], [], color=PM, lw=0, marker='o', mfc='w', ms=8, label='via of PMOD-4 / PMOD-10'),
     Line2D([], [], color='#cfdcd2', lw=2, label='other Top copper')]
ax.legend(handles=h, loc='lower left', bbox_to_anchor=(.005, .0), fontsize=10.5, framealpha=1, ncol=3)
ax.text((X0 + W) / 2 - 6.4, 27.1, 'Fab B Rev 5 study: J1 south, STEMMA QT X5 north-east\nTop view, east half, mm, north up.\nModel only, not applied in Altium.', fontsize=13, ha='center', va='center')
plt.savefig(sys.argv[2], dpi=105)
