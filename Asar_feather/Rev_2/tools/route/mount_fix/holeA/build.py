"""Hole A (2.54, 2.54) Level 1 mounting-hole fix, Asar Feather Rev 2 (board 9909beed). Read-only on the board.

    python build.py            (run from this folder; plain python)

Start = ../model_base.json (route_model.py of the saved board 9909beed, re-read and found identical 2026-12-02).
Design (NOTES.md has the reasoning):
  * the LED column LD3 / LD4 / LD5 moves +0.86 mm east as one block (x 5.53 -> 6.39, rows unchanged at y 3.03,
    4.33, 6.76), so LD3-A lands 2.600 from the hole centre and the column stays a column under the DONE label;
  * R136 turns from 90 to 180 at (2.28, 5.85): pad 1 (VCC3V3) at (2.58, 5.85), pad 2 (NetLD6_A) at (1.98, 5.85),
    its 4-record VCC3V3 microvia stack goes into pad 1;
  * the LED vias follow their pads (PGOOD pair and the two GND lasers by +0.86 x, same offset inside the pad);
    the CHRG laser pair goes INTO LD4-K at (6.95, 4.33) with a new L3 run; LD4_A gets one Top segment to its via;
    NetLD5_A gets one 45-degree Top segment R135-2 -> LD5-A;
  * the VU through via (USB 5 V feed to R26's 100k EN pull-up only) moves from (7.65, 4.825) to (8.15, 5.05),
    clear of the moved LD4-K; its L3 / L5 legs are re-laid straight from the (7.49, 4.15) stack and the Bottom
    0.4 mm feed gets a 0.55 mm extension from its old end.
Writes (this folder): parts.json, plan.json, silk.json, comps_after.json, model_parts.json, model_placed.json.
"""
import copy
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(HERE, '..', 'model_base.json')
COMPS = os.path.join(HERE, 'comps_base.json')      # comps_from_board.py of 9909beed (KiCad python, read-only)
S = json.load(open(BASE))
DX = 0.86                                           # column shift east
TOP = 'Top Layer'

# ---- parts ---------------------------------------------------------------------------------------------------------
def pads_of(ref):
    return {p['pad']: p for p in S['pads'] if p['ref'] == ref}


parts = []
for ref in ('LD3', 'LD4', 'LD5'):
    P = pads_of(ref)
    parts.append({'ref': ref,
                  'from': {'layer': 'Top', 'rot': 0, 'pads': {k: [p['x'], p['y']] for k, p in sorted(P.items())}},
                  'to': {'layer': 'Top', 'rot': 0, 'pads': {k: [round(p['x'] + DX, 4), p['y']] for k, p in sorted(P.items())}}})
P = pads_of('R136')
assert (P['1']['x'], P['1']['y'], P['2']['x'], P['2']['y']) == (1.98, 5.21, 1.98, 5.81)
parts.append({'ref': 'R136',
              'from': {'layer': 'Top', 'rot': 90, 'pads': {'1': [1.98, 5.21], '2': [1.98, 5.81]}},
              'to': {'layer': 'Top', 'rot': 180, 'pads': {'1': [2.58, 5.85], '2': [1.98, 5.85]}},
              'origin': {'from': [1.98, 5.51], 'to': [2.28, 5.85]}})

M = copy.deepcopy(S)
moves = {p['ref']: p for p in parts}
for p in M['pads']:
    mv = moves.get(p['ref'])
    if not mv:
        continue
    x, y = mv['to']['pads'][p['pad']]
    p['x'], p['y'] = x, y
    if mv['from']['rot'] % 180 != mv['to']['rot'] % 180:       # a quarter turn swaps the pad extent
        p['w'], p['h'] = p['h'], p['w']
json.dump(M, open(os.path.join(HERE, 'model_parts.json'), 'w'))

# ---- copper plan ---------------------------------------------------------------------------------------------------
def find_track(net, layer, a, b):
    hit = [t for t in S['tracks'] if t['net'] == net and t['layer'] == layer and
           ({(round(t['x1'], 4), round(t['y1'], 4)), (round(t['x2'], 4), round(t['y2'], 4))} == {a, b})]
    assert len(hit) == 1, (net, layer, a, b, len(hit))
    return hit[0]


def find_vias(net, x, y, n):
    hit = [v for v in S['vias'] if v['net'] == net and abs(v['x'] - x) < 1e-6 and abs(v['y'] - y) < 1e-6]
    assert len(hit) == n, (net, x, y, len(hit))
    return hit


RM_T = [('PWR_PGOODALL', TOP, (4.95, 3.375), (4.95, 3.4)),
        ('PWR_PGOODALL', 'L3-SIG', (4.95, 3.4), (4.95, 5.175)),
        ('PWR_PGOODALL', 'L3-SIG', (4.95, 5.175), (5.325, 5.55)),
        ('PWR_CHRG', TOP, (5.975, 4.675), (5.975, 4.7)),
        ('PWR_CHRG', 'L3-SIG', (5.975, 4.7), (5.525, 6.475)),
        ('LD4_A', TOP, (5.075, 4.675), (5.1, 4.7)),
        ('LD4_A', TOP, (5.1, 4.7), (5.425, 4.7)),
        ('LD4_A', TOP, (5.425, 4.7), (5.85, 5.125)),
        ('LD4_A', TOP, (5.85, 5.125), (6.325, 5.125)),
        ('NetLD5_A', TOP, (4.73, 5.81), (4.73, 6.76)),
        ('NetLD6_A', TOP, (1.98, 5.81), (1.98, 6.76)),
        ('VU', 'L3-SIG', (7.49, 4.15), (7.65, 4.825)),
        ('VU', 'L5-VCC3V3', (7.49, 4.15), (7.65, 4.825))]
rm = [find_track(*r) for r in RM_T]
RM_V = [('PWR_PGOODALL', 4.95, 3.4, 2), ('GND', 5.975, 2.675, 1), ('PWR_CHRG', 5.975, 4.7, 2), ('GND', 5.975, 6.4, 1),
        ('VCC3V3', 1.875, 5.1, 4), ('VU', 7.65, 4.825, 1)]
vrm = [v for r in RM_V for v in find_vias(*r)]

# new via positions: each removed via record re-used with its own size / hole / span (existing via types only)
VNEW = {('PWR_PGOODALL', 4.95, 3.4): (4.95 + DX, 3.4),       # same spot inside LD3-A as before
        ('GND', 5.975, 2.675): (5.975 + DX, 2.675),          # same spot inside LD3-K
        ('PWR_CHRG', 5.975, 4.7): (6.95, 4.33),              # into LD4-K (was beside it, under the old body edge)
        ('GND', 5.975, 6.4): (5.975 + DX, 6.4),              # same spot inside LD5-K
        ('VCC3V3', 1.875, 5.1): (2.58, 5.85),                # R136-1 pad centre
        ('VU', 7.65, 4.825): (8.15, 5.05)}                   # out of the moved LD4-K
vadd = []
for v in vrm:
    x, y = VNEW[(v['net'], v['x'], v['y'])]
    vadd.append(dict(v, x=round(x, 4), y=round(y, 4)))

W = 0.0762
add = [('PWR_PGOODALL', 'L3-SIG', W, (5.81, 3.4), (5.325, 3.885)),
       ('PWR_PGOODALL', 'L3-SIG', W, (5.325, 3.885), (5.325, 5.55)),
       ('PWR_CHRG', 'L3-SIG', W, (6.95, 4.33), (6.95, 5.05)),
       ('PWR_CHRG', 'L3-SIG', W, (6.95, 5.05), (5.525, 6.475)),
       ('LD4_A', TOP, W, (5.59, 4.39), (6.325, 5.125)),
       ('NetLD5_A', TOP, W, (4.73, 5.81), (5.59, 6.67)),
       ('NetLD6_A', TOP, W, (1.98, 5.85), (1.98, 6.76)),
       ('VU', 'L3-SIG', 0.25, (7.49, 4.15), (8.15, 5.05)),
       ('VU', 'L5-VCC3V3', 0.25, (7.49, 4.15), (8.15, 5.05)),
       ('VU', 'Bottom Layer', 0.4, (7.65, 4.825), (8.15, 5.05))]
tracks = [{'net': n, 'layer': l, 'w': w, 'x1': a[0], 'y1': a[1], 'x2': b[0], 'y2': b[1]} for n, l, w, a, b in add]
# widths as the nets already use: 0.0762 signal (as removed), VU 0.25 inner / 0.4 Bottom (as the legs they replace)
for t in tracks:
    same = [r['w'] for r in rm if r['net'] == t['net'] and r['layer'] == t['layer']]
    assert not same or t['w'] in same, t
plan = {'remove': rm, 'remove_vias': vrm, 'tracks': tracks,
        'vias': [{'net': v['net'], 'x': v['x'], 'y': v['y'], 'size': v['size'], 'hole': v['hole'],
                  'from': v['span'][0], 'to': v['span'][-1]} for v in vadd]}
json.dump(plan, open(os.path.join(HERE, 'plan.json'), 'w'), indent=1)
json.dump(parts, open(os.path.join(HERE, 'parts.json'), 'w'), indent=1)

P2 = copy.deepcopy(M)
P2['tracks'] = [t for t in P2['tracks'] if t not in rm] + copy.deepcopy(tracks)
P2['vias'] = [v for v in P2['vias'] if v not in vrm] + vadd
assert len(P2['tracks']) == len(S['tracks']) - len(rm) + len(tracks)
assert len(P2['vias']) == len(S['vias'])
json.dump(P2, open(os.path.join(HERE, 'model_placed.json'), 'w'))

# ---- comps for body_check: R136 turns 90 -> 180 ----------------------------------------------------------------------
D = json.load(open(COMPS))
for c in D['comps']:
    if c['ref'] == 'R136':
        assert c['rot'] == 90.0
        c['rot'] = 180.0
json.dump(D, open(os.path.join(HERE, 'comps_after.json'), 'w'), indent=0)

# ---- silkscreen -----------------------------------------------------------------------------------------------------
# The three LED cathode dots are arcs OWNED by LD3 / LD4 / LD5 (AsarLedDots.pas, pin1_dots): they ride with the
# component move; listed here so the merged script and the checks know where they end up. No free silk changes.
DOTS = {'LD3': (7.305, 2.655), 'LD4': (7.305, 3.955), 'LD5': (7.305, 6.385)}
silk = []
for ref, (x, y) in DOTS.items():
    silk.append({'op': 'move', 'kind': 'arc', 'layer': 'Top Overlay', 'owner': ref,
                 'old': {'x': x, 'y': y, 'r': 0.1, 'w': 0.2, 'sa': 0, 'ea': 360},
                 'new': {'x': round(x + DX, 4), 'y': y, 'r': 0.1, 'w': 0.2, 'sa': 0, 'ea': 360},
                 'why': 'cathode dot owned by %s: moves with the part (+%.2f x), K + (0.975, -0.375) as before; '
                        'no separate edit' % (ref, DX)})
silk.append({'op': 'none', 'kind': 'text', 'layer': 'Top Overlay',
             'old': {'text': 'DONE', 'x': 4.955, 'y': 7.56, 'h': 0.8, 'w': 0.15, 'rot': 0},
             'new': {'text': 'DONE', 'x': 4.955, 'y': 7.56, 'h': 0.8, 'w': 0.15, 'rot': 0},
             'why': 'free text kept: its ink (4.88-7.96) now centres on LD5 (6.39); y gap to LD5 unchanged'})
silk.append({'op': 'none', 'kind': 'text', 'layer': 'Top Overlay',
             'old': {'text': 'RXTX', 'x': 1.18, 'y': 4.335, 'h': 0.8, 'w': 0.15, 'rot': 90},
             'new': {'text': 'RXTX', 'x': 1.18, 'y': 4.335, 'h': 0.8, 'w': 0.15, 'rot': 90},
             'why': 'free text kept beside LD6 (LD6 does not move); R136 pads now 0.50 east of its box'})
silk.append({'op': 'none', 'kind': 'nameon/commenton',
             'why': 'LD3, LD4, LD5, R136 keep NameOn/CommentOn as they are (all hidden); their hidden texts move with the parts'})
json.dump(silk, open(os.path.join(HERE, 'silk.json'), 'w'), indent=1)
print('parts %d; plan: remove %d tracks + %d vias, add %d tracks + %d vias' % (
    len(parts), len(rm), len(vrm), len(tracks), len(vadd)))
