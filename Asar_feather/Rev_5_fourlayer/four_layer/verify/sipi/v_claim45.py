"""Claims 4-5 cross-checks from rev4_model.json: VCC1V0 geometry and widths; return-path inductance at a
GND<->VCC3V3 transition for the actual via radii; distance from SDRAM ref-change sites to VCC3V3-GND caps."""
import json, math, os, collections
HERE = os.path.dirname(os.path.abspath(__file__))
M = json.load(open(os.path.join(HERE, '..', '..', 'rev4_model.json')))
P, T, V = M['pads'], M['tracks'], M['vias']
u1v = [p for p in P if p['ref'] == 'U1' and p['net'] == 'VCC1V0']
c84 = [p for p in P if p['ref'] == 'C84' and p['net'] == 'VCC1V0'][0]
bx = sum(p['x'] for p in u1v) / len(u1v); by = sum(p['y'] for p in u1v) / len(u1v)
print('U1 VCC1V0 balls %d, centroid (%.2f, %.2f); C84 (%.2f, %.2f) on %s; straight %.2f mm, Manhattan %.2f mm'
      % (len(u1v), bx, by, c84['x'], c84['y'], c84['layers'], math.hypot(bx - c84['x'], by - c84['y']), abs(bx - c84['x']) + abs(by - c84['y'])))
L = collections.defaultdict(float); Wd = collections.defaultdict(set)
for t in T:
    if t['net'] == 'VCC1V0':
        L[t['layer']] += math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']); Wd[t['layer']].add(t['w'])
print('VCC1V0 tracks by layer:', {k: (round(v, 1), sorted(Wd[k])) for k, v in L.items()})

# return-path inductance, two vias through a cavity of thickness d, radii r1, r2, spacing D: L = mu0 d/(2 pi) ln(D^2/(r1 r2))
mu0 = 4e-7 * math.pi
for d in (1.00, 1.30):
    for D in (0.5, 1.0, 2.0, 2.85):
        for r1, r2, lab in ((0.10, 0.10, 'r 0.10 both (sipi)'), (0.075, 0.075, 'buried 0.15 both'), (0.075, 0.05, 'buried 0.15 + 0.10 laser-stack cap via')):
            Lc = mu0 * d * 1e-3 / (2 * math.pi) * math.log(D * D / (r1 * r2)) * 1e9
            print('  d %.2f D %.2f %-38s cavity %.2f nH, +0.6 nH cap = %.2f nH' % (d, D, lab, Lc, Lc + 0.6))

# VCC3V3-GND capacitors and distance from each SDRAM GND<->VCC ref-change site
byref = collections.defaultdict(list)
for p in P: byref[p['ref']].append(p)
caps = [(r, sum(q['x'] for q in ps) / len(ps), sum(q['y'] for q in ps) / len(ps), ps[0]['layers'][0]) for r, ps in byref.items()
        if r.startswith('C') and {q['net'] for q in ps} == {'GND', 'VCC3V3'}]
print('VCC3V3-GND caps: %d (Bottom %d)' % (len(caps), sum(1 for c in caps if c[3] == 'Bottom Layer')))
