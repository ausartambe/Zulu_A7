"""Escape study, step 4: Top lanes through the part rows just outside U1's north and east edges (3 mil).
    python -B band.py
A lane is a 0.0762 track at 0.1524 pitch, kept 0.0762 + 0.0381 from every Top pad (any net) of the parts row."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
M = json.load(open(os.path.join(HERE, '..', 'rev4_model.json')))
K = 0.0762 + 0.0381
def lanes(intervals, lo, hi):
    iv = sorted((max(lo, a), min(hi, b)) for a, b in intervals if b > lo and a < hi)
    free = []; cur = lo
    for a, b in iv:
        if a > cur: free.append((cur, a))
        cur = max(cur, b)
    if cur < hi: free.append((cur, hi))
    n = sum(int((b - a) / 0.1524) + 1 for a, b in free if b - a >= 0)
    return n, free
X0, X1, Y0, Y1 = 19.9, 28.9, 6.93, 15.93
for name, sel, axis, lo, hi in (
        ('north row (y 16.3-17.6), x 19.6-29.2', lambda p: 16.3 < p['y'] < 17.6, 'x', 19.6, 29.2),
        ('east row (x 29.3-30.6), y 6.6-16.3', lambda p: 29.3 < p['x'] < 30.6, 'y', 6.6, 16.3)):
    ps = [p for p in M['pads'] if p['ref'] != 'U1' and 'Top Layer' in p['layers'] and sel(p)]
    iv = [((p['x'] if axis == 'x' else p['y']) - (p['w'] if axis == 'x' else p['h']) / 2 - K,
           (p['x'] if axis == 'x' else p['y']) + (p['w'] if axis == 'x' else p['h']) / 2 + K) for p in ps]
    n, free = lanes(iv, lo, hi)
    print('%s: parts %s; free Top lanes through the row: %d; free spans %s' % (name, sorted(set(p['ref'] for p in ps)), n,
          ' '.join('%.2f-%.2f' % f for f in free)))

# Bottom: the U1-U3 gap (x 29.3-31.5) and the strip under U3, cut lines along y
for name, x0, x1, lo, hi in (('Bottom, U1-U3 gap (x 29.3-31.5), y 6.6-16.3', 29.3, 31.5, 6.6, 16.3),
                             ('Bottom, under U3 (x 31.5-38.7), y 7.7-15.1', 31.5, 38.7, 7.7, 15.1)):
    ps = [p for p in M['pads'] if p['layers'] == ['Bottom Layer'] and x0 - 0.3 < p['x'] < x1 + 0.3]
    iv = [(p['y'] - p['h'] / 2 - K, p['y'] + p['h'] / 2 + K) for p in ps]
    n, free = lanes(iv, lo, hi)
    print('%s: parts %s; free Bottom lanes running E-W across the strip: %d; free spans %s' % (name, sorted(set(p['ref'] for p in ps)), n,
          ' '.join('%.2f-%.2f' % f for f in free)))
u8ep = [p for p in M['pads'] if p['ref'] == 'U8' and p['w'] > 2][0]
x4 = [p for p in M['pads'] if p['ref'] == 'X4']
print('U8 EP x %.2f-%.2f y %.2f-%.2f; X4 Top pads overlapping it: %s' % (u8ep['x'] - u8ep['w'] / 2, u8ep['x'] + u8ep['w'] / 2, u8ep['y'] - u8ep['h'] / 2, u8ep['y'] + u8ep['h'] / 2,
      [(p['pad'], p['x'], p['y'], p['w'], p['h'], p['layers']) for p in x4 if abs(p['x'] - u8ep['x']) < u8ep['w'] / 2 + p['w'] / 2 and abs(p['y'] - u8ep['y']) < u8ep['h'] / 2 + p['h'] / 2]))
