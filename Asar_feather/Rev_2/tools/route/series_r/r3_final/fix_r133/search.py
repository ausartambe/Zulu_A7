"""Search x/y shifts of R130, R132, R133 (south group) so every Top mask web (Euclidean, exp 0.05, U1 0) >= 0.10,
copper pad-pad >= 0.15 between parts, every Top track end that touched a moved pad stays inside it, and the moved
parts stay >= 0.27 from U3's body (y 7.43). Score: minimum web, then least movement."""
import json, math, itertools
pl = json.load(open('model_placed.json'))
pads = pl['pads']; tracks = [t for t in pl['tracks'] if t['layer'] == 'Top Layer']
MOV = ['R130', 'R132', 'R133']
def rect(x, y, w, h, e): return (x - w/2 - e, y - h/2 - e, x + w/2 + e, y + h/2 + e)
def rgap(a, b):
    dx = max(0, max(a[0], b[0]) - min(a[2], b[2])); dy = max(0, max(a[1], b[1]) - min(a[3], b[3])); return math.hypot(dx, dy)
top = [p for p in pads if 'Top Layer' in p['layers'] and not p.get('drill')]
# track ends on moved pads
ends = {}
for p in top:
    if p['ref'] in MOV:
        r = rect(p['x'], p['y'], p['w'], p['h'], 0)
        ends[(p['ref'], p['pad'])] = [(x, y) for t in tracks if t['net'] == p['net'] for x, y in ((t['x1'], t['y1']), (t['x2'], t['y2'])) if r[0]-1e-6 <= x <= r[2]+1e-6 and r[1]-1e-6 <= y <= r[3]+1e-6]
local = [p for p in top if 31.0 < p['x'] < 34.5 and 4.5 < p['y'] < 8.0]
rng = [round(-0.12 + 0.01*i, 2) for i in range(17)]
best = []
for d130, d132, d133x in itertools.product([0, 0.01, 0.02, 0.03, 0.04], [round(-0.01*i, 2) for i in range(13)], rng):
    for d133y in (0, -0.01, -0.02):
        sh = {'R130': (d130, 0), 'R132': (d132, 0), 'R133': (d133x, d133y)}
        P = [dict(p, x=p['x'] + sh.get(p['ref'], (0, 0))[0], y=p['y'] + sh.get(p['ref'], (0, 0))[1]) for p in local]
        ok = True
        for (ref, pad), pts in ends.items():
            q = next(p for p in P if p['ref'] == ref and p['pad'] == pad); r = rect(q['x'], q['y'], q['w'], q['h'], -0.01)
            if not all(r[0] <= x <= r[2] and r[1] <= y <= r[3] for x, y in pts): ok = False; break
        if not ok: continue
        mw = 9; mc = 9
        for a, b in itertools.combinations(P, 2):
            if a['ref'] == b['ref']: continue
            if a['ref'] not in MOV and b['ref'] not in MOV: continue
            ea = 0 if a['ref'] == 'U1' else 0.05; eb = 0 if b['ref'] == 'U1' else 0.05
            mw = min(mw, rgap(rect(a['x'], a['y'], a['w'], a['h'], ea), rect(b['x'], b['y'], b['w'], b['h'], eb)))
            mc = min(mc, rgap(rect(a['x'], a['y'], a['w'], a['h'], 0), rect(b['x'], b['y'], b['w'], b['h'], 0)))
        if mw >= 0.1 and mc >= 0.15:
            best.append((round(mw, 4), -round(abs(d130) + abs(d132) + abs(d133x) + abs(d133y), 3), d130, d132, d133x, d133y))
best.sort(reverse=True)
print(len(best), 'feasible; top 10 (minweb, -move, dR130x, dR132x, dR133x, dR133y):')
for b in best[:10]: print(' ', b)
least = sorted(best, key=lambda b: (b[1] * -1, -b[0]))[:5]
print('least movement:'); [print(' ', b) for b in least]
