"""Lane capacity across a vertical cut x = X (y 13.0-17.0), per inner/Bottom layer, counting only the fixed copper that
survives when D0-D7 and the collateral nets (A3 BS1 LDQM RAS# WE# SD-CMD CHAN20) are ripped in the zone.
A lane = a 0.10 mm SDRAM track at 0.10 mm clearance (router/route_check rule on L3/L4/Bottom).

   python cut.py <model.json> X [--extra hand.json]      (--extra: add the tracks/vias of a plan-like json as fixed copper)
"""
import json
import math
import sys

STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
M = json.load(open(sys.argv[1]))
X = float(sys.argv[2])
if '--extra' in sys.argv:
    E = json.load(open(sys.argv[sys.argv.index('--extra') + 1]))
    M['tracks'] = M['tracks'] + E.get('tracks', [])
    M['vias'] = M['vias'] + [dict(v, span=STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]) for v in E.get('vias', [])]
FREE = {'D%d' % i for i in range(8)} | {'SDRAM-D%d' % i for i in range(8)} | {
    'A3', 'BS1', 'LDQM', 'RAS#', 'WE#', 'SD-CMD', 'CHAN20'}
W, CL = 0.10, 0.10
Y0, Y1 = 13.0, 17.0


def reach(x1, y1, x2, y2, r):
    """y interval of the cut line within distance r of segment (x1,y1)-(x2,y2), or None"""
    ys = []
    n = 200
    for k in range(n + 1):
        px, py = x1 + (x2 - x1) * k / n, y1 + (y2 - y1) * k / n
        dx = abs(px - X)
        if dx <= r:
            h = math.sqrt(r * r - dx * dx)
            ys += [py - h, py + h]
    return (min(ys), max(ys)) if ys else None


for L in ('L3-SIG', 'L4-SIG', 'Bottom Layer'):
    blk = []
    for t in M['tracks']:
        if t['layer'] == L and t['net'] not in FREE:
            iv = reach(t['x1'], t['y1'], t['x2'], t['y2'], t['w'] / 2 + CL + W / 2)
            if iv:
                blk.append(iv + ('track %s' % t['net'],))
    for v in M['vias']:
        if L in v['span'] and v['net'] not in FREE:
            iv = reach(v['x'], v['y'], v['x'], v['y'], v['size'] / 2 + CL + W / 2)
            if iv:
                blk.append(iv + ('via %s (%.3f,%.3f)' % (v['net'], v['x'], v['y']),))
    for p in M['pads']:
        if L in (p['layers'] or []) and p['net'] not in FREE:
            r = CL + W / 2
            if abs(p['x'] - X) <= p['w'] / 2 + r:
                blk.append((p['y'] - p['h'] / 2 - r, p['y'] + p['h'] / 2 + r, 'pad %s-%s %s' % (p['ref'], p['pad'], p['net'])))
    blk = sorted(b for b in blk if b[1] >= Y0 and b[0] <= Y1)
    free, cur = [], Y0
    for a, b, why in blk:
        if a > cur:
            free.append((cur, a))
        cur = max(cur, b)
    if cur < Y1:
        free.append((cur, Y1))
    lanes = sum(int(math.floor((b - a) / (W + CL) + 1e-9)) + 1 for a, b in free)
    print('%-12s x=%.2f  free centreline y: %s  -> %d lanes' % (L, X, ' '.join('[%.3f,%.3f]' % ab for ab in free), lanes))
    for a, b, why in blk:
        print('      blocked %.3f-%.3f  %s' % (a, b, why))
