"""SDRAM-Dn length per bit (U3 ball -> R pad 1): track length of the net in the plan, plus the straight stubs from the
ball centre / pad centre to the nearest track end (centre-to-centre path), vias counted.
    python lengths.py plan.json model.json"""
import json, math, sys
P = json.load(open(sys.argv[1])); M = json.load(open(sys.argv[2]))
BALL = {'D8': 'E1', 'D9': 'D2', 'D10': 'D1', 'D11': 'C2', 'D12': 'C1', 'D13': 'B2', 'D14': 'B1', 'D15': 'A2'}
rows = []
for b in ['D%d' % i for i in range(8, 16)]:
    n = 'SDRAM-' + b
    ts = [t for t in P['tracks'] if t['net'] == n]
    vs = [v for v in P['vias'] if v['net'] == n]
    L = sum(math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) for t in ts)
    ball = [p for p in M['pads'] if p['ref'] == 'U3' and p['pad'] == BALL[b]][0]
    pad = [p for p in M['pads'] if p['net'] == n and p['ref'].startswith('R')]
    ends = [(t['x1'], t['y1']) for t in ts] + [(t['x2'], t['y2']) for t in ts]
    s1 = min(math.hypot(x - ball['x'], y - ball['y']) for x, y in ends) if ends else 0
    s2 = min(math.hypot(x - pad[0]['x'], y - pad[0]['y']) for x, y in ends) if ends and pad else 0
    rows.append((b, round(L, 3), round(L + s1 + s2, 3), len(vs)))
    print('%-4s SDRAM-%s track %.3f mm, ball-centre to pad-centre %.3f mm, %d via objects %s' % (
        b, b, L, L + s1 + s2, len(vs), 'OVER 3.5' if L + s1 + s2 > 3.5 else ('over 2.0 target' if L + s1 + s2 > 2.0 else 'ok')))
