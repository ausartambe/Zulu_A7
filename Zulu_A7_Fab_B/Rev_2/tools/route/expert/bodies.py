"""bodies.py PART.json ...   -- part-to-part gaps of the plan (tools/body_check.py model, X2 housings included) for the moved parts; exit 1 on an overlap or under 0.10 mm to a pad / body,
0.05 mm to the X2 housings (rule ComponentClearance_X2), 0.254 mm body to body (rule ComponentClearance).  Parts that did not move are the release gate's business."""
import json, sys
sys.dont_write_bytecode = True
import xp
sys.path.insert(0, xp.HERE + '/../..'); import body_check as BC
M = xp.base(); P = [json.load(open(a)) for a in sys.argv[1:]]; P = [p for p in P if isinstance(p.get('tracks', []), list)]; e = xp.apply(M, P); assert not e, e
D = json.load(open(xp.HERE + '/comps_base.json')); C = {c['ref']: c for c in D['comps']}; mv = {m['ref']: m for p in P for m in p.get('moves', [])}
b0 = {(q['ref'], q['pad']): q for q in xp.base()['tp']}
for r, m in mv.items():
    C[r]['layer'] = 'TOP' if m['layer'] == 'Top Layer' else 'BOTTOM'; a, b = m['pads']['1'], m['pads']['2']; o1, o2 = b0[(r, '1')], b0[(r, '2')]
    if (abs(a[0] - b[0]) > abs(a[1] - b[1])) != (abs(o1['x'] - o2['x']) > abs(o1['y'] - o2['y'])): C[r]['rot'] = (C[r]['rot'] + 90) % 360
pads = []
for q in M['tp']:
    s = next(iter(q['layers'].values())); w, h = (s['w'], s['h']) if round(s['rot']) % 180 == 0 else (s['h'], s['w']); pads.append(dict(ref=q['ref'], pad=q['pad'], x=q['x'], y=q['y'], w=w, h=h, layers=[] if q['drill'] else list(q['layers'])))
R = BC.check(BC.build({'pads': pads}, D), set(mv), .30); bad = 0; seen = {}
for s, k, a, b, p, g in R:
    if (s, k, a, b) not in seen or g < seen[(s, k, a, b)][1]: seen[(s, k, a, b)] = (p, g)
for (s, k, a, b), (p, g) in sorted(seen.items(), key=lambda z: z[1][1]):
    lim = (.05 if 'X2' in a + b else .254) if k == 'body_body' else 0 if k == 'body_body_max' or 'X2' in a + b else .10; f = g < lim - 1e-6; bad += f; print('  %s %-6s %-13s %-10s %-10s %-3s %.3f' % ('FAIL' if f else 'near', s, k, a, b, p, g))
print('BODIES', 'FAIL %d' % bad if bad else 'PASS', '| moved parts', len(mv)); sys.exit(1 if bad else 0)
