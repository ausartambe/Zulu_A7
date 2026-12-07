"""survey of the X3 region of model_base.json (read-only)"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
M = json.load(open(os.path.join(HERE, '..', 'model_base.json')))
SD = ['SD-DAT0', 'SD-DAT1', 'SD-DAT2', 'SD-DAT3', 'SD-CMD', 'SD-CLK']
for p in M['pads']:
    if p['ref'] in ('X3', 'R80', 'C3', 'R34', 'R35', 'C11', 'X5', 'R81', 'R82', 'C12'):
        print('PAD', p['ref'], p['pad'], p['net'], p['x'], p['y'], p['w'], p['h'], p['shape'], p['layers'], p['drill'])
nets = set(sys.argv[1].split(',')) if len(sys.argv) > 1 else set(SD)
x0, x1 = (float(sys.argv[2]), float(sys.argv[3])) if len(sys.argv) > 3 else (0, 51)
for t in M['tracks']:
    if t['net'] in nets and (x0 <= max(t['x1'], t['x2'])) and min(t['x1'], t['x2']) <= x1:
        print('TRK', t['net'], t['layer'], t['w'], t['x1'], t['y1'], t['x2'], t['y2'])
for v in M['vias']:
    if v['net'] in nets and x0 <= v['x'] <= x1:
        print('VIA', v['net'], v['x'], v['y'], v['size'], v['hole'], v['span'][0], v['span'][-1])
