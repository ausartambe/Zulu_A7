"""dump copper in a box of a route model, by layer (analysis helper, read-only)."""
import json, sys
M = json.load(open(sys.argv[1]))
x0, y0, x1, y1 = [float(v) for v in sys.argv[2].split(',')]
def inb(x, y): return x0 <= x <= x1 and y0 <= y <= y1
print('PADS')
for p in M['pads']:
    if inb(p['x'], p['y']):
        print('  %-8s %-3s %-10s (%.4f,%.4f) %.3fx%.3f drill %.3f %s' % (p['ref'], p['pad'], p['net'], p['x'], p['y'], p['w'], p['h'], p['drill'], ','.join(l[:3] for l in p['layers']) if not p['drill'] else 'TH'))
L = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
for l in L:
    ts = [t for t in M['tracks'] if t['layer'] == l and (inb(t['x1'], t['y1']) or inb(t['x2'], t['y2']))]
    print('TRACKS', l, len(ts))
    for t in sorted(ts, key=lambda t: (t['net'], t['x1'])):
        print('  %-10s w%.4f (%.4f,%.4f)-(%.4f,%.4f)' % (t['net'], t['w'], t['x1'], t['y1'], t['x2'], t['y2']))
print('VIAS')
for v in sorted([v for v in M['vias'] if inb(v['x'], v['y'])], key=lambda v: (v['net'], v['x'], v['y'])):
    print('  %-10s (%.4f,%.4f) %.2f/%.2f %s-%s' % (v['net'], v['x'], v['y'], v['size'], v['hole'], v['span'][0][:3], v['span'][-1][:3]))
