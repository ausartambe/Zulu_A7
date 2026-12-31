"""dump_area.py -- list model copper in a window (planner C scratch, read-only)."""
import json, sys
sys.dont_write_bytecode = True
M = json.load(open(sys.argv[1]))
x0, y0, x1, y1 = map(float, sys.argv[2:6])
def inb(x, y): return x0 <= x <= x1 and y0 <= y <= y1
print('PADS')
for p in M['pads']:
    if inb(p['x'], p['y']):
        print('  %-5s %-4s %-14s (%.4f, %.4f) %s %.3fx%.3f %s drill %.3f' % (p['ref'], p['pad'], p['net'], p['x'], p['y'], p['shape'], p['w'], p['h'], ','.join(l.split('-')[0].replace(' Layer','') for l in p['layers']), p['drill']))
print('TRACKS')
for t in sorted(M['tracks'], key=lambda t: (t['layer'], t['net'])):
    if inb(t['x1'], t['y1']) or inb(t['x2'], t['y2']):
        print('  %-12s %-14s w%.4f (%.4f, %.4f)-(%.4f, %.4f)' % (t['layer'], t['net'], t['w'], t['x1'], t['y1'], t['x2'], t['y2']))
print('VIAS')
for v in M['vias']:
    if inb(v['x'], v['y']):
        print('  %-14s (%.4f, %.4f) %.2f/%.2f %s' % (v['net'], v['x'], v['y'], v['size'], v['hole'], '-'.join(s.split('-')[0].replace(' Layer','') for s in v['span'])))
