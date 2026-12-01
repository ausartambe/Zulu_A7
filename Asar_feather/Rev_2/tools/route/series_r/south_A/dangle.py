"""Dangling track ends (antenna stubs) on given nets: a track end that touches no other same-net track, via or pad on
its layer.   python dangle.py <model.json> NET[,NET...]"""
import json
import math
import sys

STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']


def seg_d(t, x, y):
    vx, vy = t['x2'] - t['x1'], t['y2'] - t['y1']
    L = vx * vx + vy * vy
    s = 0 if L == 0 else max(0, min(1, ((x - t['x1']) * vx + (y - t['y1']) * vy) / L))
    return math.hypot(x - t['x1'] - s * vx, y - t['y1'] - s * vy)


def main():
    M = json.load(open(sys.argv[1]))
    nets = set(sys.argv[2].split(','))
    bad = []
    for i, t in enumerate(M['tracks']):
        if t['net'] not in nets:
            continue
        for x, y in ((t['x1'], t['y1']), (t['x2'], t['y2'])):
            ok = False
            for j, u in enumerate(M['tracks']):
                if j != i and u['net'] == t['net'] and u['layer'] == t['layer'] and seg_d(u, x, y) <= 2e-3:
                    ok = True
                    break
            if not ok:
                for v in M['vias']:
                    sp = v.get('span') or STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]
                    if v['net'] == t['net'] and t['layer'] in sp and math.hypot(v['x'] - x, v['y'] - y) <= v['size'] / 2 + 1e-3:
                        ok = True
                        break
            if not ok:
                for p in M['pads']:
                    if p['net'] == t['net'] and (t['layer'] in (p['layers'] or STACK)):
                        if p['ref'] in ('U1', 'U3'):
                            hit = math.hypot(p['x'] - x, p['y'] - y) <= p['w'] / 2 + 1e-3
                        else:
                            hit = abs(p['x'] - x) <= p['w'] / 2 + 1e-3 and abs(p['y'] - y) <= p['h'] / 2 + 1e-3
                        if hit:
                            ok = True
                            break
            if not ok:
                bad.append('%s %s end (%.4f,%.4f) of (%.4f,%.4f)-(%.4f,%.4f)' % (t['net'], t['layer'], x, y, t['x1'], t['y1'], t['x2'], t['y2']))
    print('dangling ends: %d' % len(bad))
    for b in bad:
        print('  ' + b)
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
