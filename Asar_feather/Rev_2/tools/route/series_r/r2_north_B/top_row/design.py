"""Round 2, north half (bits 0-7), strategy B: placement + hand copper.  Imported by prep.py, gates.py, assemble.py.

Layout "row6 + gap2" (chosen over "row8" and "row7 + gap1", see sites2.py / compare.py):
  ROW  six rot-90 parts (pad 1 south at y 15.725, pad 2 north at y 16.325, centre y 16.025) in the strip between U3's
       body (y <= 15.43; box >= 0.26 away) and the R6-R14 row (bodies y >= 16.72).  x 31.38 / 32.00 / 32.62 / 33.24 /
       34.01 / 34.63, west -> east D1, D4, D3, D6, D5, D7 (the planar order of the ball escapes).  The 33.24 -> 34.01 gap
       is wider because CHAN20's L3 diagonal (XADC, not touched) crosses the row there and pad 2 carries the Dn microvia.
       x >= 31.335 keeps pad 1 >= 0.26 from U3's WEST outline edge (kept, owner rule); x <= 34.63 keeps pad 2 >= 0.0762
       from NODE_P0 (XADC, not touched).
  GAP  two rot-180 parts (pad 1 east) in the U1-U3 gap at x 30.03 (pad 1 x 30.33 keeps 0.26 from the west silk edge),
       y 14.00 (D0) and 14.62 (D2).
SDRAM-Dn stubs are plain Top tracks (no via), ball centre -> pad 1 centre, 0/45/90 only.
Dn leaves each ROW part through a microvia stack (Top-L2, L2-L3, 0.30/0.15) centred in pad 2 (filled laser via in pad,
as U1's in-pad stacks); the GAP parts' pad 2 are reached by the router.
FLASH-D01's Top detour around D0's old dog-bone via becomes a straight run at y 13.68 into its existing via.
"""

# ref: (bit, rot, centre x, centre y)
PARTS = {
    'R119': (0, 180, 30.03, 14.00),
    'R121': (2, 180, 30.03, 14.6205),
    'R120': (1, 90, 31.34, 16.025),
    'R123': (4, 90, 31.9605, 16.025),
    'R122': (3, 90, 32.581, 16.025),
    'R125': (6, 90, 33.2015, 16.025),
    'R124': (5, 90, 33.9995, 16.025),
    'R126': (7, 90, 34.62, 16.025),
}
ROW = ['R120', 'R123', 'R122', 'R125', 'R124', 'R126']
import os as _os
VARIANT = _os.environ.get('R2NB_VARIANT', '')
ALL_PARTS = dict(PARTS)
if VARIANT == 'row6':      # fallback scope: the six ROW parts only; D0 keeps its routing, D2 is re-routed without R
    PARTS = {k: v for k, v in PARTS.items() if k in ROW}
OFF = {0: ((-0.3, 0), (0.3, 0)), 90: ((0, -0.3), (0, 0.3)), 180: ((0.3, 0), (-0.3, 0)), 270: ((0, 0.3), (0, -0.3))}
LASER = (0.30, 0.15)
W = 0.0762


def pad_xy(ref, pad):
    bit, rot, x, y = ALL_PARTS[ref]
    (a, b), (c, d) = OFF[rot]
    return (round(x + a, 4), round(y + b, 4)) if pad == '1' else (round(x + c, 4), round(y + d, 4))


def P1(ref):
    return pad_xy(ref, '1')


# SDRAM-Dn stubs, U3 ball centre -> pad 1 centre (Top): bit -> points
def _stubs():
    x1, y1 = P1('R120')
    x4, y4 = P1('R123')
    x3, y3 = P1('R122')
    x6, y6 = P1('R125')
    x5, y5 = P1('R124')
    x7, y7 = P1('R126')
    x2, y2 = P1('R121')
    return {
        0: [(31.80, 13.83), (31.63, 14.00), P1('R119')],
        2: [(32.60, 13.83), (32.23, 14.20), (x2 + (y2 - 14.20), 14.20), (x2, y2)],
        1: [(32.60, 14.63), (32.55, 14.63), (32.55 - (y1 - 14.63), y1), (x1, y1)],
        4: [(33.40, 13.83), (33.00, 14.23), (33.00, y4 - (33.00 - x4)), (x4, y4)],
        3: [(33.40, 14.63), (x3, 14.63 + (33.40 - x3)), (x3, y3)],
        6: [(34.20, 13.83), (33.80, 14.23), (33.80, y6 - (33.80 - x6)), (x6, y6)],
        5: [(34.20, 14.63), (34.20, y5 - (34.20 - x5)), (x5, y5)],
        7: [(35.00, 14.63), (x7, 14.63 + (35.00 - x7)), (x7, y7)],
    }


STUBS = {b: p for b, p in _stubs().items() if b in {v[0] for v in PARTS.values()}}
REF_OF_BIT = {v[0]: k for k, v in PARTS.items()}


def pads():
    out = []
    for ref, (bit, rot, x, y) in PARTS.items():
        for pad, net in (('1', 'SDRAM-D%d' % bit), ('2', 'D%d' % bit)):
            px, py = pad_xy(ref, pad)
            out.append(dict(ref=ref, pad=pad, net=net, x=px, y=py, shape='rect', w=0.3, h=0.3, layers=['Top Layer'],
                            drill=0.0, plated=False))
    return out


def parts_json():
    out = []
    for ref, (bit, rot, x, y) in sorted(PARTS.items()):
        out.append(dict(ref=ref, bit=bit, net1='SDRAM-D%d' % bit, net2='D%d' % bit, rot=rot, centre=[x, y],
                        pad1=list(pad_xy(ref, '1')), pad2=list(pad_xy(ref, '2')), pattern='R0201', layer='Top',
                        value='22', mpn='RC0201FR-0722RL'))
    return out


def _tracks(pts, net, layer='Top Layer', w=W):
    pts = [(round(a, 4), round(b, 4)) for a, b in pts]
    return [dict(net=net, layer=layer, w=w, x1=a[0], y1=a[1], x2=b[0], y2=b[1]) for a, b in zip(pts, pts[1:]) if a != b]


def stub_tracks():
    return [t for bit, pts in STUBS.items() for t in _tracks(pts, 'SDRAM-D%d' % bit)]


# Dn microvia stack per ROW part: (x, y, deepest layer).  East of CHAN20's L3 diagonal (R124, R126) the stack goes on
# to L4 (buried 0.27/0.15 on the same point), since D5 / D7 cannot cross CHAN20 on L3 to run west.  R124's stack sits
# 0.0305 east / 0.035 south of the pad centre (land still over the pad) to keep 0.10 (SDRAM rule on L3) to CHAN20.
VIA_AT = {'R120': None, 'R123': None, 'R122': None, 'R125': None, 'R124': ((34.03, 16.29), 'L4-SIG'),
          'R126': (None, 'L4-SIG')}


def vip_vias():
    """Dn microvia stack in pad 2 of every ROW part (plan format)"""
    out = []
    for ref in ROW:
        bit = PARTS[ref][0]
        x, y = pad_xy(ref, '2')
        deep = 'L3-SIG'
        if VIA_AT.get(ref):
            xy, deep = VIA_AT[ref]
            if xy:
                x, y = xy
        objs = [('Top Layer', 'L2-GND', 0.30, 0.15), ('L2-GND', 'L3-SIG', 0.30, 0.15)]
        if deep == 'L4-SIG':
            objs.append(('L3-SIG', 'L4-SIG', 0.27, 0.15))
        for f, t, sz, h in objs:
            out.append(dict(net='D%d' % bit, x=x, y=y, size=sz, hole=h, **{'from': f}, to=t))
    return out


# FLASH-D01: remove the Top detour, add a straight run into the kept via (31.575, 13.45)
FLASH_RM = [] if VARIANT == 'row6' else [('FLASH-D01', 'Top Layer', 30.175, 13.675, 30.7716, 14.2716), ('FLASH-D01', 'Top Layer', 30.75, 14.25, 31.575, 13.45)]
FLASH_ADD = [] if VARIANT == 'row6' else _tracks([(30.175, 13.675), (31.35, 13.675), (31.575, 13.45)], 'FLASH-D01')
