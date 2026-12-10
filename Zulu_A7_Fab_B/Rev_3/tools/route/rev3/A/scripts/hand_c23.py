"""hand_c23.py <model.json> <out.json>: CHAN23 hand route on L3 (exact checks; the grid router cannot see these gaps
with its 0.02 mm raster margin): from the west island's L3 end at the stack (37.00, 6.65) east above D2, between the
D0 through via (38.025, 7.05) and CHAN18's stack (38.20, 6.45), between the VCC3V3 through via (39.75, 6.45) and
LED0_G's L2-L3 via (39.85, 7.05), over SD-CMD's L3 stub, under CHAN26's via, then down to the east island's stack
(41.15, 6.20) where its L3 run to U1-V14 starts. No vias. The old Top piece (38.20, 4.50)-(41.15, 6.20) and the two
Top-L2-L3 stacks become dead and are pruned at compose."""
import json
import sys

import ageo as X

# vertices at the middle of the two tight gaps (D0 / CHAN18 at (38.117, 6.733); VCC3V3 / LED0_G at (39.802, 6.762),
# crossed perpendicular to the line between the two via centres): min slack 0.012 mm over the exact rules
PTS = [(37.0, 6.65), (37.75, 6.65), (38.117, 6.733), (38.6, 6.85), (39.802, 6.762), (40.0, 6.729), (40.25, 6.83),
       (40.95, 6.91), (41.15, 6.70), (41.15, 6.2)]


def main():
    M = X.load(sys.argv[1])
    tr = [X.T('CHAN23', X.L3, 0.0762, *PTS[i], *PTS[i + 1]) for i in range(len(PTS) - 1)]
    pr = X.check(M, tr, [])
    idx = X.index(M)
    s, h = X.slack(M, [('t', t) for t in tr], idx)
    for p in pr:
        print('PROBLEM', p)
    print('CHAN23 hand route: %d tracks, %.3f mm, problems %d, min clearance slack %.4f mm' % (
        len(tr), sum(((t['x2'] - t['x1']) ** 2 + (t['y2'] - t['y1']) ** 2) ** 0.5 for t in tr), len(pr), s))
    json.dump({'tracks': tr, 'vias': [], 'remove': [], 'log': ['hand CHAN23 L3']}, open(sys.argv[2], 'w', newline='\n'),
              indent=1)


if __name__ == '__main__':
    main()
