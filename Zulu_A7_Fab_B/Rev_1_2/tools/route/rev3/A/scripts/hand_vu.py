"""hand_vu.py <model.json> <out.json> [width]: VU through the X4-MP2 neck by hand at the owner's preferred 0.40 mm
(the grid router reports 'nopath' at 0.40: its 0.02 mm raster margin; the exact gaps are 0.11 mm to X4-MP2's top
and 0.09 mm to CHAN24's via (37.75, 4.45)). Starts exactly on the end (33.95, 5.70) of the kept 0.20 Top run from
the west, ends on the centreline of the kept 0.20 piece (37.69, 3.3432)-(42.825, 2.95) east of the neck. Top only,
no vias (no layer change, so the '2 vias per layer change' preference does not arise)."""
import json
import sys

import ageo as X


def main():
    w = float(sys.argv[3]) if len(sys.argv) > 3 else 0.40
    xv = 37.80
    ye = round(3.3432 - (xv - 37.69) * ((3.3432 - 2.95) / (42.825 - 37.69)), 4)
    P = [(33.95, 5.7), (36.95, 4.01), (37.66, 4.01), (xv, 4.01 - (xv - 37.66)), (xv, ye)]
    M = X.load(sys.argv[1])
    tr = [X.T('VU', X.TOP, w, *P[i], *P[i + 1]) for i in range(len(P) - 1)]
    pr = X.check(M, tr, [])
    idx = X.index(M)
    for p in pr:
        print('PROBLEM', p)
    print('VU hand route w %.2f: %d tracks, %.3f mm, problems %d, min slack %.4f' % (
        w, len(tr), sum(((t['x2'] - t['x1']) ** 2 + (t['y2'] - t['y1']) ** 2) ** 0.5 for t in tr), len(pr),
        min(X.slack(M, [('t', t)], idx)[0] for t in tr)))
    json.dump({'tracks': tr, 'vias': [], 'remove': [], 'log': ['hand VU w %.2f' % w]}, open(sys.argv[2], 'w', newline='\n'),
              indent=1)


if __name__ == '__main__':
    main()
