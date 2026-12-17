"""render_top.py <result_model.json> <spec.json> <out.png> <title> : Top view of the east end, x 45-69."""
import sys, json
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon
M = json.load(open(sys.argv[1])); sp = json.load(open(sys.argv[2])); sda, scl = sp['x5_nets']['3'], sp['x5_nets']['4']
f, a = plt.subplots(figsize=(13, 14)); a.set_xlim(45, 69); a.set_ylim(-.4, 25.8); a.set_aspect('equal'); a.set_facecolor('#f4f4f0')
a.add_patch(Rectangle((0, 0), 68.58, 25.4, fc='#e3efe3', ec='k', lw=2))
C = {sda: '#1f5fd0', scl: '#d8a200', 'VCC3V3': '#c62828', 'GND': '#444'}
col = lambda n, d: C.get(n, d)
k = 72 * 13 * .9 / 24
for lay, d, z, al in (('Bottom Layer', '#9aa7c0', 1, .7), ('Top Layer', '#b87333', 4, 1)):
    for t in M['tracks']:
        if t['layer'] == lay and max(t['x1'], t['x2']) > 45:
            hot = t['net'] in (sda, scl) or lay[0] == 'T'
            a.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color=col(t['net'], d) if hot else d, lw=max(t['w'] * k, 1), alpha=al, zorder=z + (2 if t['net'] in (sda, scl) else 0),
                   ls='-' if lay[0] == 'T' else (0, (3, 1)), solid_capstyle='round')
for p in M['pads']:
    if p['x'] < 45: continue
    if p['drill']:
        a.add_patch(Rectangle((p['x'] - p['w'] / 2, p['y'] - p['h'] / 2), p['w'], p['h'], fc=col(p['net'], '#c9a14a'), alpha=.8, zorder=7)); a.add_patch(Circle((p['x'], p['y']), p['drill'] / 2, fc='w', zorder=8))
        if p['ref'] == 'J1': a.text(p['x'], p['y'], p['pad'], ha='center', va='center', fontsize=9, zorder=9)
    elif 'Top Layer' in p['layers']:
        a.add_patch(Rectangle((p['x'] - p['w'] / 2, p['y'] - p['h'] / 2), p['w'], p['h'], fc=col(p['net'], '#c9a14a'), zorder=7))
for v in M['vias']:
    if v['x'] > 45: a.add_patch(Circle((v['x'], v['y']), v['size'] / 2, fc='none' if v['span'][0] != 'Top Layer' else '#fff', ec='#555', lw=.7, zorder=6))
for x, y, w, h, n, c in ((62.59, 7.62, 5.08, 15.24, 'J1 body (Pmod), moved 2.54 N', '#7b1fa2'), (63.73, .8, 4.25, 6.0, 'X5 STEMMA QT, mouth EAST', '#00695c'), (41.79, 7.29, 9.22, 9.22, 'U1', '#333')):
    a.add_patch(Rectangle((x, y), w, h, fill=False, ec=c, lw=2.2, zorder=10))
a.plot([62.59, 67.67], [5.08, 5.08], color='#7b1fa2', ls=':', lw=1.5, zorder=10); a.text(61.3, 25.5, 'Pmod module outline y 5.08 - 25.40', fontsize=8, color='#7b1fa2')
a.add_patch(Rectangle((61.0, 5.08), 7.0, 20.32, fill=False, ec='#7b1fa2', ls=':', lw=1, zorder=2))
box = dict(fc='w', ec='none', alpha=.85, pad=1)
for x, y, s, c in ((65.13, 23.15, 'J1', '#7b1fa2'), (66.2, 4.6, 'X5', '#00695c'), (48, 11.9, 'U1', '#333'), (59.3, 18.2, 'R4', '#333'), (61.45, 3.1, 'R137', '#333'), (62.0, 6.4, 'R138', '#333'), (61.5, 24.5, 'R26 (Bottom)', '#667')):
    a.text(x, y, s, color=c, fontsize=10, weight='bold', ha='center', bbox=box, zorder=12)
for y, s in ((2.3, '1 GND'), (3.3, '2 3V3'), (4.3, '3 SDA'), (5.3, '4 SCL')): a.text(63.95, y, s, fontsize=8, va='center', zorder=12, color='w', weight='bold')
for p in M['pads']:
    if p['ref'] == 'R26': a.add_patch(Rectangle((p['x'] - .15, p['y'] - .15), .3, .3, fc='#9aa7c0', ec='k', lw=.5, zorder=5))
a.set_title(sys.argv[4] + '\nsolid = Top copper; dashed = Bottom copper seen through (blue SDA %s, yellow SCL %s, red 3V3, grey GND); L3 / L4 not shown' % (sda, scl), fontsize=10)
a.set_xlabel('x mm'); a.set_ylabel('y mm'); plt.tight_layout(); plt.savefig(sys.argv[3], dpi=100)
