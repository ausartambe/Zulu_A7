"""Round 2, north half (bits 0-7), strategy A: placement, hand SDRAM-Dn stubs, hand pad-2 via stacks and the hand
D0 piece.  Imported by prep.py, gates.py and the checks.

Placement (U3's north silk segment deleted, a 0.30 mm corner tick kept at the NW corner; R6-R14 row at y 16.87 above,
U3 body box top at y 15.43 below; NODE_P0's Top track at x 34.90 (XADC, not touched) closes the strip at the east):
  six rot 90 parts (pad 1 south) in one row, centres y 16.05, x 31.64 .. 34.605 at 0.593 pitch:
      R120 D1, R123 D4, R122 D3, R125 D6, R124 D5, R126 D7  (the order of their stub channels between U3's balls)
  R121 D2  rot 180 (pad 1 east) at (30.85, 16.08), over the end of U3's west silk edge (pads 0.275 above it)
  R119 D0  rot 180 (pad 1 east) at (30.05, 15.28), at the north end of the U1-U3 gap (pad 1 0.275 from the west edge)
Only six 0.66 mm bodies fit between the silk edge and NODE_P0 at the 0.26 mm body rule, so D0 and D2 take the two spots
west of the row; D0 reaches its pad on one 45 degree line from A8, D2 runs between A9 and the row.
"""

PARTS = {          # ref: (bit, rot, centre x, centre y)
    'R119': (0, 180, 30.05, 15.28),
    'R121': (2, 180, 30.85, 16.08),
    'R120': (1, 90, 31.64, 16.05),
    'R123': (4, 90, 32.233, 16.05),
    'R122': (3, 90, 32.826, 16.05),
    'R125': (6, 90, 33.419, 16.05),
    'R124': (5, 90, 34.012, 16.05),
    'R126': (7, 90, 34.605, 16.05),
}
OFF = {0: ((-0.3, 0), (0.3, 0)), 90: ((0, -0.3), (0, 0.3)), 180: ((0.3, 0), (-0.3, 0)), 270: ((0, 0.3), (0, -0.3))}
LASER, BURIED = (0.30, 0.15), (0.27, 0.15)
W = 0.0762
WI = 0.10     # SDRAM nets on L3/L4/Bottom

# SDRAM-Dn stubs, ball centre -> pad 1 centre, every segment at 0/45/90 degrees
STUBS = {
    0: [('Top Layer', [(31.80, 13.83), (30.35, 15.28)])],
    2: [('Top Layer', [(32.60, 13.83), (32.20, 14.23), (32.20, 14.70), (31.15, 15.75), (31.15, 16.08)])],
    1: [('Top Layer', [(32.60, 14.63), (31.64, 15.59), (31.64, 15.75)])],
    4: [('Top Layer', [(33.40, 13.83), (33.00, 14.23), (33.00, 14.833), (32.233, 15.60), (32.233, 15.75)])],
    3: [('Top Layer', [(33.40, 14.63), (33.40, 15.026), (32.826, 15.60), (32.826, 15.75)])],
    6: [('Top Layer', [(34.20, 13.83), (33.80, 14.23), (33.80, 15.219), (33.419, 15.60), (33.419, 15.75)])],
    5: [('Top Layer', [(34.20, 14.63), (34.20, 15.412), (34.012, 15.60), (34.012, 15.75)])],
    7: [('Top Layer', [(35.00, 14.63), (35.00, 15.205), (34.605, 15.60), (34.605, 15.75)])],
}
STUB_VIAS = []

# Dn pieces drawn by hand (pad 2 -> U1 ball) and the pad-2 via stacks (Top-L2-L3 lasers in the pad) that hand the
# other bits to the router on L3
DN_HAND = {
    0: [('Top Layer', [(29.75, 15.28), (29.65, 15.18), (28.65, 15.18), (28.40, 15.43)])],   # R119-2 -> U1-V2
}
PAD2_STACK = ['R120', 'R123', 'R122', 'R125', 'R124', 'R126']
DN_HAND_VIAS = []      # (bit, x, y, from, to, size, hole); the pad-2 stacks are added by dn_hand_vias()


def pad_xy(ref, n):
    bit, rot, x, y = PARTS[ref]
    (a, b), (c, d) = OFF[rot]
    return (round(x + a, 4), round(y + b, 4)) if n == 1 else (round(x + c, 4), round(y + d, 4))


def pads():
    out = []
    for ref, (bit, rot, x, y) in PARTS.items():
        for n, net in ((1, 'SDRAM-D%d' % bit), (2, 'D%d' % bit)):
            px, py = pad_xy(ref, n)
            out.append(dict(ref=ref, pad=str(n), net=net, x=px, y=py, shape='rect', w=0.3, h=0.3,
                            layers=['Top Layer'], drill=0.0, plated=False))
    return out


def parts_json():
    out = []
    for ref, (bit, rot, x, y) in sorted(PARTS.items()):
        out.append(dict(ref=ref, bit=bit, net1='SDRAM-D%d' % bit, net2='D%d' % bit, rot=rot, centre=[x, y],
                        pad1=list(pad_xy(ref, 1)), pad2=list(pad_xy(ref, 2)),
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


def dn_hand_tracks():
    return [t for bit, runs in DN_HAND.items() for t in _tracks(runs, 'D%d' % bit)]


def dn_hand_vias():
    out = []
    for ref in PAD2_STACK:
        bit = PARTS[ref][0]
        x, y = pad_xy(ref, 2)
        for f, t in (('Top Layer', 'L2-GND'), ('L2-GND', 'L3-SIG')):
            out.append(dict(net='D%d' % bit, x=x, y=y, size=LASER[0], hole=LASER[1], **{'from': f}, to=t))
    for b, x, y, f, t, s, h in DN_HAND_VIAS:
        out.append(dict(net='D%d' % b, x=x, y=y, size=s, hole=h, **{'from': f}, to=t))
    return out
