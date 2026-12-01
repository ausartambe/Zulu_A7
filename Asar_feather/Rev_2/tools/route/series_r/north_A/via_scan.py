"""Scan legal spots for a via column of one net:  python via_scan.py <model> NET KIND x0 x1 y0 y1 [step]
KIND: stack_top (Top>L2>L3), col4 (Top>L2>L3 + L3>L4 buried), buried (L3>L4), stack_bot (L4>L5>Bottom),
      col_bot (L3>L4 buried + L4>L5>Bottom).  Clearance per router.py rules at --clear 0.077 (SDRAM 0.10 on L3/L4,
      0.20 SDRAM-CLK there), hole-to-hole 0.24 for vias sharing a layer, 0.30 board edge ignored (inner area).
Prints spots ordered by worst margin (largest first)."""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', '..', '..')))
import route_conn as C  # noqa: E402
import router as R  # noqa: E402

R.CLEAR = 0.077
STACK = R.STACK
KINDS = {
    'stack_top': [('Top Layer', 'L2-GND', 0.30, 0.15), ('L2-GND', 'L3-SIG', 0.30, 0.15)],
    'col4': [('Top Layer', 'L2-GND', 0.30, 0.15), ('L2-GND', 'L3-SIG', 0.30, 0.15), ('L3-SIG', 'L4-SIG', 0.27, 0.15)],
    'buried': [('L3-SIG', 'L4-SIG', 0.27, 0.15)],
    'stack_bot': [('L4-SIG', 'L5-VCC3V3', 0.30, 0.15), ('L5-VCC3V3', 'Bottom Layer', 0.30, 0.15)],
    'col_bot': [('L3-SIG', 'L4-SIG', 0.27, 0.15), ('L4-SIG', 'L5-VCC3V3', 0.30, 0.15), ('L5-VCC3V3', 'Bottom Layer', 0.30, 0.15)],
}


def margin(M, net, objs, x, y):
    worst = 9.0
    lay = {}
    for fr, to, size, hole in objs:
        for L in STACK[STACK.index(fr):STACK.index(to) + 1]:
            lay[L] = max(lay.get(L, 0), size / 2)
    hole = max(o[3] for o in objs) / 2
    for L, r in lay.items():
        if L in ('L2-GND', 'L5-VCC3V3'):
            pass
        for p in M['pads']:
            ls = p['layers'] or (STACK if p['drill'] > 0 else [])
            if L in ls and p['net'] != net and abs(p['x'] - x) < 2 and abs(p['y'] - y) < 2:
                worst = min(worst, C.pad_point(p, x, y) - r - max(R.clearance(net, L), R.clearance(p['net'], L)))
        for t in M['tracks']:
            if t['layer'] == L and t['net'] != net and min(abs(t['x1'] - x), abs(t['x2'] - x)) < 4:
                g = C.seg_dist(t['x1'], t['y1'], t['x2'], t['y2'], x, y) - r - t['w'] / 2
                worst = min(worst, g - max(R.clearance(net, L), R.clearance(t['net'], L)))
        for v in M['vias']:
            if L in v['span'] and abs(v['x'] - x) < 1.5 and abs(v['y'] - y) < 1.5 and v['net'] != net:
                d = math.hypot(v['x'] - x, v['y'] - y)
                if v['net'] != net:
                    worst = min(worst, d - r - v['size'] / 2 - max(R.clearance(net, L), R.clearance(v['net'], L)))
                if d > 1e-6:
                    worst = min(worst, d - hole - v['hole'] / 2 - 0.24)
    return worst


def main():
    M = json.load(open(sys.argv[1]))
    net, kind = sys.argv[2], sys.argv[3]
    x0, x1, y0, y1 = [float(a) for a in sys.argv[4:8]]
    st = float(sys.argv[8]) if len(sys.argv) > 8 else 0.025
    out = []
    nx, ny = int(round((x1 - x0) / st)), int(round((y1 - y0) / st))
    for i in range(nx + 1):
        for j in range(ny + 1):
            x, y = round(x0 + i * st, 4), round(y0 + j * st, 4)
            m = margin(M, net, KINDS[kind], x, y)
            if m >= 0:
                out.append((round(m, 4), x, y))
    out.sort(reverse=True)
    for o in out[:15]:
        print(o)
    print(len(out), 'legal spots')


if __name__ == '__main__':
    main()
