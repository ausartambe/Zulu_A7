"""What stands in the way of the Molex X3 at a given front line XF and centre YC (read-only, on model_base.json).
    python -B conflicts.py [XF] [YC]"""
import json, os, sys
sys.dont_write_bytecode = True
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, '..', '..'))
import route_conn as C, body_check as BC, pattern as P, math
XF = float(sys.argv[1]) if len(sys.argv) > 1 else 51.0
YC = float(sys.argv[2]) if len(sys.argv) > 2 else 11.43
M = json.load(open(os.path.join(H, 'model_base.json'))); D = json.load(open(os.path.join(H, 'comps_base.json')))
B = P.board(XF, YC)
bx = lambda b: {'x': (b[0]+b[2])/2, 'y': (b[1]+b[3])/2, 'w': b[2]-b[0], 'h': b[3]-b[1], 'shape': 'rect', 'ref': 'X3'}
def dpt(b, x, y): return math.hypot(max(b[0]-x, 0, x-b[2]), max(b[1]-y, 0, y-b[3]))
print('XF %.2f YC %.2f body %s' % (XF, YC, B['body']))
for k, b in B['pads'].items(): print('  pad %-2s %-8s %s' % (k, P.NETS[k], b))
for b in B['ko']: print('  ko', b)
parts = BC.build(M, D)['Bottom']
print('-- parts'); hits = {}
for r, p in parts.items():
    if r == 'X3': continue
    for b in p['body']:
        g = BC.gap(B['body'], b)
        if g < 0.25: print('  body/body %-9s %.3f' % (r, g))
    for pb, q in p['pads']:
        g = BC.gap(B['body'], pb); n = min((BC.gap(x, pb), k) for k, x in B['pads'].items())
        if g < 0.25 or n[0] < 0.25: print('  %-5s-%s body %.3f pad %s %.3f' % (r, q['pad'], g, n[1], n[0]))
print('-- vias on Bottom: pad<0.15 (land to pad) or no-copper<0.05 ; through vias NO-PLUG need >= mask')
for v in M['vias']:
    if 'Bottom Layer' not in v['span']: continue
    r = v['size']/2; n = min((dpt(b, v['x'], v['y'])-r, k) for k, b in B['pads'].items()); k = min(dpt(b, v['x'], v['y'])-r for b in B['ko'])
    if n[0] < 0.15 or k < 0.05: print('  %-11s (%.3f, %.3f) %.2f/%.2f %s  pad %s %.3f  ko %.3f' % (v['net'], v['x'], v['y'], v['size'], v['hole'], v['span'][0][:2], n[1], n[0], k))
print('-- Bottom tracks')
for t in M['tracks']:
    if t['layer'] != 'Bottom Layer': continue
    s = (t['x1'], t['y1'], t['x2'], t['y2']); r = t['w']/2
    n = min((C.pad_seg(bx(b), s)-r, k) for k, b in B['pads'].items()); k = min(C.pad_seg(bx(b), s)-r for b in B['ko'])
    if n[0] < 0.0762 or k < 0.0: print('  %-11s w%.3f (%.3f,%.3f)-(%.3f,%.3f) pad %s %.3f ko %.3f' % (t['net'], t['w'], *s, n[1], n[0], k))
