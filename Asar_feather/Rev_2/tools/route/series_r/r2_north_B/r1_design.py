"""North half (bits 0-7) of the Asar Rev 2 DQ series resistors, strategy B (rebuild): the placement, the hand-drawn
SDRAM-Dn stubs (U3 ball -> R pad 1) and the hand-drawn U1-end Dn pieces.  Imported by prep.py and the checks.

Placement (sites.py screen of model_renet.json; U3's Top silk outline at y 15.505-15.655, x 30.775-33.975, keeps every
new pad at y >= 15.915 over that span, so only rot 0 parts fit in the strip under the R6-R14 row there):
  G1-G3  rot 180 (pad 1 east) stacked at 0.63 mm in the U1-U3 gap, x 30.03, y 14.30/14.93/15.56   D1, D0, D2
  R1-R3  rot 180 (pad 1 east) in the strip, y 16.10, x 31.51 / 32.63 / 33.75 (1.12 pitch)          D3, D4, D5
  E      rot 90  (pad 1 south) at x 34.60 (the only rot 90 spot right of the silk)                D6
  F      rot 0   (pad 1 west)  at (36.60, 16.20), threaded between NODE_P0 / ANALOG-IO0           D7
The gap stack is ordered for the U1 end: D1 (U1's east column, y 14.93) -> G1, D0 (V2, out between the U and V rows)
-> G2, D2 (U4, its existing fan-out between the V and W rows) -> G3, so the three Dn pieces are short Top tracks with
no via.  At the U3 end that order needs one crossing: SDRAM-D1 drops through a microvia stack between B8/B9/C8/C9,
runs on L3 under A2's L3 run (between A0 and A2) and comes up in R120-1.  Every other stub is a plain Top track.
"""

# ref: (bit, rot, centre x, centre y)
PARTS = {
    'R119': (0, 180, 30.03, 14.93),
    'R120': (1, 180, 30.03, 14.30),
    'R121': (2, 180, 30.03, 15.56),
    'R122': (3, 180, 31.51, 16.10),
    'R123': (4, 180, 32.63, 16.10),
    'R124': (5, 180, 33.75, 16.10),
    'R125': (6, 90, 34.60, 16.05),
    'R126': (7, 0, 36.60, 16.20),
}
OFF = {0: ((-0.3, 0), (0.3, 0)), 90: ((0, -0.3), (0, 0.3)), 180: ((0.3, 0), (-0.3, 0)), 270: ((0, 0.3), (0, -0.3))}
LASER, BURIED = (0.30, 0.15), (0.27, 0.15)

# SDRAM-Dn stubs, ball centre -> pad 1, every segment at 0/45/90 degrees: bit: [(layer, [points])]
STUBS = {
    0: [('Top Layer', [(31.80, 13.83), (30.70, 14.93), (30.33, 14.93)])],
    1: [('Top Layer', [(32.60, 14.63), (33.00, 14.23)]),
        ('L3-SIG', [(33.00, 14.23), (32.94, 14.17), (30.46, 14.17), (30.33, 14.30)])],
    2: [('Top Layer', [(32.60, 13.83), (32.20, 14.23), (32.20, 14.85), (32.08, 14.97), (31.03, 14.97), (30.45, 15.55)])],
    3: [('Top Layer', [(33.40, 14.63), (32.20, 15.83), (31.91, 15.83), (31.81, 15.93), (31.81, 16.10)])],
    4: [('Top Layer', [(33.40, 13.83), (33.80, 14.23), (33.80, 14.70), (32.93, 15.57), (32.93, 16.10)])],
    5: [('Top Layer', [(34.20, 14.63), (34.20, 15.75), (34.05, 15.90), (34.05, 16.10)])],
    6: [('Top Layer', [(34.20, 13.83), (34.60, 14.23), (34.60, 15.75)])],
    7: [('Top Layer', [(35.00, 14.63), (35.00, 15.08), (36.12, 16.20), (36.30, 16.20)])],
}
STUB_VIAS = [  # (bit, x, y, from, to, size, hole): SDRAM-D1's two microvia stacks (Top-L2-L3)
    (1, 33.00, 14.23, 'Top Layer', 'L2-GND') + LASER, (1, 33.00, 14.23, 'L2-GND', 'L3-SIG') + LASER,
    (1, 30.33, 14.30, 'Top Layer', 'L2-GND') + LASER, (1, 30.33, 14.30, 'L2-GND', 'L3-SIG') + LASER,
]
W = 0.0762
WI = 0.10     # SDRAM nets on L3/L4/Bottom


def pads():
    out = []
    for ref, (bit, rot, x, y) in PARTS.items():
        (a, b), (c, d) = OFF[rot]
        out.append(dict(ref=ref, pad='1', net='SDRAM-D%d' % bit, x=round(x + a, 4), y=round(y + b, 4), shape='rect',
                        w=0.3, h=0.3, layers=['Top Layer'], drill=0.0, plated=False))
        out.append(dict(ref=ref, pad='2', net='D%d' % bit, x=round(x + c, 4), y=round(y + d, 4), shape='rect',
                        w=0.3, h=0.3, layers=['Top Layer'], drill=0.0, plated=False))
    return out


def parts_json():
    out = []
    for ref, (bit, rot, x, y) in sorted(PARTS.items()):
        (a, b), (c, d) = OFF[rot]
        out.append(dict(ref=ref, net1='SDRAM-D%d' % bit, net2='D%d' % bit, rot=rot, centre=[x, y],
                        pad1=[round(x + a, 4), round(y + b, 4)], pad2=[round(x + c, 4), round(y + d, 4)],
                        pattern='R0201', layer='Top', value='22', mpn='RC0201FR-0722RL'))
    return out


def _tracks(runs, net):
    out = []
    for layer, pts in runs:
        w = W if layer == 'Top Layer' else WI
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            out.append(dict(net=net, layer=layer, w=w, x1=x1, y1=y1, x2=x2, y2=y2))
    return out


def stub_tracks():
    return [t for bit, runs in STUBS.items() for t in _tracks(runs, 'SDRAM-D%d' % bit)]


# Dn pieces drawn by hand at the U1 end and the kept U1-side copper they replace
DN_HAND = {
    1: [('Top Layer', [(28.90, 14.93), (29.03, 14.93), (29.62, 14.34)])],                  # U1-U1 -> R120-2
    0: [('Top Layer', [(28.40, 15.43), (28.65, 15.18), (29.48, 15.18), (29.63, 15.03)])],  # U1-V2 -> R119-2
    2: [('Top Layer', [(29.025, 15.675), (29.65, 15.675)])],                               # U4 fan-out -> R121-2
    3: [('Top Layer', [(28.95, 16.20), (31.11, 16.20), (31.21, 16.10)])],                  # W2 fan-out -> R122-2
}
DN_HAND_VIAS = []
DN_RIP_NET_LAYER = [('D0', 'L3-SIG')]      # D0's kept L3 piece from the V2 stack (D0 now leaves V2 on Top)
DN_RIP_EXTRA_TRACKS = [
    dict(net='D1', layer='Top Layer', x1=28.95, y1=15.0, x2=29.4, y2=15.45),        # D1 dog-bone
    dict(net='D3', layer='Top Layer', x1=28.95, y1=16.2, x2=29.399, y2=16.3366),    # D3 off-angle fan-out end
]
DN_RIP_EXTRA_VIAS = [(29.40, 15.45, 'D1'), (28.3999, 15.4301, 'D0')]   # D1 dog-bone stack, D0's V2 in-pad stack


def dn_hand_tracks():
    return [t for bit, runs in DN_HAND.items() for t in _tracks(runs, 'D%d' % bit)]


def dn_hand_vias():
    return [dict(net='%s%d' % (pre, b), x=x, y=y, size=s, hole=h, **{'from': f}, to=t)
            for pre, lst in (('D', DN_HAND_VIAS), ('SDRAM-D', STUB_VIAS)) for b, x, y, f, t, s, h in lst]


# Hand clean-ups applied to the router's Dn copper after the gloss pass (assemble.py): (remove tracks, remove vias,
# add tracks, add vias).  D5 ends in a via stack on R124-2's south-east corner (D7's L3 diagonal passes under the pad
# centre, so the stack cannot sit there); the router added a 0.06 mm Top stub from it into the pad, which the via land
# already overlaps: the stub is dropped.  D6's first L3 segment out of its kept fan-out was off-angle (the gloss pass keeps chains
# that touch existing copper): it becomes a 45 degree + straight pair.
FIX_REMOVE_TRACKS = [
    ('D5', 'Top Layer', 33.575, 15.95, 33.55, 15.975),
    ('D5', 'Top Layer', 33.55, 15.975, 33.55, 16.0), ('D6', 'L3-SIG', 26.75, 16.55, 27.35, 16.9),
]
FIX_REMOVE_VIAS = []
FIX_ADD = {
    6: [('L3-SIG', [(26.75, 16.55), (27.10, 16.90), (27.35, 16.90)])],
}
FIX_ADD_VIAS = []


def fix_add_tracks():
    return [t for bit, runs in FIX_ADD.items() for t in _tracks(runs, 'D%d' % bit)]


def fix_add_vias():
    return [dict(net='D%d' % b, x=x, y=y, size=s, hole=h, **{'from': f}, to=t) for b, x, y, f, t, s, h in FIX_ADD_VIAS]


# GND re-tie at U3's F9 (WE#): the GND L3 track (35.60,15.175)-(36.175,14.35) is the only path from C142-2's via stack
# (36.175,14.35: L3-L4, L4-L5, L5-Bottom, reaching C142-2 on the Bottom) to the L2 GND plane (through the L2-L3 via at
# (35.5957,15.1729)).  It walls U3-F9 off on L3.  A Top-less L2-L3 microvia on that stack ties it straight to L2 (a
# shorter, lower-inductance return for C142 than the 1 mm 3-mil L3 track) and the L3 track is removed, which frees an
# in-pad microvia at F9 so WE# can leave its ball on an inner layer.
GND_RIP_TRACKS = [('GND', 'L3-SIG', 35.60, 15.175, 35.75, 14.95), ('GND', 'L3-SIG', 35.75, 14.95, 35.775, 14.90),
                  ('GND', 'L3-SIG', 35.775, 14.90, 36.175, 14.35)]
GND_ADD_VIAS = [dict(net='GND', x=36.175, y=14.35, size=0.30, hole=0.15, **{'from': 'L2-GND'}, to='L3-SIG')]
