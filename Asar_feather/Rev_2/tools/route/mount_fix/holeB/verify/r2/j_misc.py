"""misc claims: off-45 segments added/removed; VU new copper to VCC1V0; new track widths vs the widths each net already
uses on that layer; via-span usage per net class."""
import collections, math
from g import REV, jl, key_t, key_v, shapes, dist, S, SH
B = jl(REV[2]['base']); A = jl('placed_rev2.json'); plan = jl(REV[2]['d'] + '/plan.json')
def off45(t):
    a = math.degrees(math.atan2(t['y2'] - t['y1'], t['x2'] - t['x1'])) % 45
    return min(a, 45 - a) > 0.5
print('off-45: added', sum(off45(t) for t in plan['tracks']), 'removed', sum(off45(t) for t in plan['remove']))
for t in plan['tracks']:
    if off45(t): print('   off-45 new', t)
SA = shapes(A)
vu = [s for s in SA if s.net == 'VU' and s.kind == 'track' and s.o in plan['tracks']]
v1 = [s for s in SA if s.net == 'VCC1V0']
print('VU new copper to VCC1V0 (same layer):', min((round(dist(a, b), 4), a.desc, b.desc) for a in vu for b in v1 if a.layer == b.layer))
# widths each net already uses per layer
use = collections.defaultdict(collections.Counter)
for t in B['tracks']:
    use[(t['net'], t['layer'])][round(t['w'], 4)] += 1
for t in plan['tracks']:
    k = (t['net'], t['layer'])
    if use[k][round(t['w'], 4)] == 0:
        print('  width not used before by %s on %s: %.4f (uses %s)' % (t['net'], SH[t['layer']], t['w'], dict(use[k])))
print('width check done')
# U7 pins
print([(p['ref'], p['pad'], p['net'], p['x'], p['y'], p['w'], p['h']) for p in A['pads'] if p['ref'] in ('U7', 'L3', 'C149', 'R103')])
