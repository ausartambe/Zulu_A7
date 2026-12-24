"""Design A of the Molex X3 job: writes design.json and plan.json beside this file.   python -B build.py

VU runs on L3 (1.10 mm strips over the L2 plane); USB5V0 goes round the east and south side of the socket; the SD lines swap their order
in the free Top column between the contacts and the Molex no-copper areas and then run in parallel on L3.  See notes.md.
"""
import json
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/')
MX = os.path.dirname(HERE)
sys.path[:0] = [MX, MX + '/lib']
import pattern as P  # noqa: E402
import geo as G  # noqa: E402
import conflicts as CF  # noqa: E402

XF, YC = 0.80, 12.90
TOP, L2, L3, L4, L5, BOT = G.STACK
W = 0.0762
M = json.load(open(MX + '/model_base.json'))
P_ = P.board(XF, YC)['pads']
cen = lambda n: (round((P_[n][0] + P_[n][2]) / 2, 4), round((P_[n][1] + P_[n][3]) / 2, 4))

rem_t, rem_v, tracks, vias = {}, {}, [], []


# ------------------------------------------------------------------------------------------------ helpers
def drop(kind, o):
    (rem_t if kind == 't' else rem_v)[id(o)] = o


def rip(net, t=None, v=None):
    """take away the tracks / vias of a net for which the test holds"""
    n = 0
    for o in M['tracks']:
        if t and o['net'] == net and t(o):
            drop('t', o)
            n += 1
    for o in M['vias']:
        if v and o['net'] == net and v(o):
            drop('v', o)
            n += 1
    assert n, 'nothing of %s matched' % net


def at(o, *xy):
    return any(abs(o['x'] - x) < 2e-3 and abs(o['y'] - y) < 2e-3 for x, y in xy)


def ends(o, *xy):
    """the track has an end at one of the points"""
    return any((abs(o['x1'] - x) < 2e-3 and abs(o['y1'] - y) < 2e-3) or (abs(o['x2'] - x) < 2e-3 and abs(o['y2'] - y) < 2e-3) for x, y in xy)


def inside(o, x0, y0, x1, y1):
    return all(x0 <= o['x' + k] <= x1 and y0 <= o['y' + k] <= y1 for k in '12')


def run(net, layer, w, *xy):
    for (a, b), (c, d) in zip(xy, xy[1:]):
        tracks.append(dict(net=net, layer=layer, w=w, x1=round(a, 4), y1=round(b, 4), x2=round(c, 4), y2=round(d, 4)))


def steps(net, x, y, a, b):
    """a laser / buried stack from layer a down to layer b"""
    i, j = G.STACK.index(a), G.STACK.index(b)
    for k in range(i, j):
        bur = G.STACK[k] == L3
        vias.append({'net': net, 'x': round(x, 4), 'y': round(y, 4), 'size': 0.27 if bur else 0.30, 'hole': 0.15, 'from': G.STACK[k],
                     'to': G.STACK[k + 1]})


def through(net, x, y):
    vias.append({'net': net, 'x': x, 'y': y, 'size': 0.35, 'hole': 0.20, 'from': TOP, 'to': BOT})


span = lambda v: (v['span'][0], v['span'][-1])

# ------------------------------------------------------------------------------------------------ everything in the way of the socket
way = CF.removal(M, CF.find(M, XF, YC)[0])
for o in way['remove']:
    drop('t', o)
for o in way['remove_vias']:
    drop('v', o)

# ------------------------------------------------------------------------------------------------ X3 ground and supply ties, in the pads
for n, pts in {'G1': [(1.65, 6.65), (2.60, 6.65)], 'G3': [(12.50, 6.42), (14.40, 6.42)], 'G4': [(12.50, 19.38), (14.40, 19.38)],
               '6': [cen('6')], 'B': [cen('B')]}.items():
    for x, y in pts:
        steps('GND', x, y, TOP, L2)
steps('VCC3V3', *cen('4'), TOP, L5)
rip('GND', v=lambda v: at(v, (15.6, 18.1), (15.6, 17.2), (15.6, 12.4), (15.6, 11.5), (1.0, 6.1)))          # ties of the 3M's pads

# ------------------------------------------------------------------------------------------------ ground vias the socket displaced
rip('GND', t=lambda t: t['layer'] == BOT and ends(t, (8.575, 18.65), (6.275, 16.775), (4.275, 16.85), (2.725, 11.725), (6.775, 5.95),
                                                  (8.675, 18.95)))
steps('GND', 8.90, 19.15, L2, BOT)                                                                         # U7-2, power ground: two
steps('GND', 8.90, 19.60, L2, BOT)
steps('GND', 6.45, 17.65, L2, BOT)                                                                         # C168-1
through('GND', 3.60, 16.60)                                                                                # C161-1
run('GND', BOT, 0.30, (3.60, 16.60), (3.90, 16.90), (4.90, 16.90))
steps('GND', 3.00, 12.30, L2, BOT)                                                                         # R103-2
through('GND', 6.70, 5.78)                                                                                 # R114-2
run('GND', BOT, 0.30, (6.70, 5.78), (6.70, 6.05), (6.80, 6.15))

# ------------------------------------------------------------------------------------------------ VU on L3
# U8-10 (DVCC, strapped to ground) gives its stack to the exposed pad, C167-1 moves its stack to the far corner of its pad
rip('GND', t=lambda t: ends(t, (11.2, 9.775)), v=lambda v: at(v, (11.2, 9.775), (7.525, 11.675)))
rip('GND', t=lambda t: ends(t, (7.525, 11.675)))
steps('GND', 10.60, 10.17, L2, BOT)
run('GND', BOT, 0.25, (10.75, 9.85), (11.35, 9.85))
steps('GND', 8.00, 12.35, L2, BOT)
run('VU', L3, 1.10, (5.85, 8.85), (5.40, 9.30), (5.40, 9.95), (6.95, 11.50), (8.79, 11.50), (9.40, 10.89), (9.40, 7.45))
run('VU', L3, 1.10, (9.40, 9.35), (12.00, 9.35), (12.40, 9.35), (12.70, 9.05))
rip('VU', t=lambda t: t['layer'] == BOT and ends(t, (8.475, 11.675)))
steps('VU', 7.025, 11.175, L3, BOT)                                                                        # U8-1 / U8-28
steps('VU', 8.86, 11.85, L3, BOT)                                                                          # C167-2, U8-5, U7
steps('VU', 9.28, 11.75, L3, BOT)
for o in M['vias']:                                                                                        # U8-11 keeps L3 .. Bottom of its stack
    if o['net'] == 'VU' and at(o, (11.925, 9.3)):
        (drop('v', o) if span(o) in ((TOP, L2), (L2, L3)) else rem_v.pop(id(o), None))
run('VU', TOP, 0.40, (9.40, 7.45), (9.40, 5.75))                                             # VIN2 straight to its capacitor C160

# ------------------------------------------------------------------------------------------------ USB5V0 round the east and south side
rip('USB5V0', t=lambda t: t['layer'] == BOT, v=lambda v: at(v, (16.375, 7.275)))
rip('USB5V0', t=lambda t: t['layer'] == TOP and (inside(t, 3.8, 14.2, 4.0, 14.4) or inside(t, 9.4, 6.3, 10.2, 7.0) or inside(t, 4.3, 7.1, 7.6, 9.5)))
run('USB5V0', TOP, 0.30, (21.225, 19.10), (15.88, 19.10), (15.38, 18.60), (15.38, 7.65), (15.10, 7.37))
run('USB5V0', TOP, 0.40, (15.10, 7.37), (12.10, 7.37), (10.72, 8.75), (6.95, 8.75))
run('USB5V0', TOP, 0.40, (6.95, 8.80), (6.95, 8.30), (5.90, 7.25))                                           # U8-25 to its capacitor C150

# ------------------------------------------------------------------------------------------------ PWR_CHRG on the Top, beside USB5V0
rip('PWR_CHRG', t=lambda t: True, v=lambda v: not at(v, (7.925, 7.475)))
run('PWR_CHRG', TOP, W, (7.925, 7.475), (8.30, 7.85), (10.87, 7.85), (11.75, 6.97), (15.30, 6.97), (15.67, 7.34), (15.67, 18.02), (16.00, 18.35),
    (16.56, 18.35), (16.83, 18.62), (17.85, 18.62), (18.03, 18.44), (22.20, 18.44), (22.75, 17.89), (22.75, 17.60))

# ------------------------------------------------------------------------------------------------ LD4_A in the old PWR_CHRG lane
rip('LD4_A', t=lambda t: True, v=lambda v: True)
steps('LD4_A', 3.35, 13.75, L3, BOT)
run('LD4_A', L3, W, (3.35, 13.75), (3.45, 13.85), (11.15, 13.85), (11.90, 14.60))
steps('LD4_A', 11.90, 14.60, L3, L4)
run('LD4_A', L4, W, (11.90, 14.60), (11.90, 14.75), (12.65, 15.50), (14.575, 15.50), (16.925, 17.85), (18.10, 17.85), (18.40, 18.15), (19.425, 18.15))
steps('LD4_A', 19.425, 18.15, L3, L4)
run('LD4_A', L3, W, (19.425, 18.15), (20.55, 18.15))
steps('LD4_A', 20.55, 18.15, TOP, L3)
run('LD4_A', TOP, W, (20.55, 18.15), (21.10, 17.60))

# ------------------------------------------------------------------------------------------------ TCK, TDI
rip('TCK', v=lambda v: at(v, (14.4, 18.725)))
steps('TCK', 14.40, 18.725, L3, L4)
run('TCK', L4, W, (14.40, 18.725), (16.245, 18.725), (16.30, 18.67))
through('TCK', 16.30, 18.67)
run('TCK', TOP, W, (16.30, 18.67), (16.43, 18.80), (23.85, 18.80), (23.925, 18.725))
rip('TDI', t=lambda t: t['layer'] == TOP and ends(t, (5.75, 6.9)))
run('TDI', TOP, W, (1.10, 20.30), (1.10, 9.60), (4.83, 5.87), (6.16, 5.87), (7.04, 4.99), (8.185, 4.99), (8.575, 4.60))

# ------------------------------------------------------------------------------------------------ SD lines
c1, c2, c3, c5, c7, c8 = (cen(n) for n in '123578')
# CLK: south down the Top column, then the southern L3 lane to the buried via at (16.625,10.45)
rip('SD-CLK', t=lambda t: t['x1'] < 16.7 and t['x2'] < 16.7 and t['layer'] in (TOP, L3), v=lambda v: at(v, (16.275, 10.775)))
run('SD-CLK', TOP, W, c5, (3.55, c5[1]), (3.85, c5[1] - 0.30), (3.85, 12.05))
steps('SD-CLK', 3.85, 12.05, TOP, L3)
run('SD-CLK', L3, W, (3.85, 12.05), (4.47, 12.67), (13.05, 12.67), (15.67, 10.05), (16.40, 10.05), (16.625, 10.275), (16.625, 10.45))
# CMD: straight from the contact, its pull-up R35 moves to the lane
rip('SD-CMD', t=lambda t: t['x1'] < 15.9 and t['x2'] < 15.9 and not ends(t, (15.8, 11.7)), v=lambda v: v['x'] < 15)
steps('SD-CMD', *c3, TOP, L3)
run('SD-CMD', L3, W, c3, (c3[0] + 12.87 - c3[1], 12.87), (3.40, 12.87), (3.58, 13.05), (13.42, 13.05), (14.32, 12.15), (15.80, 12.15))
R35 = {'1': [16.60, 9.60], '2': [16.60, 8.30]}
steps('SD-CMD', 16.90, 9.60, L3, BOT)
run('SD-CMD', L3, W, (17.50, 9.60), (16.90, 9.60))
rip('VCC3V3', t=lambda t: t['layer'] == BOT and ends(t, (9.92, 21.38)), v=lambda v: at(v, (9.92, 21.38)))
steps('VCC3V3', 16.60, 8.30, L5, BOT)
# DAT3: north past contact 3 on the Top, L3 to the old buried via; pull-up branch in the old CMD lane
rip('SD-DAT3', t=lambda t: ends(t, (13.825, 15.075), (14.075, 14.8)))
run('SD-DAT3', TOP, W, c2, (2.95, c2[1]), (3.00, c2[1] + 0.05), (3.00, 13.25))
steps('SD-DAT3', 3.00, 13.25, TOP, L3)
run('SD-DAT3', L3, W, (3.00, 13.25), (3.20, 13.45), (13.10, 13.45), (14.075, 14.425))
run('SD-DAT3', L3, W, (13.00, 13.45), (13.00, 16.05), (13.25, 16.30))
# DAT2: north past contacts 2 .. 4 on the Top, L3, L4 under the VCC1V8 strip
rip('SD-DAT2', t=lambda t: ends(t, (11.75, 14.75), (15.125, 15.725)), v=lambda v: at(v, (11.75, 14.75), (15.125, 15.725)))
run('SD-DAT2', TOP, W, c1, (3.10, c1[1]), (3.30, c1[1] + 0.20), (3.30, 14.40))
steps('SD-DAT2', 3.30, 14.40, TOP, L3)
run('SD-DAT2', L3, W, (3.30, 14.40), (11.15, 14.40), (11.50, 14.75))
steps('SD-DAT2', 11.50, 14.75, L3, L4)
run('SD-DAT2', L4, W, (11.50, 14.75), (13.05, 16.30), (13.85, 16.30), (14.35, 15.80), (14.45, 15.80))
for o in M['vias']:                                                                                        # R34-3 keeps L4 .. Bottom
    if o['net'] == 'SD-DAT2' and at(o, (13.85, 16.3)):
        (drop('v', o) if span(o) in ((TOP, L2), (L2, L3), (L3, L4)) else rem_v.pop(id(o), None))
steps('SD-DAT2', 14.45, 15.80, L3, L4)
run('SD-DAT2', L3, W, (14.45, 15.80), (14.60, 15.65), (15.975, 15.65))
# DAT0, DAT1: straight east on L3
rip('SD-DAT0', t=lambda t: ends(t, (7.925, 16.125)))
rip('SD-DAT0', t=lambda t: t['layer'] == BOT and ends(t, (24.725, 18.30), (23.95, 18.30)), v=lambda v: at(v, (23.85, 18.40)))   # dead 2.4 mm stub
steps('SD-DAT0', *c7, TOP, L3)
run('SD-DAT0', L3, W, c7, (11.05 - (c7[1] - 16.0), c7[1]), (11.05, 16.0))
rip('SD-DAT1', t=lambda t: t['layer'] == L4 and ends(t, (7.25, 18.15), (11.45, 18.15)))
steps('SD-DAT1', *c8, TOP, L3)
run('SD-DAT1', L3, W, c8, (11.45 - (19.1 - c8[1]), c8[1]), (11.45, 19.1))
steps('SD-DAT1', 11.45, 19.1, L3, L4)

# ------------------------------------------------------------------------------------------------ write
strip_t = lambda t: {k: t[k] for k in ('net', 'layer', 'w', 'x1', 'y1', 'x2', 'y2')}
strip_v = lambda v: {'net': v['net'], 'x': v['x'], 'y': v['y'], 'size': v['size'], 'hole': v['hole'], 'from': v['span'][0], 'to': v['span'][-1]}
design = {'xf': XF, 'yc': YC, 'note': 'design A', 'moves': {'R35': {'pads': R35, 'turn': True, 'why': 'SD-CMD pull-up beside the new SD-CMD lane: '
          'SD-CMD loses its detour to (10.1,20.5) and the 11 mm stub that keeping R35 would cost'}}}
if os.path.exists(HERE + '/silk_moves.json'):
    design['silk_moves'] = json.load(open(HERE + '/silk_moves.json'))
plan = {'remove': [strip_t(t) for t in rem_t.values()], 'remove_vias': [strip_v(v) for v in rem_v.values()], 'tracks': tracks, 'vias': vias}
for n, o in (('design.json', design), ('plan.json', plan)):
    with open(HERE + '/' + n, 'w', newline='\n') as f:
        json.dump(o, f, indent=1)
print('plan: -%d tracks -%d vias +%d tracks +%d vias' % tuple(len(plan[k]) for k in ('remove', 'remove_vias', 'tracks', 'vias')))
