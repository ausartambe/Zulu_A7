"""Per-bit report: R position/rotation, SDRAM-Dn length (U3 ball centre -> R pad 1 centre, along the copper; vias add
the nominal stack drop), Dn before (U1 ball -> U3 ball on model_base) / round-1 (R pad 2 -> U1 ball on the round-1
merged board, placed bits only) / now (R pad 2 -> U1 ball), new via sites per bit.
    python lengths.py"""
from collections import Counter
from common import *
sys.path.insert(0, os.path.join(SR, 'south_A'))
from stub_len import net_len  # noqa: E402

BALL = {8: 'E1', 9: 'D2', 10: 'D1', 11: 'C2', 12: 'C1', 13: 'B2', 14: 'B1', 15: 'A2'}
base = load(os.path.join(SR, 'model_base.json'))
r1 = load(os.path.join(SR, 'merged', 'model_placed.json'))
M = load(os.path.join(HERE, 'model_placed.json'))
parts = load(os.path.join(HERE, 'parts.json'))
r1parts = {q['ref'] for q in load(os.path.join(SR, 'merged', 'parts.json'))}
plan = load(os.path.join(HERE, 'plan.json'))
r1plan = load(os.path.join(SR, 'merged', 'plan.json'))
pv = Counter((v['net'], v['from'][:3] + '-' + v['to'][:3]) for v in plan['vias'])


def pad(Mm, ref, name):
    return [p for p in Mm['pads'] if p['ref'] == ref and p['pad'] == name][0]


def u1(Mm, n):
    return [p for p in Mm['pads'] if p['ref'] == 'U1' and p['net'] == n][0]


print('%-4s %-4s %-4s %-29s %-3s | %-8s %-5s | %-9s %-9s %-9s %-7s | %s' % (
    'bit', 'ref', 'ball', 'pad1 / pad2', 'rot', 'SDRAM-Dn', 'vias', 'Dn base', 'Dn rnd-1', 'Dn now', 'd(base)', 'new via objects (Dn, SDRAM-Dn)'))
worst = 0
for q in parts:
    b = q['bit']; n = 'D%d' % b
    before = net_len(base, n, u1(base, n), pad(base, 'U3', BALL[b]))
    p1, p2 = pad(M, q['ref'], '1'), pad(M, q['ref'], '2')
    s = net_len(M, 'SDRAM-' + n, pad(M, 'U3', BALL[b]), p1)
    a = net_len(M, n, p2, u1(M, n))
    r = net_len(r1, n, pad(r1, q['ref'], '2'), u1(r1, n)) if q['ref'] in r1parts else float('nan')
    sv = sum(1 for v in M['vias'] if v['net'] == 'SDRAM-' + n)
    nv = {k[1]: c for k, c in pv.items() if k[0] in (n, 'SDRAM-' + n)}
    worst = max(worst, s)
    print('%-4s %-4s %-4s (%.3f,%.3f)/(%.3f,%.3f) %-3d | %-8.3f %-5d | %-9.3f %-9.3f %-9.3f %+7.3f | %s' % (
        n, q['ref'], BALL[b], p1['x'], p1['y'], p2['x'], p2['y'], q['rot'], s, sv, before, r, a, a - before, nv or 'none'))
print('worst SDRAM-Dn %.3f mm (target <= 2, limit 3)' % worst)
other = {k: c for k, c in pv.items() if not (k[0].startswith('SDRAM-D') or (k[0][:1] == 'D' and k[0][1:].isdigit()))}
print('plan via objects by net/type (non-DQ):', other)
print('plan via objects %d at %d sites; through vias %d' % (
    len(plan['vias']), len({(round(v['x'], 3), round(v['y'], 3)) for v in plan['vias']}),
    sum(1 for v in plan['vias'] if v['from'] == 'Top Layer' and v['to'] == 'Bottom Layer')))
print('removed tracks by net:', dict(Counter(t['net'] for t in plan['remove'])))
print('removed vias by net:', dict(Counter(v['net'] for v in plan['remove_vias'])))
print('new tracks by net:', dict(Counter(t['net'] for t in plan['tracks'])))
print('vs round-1 merged plan: removes +%d, via removes %+d, tracks %+d, vias %+d' % (
    len(plan['remove']) - len(r1plan['remove']), len(plan['remove_vias']) - len(r1plan['remove_vias']),
    len(plan['tracks']) - len(r1plan['tracks']), len(plan['vias']) - len(r1plan['vias'])))
for n in ('LED1', 'N$LD1A'):
    ln = lambda Mm: sum(math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) for t in Mm['tracks'] if t['net'] == n)
    print('%s copper: base %.2f mm / %d vias, round-1 %.2f / %d, now %.2f / %d' % (
        n, ln(base), sum(v['net'] == n for v in base['vias']), ln(r1), sum(v['net'] == n for v in r1['vias']), ln(M), sum(v['net'] == n for v in M['vias'])))
