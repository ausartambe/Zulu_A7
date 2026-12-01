"""New pads >= 0.26 mm from every printing Top Overlay object (silk.json, read from the saved PcbDoc like
tools/route/led_labels/find_spots.py: texts as stroke-font ink boxes, tracks / arcs / fills as boxes).
    python silk_gate.py model_placed.json REF [REF ...]"""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
M = json.load(open(sys.argv[1])); refs = set(sys.argv[2:])
silk = json.load(open(os.path.join(HERE, 'silk.json')))
def gap(a, b):
    dx = max(a[0] - b[2], b[0] - a[2]); dy = max(a[1] - b[3], b[1] - a[3])
    return max(dx, dy) if dx < 0 and dy < 0 else math.hypot(max(dx, 0), max(dy, 0))
rows = []
for p in M['pads']:
    if p['ref'] in refs:
        b = (p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2)
        g, s = min((gap(b, s[1:]), s[0]) for s in silk)
        rows.append((round(g, 4), p['ref'] + '-' + p['pad'], s))
rows.sort()
for r in rows[:6]: print('  %.4f %-8s %s' % r)
bad = [r for r in rows if r[0] < 0.26]
print('silk_gate: %d pads, min %.4f -> %s' % (len(rows), rows[0][0], 'FAIL %d' % len(bad) if bad else 'PASS'))
sys.exit(1 if bad else 0)
