"""south_B copy of tools/route/led_port/newpad_gate.py, unchanged except this line: run it on model_placed.json (plan already applied, so removed copper is not counted).
"""
"""New-pad gate (2026-11-27): route_check judges new tracks/vias only, so check the added SMD pads themselves against every
other-net Top copper (tracks, vias reaching Top, pads, NPTH/PTH holes) with exact geometry.
    python tools/route/led_port/newpad_gate.py <model.json> [plan.json] REF [REF ...]   (min gap 0.0762, reports < 0.09)"""
import json
import math
import sys


def seg_rect_gap(t, r):
    # distance from segment to axis-aligned rectangle (sampled finely, exact enough at 0.002 mm)
    L = math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1'])
    n = max(2, int(L / 0.002) + 1)
    best = 9.0
    for i in range(n):
        x = t['x1'] + (t['x2'] - t['x1']) * i / (n - 1)
        y = t['y1'] + (t['y2'] - t['y1']) * i / (n - 1)
        best = min(best, math.hypot(max(r[0] - x, x - r[1], 0), max(r[2] - y, y - r[3], 0)))
    return best - t['w'] / 2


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
        near = lambda x, y, m=2.0: abs(x - p['x']) < m and abs(y - p['y']) < m  # noqa: E731
        for t in M['tracks']:
            if t['layer'] == 'Top Layer' and t['net'] != p['net'] and (near(t['x1'], t['y1'], 4) or near(t['x2'], t['y2'], 4)):
                worst.append((round(seg_rect_gap(t, r), 4), p['ref'] + '-' + p['pad'], 'track ' + t['net']))
        for v in M['vias']:
            if 'Top Layer' in v.get('span', ['Top Layer']) and v['net'] != p['net'] and near(v['x'], v['y']):
                g = math.hypot(max(r[0] - v['x'], v['x'] - r[1], 0), max(r[2] - v['y'], v['y'] - r[3], 0)) - v['size'] / 2
                worst.append((round(g, 4), p['ref'] + '-' + p['pad'], 'via ' + v['net']))
        for q in M['pads']:
            if q is p or not (q['drill'] or 'Top Layer' in q['layers']) or (q['net'] == p['net'] and q['net']) or not near(q['x'], q['y']):
                continue
            s = (q['x'] - q['w'] / 2, q['x'] + q['w'] / 2, q['y'] - q['h'] / 2, q['y'] + q['h'] / 2)
            g = math.hypot(max(r[0] - s[1], s[0] - r[1], 0), max(r[2] - s[3], s[2] - r[3], 0))
            worst.append((round(g, 4), p['ref'] + '-' + p['pad'], 'pad %s-%s %s' % (q['ref'], q['pad'], q['net'])))
    worst.sort()
    bad = [w for w in worst if w[0] < 0.0762]
    for w in worst[:12]:
        print('%7.4f  %-8s %s' % w)
    print('FAIL %d' % len(bad) if bad else 'PASS (min %.4f)' % worst[0][0])
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
