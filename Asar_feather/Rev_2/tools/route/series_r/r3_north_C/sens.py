"""Distance from this plan's new copper (tracks / vias) to sensitive nets (XADC: CHAN*, ANALOG*, NODE_P*, AIN*, VP/VN;
JTAG FPGA-T*), same layer, edge to edge, < 0.30 mm listed.   python sens.py"""
import re
from common import *
import route_conn as C
M = load('model_placed.json'); P = load('plan.json')
SENS = re.compile(r'^(CHAN|ANALOG|NODE_P|AIN|VP|VN|FPGA-T)')
rows = []
def tseg(t): return (t['x1'], t['y1'], t['x2'], t['y2'])
sens_t = [t for t in M['tracks'] if SENS.match(t['net'])]
sens_v = [v for v in M['vias'] if SENS.match(v['net'])]
sens_p = [p for p in M['pads'] if SENS.match(p['net'])]
for t in P['tracks']:
    for u in sens_t:
        if u['layer'] != t['layer']: continue
        d = C.seg_seg(tseg(t), tseg(u)) - t['w'] / 2 - u['w'] / 2
        if d < 0.3: rows.append((round(d, 3), t['net'], u['net'], t['layer'], tseg(t)))
    for v in sens_v:
        if t['layer'] in v['span']:
            d = C.seg_dist(*tseg(t), v['x'], v['y']) - t['w'] / 2 - v['size'] / 2
            if d < 0.3: rows.append((round(d, 3), t['net'], v['net'] + ' via', t['layer'], tseg(t)))
    for p in sens_p:
        if t['layer'] in (p['layers'] or STACK):
            d = C.seg_dist(*tseg(t), p['x'], p['y']) - t['w'] / 2 - max(p['w'], p['h']) / 2
            if d < 0.3: rows.append((round(d, 3), t['net'], '%s-%s %s' % (p['ref'], p['pad'], p['net']), t['layer'], tseg(t)))
for v in P['vias']:
    sp = vspan(v)
    for u in sens_t:
        if u['layer'] in sp:
            d = C.seg_dist(*tseg(u), v['x'], v['y']) - u['w'] / 2 - v['size'] / 2
            if d < 0.3: rows.append((round(d, 3), v['net'] + ' via', u['net'], u['layer'], (v['x'], v['y'])))
for r in sorted(set(rows)): print(' ', r)
print('%d new-copper items within 0.30 mm of XADC / JTAG copper' % len(set(rows)))
