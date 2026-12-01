"""Per-bit report for the merged plan: R position/rotation, SDRAM-Dn length (U3 ball -> R pad 1), Dn length before
(U1 ball -> U3 ball on model_base) and after (R pad 2 -> U1 ball), new vias per net.  Lengths follow the copper
(south_A/stub_len.net_len: shortest path over tracks, via drops counted with the nominal stack heights).
    python lengths.py"""
import json
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'south_A'))
from stub_len import net_len  # noqa: E402

BALL = {8: 'E1', 9: 'D2', 10: 'D1', 11: 'C2', 12: 'C1', 13: 'B2', 14: 'B1', 15: 'A2'}
base = json.load(open(os.path.join(HERE, '..', 'model_base.json')))
M = json.load(open(os.path.join(HERE, 'model_placed.json')))
parts = json.load(open(os.path.join(HERE, 'parts.json')))
plan = json.load(open(os.path.join(HERE, 'plan.json')))
pv = Counter((v['net'], v['from'][:3] + '-' + v['to'][:3]) for v in plan['vias'])
sites = {}
for v in plan['vias']:
    sites.setdefault(v['net'], set()).add((round(v['x'], 3), round(v['y'], 3)))


def pad(Mm, ref, name):
    return [p for p in Mm['pads'] if p['ref'] == ref and p['pad'] == name][0]


print('%-4s %-4s %-4s %-17s %-3s | %-9s %-6s | %-9s %-9s %-7s | %s' % (
    'bit', 'ref', 'ball', 'pad1 / pad2', 'rot', 'SDRAM-Dn', 'Vstub', 'Dn before', 'Dn after', 'delta', 'new vias'))
for q in sorted(parts, key=lambda r: r['bit']):
    b = q['bit']
    n = 'D%d' % b
    u1b = [p for p in base['pads'] if p['ref'] == 'U1' and p['net'] == n][0]
    u3b = pad(base, 'U3', BALL[b])
    before = net_len(base, n, u1b, u3b)
    ball = pad(M, 'U3', BALL[b])
    p1, p2 = pad(M, q['ref'], '1'), pad(M, q['ref'], '2')
    u1 = [p for p in M['pads'] if p['ref'] == 'U1' and p['net'] == n][0]
    s = net_len(M, 'SDRAM-' + n, ball, p1)
    a = net_len(M, n, p2, u1)
    sv = sum(1 for v in M['vias'] if v['net'] == 'SDRAM-' + n)
    nv = {k[1]: c for k, c in pv.items() if k[0] in (n, 'SDRAM-' + n)}
    print('%-4s %-4s %-4s (%.3f,%.3f)/(%.3f,%.3f) %-3d | %-9.3f %-6d | %-9.3f %-9.3f %+7.3f | %s' % (
        'D%d' % b, q['ref'], BALL[b], p1['x'], p1['y'], p2['x'], p2['y'], q['rot'], s, sv, before, a, a - before,
        '%d objects at %d sites %s' % (sum(nv.values()), len(sites.get(n, set())), nv) if nv else 'none'))
other = {k: c for k, c in pv.items() if not (k[0].startswith('SDRAM-D') or (k[0][:1] == 'D' and k[0][1:].isdigit()))}
print('collateral new vias (other nets):', other)
print('plan via objects %d at %d sites; through vias %d' % (
    len(plan['vias']), len({(round(v['x'], 3), round(v['y'], 3)) for v in plan['vias']}),
    sum(1 for v in plan['vias'] if v['from'] == 'Top Layer' and v['to'] == 'Bottom Layer')))
print('removed tracks by net:', dict(Counter(t['net'] for t in plan['remove'])))
print('removed vias by net:', dict(Counter(v['net'] for v in plan['remove_vias'])))
print('new tracks by net:', dict(Counter(t['net'] for t in plan['tracks'])))
