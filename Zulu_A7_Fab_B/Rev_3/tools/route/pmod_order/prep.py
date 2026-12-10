"""Fab B Rev 2, 2026-12-07: J1 (Pmod 2x6) pad order -> the schematic / Digilent Pmod order.

    python tools/route/pmod_order/prep.py        (from the revision folder)

base_cur.json is route_model.py's extract of board md5 4731c5d2 (identical to tools/route/release_gate/model.json).
J1 sits at (66.40, 12.70) rot 90. Today pins 1-6 run SOUTH -> NORTH in the inner column (x 65.13) and 7-12 SOUTH ->
NORTH in the edge column (x 67.67): the mirror image of the schematic and of the Pmod host pin-out. The fix mirrors
J1's pads about the part's own y axis (board y' = 25.40 - y): every pad keeps its name, net and shape (pad 1 stays
the square one) and only its position changes. Pin 1 then sits at the NORTH of the inner column and 7 beside it in
the edge column.

Writes:
  base_new.json   base_cur with J1's pads mirrored and every track/via of the eight PMOD-n nets removed
  rip.json        the removed copper (removal keys of board 4731c5d2)
  j1_pads.json    old -> new position of each J1 pad (input to FabB_J1Mirror.pas)
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
NETS = ['PMOD-%d' % i for i in (1, 2, 3, 4, 7, 8, 9, 10)]
CY = 12.70

M = json.load(open(os.path.join(HERE, 'base_cur.json')))
j1 = [p for p in M['pads'] if p['ref'] == 'J1']
assert len(j1) == 12
moves = []
for p in sorted(j1, key=lambda p: int(p['pad'])):
    n = int(p['pad'])
    col = 65.13 if n <= 6 else 67.67
    old_y = 6.35 + 2.54 * ((n - 1) % 6)
    assert abs(p['x'] - col) < 1e-3 and abs(p['y'] - old_y) < 1e-3, p
    new_y = round(2 * CY - p['y'], 4)
    moves.append({'pad': p['pad'], 'net': p['net'], 'x': p['x'], 'y_old': p['y'], 'y_new': new_y})
    p['y'] = new_y
for n in NETS:
    refs = sorted({(p['ref'], p['pad']) for p in M['pads'] if p['net'] == n})
    assert len(refs) == 2 and refs[0][0] == 'J1' and refs[1][0].startswith('R'), (n, refs)
rip = {'remove': [t for t in M['tracks'] if t['net'] in NETS],
       'remove_vias': [v for v in M['vias'] if v['net'] in NETS], 'tracks': [], 'vias': []}
M['tracks'] = [t for t in M['tracks'] if t['net'] not in NETS]
M['vias'] = [v for v in M['vias'] if v['net'] not in NETS]
json.dump(M, open(os.path.join(HERE, 'base_new.json'), 'w'))
json.dump(rip, open(os.path.join(HERE, 'rip.json'), 'w'), indent=1)
json.dump(moves, open(os.path.join(HERE, 'j1_pads.json'), 'w'), indent=1)
print('ripped %d tracks, %d vias on %d nets' % (len(rip['remove']), len(rip['remove_vias']), len(NETS)))
for mv in moves:
    print('J1-%-2s %-8s x %.2f  y %.2f -> %.2f' % (mv['pad'], mv['net'], mv['x'], mv['y_old'], mv['y_new']))
