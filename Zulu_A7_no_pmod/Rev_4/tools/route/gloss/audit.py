"""Board-wide routing-quality audit of tools/route/model.json (2026-11-27, Rev 4 clean-up). Read-only.

    python tools/route/gloss/audit.py [model.json] [--json out.json]

Per signal track (plane-layer copper and pour nets are skipped where noted):
  off_angle   a segment whose direction is not a multiple of 45 deg (tolerance 0.5 deg) and longer than 0.05 mm
  micro       a segment shorter than its own width that is not a pad/via entry stub
  acute       a free bend (exactly two same-net segments meet, no pad/via there) whose inside angle is < 90 deg
  collinear   a free joint between two segments in the same direction (mergeable without moving copper)
Bends inside a pad or on a via are not judged: the copper there is covered by the pad/via land.
Also reports per net the routed length against the straight pin-to-pin distance is NOT done here (multi-pin nets);
detours are judged by the plan step, not by this audit.
"""
import collections
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(os.path.dirname(HERE))
EPS = 0.0015
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']


def span(v):
    return v['span'] if 'span' in v else STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]


def key(x, y):
    return (round(x / EPS), round(y / EPS))


def ang(t):
    return math.degrees(math.atan2(t['y2'] - t['y1'], t['x2'] - t['x1'])) % 180


def length(t):
    return math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1'])


def off45(a):
    r = a % 45
    return min(r, 45 - r) > 0.5


def in_pad(p, x, y):
    return abs(x - p['x']) <= p['w'] / 2 + 1e-4 and abs(y - p['y']) <= p['h'] / 2 + 1e-4


def analyse(M):
    pads_by_layer = collections.defaultdict(list)
    for p in M['pads']:
        for L in p['layers']:
            pads_by_layer[L].append(p)
    via_pts = collections.defaultdict(set)
    for v in M['vias']:
        for L in span(v):
            via_pts[(v['net'], L)].add(key(v['x'], v['y']))
    ends = collections.defaultdict(list)       # (net, layer, point) -> [(track index, which end)]
    for i, t in enumerate(M['tracks']):
        for e, (x, y) in enumerate(((t['x1'], t['y1']), (t['x2'], t['y2']))):
            ends[(t['net'], t['layer'], key(x, y))].append((i, e))

    def covered(net, layer, x, y):
        if key(x, y) in via_pts[(net, layer)]:
            return True
        for v in M['vias']:
            if v['net'] == net and layer in span(v) and math.hypot(v['x'] - x, v['y'] - y) < v['size'] / 2:
                return True
        return any(p['net'] == net and in_pad(p, x, y) for p in pads_by_layer[layer])

    out = collections.defaultdict(list)
    for i, t in enumerate(M['tracks']):
        if t['layer'] in ('L2-GND', 'L5-VCC3V3'):
            continue
        L = length(t)
        if L > 0.05 and off45(ang(t)):
            out['off_angle'].append(i)
        if L < t['w'] - 1e-6:
            a_cov = covered(t['net'], t['layer'], t['x1'], t['y1'])
            b_cov = covered(t['net'], t['layer'], t['x2'], t['y2'])
            if not (a_cov or b_cov):
                out['micro'].append(i)
    for (net, layer, pt), lst in ends.items():
        if layer in ('L2-GND', 'L5-VCC3V3') or len(lst) != 2:
            continue
        x, y = pt[0] * EPS, pt[1] * EPS
        if covered(net, layer, x, y):
            continue
        (i, ei), (j, ej) = lst
        ti, tj = M['tracks'][i], M['tracks'][j]
        if length(ti) < 1e-6 or length(tj) < 1e-6:
            continue
        # direction vectors pointing AWAY from the joint
        def away(t, e):
            if e == 0:
                return t['x2'] - t['x1'], t['y2'] - t['y1']
            return t['x1'] - t['x2'], t['y1'] - t['y2']
        ax, ay = away(ti, ei)
        bx, by = away(tj, ej)
        cos = (ax * bx + ay * by) / (math.hypot(ax, ay) * math.hypot(bx, by))
        inside = math.degrees(math.acos(max(-1, min(1, cos))))
        if inside > 179.5:
            out['collinear'].append((i, j))
        elif inside < 89.5:
            out['acute'].append((i, j, round(inside, 1), net, layer, round(x, 3), round(y, 3)))
    return out


def main():
    argv = sys.argv[1:]
    if '--json' in argv:
        k = argv.index('--json')
        argv = argv[:k] + argv[k + 2:]
    args = [a for a in argv if not a.startswith('--')]
    src = args[0] if args else os.path.join(TOOLS, 'route', 'model.json')
    M = json.load(open(src))
    out = analyse(M)
    sig = [t for t in M['tracks'] if t['layer'] not in ('L2-GND', 'L5-VCC3V3')]
    print('signal tracks %d' % len(sig))
    for k in ('off_angle', 'micro', 'acute', 'collinear'):
        print('%-10s %d' % (k, len(out[k])))
    nets = collections.Counter(M['tracks'][i]['net'] for i in out['off_angle'])
    print('off-angle segments on %d nets; top: %s' % (len(nets), nets.most_common(12)))
    acute = sorted(out['acute'], key=lambda a: a[2])
    print('sharpest bends:')
    for a in acute[:15]:
        print('  %5.1f deg  %-14s %-12s (%.3f, %.3f)' % (a[2], a[3], a[4], a[5], a[6]))
    if '--json' in sys.argv:
        dst = sys.argv[sys.argv.index('--json') + 1]
        json.dump({k: v for k, v in out.items()}, open(dst, 'w'))


if __name__ == '__main__':
    main()
