"""render.py <result_model.json> <out.png> -- Top view of the east end (x 45-69): Top copper, I2C on every layer, bodies"""
import sys, json
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle as Rc, Circle
from matplotlib.lines import Line2D
M = json.load(open(sys.argv[1])); s = .52; pt = s * 72
fig, a = plt.subplots(figsize=(24.6 * s, 26.6 * s))
a.set_xlim(45, 69.8); a.set_ylim(-.8, 26); a.set_aspect('equal'); a.set_facecolor('white')
a.add_patch(Rc((40, 0), 28.58, 25.4, fc='#f4f8f4', ec='k', lw=1.5, zorder=0))
LS = {'Top Layer': '-', 'L3-SIG': (0, (2, 1)), 'L4-SIG': (0, (1, 1)), 'Bottom Layer': (0, (4, 1, 1, 1))}
C = {'I2C-SDA': '#1f4fd8', 'I2C-SCL': '#d89000'}
for t in M['tracks']:
    n, l = t['net'], t['layer']
    if n in C: a.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color=C[n], lw=2.4, ls=LS[l], zorder=6)
    elif l == 'Top Layer': a.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color='#c0392b' if n == 'VCC3V3' else '#555' if n == 'GND' else '#9ab89a', lw=max(1, t['w'] * pt), solid_capstyle='round', zorder=2)
    elif l == 'Bottom Layer' and n.startswith('PMOD'): a.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color='#b59ad0', lw=1, zorder=1)
for v in M['vias']:
    sp = v['span']
    if 'Top Layer' in sp or v['net'] in C: a.add_patch(Circle((v['x'], v['y']), v['size'] / 2, fc=C.get(v['net'], '#cfcfcf'), ec='k', lw=.4, zorder=7))
for p in M['pads']:
    if p['x'] < 44.8: continue
    if p['drill'] > 0:
        a.add_patch(Circle((p['x'], p['y']), p['w'] / 2, fc='#d9b44a', ec='k', lw=.4, zorder=3)); a.add_patch(Circle((p['x'], p['y']), p['drill'] / 2, fc='w', ec='k', lw=.4, zorder=4))
        if p['ref'] == 'J1': a.text(p['x'], p['y'], p['pad'], ha='center', va='center', fontsize=8, zorder=9)
    elif p['layers'] and 'Top Layer' in p['layers']:
        a.add_patch(Rc((p['x'] - p['w'] / 2, p['y'] - p['h'] / 2), p['w'], p['h'], fc='#e0a050', ec='k', lw=.3, zorder=5))
for r, c, n in (((62.59, 7.62, 5.08, 15.24), '#222', 'J1 (Pmod) +2.54'), ((63.73, .8, 4.25, 6.0), '#0a7a3a', 'X5'), ((41.79, 7.29, 9.22, 9.22), '#444', 'U1')):
    a.add_patch(Rc(r[:2], r[2], r[3], fill=False, ec=c, lw=1.8, zorder=8)); a.text(max(r[0], 45) + .15, r[1] + r[3] + .12, n, fontsize=10, color=c, zorder=9, weight='bold')
a.add_patch(Rc((62.59, 5.08), 5.08, 15.24, fill=False, ec='#999', lw=1, ls=':', zorder=1)); a.add_patch(Rc((65.0, 5.08), 3.58, 20.32, fill=False, ec='#999', lw=.8, ls='--', zorder=1))
a.add_patch(Rc((67.98, 1.3), 2.0, 5.0, fill=False, ec='#0a7a3a', lw=1, ls='--', zorder=8)); a.text(68.7, 3.8, 'plug / cable', rotation=90, fontsize=7, va='center')
for q, n in zip((2.3, 3.3, 4.3, 5.3), ('1 GND', '2 3V3', '3 SDA', '4 SCL')): a.text(64.3, q, n, fontsize=7, va='center', zorder=9)
for x, y, n in ((61.6, 5.6, 'R137'), (61.3, 9.3, 'R138'), (62.3, 24.5, 'R26 (Bottom)'), (51.05, 9.75, ''), (46.0, 10.3, 'SDA = P19, SCL = N19, BTN = M18')): a.text(x, y, n, fontsize=7.5, zorder=9)
for q in M['pads']:
    if q['ref'] == 'R26': a.add_patch(Rc((q['x'] - .15, q['y'] - .15), .3, .3, fill=False, ec='#7040a0', lw=1.2, zorder=6))
a.legend(handles=[Line2D([], [], color=C['I2C-SDA'], lw=2.4, label='I2C-SDA'), Line2D([], [], color=C['I2C-SCL'], lw=2.4, label='I2C-SCL')] +
         [Line2D([], [], color='k', lw=1.6, ls=LS[l], label=l) for l in LS] + [Line2D([], [], color='#b59ad0', label='PMOD, Bottom')], loc='upper left', fontsize=7.5, framealpha=.95)
a.set_title('Approach A: J1 2.54 mm north, STEMMA QT X5 in the SE corner (Top view, model, not applied)', fontsize=10); a.tick_params(labelsize=7)
plt.tight_layout(); plt.savefig(sys.argv[2], dpi=100)
