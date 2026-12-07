"""manual.py -- hand-placed VU copper for the X3 keep-outs (port of Fab B's manual_x3.py idea to Rev 4's geometry).

VU (LTC3556 PowerPath VOUT, ~0.8-1 A) loses three links under SLOT1/SLOT2. After the rip it is three islands:
  1  U8-24 VOUT, U8-1/5/28, C167, L8, C147, C78, C149, R108, U7   (through vias (8.45,12.2), (7.05,11.325), (5.325,9.425))
  2  U8-11 VIN3, U8-18 VIN2, C160, X2-22                            (Top 0.40 (9.4,7.45)->(11.925,9.3), stacks, through)
  3  C148-2, the VIN3 10 uF bypass, Bottom (11.9,12.05), under SLOT2
Hand copper:
  1<->2  Top 0.40, octilinear, from the island-1 through via (8.45,12.2) to the island-2 stack (9.4,7.45), west of
         the slot boxes (>= 0.65 mm from KO x 9.30), with a Top 0.40 branch to the island-1 through via
         (7.05,11.325): the 1<->2 current changes layer through two through vias on island 1 (island 2 meets it on
         Top already). A 2nd via beside (8.45,12.2) has no room: L4 PWR_SW1, the U8 pad row, C167's pads and the Top
         SD-CMD track.
  3<->2  two Bottom-L5-L4-L3 microvia stacks at C148-2's south edge ((11.6,11.35), (12.0,11.35); Bottom 0.40 into
         the pad), an L3 strip 1.10 wide (the VU inner Width rule) down to a Top-L2-L3 stack at (12.0,9.8), Top 0.40
         onto the island-2 Top track at (12.0,9.225), 0.1 mm from the (11.925,9.3) VU column over U8-11. The strip's
         cap also overlaps the column's L3 land; it cannot end on the column centre (its 0.55 cap would cross TCK at
         y 8.825 on L3, and VU is 1.10 minimum on L3).
         C148's loop: pad -> stacks -> L3 ~1.6 mm -> stack -> column -> U8-11; return through C148-1 and L2/L5.
    python manual.py            writes work/manual.json  (tracks, vias with from/to/span)
The hand-copper pass before this one (slanted link, strip end off the column) is kept as work/manual_v1.py.bak.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import router as R  # noqa: E402

STACK = R.STACK
TOP, BOT, L3 = 'Top Layer', 'Bottom Layer', 'L3-SIG'


def V(kind, net, x, y):
    objs = R.VIAS[kind][0]
    return [{'net': net, 'x': round(x, 4), 'y': round(y, 4), 'size': s, 'hole': h, 'from': fr, 'to': to,
             'span': STACK[STACK.index(fr):STACK.index(to) + 1]} for fr, to, s, h in objs]


def T(net, layer, w, x1, y1, x2, y2):
    return {'net': net, 'layer': layer, 'w': w, 'x1': round(x1, 4), 'y1': round(y1, 4), 'x2': round(x2, 4),
            'y2': round(y2, 4)}


def build():
    tr, vi = [], []
    # 1 <-> 2: octilinear link from the island-1 through via (8.45,12.2) down x 8.45 (>= 0.65 mm from the slot boxes),
    # 45 deg past the GND microvia (8.275,8.275), into the island-2 stack (9.4,7.45); a branch meets the island-1 through
    # via (7.05,11.325), so the link changes layer through two through vias on island 1
    tr.append(T('VU', TOP, 0.40, 8.45, 12.2, 8.45, 9.0))
    tr.append(T('VU', TOP, 0.40, 8.45, 9.0, 9.4, 8.05))
    tr.append(T('VU', TOP, 0.40, 9.4, 8.05, 9.4, 7.45))
    tr.append(T('VU', TOP, 0.40, 7.05, 11.325, 7.325, 11.6))
    tr.append(T('VU', TOP, 0.40, 7.325, 11.6, 8.45, 11.6))
    # 3 <-> 2: two Bottom-L5-L4-L3 stacks at C148-2's south edge, L3 1.10 (the VU inner Width rule) to a Top-L2-L3 stack
    A3, A2 = (11.6, 11.35), (12.0, 11.35)
    for p in (A3, A2):
        vi += V('stack_bot', 'VU', *p) + V('buried', 'VU', *p)
        tr.append(T('VU', BOT, 0.40, p[0], p[1], p[0], 11.75))
    tr.append(T('VU', L3, 1.10, A3[0], A3[1], A2[0], A2[1]))
    # the strip ends on its own Top-L2-L3 stack P: a 1.10 cap centred on the (11.925,9.3) column would cross TCK
    # (L3, y 8.825); P's cap still overlaps the column land on L3, and P drops on Top onto the island-2 Top track
    # (11.925,9.3)-(12.175,9.05) at (12.0,9.225)
    P = (12.0, 9.8)
    vi += V('stack_top', 'VU', *P)
    tr.append(T('VU', L3, 1.10, A2[0], A2[1], P[0], P[1]))
    tr.append(T('VU', TOP, 0.40, P[0], P[1], 12.0, 9.225))
    return tr, vi


if __name__ == '__main__':
    tr, vi = build()
    os.makedirs(os.path.join(HERE, 'work'), exist_ok=True)
    json.dump({'tracks': tr, 'vias': vi, 'remove': [], 'remove_vias': []},
              open(os.path.join(HERE, 'work', 'manual.json'), 'w'), indent=1)
    print('manual: %d tracks %d vias' % (len(tr), len(vi)))
