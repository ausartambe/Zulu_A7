"""dump copper in a box per layer (planner C helper; read-only)"""
import json, sys
M = json.load(open(sys.argv[1]))
x0, y0, x1, y1 = [float(v) for v in sys.argv[2].split(',')]
def inb(x, y, m=0):
    return x0 - m <= x <= x1 + m and y0 - m <= y <= y1 + m
print('PADS')
for p in M['pads']:
    if inb(p['x'], p['y']):
        print('  %-5s %-3s %-10s (%.4f,%.4f) %s %.3fx%.3f %s drill %.3f %s' % (p['ref'], p['pad'], p['net'], p['x'], p['y'], p['shape'], p['w'], p['h'], ','.join(l.split('-')[0].replace(' Layer','') for l in p['layers']), p['drill'], p.get('layer_wh','')))
for L in ['Top Layer','L2-GND','L3-SIG','L4-SIG','L5-VCC3V3','Bottom Layer']:
    print('TRACKS', L)
    for t in M['tracks']:
        if t['layer'] == L and (inb(t['x1'], t['y1']) or inb(t['x2'], t['y2'])):
            print('  %-10s w%.4f (%.4f,%.4f)-(%.4f,%.4f)' % (t['net'], t['w'], t['x1'], t['y1'], t['x2'], t['y2']))
print('VIAS')
for v in M['vias']:
    if inb(v['x'], v['y']):
        print('  %-10s (%.4f,%.4f) %.2f/%.2f %s-%s' % (v['net'], v['x'], v['y'], v['size'], v['hole'], v['span'][0].split('-')[0].replace(' Layer',''), v['span'][-1].split('-')[0].replace(' Layer','')))
