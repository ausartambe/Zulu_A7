"""centre.py RESULT.json OUT.json -- every track that ends inside a plated through-hole pad of its net goes on to the pad centre.
A track that already aims at the centre is lengthened; the others are listed (they need a hand)."""
# Asar Feather Rev 4 port (2026-12-23) of Zulu_A7_Fab_B/Rev_7/tools/route/human_route/centre.py; unchanged (X2 header pins, X1 slot lugs and X4 pins are the plated holes)
import json, math, sys
M = json.load(open(sys.argv[1])); base = json.load(open(__file__.replace(chr(92), '/').rsplit('/', 1)[0] + '/model_base.json')); n = 0; left = []
for p in base['pads']:
    if not (p['drill'] > 0 and p['plated']): continue
    for t in M['tracks']:
        if t['net'] != p['net']: continue
        for a, b in (('1', '2'), ('2', '1')):
            x, y, u, v = t['x' + a], t['y' + a], t['x' + b], t['y' + b]
            if abs(x - p['x']) > p['w'] / 2 or abs(y - p['y']) > p['h'] / 2 or math.hypot(x - p['x'], y - p['y']) < 0.002: continue
            if abs(u - p['x']) < p['w'] / 2 and abs(v - p['y']) < p['h'] / 2: continue            # a piece wholly inside the pad
            if any(q is not t and q['net'] == t['net'] and q['layer'] == t['layer'] and min(math.hypot(q['x1'] - x, q['y1'] - y), math.hypot(q['x2'] - x, q['y2'] - y)) < 0.002 for q in M['tracks']): continue
            L = math.hypot(x - u, y - v); off = abs((p['x'] - u) * (y - v) - (p['y'] - v) * (x - u)) / L
            if off < 0.004: t['x' + a], t['y' + a] = p['x'], p['y']; n += 1
            else: left.append('%s-%s %s %s end %.3f,%.3f centre %.3f,%.3f' % (p['ref'], p['pad'], t['net'], t['layer'], x, y, p['x'], p['y']))
json.dump(M, open(sys.argv[2], 'w')); print('lengthened', n, ' left', len(left)); print('\n'.join(left))
