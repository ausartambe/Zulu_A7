# Rev 1 copy of the round-1 verifier script (holeB/verify/v2b_h2h.py), paths re-pointed to the Rev 1 board / model
# and to holeB/rev1/; logic unchanged. Generated 2026-12-02.
"""Does the saved (DRC 0) board already have via holes closer than 0.24 mm in non-overlapping spans? If so Altium's
HoleToHoleClearance ignores span-disjoint pairs and the new EE-CS / CLPROG pair (0.075) is legal by precedent."""
# 2026-12-02 privacy fix (public repository): the local absolute paths are computed at run time, not written.
import os as _os
_ASAR = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', '..', '..', '..')).replace(chr(92), '/') + '/'   # Asar_feather/
import json, math, collections
B = json.load(open(_ASAR + 'Rev_1/tools/route/mount_fix/model_base.json'))
SN = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
V = B['vias']
n_dis = 0; n_ov = 0; ex = []
grid = collections.defaultdict(list)
for i, v in enumerate(V):
    grid[(int(v['x'] / 0.5), int(v['y'] / 0.5))].append(i)
for i, v in enumerate(V):
    gx, gy = int(v['x'] / 0.5), int(v['y'] / 0.5)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for j in grid[(gx + dx, gy + dy)]:
                if j <= i: continue
                w = V[j]
                d = math.hypot(v['x'] - w['x'], v['y'] - w['y'])
                if d < 1e-3: continue
                g = d - v['hole'] / 2 - w['hole'] / 2
                if g < 0.24:
                    a1, b1 = SN.index(v['span'][0]), SN.index(v['span'][-1])
                    a2, b2 = SN.index(w['span'][0]), SN.index(w['span'][-1])
                    disj = b1 < a2 or b2 < a1
                    if disj:
                        n_dis += 1
                        if len(ex) < 5: ex.append((round(g, 3), v['net'], v['span'][0], v['span'][-1], w['net'], w['span'][0], w['span'][-1], v['x'], v['y']))
                    else:
                        n_ov += 1
print('base board via-hole pairs < 0.24: span-disjoint %d, span-overlapping %d' % (n_dis, n_ov))
for e in ex: print('  ', e)
for p in B['pads']:
    if p['ref'] in ('U7', 'R103'):
        print(p['ref'], p['pad'], p['net'], p['x'], p['y'], p['w'], p['h'], p['layers'][0])
