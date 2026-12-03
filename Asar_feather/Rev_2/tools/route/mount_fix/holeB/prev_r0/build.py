"""Hole B (2.54, 20.32) Level 1 mounting-hole fix on Asar Rev 2 -- the gated delta (2026-12-02).

    python build.py            (run from this folder; reads ../model_base.json, writes the files below)

Start = ../model_base.json (route_model.py of the saved board, MD5 9909beed). Nothing here touches the board.

Part moves (pad centres board-relative, y up):
  U10  Top     (5.45, 19.00) rot 0   -> (3.60, 16.70) rot 90   south of the hole, between it and the micro-B shell
  C168 Bottom  (4.125, 18.31) rot 0  -> (2.35, 15.95) rot 0    tangential, r 3.88 (was 1.52 from the hole centre)
  C161 Bottom  (3.35, 17.05) rot 0   -> (2.65, 17.10) rot 0    tangential, r 2.78
Copper (plan.json, emit_copper format):
  U10    its 13 old lasers and 4 Top / 4 L3 EE stubs out; 4 EE Top-L2 + L2-L3 0.25/0.10 stacks in pads 1-4
         (staggered in x so the L2 antipads do not merge), the VCC3V3 4-stack in pad 8, a GND Top-L2 laser in pad 5,
         4 short L3 hook-ups onto the existing EE runs.
  VU     the through via (4.25, 16.275) and the west Top trunk (to (8.05, 16.925)) out; the Bottom feed from C149-2
         now runs on the Bottom straight to U8-1's VU through via (8.36, 15.17): 0.4 up x 3.95 to y 15.2, then 0.3 east.
  C168   old GND vias / stubs and FB1 stub out; GND through via (0.60, 15.95) + 0.3 stub; FB1 0.0762 Bottom run up the
         channel x 4.30 (between C161 and R103) and over to L9-2.
  C161   old GND through via, GND laser and the L5 GND link out; GND through via (1.20, 17.10) + 0.3 stub; C161-2 joins
         the existing CLPROG stack (3.925, 16.675) with a 0.0762 Bottom stub (the L4 CLPROG route is unchanged).
  FB3    the 12-segment masked Bottom loop (r 2.51) out; L5-Bot + L4-L5 stack at (6.65, 21.60) beside R115-2, a
         0.0762 Bottom stub into R115-2, and an L4 run to C164-1's existing FB3 stack (5.45, 19.15).
Writes model_parts.json (base + part moves), plan.json, model_placed.json, parts.json, silk.json, comps_after.json.
"""
import copy
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(HERE, '..', 'model_base.json')
COMPS = os.path.join(HERE, '..', '..', 'body_gate', 'comps.json')
S = json.load(open(BASE))

# ---------------------------------------------------------------- parts
MOVES = {  # ref: (side, old centre, old rot, new centre, new rot)
    'U10': ('Top', (5.45, 19.00), 0, (3.60, 16.70), 90),
    'C168': ('Bottom', (4.125, 18.31), 0, (2.35, 15.95), 0),
    'C161': ('Bottom', (3.35, 17.05), 0, (2.65, 17.10), 0),
}


def rot(dx, dy, a):
    c, s = round(math.cos(math.radians(a)), 12), round(math.sin(math.radians(a)), 12)
    return dx * c - dy * s, dx * s + dy * c


M = copy.deepcopy(S)
parts = []
for ref, (side, (ox, oy), orot, (nx, ny), nrot) in MOVES.items():
    ps = [p for p in M['pads'] if p['ref'] == ref]
    assert ps and all(p['layers'] == [side + ' Layer'] for p in ps), ref
    frm = {'layer': side, 'rot': orot, 'pads': {}}
    to = {'layer': side, 'rot': nrot, 'pads': {}}
    for p in ps:
        frm['pads'][p['pad']] = [p['x'], p['y']]
        dx, dy = rot(p['x'] - ox, p['y'] - oy, nrot - orot)
        p['x'], p['y'] = round(nx + dx, 4), round(ny + dy, 4)
        if (nrot - orot) % 180 == 90:
            p['w'], p['h'] = p['h'], p['w']
        to['pads'][p['pad']] = [p['x'], p['y']]
    parts.append({'ref': ref, 'from': frm, 'to': to,
                  'origin_from': [ox, oy], 'origin_to': [nx, ny]})
json.dump(M, open(os.path.join(HERE, 'model_parts.json'), 'w'))
json.dump(parts, open(os.path.join(HERE, 'parts.json'), 'w'), indent=1)

C = json.load(open(COMPS))
for c in C['comps']:
    if c['ref'] in MOVES:
        c['rot'] = float(MOVES[c['ref']][4])
json.dump(C, open(os.path.join(HERE, 'comps_after.json'), 'w'), indent=0)

# ---------------------------------------------------------------- copper
def take_t(net, layer, x1, y1, x2, y2):
    hit = [t for t in S['tracks'] if t['net'] == net and t['layer'] == layer and (
        abs(t['x1'] - x1) + abs(t['y1'] - y1) + abs(t['x2'] - x2) + abs(t['y2'] - y2) < 1e-6 or
        abs(t['x1'] - x2) + abs(t['y1'] - y2) + abs(t['x2'] - x1) + abs(t['y2'] - y1) < 1e-6)]
    assert len(hit) == 1, (net, layer, x1, y1, x2, y2, len(hit))
    return hit[0]


def take_v(net, x, y, n):
    hit = [v for v in S['vias'] if v['net'] == net and abs(v['x'] - x) < 1e-6 and abs(v['y'] - y) < 1e-6]
    assert len(hit) == n, (net, x, y, len(hit))
    return hit


TOP, L3, L4, L5, BOT = 'Top Layer', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer'
rm = []
# U10's old fan-out
rm += [take_t('EE-CS', TOP, 4.775, 17.225, 4.875, 17.025), take_t('EE-CS', TOP, 4.875, 17.0, 4.875, 17.025),
       take_t('EE-CS', TOP, 4.875, 17.0, 5.075, 16.8), take_t('EE-DATA', TOP, 5.775, 17.3, 5.8, 17.3),
       take_t('EE-CS', L3, 5.075, 16.8, 5.525, 15.55), take_t('EE-CLK', L3, 5.275, 17.225, 7.0, 16.45),
       take_t('EE-DATA-DO', L3, 6.2, 17.575, 6.225, 17.55)]
# VU: west Top trunk and the Bottom stub into its via
for a, b in [((4.25, 16.275), (5.2, 16.275)), ((5.2, 16.275), (5.5, 16.575)), ((5.5, 16.575), (5.525, 16.575)),
             ((5.525, 16.575), (5.55, 16.6)), ((5.55, 16.6), (5.575, 16.6)), ((5.575, 16.6), (5.6, 16.625)),
             ((5.6, 16.625), (8.05, 16.925))]:
    rm.append(take_t('VU', TOP, *a, *b))
for a, b in [((3.95, 13.825), (3.95, 15.825)), ((3.95, 15.825), (4.225, 16.225)), ((4.225, 16.225), (4.25, 16.25)),
             ((4.25, 16.25), (4.25, 16.275))]:
    rm.append(take_t('VU', BOT, *a, *b))
# C168 / C161 own copper
rm += [take_t('GND', BOT, 2.465, 18.0, 2.875, 18.0), take_t('GND', BOT, 3.795, 17.88, 4.1, 17.785),
       take_t('GND', BOT, 3.02, 16.63, 3.325, 16.6), take_t('PWR_FB1', BOT, 5.4, 18.75, 5.975, 19.05),
       take_t('GND', L5, 2.925, 16.9, 3.325, 16.6)]
# FB3 masked Bottom loop, C164-1 -> R115-2
FB3LOOP = [(5.275, 19.35), (5.25, 19.45), (5.075, 19.625), (5.075, 20.075), (5.275, 21.175), (5.375, 21.35),
           (5.625, 21.6), (5.625, 21.625), (5.65, 21.65), (5.65, 21.675), (5.85, 21.875), (6.75, 21.875), (6.95, 21.725)]
for a, b in zip(FB3LOOP, FB3LOOP[1:]):
    rm.append(take_t('PWR_FB3', BOT, *a, *b))
assert len({id(t) for t in rm}) == len(rm)

rmv = []
rmv += take_v('EE-CS', 5.075, 16.8, 2) + take_v('EE-CLK', 5.275, 17.225, 2) + take_v('EE-DATA', 5.8, 17.3, 2)
rmv += take_v('EE-DATA-DO', 6.2, 17.575, 2) + take_v('VCC3V3', 4.6, 20.125, 4) + take_v('GND', 6.1, 20.125, 1)
rmv += take_v('GND', 2.465, 18.0, 1) + take_v('GND', 4.1, 17.785, 1) + take_v('GND', 3.325, 16.6, 1)
rmv += take_v('GND', 2.925, 16.9, 1) + take_v('VU', 4.25, 16.275, 1)
assert len({id(v) for v in rmv}) == len(rmv)

tracks, vias = [], []


def T(net, layer, w, pts):
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        tracks.append({'net': net, 'layer': layer, 'w': w, 'x1': x1, 'y1': y1, 'x2': x2, 'y2': y2})


def V(net, x, y, size, hole, frm, to):
    vias.append({'net': net, 'x': x, 'y': y, 'size': size, 'hole': hole, 'from': frm, 'to': to})


def stack(net, x, y, levels):
    for size, hole, frm, to in levels:
        V(net, x, y, size, hole, frm, to)


W = 0.0762
EE = [('EE-CS', 4.85, 15.95), ('EE-CLK', 5.25, 16.45), ('EE-DATA', 4.85, 16.95), ('EE-DATA-DO', 5.25, 17.45)]
for net, x, y in EE:   # 0.25/0.10 Top-L2 + L2-L3, the type of U10's old EE-DATA-DO stack
    stack(net, x, y, [(0.25, 0.10, TOP, 'L2-GND'), (0.25, 0.10, 'L2-GND', L3)])
# U10-8 VCC3V3: the old pad-8 stack, level for level; U10-5 GND: the old 0.30/0.15 Top-L2
stack('VCC3V3', 2.0, 15.95, [(0.3, 0.15, TOP, 'L2-GND'), (0.3, 0.15, 'L2-GND', L3), (0.27, 0.15, L3, L4),
                            (0.3, 0.15, L4, L5)])
V('GND', 2.0, 17.45, 0.3, 0.15, TOP, 'L2-GND')
T('EE-CS', L3, W, [(4.85, 15.95), (5.525, 15.55)])
T('EE-CLK', L3, W, [(5.25, 16.45), (7.0, 16.45)])
T('EE-DATA', L3, W, [(4.85, 16.95), (5.45, 16.95), (5.8, 17.3)])
T('EE-DATA-DO', L3, W, [(5.25, 17.45), (5.35, 17.55), (6.225, 17.55)])
# VU on the Bottom, C149-2 -> U8-1's through via
T('VU', BOT, 0.4, [(3.95, 13.825), (3.95, 15.2)])
T('VU', BOT, 0.3, [(3.95, 15.2), (8.21, 15.2), (8.36, 15.17)])
# C168 / C161
V('GND', 0.60, 15.95, 0.35, 0.20, TOP, BOT)
T('GND', BOT, 0.3, [(0.60, 15.95), (1.20, 15.95)])
V('GND', 1.20, 17.10, 0.35, 0.20, TOP, BOT)
T('GND', BOT, 0.3, [(1.20, 17.10), (1.80, 17.10)])
T('PWR_FB1', BOT, W, [(3.50, 15.95), (4.30, 15.95), (4.30, 17.75), (5.00, 18.45), (6.00, 18.45), (6.50, 18.95)])
T('PWR_CLPROG', BOT, W, [(3.55, 16.75), (3.925, 16.675)])
# FB3 link to L4
stack('PWR_FB3', 6.65, 21.60, [(0.3, 0.15, L5, BOT), (0.3, 0.15, L4, L5)])
T('PWR_FB3', BOT, W, [(6.65, 21.60), (7.05, 21.625)])
T('PWR_FB3', L4, W, [(6.65, 21.60), (5.15, 20.10), (5.15, 19.45), (5.45, 19.15)])

plan = {'remove': rm, 'remove_vias': rmv, 'tracks': tracks, 'vias': vias}
json.dump(plan, open(os.path.join(HERE, 'plan.json'), 'w'), indent=1)

STACK = [TOP, 'L2-GND', L3, L4, L5, BOT]
P = copy.deepcopy(M)
rmk = [json.dumps(t, sort_keys=True) for t in rm]
P['tracks'] = [t for t in P['tracks'] if json.dumps(t, sort_keys=True) not in rmk] + [dict(t) for t in tracks]
assert len(P['tracks']) == len(M['tracks']) - len(rm) + len(tracks)
rvk = [json.dumps(v, sort_keys=True) for v in rmv]
P['vias'] = [v for v in P['vias'] if json.dumps(v, sort_keys=True) not in rvk] + [
    {'net': v['net'], 'x': v['x'], 'y': v['y'], 'size': v['size'], 'hole': v['hole'],
     'span': STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]} for v in vias]
assert len(P['vias']) == len(M['vias']) - len(rmv) + len(vias)
json.dump(P, open(os.path.join(HERE, 'model_placed.json'), 'w'))

# ---------------------------------------------------------------- silk
# U10's pin-1 tick is a footprint primitive: it moves with U10 (no op). Only the free 'X1' legend, which the new U10
# body covers, moves: anchor (2.25, 17.35) -> (5.00, 14.00), east of X1's MP1 shell tab (ink box 4.925..6.142 x
# 13.925..14.875).
tick_old = [(4.15, 17.35), (4.15, 17.55)]
ox, oy = MOVES['U10'][1]
nx, ny = MOVES['U10'][3]
tick_new = [tuple(round(c, 4) for c in (nx + rot(x - ox, y - oy, 90)[0], ny + rot(x - ox, y - oy, 90)[1])) for x, y in tick_old]
silk = [
    {'op': 'move', 'kind': 'text', 'layer': 'Top Overlay', 'owner': None,
     'old': {'text': 'X1', 'x': 2.25, 'y': 17.35, 'h': 0.8, 'stroke': 0.15, 'rot': 0.0},
     'new': {'text': 'X1', 'x': 5.00, 'y': 14.00, 'h': 0.8, 'stroke': 0.15, 'rot': 0.0},
     'why': "free 'X1' legend: the moved U10 body covers its old spot; new spot is beside X1's MP1 shell tab"},
    {'op': 'follows_part', 'kind': 'track', 'layer': 'Top Overlay', 'owner': 'U10',
     'old': {'x1': tick_old[0][0], 'y1': tick_old[0][1], 'x2': tick_old[1][0], 'y2': tick_old[1][1], 'w': 0.15},
     'new': {'x1': tick_new[0][0], 'y1': tick_new[0][1], 'x2': tick_new[1][0], 'y2': tick_new[1][1], 'w': 0.15},
     'why': "U10's footprint pin-1 tick (its polarity mark) moves with the part; no edit, listed for the silk checks"},
    {'op': 'none', 'kind': 'text', 'layer': 'Top/Bottom Overlay', 'owner': 'U10, C168, C161',
     'why': 'designators and comments of U10, C168 and C161 are hidden (NAMEON/COMMENTON FALSE); leave them hidden'},
]
json.dump(silk, open(os.path.join(HERE, 'silk.json'), 'w'), indent=1)
print('parts', [p['ref'] for p in parts])
print('plan: remove %d tracks, %d vias; add %d tracks, %d vias' % (len(rm), len(rmv), len(tracks), len(vias)))
print('U10 tick ->', tick_new)
