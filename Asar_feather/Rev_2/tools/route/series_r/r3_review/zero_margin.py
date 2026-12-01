"""The 9 SDRAM inner pairs at exactly 0.1000 mm vs the board rule Clearance_SDRAM_INNER = 3.937 mil (39370 internal
units of 1e-4 mil): gap after MMsToCoord rounding (round and trunc), as Altium will hold it."""
import json, math, os
SR = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
F = json.load(open(os.path.join(SR, 'r3_final', 'model_placed.json')))
U = 2.54e-6
def c(v, f): return f(v / U)
def segpt(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1; L2 = dx*dx + dy*dy
    t = 0 if L2 < 1e-18 else max(0, min(1, ((px-x1)*dx + (py-y1)*dy)/L2))
    return math.hypot(px-(x1+t*dx), py-(y1+t*dy))
pairs = [(4676, 1712), (4647, 746), (4622, 1723), (4631, 1120), (4633, 692), (4633, 696), (4600, 746), (4586, 1768), (4639, 1753)]
for f, name in ((round, 'round'), (math.floor, 'trunc')):
    res = []
    for ti, vi in pairs:
        t = F['tracks'][ti]; v = F['vias'][vi]
        d = segpt(c(v['x'], f), c(v['y'], f), c(t['x1'], f), c(t['y1'], f), c(t['x2'], f), c(t['y2'], f))
        g = d - c(t['w'], f) / 2 - c(v['size'], f) / 2
        res.append((round(g, 2), t['net'], v['net'], t['layer']))
    print(name, 'rule 39370 units; gaps:', res, '-> under rule:', sum(1 for r in res if r[0] < 39370 - 1e-6))
