"""ties.py -- every GND_TOP / GND_BOTTOM piece of the saved board: its direct vias to L2 (a GND via whose span reaches
L2-GND and whose land touches the piece, or a GND pad of the piece with such a via) and the farthest outline point from
the nearest one (read-only).   python -B ties.py"""
import math
import sys

sys.dont_write_bytecode = True
import rd  # noqa: E402

B = rd.load(rd.SAVED)
STK = rd.STACK


def reaches_l2(v, L):
    i, j = STK.index(v['span'][0]), STK.index(v['span'][-1])
    return i <= 1 <= j and (L in v['span'])


rows = []
for r in B['regions']:
    if r['pname'] not in ('GND_TOP', 'GND_BOTTOM'):
        continue
    L = r['layer']
    rings = [r['pts']] + r['holes']
    ties = [(v['x'], v['y']) for v in B['vias'] if v['net'] == 'GND' and reaches_l2(v, L) and rd.ring_pt_dist(rings, v['x'], v['y']) <= v['size'] / 2 + 0.01]
    # stacked columns on the Bottom: L5-Bot laser on top of L4-L5 / L3-L4 / L2-L3 at the same XY
    if L == 'Bottom Layer':
        col = {}
        for v in B['vias']:
            if v['net'] == 'GND':
                col.setdefault((round(v['x'], 3), round(v['y'], 3)), set()).update(v['span'])
        for v in B['vias']:
            if v['net'] == 'GND' and 'Bottom Layer' in v['span'] and 'L2-GND' in col[(round(v['x'], 3), round(v['y'], 3))] and \
                    rd.ring_pt_dist(rings, v['x'], v['y']) <= v['size'] / 2 + 0.01:
                ties.append((v['x'], v['y']))
    ties = sorted(set((round(a, 3), round(b, 3)) for a, b in ties))
    far = max(min((math.hypot(x - a, y - b) for a, b in ties), default=99) for x, y in r['pts'])
    area = rd.regions.area(r['pts']) - sum(map(rd.regions.area, r['holes']))
    rows.append((L[:3], round(area, 2), len(ties), round(far, 2), tuple(round(v, 2) for v in r['pts'][0])))
for z in sorted(rows, key=lambda z: (z[2], -z[3])):
    print('  %s piece %7.2f mm2  ties %2d  farthest point from a tie %5.2f mm  at %s' % z)
