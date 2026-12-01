"""Altium HoleToHoleClearance = 0.24 (9.4488 mil, stacked microvias allowed). If Altium compares holes whose spans merely
share a boundary layer (e.g. Top-L2 vs L2-L3 at different points), are there such pairs < 0.24 on base (DRC 0) and new
ones on the final board?"""
import json, math, os
from collections import Counter
SR = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
B = json.load(open(os.path.join(SR, 'model_base.json'))); F = json.load(open(os.path.join(SR, 'r3_final', 'model_placed.json')))
P = json.load(open(os.path.join(SR, 'r3_final', 'plan.json')))
ST = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
def sp(v):
    s = v.get('span') or ST[ST.index(v['from']):ST.index(v['to']) + 1]
    return set(s), set(zip(s, s[1:]))
def pairs(M, only=None):
    V = M['vias']; out = Counter(); ex = []
    idx = {}
    for i, v in enumerate(V): idx.setdefault((int(v['x'] // 0.5), int(v['y'] // 0.5)), []).append(i)
    for i, a in enumerate(V):
        if only and not only(a): continue
        la, da = sp(a)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for j in idx.get((int(a['x'] // 0.5) + dx, int(a['y'] // 0.5) + dy), ()):
                    if j <= i and not only: continue
                    if j == i: continue
                    b = V[j]; lb, db = sp(b)
                    d = math.hypot(a['x'] - b['x'], a['y'] - b['y'])
                    if d < 1e-3: continue
                    e = d - a['hole'] / 2 - b['hole'] / 2
                    if e < 0.24 and (la & lb) and not (da & db):
                        out['boundary-only'] += 1; ex.append((round(e, 3), a['net'], b['net'], a['x'], a['y'], b['x'], b['y'], sorted(la & lb)))
    return out, sorted(ex)[:5]
print('base  pairs < 0.24 sharing only a boundary layer:', pairs(B))
pk = {(v['net'], round(v['x'], 4), round(v['y'], 4), v['from'], v['to']) for v in P['vias']}
newf = lambda v: (v['net'], round(v['x'], 4), round(v['y'], 4), v['span'][0], v['span'][-1]) in pk
print('final pairs < 0.24 sharing only a boundary layer, involving a NEW via:', pairs(F, newf))
