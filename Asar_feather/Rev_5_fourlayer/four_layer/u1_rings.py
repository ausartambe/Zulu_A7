"""4-layer study, step 2: CPG236 (U1) ball map from the board - which grid positions carry balls, which nets, ring depth."""
import json, collections, sys
M = json.load(open('rev4_model.json'))
ps = [p for p in M['pads'] if p['ref'] == 'U1']
xs = sorted(set(round(p['x'], 2) for p in ps)); ys = sorted(set(round(p['y'], 2) for p in ps))
x0, y0 = min(xs), min(ys)
grid = {}
for p in ps:
    i = round((p['x'] - x0) / 0.5); j = round((p['y'] - y0) / 0.5); grid[(i, j)] = p
N = max(max(i for i, j in grid), max(j for i, j in grid)) + 1
print('grid %dx%d, balls %d, empty positions %d' % (N, N, len(grid), N * N - len(grid)))
def cls(n):
    if n == 'GND': return 'G'
    if n.startswith('VCC') or n in ('VU',): return 'P'
    if not n or n.startswith('NetU1') or n.startswith('unconnected'): return '.'
    return 'S'
rows = []
for j in reversed(range(N)):
    rows.append(''.join(cls(grid[(i, j)]['net']) if (i, j) in grid else ' ' for i in range(N)))
print('\n'.join(rows))
ring = lambda i, j: min(i, j, N - 1 - i, N - 1 - j) + 1
c = collections.Counter((ring(i, j), cls(p['net'])) for (i, j), p in grid.items())
for r in range(1, (N + 1) // 2 + 1):
    print('ring %2d: S %3d  P %3d  G %3d  unused %3d  empty %3d' % (r, c[(r, 'S')], c[(r, 'P')], c[(r, 'G')], c[(r, '.')],
          sum(1 for i in range(N) for j in range(N) if ring(i, j) == r and (i, j) not in grid)))
pw = collections.Counter(p['net'] for p in ps if cls(p['net']) == 'P'); print('power balls:', dict(pw))
# what sits under U1 on the bottom side
bx0, bx1, by0, by1 = x0 - 0.3, x0 + (N - 1) * 0.5 + 0.3, y0 - 0.3, y0 + (N - 1) * 0.5 + 0.3
under = collections.Counter(p['ref'] for p in M['pads'] if p['layers'] == ['Bottom Layer'] and bx0 < p['x'] < bx1 and by0 < p['y'] < by1)
print('U1 field %.2f-%.2f x %.2f-%.2f; bottom parts under it: %s' % (bx0, bx1, by0, by1, dict(under)))
vin = collections.Counter('>'.join(v['span']) for v in M['vias'] if bx0 < v['x'] < bx1 and by0 < v['y'] < by1)
print('vias inside U1 field:', dict(vin))
