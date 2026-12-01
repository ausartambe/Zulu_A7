"""south_A hand clean-up of the Top chains the gloss could not make octilinear (and router duplicates of kept copper).

    python handfix.py plan_in.json plan_out.json

Every chain below replaces ALL plan tracks of that net on Top inside its box; the new chains are 0/45/90 only, end
inside the same pads / via lands / kept-copper ends as the router's, and are re-checked by route_check.py.
"""
import json
import os
import sys

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'model_base.json')

T = 'Top Layer'
W = 0.0762
# net: (box x0, x1, y0, y1 of the plan Top tracks to replace, [points])
CHAINS = {
    'SDRAM-D12': ((32.5, 33.5, 6.0, 8.3), [[(33.375, 8.075), (33.375, 7.2), (33.015, 6.84), (33.015, 6.4), (32.8, 6.185)]]),
    'D13': ((29.1, 30.4, 7.0, 10.4), [[(29.2, 10.275), (29.305, 10.275), (29.625, 9.955), (29.625, 8.6), (29.45, 8.425),
                                       (29.45, 7.9), (30.1, 7.25)]]),
    'D14': ((28.7, 32.3, 6.0, 6.8), [[(29.0, 6.675), (29.3, 6.375), (31.9, 6.375), (32.0, 6.275)]]),
    'D8': ((34.4, 35.9, 6.0, 8.9), [[(34.525, 8.8), (34.6, 8.725), (34.6, 7.6), (35.45, 6.75), (35.45, 6.45), (35.7, 6.2)]]),
    'FPGA-CCLK': ((28.3, 32.2, 5.0, 6.6), [[(28.475, 6.5), (28.85, 6.5), (29.22, 6.13), (31.3, 6.13), (31.3, 5.25),
                                             (32.1, 5.25)]]),
    'BTN': ((37.0, 38.6, 6.9, 7.6), [[(37.075, 7.0), (37.95, 7.0), (38.45, 7.5), (38.5, 7.5)]]),
}
# router segments lying on kept copper (redundant duplicates): drop
DROP = [('BTN', T, 28.3, 5.9, 28.5, 6.1), ('FPGA-CCLK', T, 37.725, 8.375, 37.725, 8.1)]


def inbox(t, b):
    return all(b[0] <= x <= b[1] and b[2] <= y <= b[3] for x, y in ((t['x1'], t['y1']), (t['x2'], t['y2'])))


def same(t, d):
    n, l, x1, y1, x2, y2 = d
    a = {(round(t['x1'], 3), round(t['y1'], 3)), (round(t['x2'], 3), round(t['y2'], 3))}
    return t['net'] == n and t['layer'] == l and a == {(round(x1, 3), round(y1, 3)), (round(x2, 3), round(y2, 3))}


def main():
    P = json.load(open(sys.argv[1]))
    keep, gone = [], []
    for t in P['tracks']:
        c = CHAINS.get(t['net'])
        if (c and t['layer'] == T and inbox(t, c[0])) or any(same(t, d) for d in DROP):
            gone.append(t)
        else:
            keep.append(t)
    for net, (box, chains) in CHAINS.items():
        for pts in chains:
            for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
                keep.append({'net': net, 'layer': T, 'w': W, 'x1': x1, 'y1': y1, 'x2': x2, 'y2': y2})
    P['tracks'] = keep
    # the LED1 L3 staircase (26.525,7.15)..(26.9,6.975) became a dead stub once the router left the track at
    # (26.5,7.15): remove it from the board copper
    base = json.load(open(BASE))
    stub = [t for t in base['tracks'] if t['net'] == 'LED1' and t['layer'] == 'L3-SIG' and
            all(26.52 <= x <= 26.91 and 6.97 <= y <= 7.155 for x, y in ((t['x1'], t['y1']), (t['x2'], t['y2'])))]
    assert len(stub) == 14, len(stub)
    P['remove'] = P['remove'] + stub
    # and start the router's L3 run exactly at the kept end (26.525,7.15), not 0.025 mm short of it
    n = 0
    for t in P['tracks']:
        if t['net'] == 'LED1' and t['layer'] == 'L3-SIG':
            if (t['x1'], t['y1'], t['x2'], t['y2']) == (26.5, 7.15, 26.8, 6.85):
                t.update(x1=26.525, x2=26.825); n += 1
            elif (t['x1'], t['y1'], t['x2'], t['y2']) == (26.8, 6.85, 29.8, 6.85):
                t.update(x1=26.825); n += 1
    assert n == 2, n
    json.dump(P, open(sys.argv[2], 'w'), indent=0)
    print('replaced %d plan tracks with %d hand tracks' % (len(gone), sum(len(p) - 1 for _, c in CHAINS.values() for p in c)))


if __name__ == '__main__':
    main()
