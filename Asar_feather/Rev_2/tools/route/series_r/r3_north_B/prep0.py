"""model_s1.json: r2_merged/model_placed + S1 fix (dead FPGA-CCLK stack removed) + the 8 north balls on SDRAM-D0..7.
rip0.json: every track/via of the rippable nets that lies (any part) inside the corridor box, except U1-field copper
(both ends x <= XW).  ripped.json = model_s1 minus rip0 (for viewing / capacity)."""
import json
import os
import sys
from common import *  # noqa

XW = float(os.environ.get('XW', '29.45'))
BOX = (XW, 39.2, 12.35, 17.9)
RIP = os.environ.get('RIP', 'D0,D1,D2,D3,D4,D5,D6,D7,A2,A3,BS1,LDQM,RAS#,WE#,SD-CMD,CHAN20').split(',')

M = load(MERGED)
fx = load(S1FIX)['remove_vias_add']
M = apply_plan(M, {'remove_vias': fx})
n = 0
for p in M['pads']:
    if p['ref'] == 'U3' and p['pad'] in NORTH_BALLS:
        assert p['net'] == 'D%d' % NORTH_BALLS[p['pad']], p
        p['net'] = 'SDRAM-D%d' % NORTH_BALLS[p['pad']]
        n += 1
assert n == 8
json.dump(M, open(os.path.join(HERE, 'model_s1.json'), 'w'))


def inb(x, y):
    return BOX[0] < x <= BOX[1] and BOX[2] <= y <= BOX[3]


rt, rv = [], []
for t in M['tracks']:
    if t['net'] not in RIP:
        continue
    pts = [(t['x1'] + (t['x2'] - t['x1']) * k / 20, t['y1'] + (t['y2'] - t['y1']) * k / 20) for k in range(21)]
    if any(inb(x, y) for x, y in pts):
        rt.append(t)
for v in M['vias']:
    if v['net'] in RIP and inb(v['x'], v['y']):
        rv.append(v)
json.dump({'remove': rt, 'remove_vias': [pv(v) for v in rv], 'tracks': [], 'vias': []},
          open(os.path.join(HERE, 'rip0.json'), 'w'), indent=0)
R = apply_plan(M, {'remove': rt, 'remove_vias': [pv(v) for v in rv]})
json.dump(R, open(os.path.join(HERE, 'ripped.json'), 'w'))
from collections import Counter
print('ripped tracks', Counter(t['net'] for t in rt))
print('ripped vias', Counter(v['net'] for v in rv))
isl = C.islands(R)
oc = C.open_count(isl)
print('opens', sum(oc.values()), dict(oc))
