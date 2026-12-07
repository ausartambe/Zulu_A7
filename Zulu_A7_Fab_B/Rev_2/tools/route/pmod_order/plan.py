"""Fab B Rev 2, 2026-12-07: hand plan for the eight Pmod signal nets after J1's pads are mirrored (see prep.py).

    python tools/route/pmod_order/plan.py      -> base_mirror.json (board 4731c5d2 with J1 mirrored, copper intact)
                                                  plan.json (remove / remove_vias = copper of board 4731c5d2)

Layer use beside J1, chosen so that no two nets cross on a layer:
  Bottom  P4 (straight up the 0.6 mm strip west of J1 to pad 4), P9 (gap between pads 4 and 3, then 45 deg to pad 9)
  L3      P3 (east of the VCC3V3 via at 63.44/13.74), P8 (beside it, gap 3/2 -> pad 8), P7 (west of that via and
          east of the TDI via at 62.85/15.35, gap 2/1 -> pad 7)
  L4      P2 (west face, pad 2), P1 (under J1-6, then up the channel between J1's two columns to pad 1)
  Top     P10 (old Top run at y 14.6, then down x 63.10 to the gap between pads 5 and 4 -> pad 10)
Kept from the old copper: the P2 and P10 Bottom stubs and full stacks, P7's Bottom stub, through via, Top run and
Top-L2-L3 stack, P8's Bottom stub and through via. Every new track is 0.0762 mm, like the copper it replaces.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
W = 0.0762
cur = json.load(open(os.path.join(HERE, 'base_cur.json')))
mir = json.load(open(os.path.join(HERE, 'base_new.json')))
base = dict(cur)
base['pads'] = mir['pads']                      # J1 mirrored
json.dump(base, open(os.path.join(HERE, 'base_mirror.json'), 'w'))

NETS = ['PMOD-%d' % i for i in (1, 2, 3, 4, 7, 8, 9, 10)]
KEEP_T = {  # (net, layer, x1, y1, x2, y2) of old tracks that stay
    ('PMOD-10', 'Bottom Layer', 59.18, 14.6, 59.6, 14.6), ('PMOD-10', 'Bottom Layer', 58.75, 14.17, 59.18, 14.6),
    ('PMOD-2', 'Bottom Layer', 59.3499, 8.49, 60.4, 8.5),
    ('PMOD-7', 'Bottom Layer', 58.3, 10.5, 58.75, 11.33), ('PMOD-7', 'Top Layer', 61.7, 9.1, 62.0, 9.0),
    ('PMOD-7', 'Top Layer', 58.3, 10.5, 61.7, 9.1),
    ('PMOD-8', 'Bottom Layer', 61.13, 11.0, 62.3, 11.0), ('PMOD-8', 'Bottom Layer', 60.8, 11.33, 61.13, 11.0),
}
KEEP_V = {('PMOD-2', 60.4, 8.5), ('PMOD-10', 59.6, 14.6), ('PMOD-7', 58.3, 10.5), ('PMOD-7', 62.0, 9.0),
          ('PMOD-8', 62.3, 11.0)}
remove = [t for t in cur['tracks'] if t['net'] in NETS and (t['net'], t['layer'], t['x1'], t['y1'], t['x2'], t['y2']) not in KEEP_T]
remove_vias = [v for v in cur['vias'] if v['net'] in NETS and (v['net'], v['x'], v['y']) not in KEEP_V]
assert len(remove) + len(KEEP_T) == len([t for t in cur['tracks'] if t['net'] in NETS])


def path(net, layer, pts):
    return [{'net': net, 'layer': layer, 'w': W, 'x1': a[0], 'y1': a[1], 'x2': b[0], 'y2': b[1]} for a, b in zip(pts, pts[1:])]


def via(net, x, y, a, b, size=0.30, hole=0.15):
    return {'net': net, 'x': x, 'y': y, 'size': size, 'hole': hole, 'from': a, 'to': b}


T, L3, L4, B = 'Top Layer', 'L3-SIG', 'L4-SIG', 'Bottom Layer'
tracks, vias = [], []
# P1: Bottom stub, B-L5-L4 stack, L4 under J1-6/12 and up the column channel x 66.40
tracks += path('PMOD-1', B, [(63.45, 5.65), (63.85, 5.25)])
vias += [via('PMOD-1', 63.85, 5.25, 'L5-VCC3V3', B), via('PMOD-1', 63.85, 5.25, 'L4-SIG', 'L5-VCC3V3')]
tracks += path('PMOD-1', L4, [(63.85, 5.25), (64.15, 4.95), (66.4, 4.95), (66.4, 17.78), (65.13, 19.05)])
# P2: kept Bottom stub + full stack at (60.4, 8.5); Top to a Top-L2-L3-L4 stack; L4 west face to pad 2
tracks += path('PMOD-2', T, [(60.4, 8.5), (62.4, 8.3)])
vias += [via('PMOD-2', 62.4, 8.3, T, 'L2-GND'), via('PMOD-2', 62.4, 8.3, 'L2-GND', L3),
         via('PMOD-2', 62.4, 8.3, L3, L4, 0.27, 0.15)]
tracks += path('PMOD-2', L4, [(62.4, 8.3), (61.96, 8.74), (61.96, 11.21), (62.4, 11.65), (62.95, 11.65), (63.1, 11.8),
                              (63.1, 14.9), (63.6, 15.4), (64.71, 16.51), (65.13, 16.51)])
# P3: Bottom to a B-L5-L4-L3 stack in the free pocket at (63.10, 9.70); L3 up east of the VCC3V3 via to pad 3
tracks += path('PMOD-3', B, [(61.3999, 8.49), (61.95, 9.04), (62.3, 9.6), (63.1, 9.7)])
vias += [via('PMOD-3', 63.1, 9.7, 'L5-VCC3V3', B), via('PMOD-3', 63.1, 9.7, L4, 'L5-VCC3V3'),
         via('PMOD-3', 63.1, 9.7, L3, L4, 0.27, 0.15)]
tracks += path('PMOD-3', L3, [(63.1, 9.7), (63.94, 10.54), (63.94, 13.5), (64.41, 13.97), (65.13, 13.97)])
# P4: Bottom only
tracks += path('PMOD-4', B, [(63.45, 8.49), (63.9, 8.94), (63.9, 11.43), (65.13, 11.43)])
# P7: kept Bottom/through/Top/stack to (62.0, 9.0); L3 north between TDO and P8's via, east of the TDI via
tracks += path('PMOD-7', L3, [(62.0, 9.0), (61.96, 9.3), (61.96, 13.3), (62.55, 13.89), (63.16, 14.5), (63.16, 15.6),
                              (63.1, 15.9), (63.1, 17.2), (63.68, 17.78), (66.4, 17.78), (67.67, 19.05)])
# P8: kept Bottom stub + through via at (62.3, 11.0); L3 east, up x 63.755, gap 3/2, 45 deg to pad 8
tracks += path('PMOD-8', L3, [(62.3, 11.0), (63.2, 11.0), (63.755, 11.555), (63.755, 14.9), (64.095, 15.24), (66.4, 15.24),
                              (67.67, 16.51)])
# P9: Bottom only
tracks += path('PMOD-9', B, [(62.8501, 11.33), (62.8501, 12.0), (63.55, 12.0), (64.25, 12.7), (66.4, 12.7), (67.67, 13.97)])
# P10: kept Bottom stub + full stack at (59.6, 14.6); Top
tracks += path('PMOD-10', T, [(59.6, 14.6), (62.9, 14.6), (63.1, 14.4), (63.1, 10.6), (63.54, 10.16), (66.4, 10.16),
                              (67.67, 11.43)])
plan = {'remove': remove, 'remove_vias': remove_vias, 'tracks': tracks, 'vias': vias}
json.dump(plan, open(os.path.join(HERE, 'plan.json'), 'w'), indent=1)
print('remove %d tracks %d vias; add %d tracks %d vias' % (len(remove), len(remove_vias), len(tracks), len(vias)))
