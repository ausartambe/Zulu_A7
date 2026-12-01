"""New-pad gate (2026-11-27; pre-filter fixed 2026-11-30): route_check judges new tracks/vias only, so check the added SMD pads
themselves against every other-net Top copper (tracks, vias reaching Top, pads, NPTH/PTH holes) with exact geometry.
    python tools/route/led_port/newpad_gate.py <model.json> [plan.json] REF [REF ...]   (min gap 0.0762, reports < 0.09)

2026-11-30 (review2 gate audit): the old proximity pre-filter (a track END within 4 mm of the pad centre, a via or pad
CENTRE within 2 mm) hid long tracks passing a new pad and large pads beside it. Candidates are now chosen by bounding
boxes grown by MARGIN (0.5 mm, far above the 0.0762 rule), and the track-to-pad distance is exact (segment vs rectangle)
instead of sampled. Pads are judged as their bounding rectangles (conservative for round lands)."""
import json
import math
import sys

MARGIN = 0.5


def seg_dist(ax, ay, bx, by, px, py):
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L))
    return math.hypot(ax + t * dx - px, ay + t * dy - py)


def seg_cross(a, b):
    def orient(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    p1, p2, q1, q2 = (a[0], a[1]), (a[2], a[3]), (b[0], b[1]), (b[2], b[3])
    d1, d2, d3, d4 = orient(q1, q2, p1), orient(q1, q2, p2), orient(p1, p2, q1), orient(p1, p2, q2)
    return (d1 > 0) != (d2 > 0) and (d3 > 0) != (d4 > 0) and d1 * d2 < 0 and d3 * d4 < 0


def seg_rect_gap(t, r):
    """exact distance from a track (segment of width w) to an axis-aligned rectangle r = (x0, x1, y0, y1)"""
    s = (t['x1'], t['y1'], t['x2'], t['y2'])
    for x, y in ((s[0], s[1]), (s[2], s[3])):
        if r[0] <= x <= r[1] and r[2] <= y <= r[3]:
            return -t['w'] / 2
    edges = [(r[0], r[2], r[1], r[2]), (r[1], r[2], r[1], r[3]), (r[1], r[3], r[0], r[3]), (r[0], r[3], r[0], r[2])]
    if any(seg_cross(s, e) for e in edges):
        return -t['w'] / 2
    d = min(math.hypot(max(r[0] - x, x - r[1], 0), max(r[2] - y, y - r[3], 0)) for x, y in ((s[0], s[1]), (s[2], s[3])))
    for cx, cy in ((r[0], r[2]), (r[1], r[2]), (r[0], r[3]), (r[1], r[3])):
        d = min(d, seg_dist(s[0], s[1], s[2], s[3], cx, cy))
    return d - t['w'] / 2


def boxes_near(a, b, m=MARGIN):
    """a, b = (x0, x1, y0, y1); True if the boxes come within m of each other"""
    return a[0] - m <= b[1] and b[0] - m <= a[1] and a[2] - m <= b[3] and b[2] - m <= a[3]


def main():
    M = json.load(open(sys.argv[1]))
    args = sys.argv[2:]
    if args and args[0].endswith('.json'):
        P = json.load(open(args.pop(0)))
        M['tracks'] += P['tracks']
        M['vias'] += [dict(v, span=v.get('span') or ['Top Layer']) for v in P['vias']]
    refs = set(args)
    new = [p for p in M['pads'] if p['ref'] in refs]
    worst = []
    for p in new:
        r = (p['x'] - p['w'] / 2, p['x'] + p['w'] / 2, p['y'] - p['h'] / 2, p['y'] + p['h'] / 2)
        for t in M['tracks']:
            if t['layer'] != 'Top Layer' or t['net'] == p['net']:
                continue
            hw = t['w'] / 2
            tb = (min(t['x1'], t['x2']) - hw, max(t['x1'], t['x2']) + hw, min(t['y1'], t['y2']) - hw, max(t['y1'], t['y2']) + hw)
            if boxes_near(r, tb):
                worst.append((round(seg_rect_gap(t, r), 4), p['ref'] + '-' + p['pad'], 'track ' + t['net']))
        for v in M['vias']:
            if 'Top Layer' not in v.get('span', ['Top Layer']) or v['net'] == p['net']:
                continue
            rv = v['size'] / 2
            if boxes_near(r, (v['x'] - rv, v['x'] + rv, v['y'] - rv, v['y'] + rv)):
                g = math.hypot(max(r[0] - v['x'], v['x'] - r[1], 0), max(r[2] - v['y'], v['y'] - r[3], 0)) - rv
                worst.append((round(g, 4), p['ref'] + '-' + p['pad'], 'via ' + v['net']))
        for q in M['pads']:
            if q is p or not (q['drill'] or 'Top Layer' in q['layers']) or (q['net'] == p['net'] and q['net']):
                continue
            s = (q['x'] - q['w'] / 2, q['x'] + q['w'] / 2, q['y'] - q['h'] / 2, q['y'] + q['h'] / 2)
            if not boxes_near(r, s):
                continue
            g = math.hypot(max(r[0] - s[1], s[0] - r[1], 0), max(r[2] - s[3], s[2] - r[3], 0))
            worst.append((round(g, 4), p['ref'] + '-' + p['pad'], 'pad %s-%s %s' % (q['ref'], q['pad'], q['net'])))
    worst.sort()
    bad = [w for w in worst if w[0] < 0.0762]
    for w in worst[:12]:
        print('%7.4f  %-8s %s' % w)
    if not worst:
        print('no other-net Top copper within %.2f mm of %s' % (MARGIN, ' '.join(sorted(refs))))
    print('FAIL %d' % len(bad) if bad else 'PASS (min %.4f)' % (worst[0][0] if worst else MARGIN))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
