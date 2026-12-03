"""Mounting-hole Level 1 fix, HOLE D (48.26, 20.32), Asar Rev 2 (board 9909beed).  Read-only on the board.

    cd tools/route/mount_fix/holeD && python build.py

Start = ../model_base.json (route_model.py of the saved 9909beed board).  Level 1: nothing (copper of any kind, or a
component body at nominal or maximum tolerance) inside r 2.50 of the hole centre on either outer layer.

Part moves (no rotation, no flip; comps.json unchanged, so no comps_after.json):
  U4  W25Q128JVPIQ WSON-8 6x5, Top  (44.30, 15.60, 0)    -> (43.75, 15.60, 0)    0.55 mm due west
      body corner (47.30, 18.10) 2.419 -> (46.75, 18.10) 2.685 nominal; 2.615 at the 6.1 x 5.1 maximum body
      (the study's 0.40 gives 2.604 / 2.535; 0.55 keeps >= 2.60 at maximum tolerance, i.e. covers screw play and
      hole position as well, for a 5-segment CCLK re-lay in U4's own east channel)
  C11 0.1 uF 0402 (U4 VCC bypass), Top (48.95, 17.505, 180) -> (48.60, 17.00, 180)  0.35 W, 0.505 S (it follows U4-8),
      still TANGENTIAL to the hole (long axis along x, C11 sits 6 deg off due south of the hole); C11-2 VCC3V3
      2.365 -> 2.870, C11-1 GND 2.564 -> 2.940; U4-8 -> C11-2 run 1.150 -> 1.441 mm; C11-2 keeps 0.50 mm of bare
      laminate to the U4-7 / U4-8 toes (paste and AOI margin to the FLASH-D03 pad)
Copper (nets VCC3V3, GND, FLASH-D02, FPGA-CCLK; laser and through-via counts both net 0):
  * C11 VCC: U4-8 -> C11-2 0.40 Top track re-laid (pad centre to pad centre);
  * C11 GND dog-bone: C11-1 -> new Top-L2 laser 0.30/0.15 at (49.25, 16.25), 0.75 S of the pad centre (was (49.60,
    18.35), 0.845 N, 2.23 from the hole);
  * X3-G3 GND feed: through via 0.35/0.20 (46.275, 16.75) -> (45.75, 16.72), centred between the EP and U4-7 (left in
    place it would sit 0.09 from the moved U4-7 FLASH-D03 copper and 0.04 from its mask opening: an unplugged tented
    through via that close to a data pad is a solder-wicking short risk), and its 0.20 Bottom stub into X3-G3;
  * FLASH-D02: through via (40.695, 14.75) -> (40.335, 14.331) (the old one would sit in the moved U4-3: a through via
    in a pad).  The new site is ON the old L4 line (sub-segment), equidistant from U4-3 and U4-4;
  * FPGA-CCLK, west: the Top-L2 + L2-L3 laser pair (42.15, 13.325) -> (41.85, 13.225) (the old land would sit 0.025 from the
    moved EP, under the 0.0762 rule); the Top approach is straightened (the 3-segment jog and the run 0.082 under U4-4's GND pad go);
  * FPGA-CCLK, east: the run under the EP edge drops from y 13.375 to 13.25 (EP gap 0.087 -> 0.212) and the climb to
    U4-6 moves from x 46.075 to 45.75, the centre of the EP / U4-5 channel (the moved U4-5 would overlap x 46.075).
Writes model_parts.json (base + part moves), plan.json (emit_copper format), parts.json, silk.json, model_placed.json.
"""
import copy
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(HERE, '..', 'model_base.json')
TOP, L2, L3, L4, BOT = 'Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'Bottom Layer'

MOVES = {'U4': (-0.55, 0.0), 'C11': (-0.35, -0.505)}
SIDE_ROT = {'U4': ('Top', 0.0), 'C11': ('Top', 180.0)}
ORIGIN = {'U4': (44.30, 15.60), 'C11': (48.95, 17.505)}   # board-relative component origins on 9909beed (= pad centroids)

# (net, layer, w, x1, y1, x2, y2) -- each must exist exactly once in model_base.json
REMOVE = [
    ('VCC3V3', TOP, 0.4, 47.15, 17.505, 48.3, 17.505),          # U4-8 -> C11-2 (old C11 site)
    ('GND', TOP, 0.4, 49.6, 17.505, 49.6, 18.35),               # C11-1 dog-bone, 2.18 from the hole
    ('GND', BOT, 0.2, 46.275, 16.75, 46.275, 17.105),           # X3-G3 feed stub
    ('FLASH-D02', TOP, 0.0762, 40.695, 14.75, 40.9881, 14.7531),
    ('FLASH-D02', L4, 0.0762, 38.675, 12.4, 40.695, 14.75),
    ('FPGA-CCLK', TOP, 0.0762, 41.175, 13.225, 41.275, 13.325),
    ('FPGA-CCLK', TOP, 0.0762, 41.275, 13.325, 42.0, 13.325),
    ('FPGA-CCLK', TOP, 0.0762, 42.0, 13.325, 42.05, 13.375),
    ('FPGA-CCLK', TOP, 0.0762, 42.05, 13.375, 42.075, 13.375),
    ('FPGA-CCLK', TOP, 0.0762, 42.075, 13.375, 42.15, 13.325),
    ('FPGA-CCLK', L3, 0.0762, 42.15, 13.325, 43.15, 13.25),
    ('FPGA-CCLK', TOP, 0.0762, 43.15, 13.25, 43.15, 13.375),        # east: stub up from the (43.15, 13.25) lasers
    ('FPGA-CCLK', TOP, 0.0762, 43.1597, 13.375, 46.0, 13.375),      # run 0.087 under the EP edge
    ('FPGA-CCLK', TOP, 0.0762, 46.0, 13.375, 46.075, 13.45),
    ('FPGA-CCLK', TOP, 0.0762, 46.075, 13.45, 46.075, 14.1),        # would overlap the moved U4-5
    ('FPGA-CCLK', TOP, 0.0762, 46.075, 14.1, 46.75, 14.775),        # into U4-6
]
# (net, x, y, size, hole, first layer, last layer) -- each must exist exactly once in model_base.json
REMOVE_VIAS = [
    ('GND', 49.6, 18.35, 0.3, 0.15, TOP, L2),
    ('GND', 46.275, 16.75, 0.35, 0.2, TOP, BOT),
    ('FLASH-D02', 40.695, 14.75, 0.35, 0.2, TOP, BOT),
    ('FPGA-CCLK', 42.15, 13.325, 0.3, 0.15, TOP, L2),
    ('FPGA-CCLK', 42.15, 13.325, 0.3, 0.15, L2, L3),
]
ADD = [
    ('VCC3V3', TOP, 0.4, 46.60, 17.505, 47.95, 17.00),         # U4-8 centre -> C11-2 centre (1.441)
    ('GND', TOP, 0.4, 49.25, 17.00, 49.25, 16.25),              # C11-1 centre -> new GND laser (0.75)
    ('GND', BOT, 0.2, 45.75, 16.72, 46.375, 17.345),            # new thru via -> inside X3-G3 (45 deg)
    ('FLASH-D02', TOP, 0.0762, 40.335, 14.331, 40.835, 14.831),  # new thru via -> inside U4-3 (moved), 45 deg
    ('FLASH-D02', L4, 0.0762, 38.675, 12.4, 40.335, 14.331),    # sub-segment of the old L4 line
    ('FPGA-CCLK', TOP, 0.0762, 41.175, 13.225, 41.85, 13.225),
    ('FPGA-CCLK', L3, 0.0762, 41.85, 13.225, 43.15, 13.25),
    ('FPGA-CCLK', TOP, 0.0762, 43.15, 13.25, 45.60, 13.25),     # from the (43.15, 13.25) lasers, 0.212 under the EP
    ('FPGA-CCLK', TOP, 0.0762, 45.60, 13.25, 45.75, 13.40),
    ('FPGA-CCLK', TOP, 0.0762, 45.75, 13.40, 45.75, 14.10),     # channel centre: 0.262 to the EP and U4-5 openings
    ('FPGA-CCLK', TOP, 0.0762, 45.75, 14.10, 46.60, 14.95),     # into U4-6 (moved)
]
ADD_VIAS = [
    ('GND', 49.25, 16.25, 0.3, 0.15, TOP, L2),
    ('GND', 45.75, 16.72, 0.35, 0.2, TOP, BOT),
    ('FLASH-D02', 40.335, 14.331, 0.35, 0.2, TOP, BOT),
    ('FPGA-CCLK', 41.85, 13.225, 0.3, 0.15, TOP, L2),
    ('FPGA-CCLK', 41.85, 13.225, 0.3, 0.15, L2, L3),
]
STACK = [TOP, L2, L3, L4, 'L5-VCC3V3', BOT]

# Silk owned by the moved parts (decoded from the 9909beed PcbDoc: Tracks6/Arcs6 layer 33 = Top Overlay).  They are
# component primitives: they move with the part, no separate script.  C11 has no overlay silk (Mechanical only).
U4_SILK = [('track', (40.50, 17.55, 40.50, 18.05), 0.15), ('track', (44.43, 12.95, 46.50, 12.95), 0.15),
           ('track', (42.10, 18.25, 46.50, 18.25), 0.15)]
U4_DOT = (40.975, 18.275, 0.10, 0.20)        # pin-1 dot: full arc r 0.10 w 0.20 (dia 0.40), owned by U4


def find_track(M, net, layer, w, x1, y1, x2, y2):
    hit = [t for t in M['tracks'] if t['net'] == net and t['layer'] == layer and abs(t['w'] - w) < 1e-6 and
           (abs(t['x1'] - x1) + abs(t['y1'] - y1) + abs(t['x2'] - x2) + abs(t['y2'] - y2) < 1e-6 or
            abs(t['x1'] - x2) + abs(t['y1'] - y2) + abs(t['x2'] - x1) + abs(t['y2'] - y1) < 1e-6)]
    assert len(hit) == 1, ('track', net, layer, x1, y1, x2, y2, len(hit))
    return hit[0]


def find_via(M, net, x, y, size, hole, a, b):
    hit = [v for v in M['vias'] if v['net'] == net and abs(v['x'] - x) < 1e-6 and abs(v['y'] - y) < 1e-6 and
           abs(v['size'] - size) < 1e-6 and abs(v['hole'] - hole) < 1e-6 and v['span'][0] == a and v['span'][-1] == b]
    assert len(hit) == 1, ('via', net, x, y, a, b, len(hit))
    return hit[0]


def emit_unique(S, rm, rmv):
    """emit_copper.py finds removals by net, layer, width, ends (either way) within 0.002 mm, and vias by net, hole,
    centre within 0.002 mm and the first/last layer: each must hit exactly one board object"""
    for r in rm:
        n = sum(1 for t in S['tracks'] if t['net'] == r['net'] and t['layer'] == r['layer'] and abs(t['w'] - r['w']) < 0.002
                and ((abs(t['x1'] - r['x1']) < 0.002 and abs(t['y1'] - r['y1']) < 0.002 and abs(t['x2'] - r['x2']) < 0.002
                      and abs(t['y2'] - r['y2']) < 0.002) or (abs(t['x1'] - r['x2']) < 0.002 and abs(t['y1'] - r['y2']) < 0.002
                                                            and abs(t['x2'] - r['x1']) < 0.002 and abs(t['y2'] - r['y1']) < 0.002)))
        assert n == 1, ('emit match', r, n)
    for r in rmv:
        n = sum(1 for v in S['vias'] if v['net'] == r['net'] and abs(v['hole'] - r['hole']) < 0.002 and
                abs(v['x'] - r['x']) < 0.002 and abs(v['y'] - r['y']) < 0.002 and v['span'][0] == r['span'][0] and
                v['span'][-1] == r['span'][-1])
        assert n == 1, ('emit via match', r, n)


def main():
    S = json.load(open(BASE))
    # ---- part moves -> model_parts.json
    M = copy.deepcopy(S)
    parts = []
    for ref, (dx, dy) in MOVES.items():
        old = {p['pad']: [p['x'], p['y']] for p in S['pads'] if p['ref'] == ref}
        for p in M['pads']:
            if p['ref'] == ref:
                p['x'] = round(p['x'] + dx, 4)
                p['y'] = round(p['y'] + dy, 4)
        new = {p['pad']: [p['x'], p['y']] for p in M['pads'] if p['ref'] == ref}
        side, rot = SIDE_ROT[ref]
        ox, oy = ORIGIN[ref]
        n = [k for k in old if k]
        assert abs(sum(old[k][0] for k in n) / len(n) - ox) < 1e-3 and abs(sum(old[k][1] for k in n) / len(n) - oy) < 1e-3
        parts.append({'ref': ref, 'dx': dx, 'dy': dy,
                      'from': {'layer': side, 'rot': rot, 'x': ox, 'y': oy,
                               'pads': {k or 'EP': v for k, v in sorted(old.items())}},
                      'to': {'layer': side, 'rot': rot, 'x': round(ox + dx, 4), 'y': round(oy + dy, 4),
                             'pads': {k or 'EP': v for k, v in sorted(new.items())}}})
    json.dump(M, open(os.path.join(HERE, 'model_parts.json'), 'w'))
    json.dump(parts, open(os.path.join(HERE, 'parts.json'), 'w'), indent=1)
    # ---- copper delta -> plan.json (removed objects copied exactly from model_base.json)
    rm = [find_track(S, *r) for r in REMOVE]
    rmv = [find_via(S, *r) for r in REMOVE_VIAS]
    emit_unique(S, rm, rmv)
    tracks = [dict(net=n, layer=l, w=w, x1=a, y1=b, x2=c, y2=d) for n, l, w, a, b, c, d in ADD]
    vias = [dict(net=n, x=x, y=y, size=s, hole=h, **{'from': a, 'to': b}) for n, x, y, s, h, a, b in ADD_VIAS]
    plan = {'remove': rm, 'remove_vias': rmv, 'tracks': tracks, 'vias': vias}
    json.dump(plan, open(os.path.join(HERE, 'plan.json'), 'w'), indent=1)
    # ---- model_placed.json = model_parts - removals + additions
    P = copy.deepcopy(M)
    P['tracks'] = [t for t in P['tracks'] if t not in rm] + copy.deepcopy(tracks)
    P['vias'] = [v for v in P['vias'] if v not in rmv] + [
        dict(net=v['net'], x=v['x'], y=v['y'], size=v['size'], hole=v['hole'],
             span=STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]) for v in vias]
    assert len(P['tracks']) == len(S['tracks']) - len(rm) + len(tracks)
    assert len(P['vias']) == len(S['vias']) - len(rmv) + len(vias)
    json.dump(P, open(os.path.join(HERE, 'model_placed.json'), 'w'))
    # ---- silk.json: U4's own overlay primitives travel with U4 (component-owned: no script op needed, listed so the
    # merge and the silk checks know where they end up); no free primitive is touched; NameOn/CommentOn unchanged
    dx = MOVES['U4'][0]
    silk = []
    for kind, (x1, y1, x2, y2), w in U4_SILK:
        silk.append({'op': 'move', 'kind': kind, 'layer': 'Top Overlay', 'owner': 'U4', 'component_owned': True,
                     'old': {'x1': x1, 'y1': y1, 'x2': x2, 'y2': y2, 'w': w},
                     'new': {'x1': round(x1 + dx, 4), 'y1': y1, 'x2': round(x2 + dx, 4), 'y2': y2, 'w': w},
                     'why': 'U4 outline segment, moves with U4 (0.55 W)'})
    cx, cy, r, w = U4_DOT
    silk.append({'op': 'move', 'kind': 'arc', 'layer': 'Top Overlay', 'owner': 'U4', 'component_owned': True,
                 'old': {'cx': cx, 'cy': cy, 'r': r, 'w': w, 'sa': 0.0, 'ea': 360.0},
                 'new': {'cx': round(cx + dx, 4), 'cy': cy, 'r': r, 'w': w, 'sa': 0.0, 'ea': 360.0},
                 'why': 'U4 pin-1 dot (marks.json U4), moves with U4; same offset to pad 1'})
    silk.append({'op': 'none', 'kind': 'designator', 'owner': 'U4 and C11',
                 'why': 'NAMEON=FALSE and COMMENTON=FALSE on both parts (Components6), unchanged: hidden texts move '
                        'with the parts and print nothing'})
    json.dump(silk, open(os.path.join(HERE, 'silk.json'), 'w'), indent=1)
    xs = [c for t in rm + tracks for c in (t['x1'], t['x2'])] + [v['x'] for v in rmv + vias] + [40.70, 47.35, 47.60, 49.95]
    ys = [c for t in rm + tracks for c in (t['y1'], t['y2'])] + [v['y'] for v in rmv + vias] + [13.05, 18.15, 16.55, 17.955]
    print('parts: U4 dx -0.55, C11 dx -0.35 dy -0.505; plan: remove %d tracks + %d vias, add %d tracks + %d vias' % (
        len(rm), len(rmv), len(tracks), len(vias)))
    print('touched region (copper ends, via centres, moved bodies/pads): x %.3f..%.3f  y %.3f..%.3f' % (
        min(xs), max(xs), min(ys), max(ys)))


if __name__ == '__main__':
    main()
