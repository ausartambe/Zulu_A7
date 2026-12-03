import json, math, sys
m = json.load(open('../../model_base.json'))
X0, X1, Y0, Y1 = [float(a) for a in sys.argv[1:5]]
HX, HY = 2.54, 20.32
def inb(x, y): return X0 <= x <= X1 and Y0 <= y <= Y1
refs = sorted({p['ref'] for p in m['pads'] if inb(p['x'], p['y'])})
print('REFS', refs)
for p in sorted(m['pads'], key=lambda p: (p['ref'], p['pad'])):
    if inb(p['x'], p['y']):
        print('PAD %-5s %-3s %-14s (%.4f,%.4f) %s %.3fx%.3f %s drill %.3f r=%.3f' % (p['ref'], p['pad'], p['net'], p['x'], p['y'], p['shape'], p['w'], p['h'], ','.join(l[:3] for l in p['layers']), p['drill'], math.hypot(p['x']-HX, p['y']-HY)))
for v in sorted(m['vias'], key=lambda v: (v['x'], v['y'])):
    if inb(v['x'], v['y']):
        print('VIA %-14s (%.4f,%.4f) %.2f/%.2f %s r=%.3f' % (v['net'], v['x'], v['y'], v['size'], v['hole'], '-'.join(l[:3] for l in v['span']), math.hypot(v['x']-HX, v['y']-HY)))
for t in sorted(m['tracks'], key=lambda t: (t['layer'], t['net'])):
    if inb(t['x1'], t['y1']) or inb(t['x2'], t['y2']):
        print('TRK %-12s %-14s w%.4f (%.4f,%.4f)-(%.4f,%.4f)' % (t['layer'], t['net'], t['w'], t['x1'], t['y1'], t['x2'], t['y2']))
