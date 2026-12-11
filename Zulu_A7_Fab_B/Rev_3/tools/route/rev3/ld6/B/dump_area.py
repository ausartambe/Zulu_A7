"""dump every model object in a box (read-only): python -B dump_area.py x0 y0 x1 y1 [layer-substring]"""
import json, sys
M = json.load(open('C:/Users/tambe/Documents/Electronics/Zulu_A7/Zulu_A7_Fab_B/Rev_3/tools/route/rev3/fix2/model_saved_eco.json'))
x0, y0, x1, y1 = map(float, sys.argv[1:5])
lf = sys.argv[5] if len(sys.argv) > 5 else None
def inb(x, y, m=0):
    return x0 - m <= x <= x1 + m and y0 - m <= y <= y1 + m
print('PADS')
for p in M['pads']:
    if inb(p['x'], p['y'], max(p['w'], p['h']) / 2) and (not lf or any(lf in l for l in p['layers']) or p['drill']):
        print('  %s-%s %s (%.4f,%.4f) %s %.3fx%.3f %s drill %.3f' % (p['ref'], p['pad'], p['net'], p['x'], p['y'], p['shape'], p['w'], p['h'], p['layers'], p['drill']))
print('TRACKS')
for t in M['tracks']:
    if (inb(t['x1'], t['y1']) or inb(t['x2'], t['y2'])) and (not lf or lf in t['layer']):
        print('  %-14s %-12s w%.4f (%.4f,%.4f)-(%.4f,%.4f)' % (t['net'], t['layer'], t['w'], t['x1'], t['y1'], t['x2'], t['y2']))
print('VIAS')
for v in M['vias']:
    if inb(v['x'], v['y']) and (not lf or any(lf in l for l in v['span'])):
        print('  %-14s (%.4f,%.4f) %.2f/%.2f %s-%s' % (v['net'], v['x'], v['y'], v['size'], v['hole'], v['span'][0], v['span'][-1]))
