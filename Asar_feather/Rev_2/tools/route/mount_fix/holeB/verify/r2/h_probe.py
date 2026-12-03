"""Do base-board via holes already sit < 0.24 apart on disjoint spans (DRC 0 board)? If so, Altium's hole-to-hole
rule ignores disjoint spans."""
import math
from g import REV, jl
B = jl(REV[2]['base'])
V = B['vias']
n = 0; ex = []
for i, a in enumerate(V):
    for b in V[i + 1:]:
        if abs(a['x'] - b['x']) > 0.6 or abs(a['y'] - b['y']) > 0.6:
            continue
        d = math.hypot(a['x'] - b['x'], a['y'] - b['y']) - a['hole'] / 2 - b['hole'] / 2
        if d < 0.24 and not set(a['span']) & set(b['span']):
            n += 1; ex.append((round(d, 3), a['net'], a['span'][0], a['span'][-1], b['net'], b['span'][0], b['span'][-1]))
        elif d < 0.24 and len(set(a['span']) & set(b['span'])) == 1 and not (abs(a['x'] - b['x']) < 1e-6 and abs(a['y'] - b['y']) < 1e-6):
            ex.append(('ONE-SHARED', round(d, 3), a['net'], a['span'], b['net'], b['span']))
print('base disjoint-span hole pairs < 0.24:', n)
print(sorted(ex, key=str)[:8])
