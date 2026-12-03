"""Hole-to-hole precedent on the saved board: drill pairs closer than 0.24 edge to edge, split by span relation;
and what the LED0_G via next to the new R82-1 laser is."""
from vgeo import *
b = board(PCB)
d = b['d']
dr = []
for r in records(d, 'Vias6/Data'):
    s = r[1][0]
    x, y, dia, hole = [v * U for v in struct.unpack_from('<4i', s, 13)]
    i0, i1 = sorted((STACK.index(s[29]), STACK.index(s[30])))
    dr.append((x, y, hole / 2, i0, i1, b['N'][struct.unpack_from('<H', s, 3)[0]], dia))
cnt = collections.Counter()
ex = collections.defaultdict(list)
for i, a in enumerate(dr):
    for c in dr[i + 1:]:
        if abs(a[0] - c[0]) > 0.6 or abs(a[1] - c[1]) > 0.6:
            continue
        cc = math.hypot(a[0] - c[0], a[1] - c[1])
        g = cc - a[2] - c[2]
        if g >= 0.24:
            continue
        if cc < 1e-4:
            rel = 'stacked (same xy)'
        elif a[4] < c[3] or c[4] < a[3]:
            rel = 'disjoint spans, offset'
        elif a[4] == c[3] or c[4] == a[3]:
            rel = 'adjacent spans (share a layer), offset'
        else:
            rel = 'overlapping spans, offset'
        cnt[rel] += 1
        ex[rel].append((round(g, 4), a[5], (round(a[0], 3), round(a[1], 3)), NAME[STACK[a[3]]] + '-' + NAME[STACK[a[4]]],
                        c[5], (round(c[0], 3), round(c[1], 3)), NAME[STACK[c[3]]] + '-' + NAME[STACK[c[4]]]))
print('saved board via-via drill pairs under 0.24 edge-to-edge:', dict(cnt))
for k, v in ex.items():
    v.sort()
    print(k, 'min', v[0])
    for e in v[:4]:
        print('    ', e)
print('vias at the LED0_G site near (37.925, 4.1):')
for a in dr:
    if abs(a[0] - 37.925) < 0.4 and abs(a[1] - 4.1) < 0.4:
        print('   ', a[5], round(a[0], 4), round(a[1], 4), 'dia %.3f hole %.3f' % (a[6], 2 * a[2]), NAME[STACK[a[3]]], '-', NAME[STACK[a[4]]])
