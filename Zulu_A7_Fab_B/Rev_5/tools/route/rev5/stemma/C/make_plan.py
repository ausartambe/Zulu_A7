"""make_plan.py <place_dir> <plan.json> : hand route of approach C (X5 shares two Pmod signals; the variant is read from the
X5 pad nets: SCL / SDA = PMOD-3 / PMOD-4 or PMOD-10 / PMOD-9).
Every old Pmod lane ends on an old hole that is now the next pin, so the lanes are extended by one pitch."""
import json, sys
B = json.load(open(sys.argv[1] + '/base_moved.json'))
T, L4, BOT = 'Top Layer', 'L4-SIG', 'Bottom Layer'
W = 0.0762
rem, remv, add, addv = [], [], [], []
def rt(net, layer, x1, y1, x2, y2):
    m = [t for t in B['tracks'] if t['net'] == net and t['layer'] == layer and
         max(abs(t['x1'] - x1), abs(t['y1'] - y1), abs(t['x2'] - x2), abs(t['y2'] - y2)) < 2e-3]
    assert len(m) == 1, (net, layer, x1, y1, len(m)); rem.append(m[0])
def rv(net, x, y, n):
    m = [v for v in B['vias'] if v['net'] == net and abs(v['x'] - x) + abs(v['y'] - y) < 2e-3]
    assert len(m) == n, (net, x, y, len(m)); remv.extend(m)
V910 = any(p['ref'] == 'X5' and p['net'] == 'PMOD-10' for p in B['pads'])
ENDS = [(t['net'], t['x%d' % i], t['y%d' % i]) for t in B['tracks'] for i in (1, 2)] + [(o['net'], o['x'], o['y']) for o in B['vias'] + B['pads']]
def snap(net, p):
    """a point that names an existing joint gets its exact coordinates"""
    c = [(abs(x - p[0]) + abs(y - p[1]), x, y) for n, x, y in ENDS if n == net and abs(x - p[0]) + abs(y - p[1]) < 3e-3]
    return min(c)[1:] if c else p
def path(net, layer, *pts, w=W):
    pts = [snap(net, p) for p in pts]
    for a, b in zip(pts, pts[1:]):
        add.append({'net': net, 'layer': layer, 'w': w, 'x1': a[0], 'y1': a[1], 'x2': b[0], 'y2': b[1]})
def via(net, x, y, *spans):
    for a, b in spans:
        thr = (a, b) == (T, BOT)
        addv.append({'net': net, 'x': x, 'y': y, 'size': .35 if thr else .30, 'hole': .20 if thr else .15, 'from': a, 'to': b})
THR, LT, L45, L5B = (T, BOT), (T, 'L2-GND'), (L4, 'L5-VCC3V3'), ('L5-VCC3V3', BOT)
# PMOD-1 / JA1: R26 north-west of J1-1, the L4 lane of JA1 runs on to it
rt('PMOD-1', BOT, 63.86, 19.05, 63.86, 22.18); rt('PMOD-1', BOT, 63.45, 22.59, 63.86, 22.18)
rt('JA1', L4, 62.4, 22.14, 62.85, 22.59); rv('JA1', 62.85, 22.59, 2)
rt('JA1', L4, 62.4, 16.75, 62.4, 22.14)
path('JA1', L4, (62.4, 16.75), (62.4, 23.4)); via('JA1', 62.4, 23.4, L45, L5B)
path('JA1', BOT, (62.4, 23.4), (62.3, 23.5), (62.3, 24.05))
path('PMOD-1', BOT, (62.9, 24.05), (63.86, 23.09), (63.86, 21.59))
# PMOD-2: via 0.055 west (room for PMOD-4), Top lane one pitch longer
rt('PMOD-2', BOT, 62.175, 10.575, 62.475, 10.875); rt('PMOD-2', BOT, 60.725, 10.575, 62.175, 10.575)
rt('PMOD-2', T, 62.475, 15.125, 63.86, 16.51); rt('PMOD-2', T, 62.475, 10.875, 62.475, 15.125); rv('PMOD-2', 62.475, 10.875, 1)
path('PMOD-2', BOT, (60.725, 10.575), (62.12, 10.575), (62.42, 10.875)); via('PMOD-2', 62.42, 10.875, THR)
path('PMOD-2', T, (62.42, 10.875), (62.42, 17.61), (63.86, 19.05))
# PMOD-3 = SCL: L4 lane one pitch longer; tap at the via beside R28, Bottom, one through via, X5-4
rt('PMOD-3', L4, 62.1, 12.21, 63.86, 13.97); rt('PMOD-3', L4, 62.1, 8.725, 62.1, 12.21)
path('PMOD-3', L4, (62.1, 8.725), (62.1, 14.75), (63.86, 16.51))
if not V910:
  path('PMOD-3', BOT, (62.1, 8.725), (62.1, 5.5), (62.3, 5.3)); via('PMOD-3', 62.3, 5.3, THR)
  path('PMOD-3', T, (62.3, 5.3), (63.15, 5.3), (63.405, 5.3)); path('PMOD-3', T, (63.15, 5.3), (63.15, 6.1))
# PMOD-4 = SDA
rt('PMOD-4', BOT, 62.79, 10.36, 63.86, 11.43); rt('PMOD-4', BOT, 60.8, 10.36, 62.79, 10.36)
path('PMOD-4', BOT, (60.8, 10.36), (62.49, 10.36), (62.757, 10.627), (62.757, 12.867), (63.86, 13.97))
if not V910:
  path('PMOD-4', BOT, (62.49, 10.36), (62.772, 10.078), (62.772, 4.772), (62.3, 4.3)); via('PMOD-4', 62.3, 4.3, THR)
  path('PMOD-4', T, (62.3, 4.3), (63.405, 4.3)); path('PMOD-4', T, (62.3, 4.3), (62.25, 4.25), (62.25, 3.8))
# PMOD-7, 8, 9: Bottom lanes one pitch longer
rt('PMOD-7', BOT, 65.13, 17.78, 66.4, 19.05); rt('PMOD-7', BOT, 62.78, 17.78, 65.13, 17.78); rt('PMOD-7', BOT, 62.6, 17.6, 62.78, 17.78)
rt('PMOD-7', BOT, 62.6, 16.1, 62.6, 17.6); rt('PMOD-7', BOT, 61.9, 15.4, 62.6, 16.1)
path('PMOD-7', BOT, (61.9, 15.4), (62.5, 16.0), (62.5, 19.9), (62.92, 20.32), (65.13, 20.32), (66.4, 21.59))
rt('PMOD-8', BOT, 65.13, 15.24, 66.4, 16.51); rt('PMOD-8', BOT, 62.56, 15.24, 65.13, 15.24); rt('PMOD-8', BOT, 62.13, 14.81, 62.56, 15.24)
rt('PMOD-8', BOT, 62.13, 11.39, 62.13, 14.81)
path('PMOD-8', BOT, (62.13, 11.39), (62.13, 15.02), (62.71, 15.6), (62.71, 17.66), (62.83, 17.78), (65.13, 17.78), (66.4, 19.05))
rt('PMOD-9', BOT, 65.13, 12.7, 66.4, 13.97); rt('PMOD-9', BOT, 62.8, 12.7, 65.13, 12.7); rt('PMOD-9', BOT, 62.4, 12.3, 62.8, 12.7)
rt('PMOD-9', BOT, 62.4, 11.3, 62.4, 12.3)
path('PMOD-9', BOT, (62.4, 11.3), (62.4, 14.84), (62.8, 15.24), (65.13, 15.24), (66.4, 16.51))
# PMOD-10: Top lane kept, turns north between the pin columns
rt('PMOD-10', T, 65.13, 10.16, 66.4, 11.43)
path('PMOD-10', T, (65.13, 10.16), (65.13, 12.7), (66.4, 13.97))
if V910:   # SCL: Top branch of PMOD-10 past the west side of J1-6, no via; SDA: Bottom from PMOD-9 between the pin columns, one via
  rt('PMOD-10', T, 62.69, 10.16, 65.13, 10.16); path('PMOD-10', T, (62.69, 10.16), (62.772, 10.16), (65.13, 10.16))
  path('PMOD-10', T, (62.772, 10.16), (62.772, 5.3), (63.15, 5.3), (63.405, 5.3)); path('PMOD-10', T, (63.15, 5.3), (63.15, 6.1))
  path('PMOD-9', BOT, (65.13, 15.24), (65.13, 4.88), (64.55, 4.3)); via('PMOD-9', 64.55, 4.3, THR)
  path('PMOD-9', T, (64.55, 4.3), (63.405, 4.3), (62.75, 4.3), (62.25, 3.8))
# X5 power straight from J1-6 on Top, pull-up feeds, GND lasers beside the lands
PX = 65.3 if V910 else 65.0
path('VCC3V3', T, (63.86, 8.89), (PX, 72.75 - PX), (PX, 3.9), (PX - 0.6, 3.3), (63.405, 3.3), w=0.5)
path('VCC3V3', T, (63.15, 6.7), (63.15, 8.18), (63.86, 8.89), w=0.2)
path('VCC3V3', T, (63.405, 3.3), (62.35, 3.3), (62.25, 3.2), w=0.2)
path('GND', T, (62.25, 2.3), (63.405, 2.3), (64.6, 2.3), w=0.3); via('GND', 62.25, 2.3, LT); via('GND', 64.6, 2.3, LT)
path('GND', T, (66.0, 1.0), (67.28, 1.0), w=0.3); via('GND', 66.0, 1.0, LT)
path('GND', T, (66.0, 6.6), (67.28, 6.6), w=0.3); via('GND', 66.0, 6.6, LT)
json.dump({'moves': [], 'remove': rem, 'remove_vias': remv, 'tracks': add, 'vias': addv}, open(sys.argv[2], 'w', newline='\n'), indent=0)
print('remove %d + %d, add %d + %d' % (len(rem), len(remv), len(add), len(addv)))
