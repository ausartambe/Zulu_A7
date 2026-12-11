"""Planner A: hand copper for the row area (non-JTAG nets), written as a plan fragment A/work/local.json.

    python -B tools/route/rev4/jtag/A/make_local.py

Taken from the router (route_local.json / route1.json) where it was clean, fixed by hand where it was not:
  * GND ties: the router dropped C11-1 / C12-1 / C13-1 through vias INTO the pads (release rule: none).  Here:
    C13-1 -> through via (0.60, 18.75) west of the pad (edge 0.425, X3 G2 0.725 away > 0.63 ring);
    C11-1 -> through via (3.90, 22.40) west of the pad; C12-1 -> through via (7.61, 21.50) between JP4-3 / JP3-1, clear of JP4-3's L5 +x spoke.
  * VCC3V3: C13-2 by Bottom to an L5-Bot laser at (2.575, 20.775) outside the X3 G2 L5 ring keep-out; lasers centred
    IN the pads (fully inside): C11-2, C12-2, R35-2; R34-5..8 tied on Bottom along
    x 15.32 (one net, inside the array) with one laser in R34-6.
  * SD-DAT2: L4 from its stack (13.85, 16.30) to an L4-L5 + L5-Bot stack centred in R34-3.
  * SD-DAT3: its L3-L4 / L4-L5 / L5-Bot stack (13.25, 19.45) half in R34-4 moves to the pad centre (13.52, 19.59).
  * SD-CMD: R35-1 from the kept through via (10.10, 20.55) on Bottom.
  * SD-DAT0, SD-DAT1, VU, VCC1V0: the router's paths; VCC1V0 also gets a 0.025 jog joining the kept C84-2 chain to the
    w0.15 trunk at (14.30, 16.075) (the T-junction relied on the ripped north segment; prune_stubs needs the end-join).
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
TOP, L2, L3, L4, L5, BOT = 'Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer'
W = 0.0762


def chain(net, layer, w, pts):
    return [{'net': net, 'layer': layer, 'w': w, 'x1': a[0], 'y1': a[1], 'x2': b[0], 'y2': b[1]}
            for a, b in zip(pts, pts[1:])]


def via(net, x, y, frm, to):
    size = 0.35 if (frm, to) == (TOP, BOT) else 0.27 if (frm, to) == (L3, L4) else 0.30
    hole = 0.20 if (frm, to) == (TOP, BOT) else 0.15
    return {'net': net, 'x': x, 'y': y, 'size': size, 'hole': hole, 'from': frm, 'to': to}


def stack(net, x, y, pairs):
    return [via(net, x, y, a, b) for a, b in pairs]


tracks, vias = [], []
remove, remove_vias = [], []
# ---- GND
tracks += chain('GND', BOT, 0.30, [(1.30, 19.59), (0.60, 18.75)])
vias += [via('GND', 0.60, 18.75, TOP, BOT)]
tracks += chain('GND', BOT, 0.30, [(4.6499, 22.34), (3.90, 22.40)])
vias += [via('GND', 3.90, 22.40, TOP, BOT)]
tracks += chain('GND', BOT, 0.30, [(6.9498, 22.34), (7.61, 21.50)])
vias += [via('GND', 7.61, 21.50, TOP, BOT)]
# ---- VCC3V3 pads to the L5 plane
tracks += chain('VCC3V3', BOT, 0.20, [(2.9999, 19.59), (2.9999, 20.35), (2.575, 20.775)])
vias.append(via('VCC3V3', 2.575, 20.775, L5, BOT))      # out of the X3 G2 ring keep-out on L5
for x, y in ((5.9499, 22.34), (8.2498, 22.34), (10.5498, 22.34), (15.3199, 18.7899)):
    vias.append(via('VCC3V3', x, y, L5, BOT))
tracks += chain('VCC3V3', BOT, 0.20, [(15.3199, 17.1899), (15.3199, 19.59)])
# ---- SD-DAT2: L4 to R34-3
tracks += chain('SD-DAT2', L4, W, [(13.85, 16.30), (13.85, 18.46), (13.5201, 18.7899)])
vias += stack('SD-DAT2', 13.5201, 18.7899, [(L4, L5), (L5, BOT)])
# ---- SD-DAT3: stack to the R34-4 centre
remove += chain('SD-DAT3', L3, W, [(13.25, 16.30), (13.25, 19.45)])
remove_vias += [dict(via('SD-DAT3', 13.25, 19.45, a, b), span=None) for a, b in ((L3, L4), (L4, L5), (L5, BOT))]
tracks += chain('SD-DAT3', L3, W, [(13.25, 16.30), (13.25, 19.32), (13.5201, 19.59)])
vias += stack('SD-DAT3', 13.5201, 19.59, [(L3, L4), (L4, L5), (L5, BOT)])
# ---- SD-CMD: R35-1 from the through via (10.10, 20.55)
tracks += chain('SD-CMD', BOT, W, [(10.10, 20.55), (10.10, 21.75), (9.45, 22.40)])
# ---- SD-DAT0 (router)
tracks += chain('SD-DAT0', BOT, W, [(11.05, 16.00), (11.225, 16.10), (11.95, 16.10), (12.00, 16.15), (12.35, 16.15),
                                     (13.175, 16.975), (13.175, 17.00)])
# ---- SD-DAT1 (router)
tracks += chain('SD-DAT1', BOT, W, [(11.45, 19.10), (13.175, 18.175)])
tracks += chain('SD-DAT1', BOT, W, [(13.875, 18.175), (13.875, 18.20), (14.125, 18.45), (14.125, 19.00), (14.15, 19.025),
                                     (14.30, 20.025)])
vias += stack('SD-DAT1', 14.30, 20.025, [(L4, L5), (L5, BOT)])
tracks += chain('SD-DAT1', L4, W, [(14.30, 20.025), (14.85, 20.575), (14.95, 20.80)])
# ---- VU (router): U7-1 / C149-2 side to the trunk
tracks += chain('VU', BOT, 0.40, [(9.30, 18.15), (8.425, 18.15), (8.375, 18.175), (8.35, 18.20), (8.325, 18.20),
                                   (8.125, 18.40), (8.10, 18.45), (8.10, 18.475), (8.075, 18.50), (8.075, 18.95)])
# ---- VCC1V0 (router) + the junction jog
tracks += chain('VCC1V0', BOT, 0.40, [(14.30, 16.075), (14.30, 16.10)])
tracks += chain('VCC1V0', BOT, 0.40, [(15.00, 15.975), (15.00, 16.525)])
vias += stack('VCC1V0', 15.00, 16.525, [(L4, L5), (L5, BOT)])
tracks += chain('VCC1V0', L4, 0.50, [(15.00, 16.525), (15.00, 20.125), (15.05, 20.175)])
vias += stack('VCC1V0', 15.05, 20.175, [(L4, L5), (L5, BOT)])
tracks += chain('VCC1V0', BOT, 0.40, [(15.05, 20.175), (15.05, 21.575), (14.525, 22.725)])
# ---- TDI east end: the old JP4-1 hole joined Top and L4; one through via keeps U2 .. R4 whole
vias += [via('TDI', 61.76, 3.72, TOP, BOT)]

STACK = [TOP, L2, L3, L4, L5, BOT]
for v in remove_vias:
    v['span'] = STACK[STACK.index(v.pop('from')):STACK.index(v.pop('to')) + 1]
json.dump({'remove': remove, 'remove_vias': remove_vias, 'tracks': tracks, 'vias': vias},
          open(os.path.join(HERE, 'work', 'local.json'), 'w', newline='\n'), indent=1)
print('local.json: remove %d tracks + %d vias, add %d tracks + %d vias' % (len(remove), len(remove_vias), len(tracks), len(vias)))
