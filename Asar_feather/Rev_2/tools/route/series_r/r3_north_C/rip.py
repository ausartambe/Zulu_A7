"""Rip set + hand seeds for the north corridor (approach C).

RIP (approved list): D0-D7, A2, A3, BS1, LDQM, RAS#, WE#, A0, A1 (needed: their L3/L4 runs at y 13.9-14.0 block the gap) -- everything except the U1 ball-field escape (the via-in-pad
stack at the ball and the escape tracks inside KEEP box); SD-CMD -- both corridor branches (U1 escape end x 29.0 ->
R35-1, R35-1 -> the L3/L4/L5/Bottom stack at (37.645, 12.62) next to X3); CHAN20 -- from the U1 field (x 27.6) to
(35.30, 18.00) on its own L3 diagonal y = x - 17.3 (the rest of the diagonal is re-laid on the same line); FLASH-D01
-- its Top V detour between the U1 field (28.775, 13.675) and its via (31.575, 13.45); the C143-2 GND hop (two
stacks + L4 strap at y 15.2).

HAND SEEDS (fixed during routing): the 8 SDRAM-Dn stubs (place.py), short 0/45/90 extensions of the kept escapes out
of the U1 ball field to x 29.30 (the router's 0.025 raster cannot work the 0.5 mm lanes), the re-laid CHAN20 diagonal.
    python rip.py   -> rip.json, hand.json, model_route.json (model_parts - rip + hand)"""
from common import *
import place

M = load(os.path.join(HERE, 'model_parts.json'))
DEF = (19.0, 29.06, 12.0, 16.07)
KEEP = {'D1': None, 'A3': None, 'D5': None, 'D6': (19.0, 28.3, 12.0, 17.2), 'D7': (19.0, 29.13, 12.0, 16.07),
        'BS1': (19.0, 29.06, 12.0, 17.3), 'WE#': (19.0, 29.43, 12.0, 16.07)}


def inbox(x, y, b):
    return b is not None and b[0] <= x <= b[1] and b[2] <= y <= b[3]


remove, remove_vias = [], []
for n in RIPNETS:
    b = KEEP.get(n, DEF)
    for t in M['tracks']:
        if t['net'] == n and not (inbox(t['x1'], t['y1'], b) and inbox(t['x2'], t['y2'], b)):
            remove.append(t)
    for v in M['vias']:
        if v['net'] == n and not inbox(v['x'], v['y'], b):
            remove_vias.append(v)
# D1 / A3 / D5: nothing of the net is inside the field except the ball -> every via must be outside (checked)
# SD-CMD: everything east of x 29.0 except the X3-side stack (37.645, 12.62) and its Bottom stub
for t in M['tracks']:
    if t['net'] == 'SD-CMD' and min(t['x1'], t['x2']) >= 29.0 - 1e-6 and not (t['layer'] == BOT and min(t['x1'], t['x2']) > 37.6):
        remove.append(t)
for v in M['vias']:
    if v['net'] == 'SD-CMD' and v['x'] > 29.0 and abs(v['x'] - 37.645) > 1e-3:
        remove_vias.append(v)
# CHAN20: corridor part (x >= 27.598 on L3), the diagonal included
for t in M['tracks']:
    if t['net'] == 'CHAN20' and t['layer'] == L3 and min(t['x1'], t['x2']) >= 27.598 - 1e-6 and 27.61 < max(t['x1'], t['x2']) <= 38.33:
        remove.append(t)
# CHAN20: its last kept field segment (27.225, 16.075)-(27.6, 15.725) is re-laid at 45 deg onto the y 15.736 lane
for t in M['tracks']:
    if t['net'] == 'CHAN20' and t['layer'] == L3 and {(t['x1'], t['y1']), (t['x2'], t['y2'])} == {(27.225, 16.075), (27.6, 15.725)}:
        remove.append(t)
# FLASH-D01 V detour
for t in M['tracks']:
    if t['net'] == 'FLASH-D01' and t['layer'] == T and 28.77 <= min(t['x1'], t['x2']) and max(t['x1'], t['x2']) <= 31.58 \
            and 13.4 < min(t['y1'], t['y2']) and max(t['y1'], t['y2']) < 14.3:
        remove.append(t)
# C143-2 GND hop
for t in M['tracks']:
    if t['net'] == 'GND' and t['layer'] == L4 and abs(t['y1'] - 15.2) < 1e-6 and abs(t['y2'] - 15.2) < 1e-6 and \
            31.69 < min(t['x1'], t['x2']) < 31.71:
        remove.append(t)
for v in M['vias']:
    if v['net'] == 'GND' and abs(v['y'] - 15.2) < 1e-6 and (abs(v['x'] - 31.7) < 1e-6 or abs(v['x'] - 32.0999) < 1e-4):
        remove_vias.append(v)

# ---- hand seeds
ht, hv = [], []
for b, pts in place.stubs().items():
    ht += path('SDRAM-D%d' % b, pts, T)
X = 29.30
EXT = [('D0', L3, [(28.80, 15.125), (X, 15.125)]),
       ('D2', T, [(29.025, 15.675), (X, 15.675)]),
       ('A2', L3, [(28.45, 14.875), (X, 14.875)]),
       ('RAS#', L4, [(29.025, 14.875), (X, 14.875)]),
       ('LDQM', L4, [(27.50, 15.825), (X, 15.825)]),
       ('SD-CMD', T, [(29.00, 14.675), (X, 14.675)]),
       ('CHAN20', L3, [(27.225, 16.075), (27.564, 15.736), (X, 15.736)]),
       ('FLASH-D01', T, [(28.775, 13.675), (X, 13.675)]),
       ('A0', L3, [(29.05, 14.20), (X, 14.20)]),
       ('A1', L4, [(29.05, 14.20), (X, 14.20)]),
       ('D3', T, [(28.65, 16.05), (28.80, 16.20), (29.10, 16.20)]),
       ('D5', T, [(27.90, 15.93), (28.39, 16.42), (29.10, 16.42)])]
for n, l, pts in EXT:
    ht += path(n, pts, l)
ht += path('CHAN20', [(35.30, 18.00), (38.325, 21.025)], L3, 0.0762)
for t in ht:
    if t['net'] in ('CHAN20', 'FLASH-D01', 'SD-CMD'):
        t['w'] = 0.0762

rk = {tk(t) for t in remove}
assert len(rk) == len(remove), 'duplicate removes'
rv = {vk(v) for v in remove_vias}
assert len(rv) == len(remove_vias)
save({'remove': remove, 'remove_vias': [dict(v, **{'from': v['span'][0], 'to': v['span'][-1]}) for v in remove_vias]},
     os.path.join(HERE, 'rip.json'), 0)
save({'tracks': ht, 'vias': hv}, os.path.join(HERE, 'hand.json'), 0)
R = load(os.path.join(HERE, 'model_parts.json'))
R['tracks'] = [t for t in R['tracks'] if tk(t) not in rk] + ht
R['vias'] = [v for v in R['vias'] if vk(v) not in rv] + [dict(v, span=vspan(v)) for v in hv]
save(R, os.path.join(HERE, 'model_route.json'))
from collections import Counter
print('remove tracks', len(remove), dict(Counter(t['net'] for t in remove)))
print('remove vias', len(remove_vias), dict(Counter(v['net'] for v in remove_vias)))
print('kept of ripped nets:')
for n in RIPNETS + PARTIAL:
    kt = [t for t in R['tracks'] if t['net'] == n and tk(t) not in {tk(h) for h in ht}]
    kv = [v for v in R['vias'] if v['net'] == n]
    print('  %-10s tracks %3d vias %2d' % (n, len(kt), len(kv)))
print('hand tracks', len(ht))
