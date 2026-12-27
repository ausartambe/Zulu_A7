"""Escape study, step 8: Rev 4 demand across the U1-U3 gap. Nets whose tracks cross the line x = 30.3 (y 6.6-16.3),
by layer, against the 4-layer capacity measured in band.py (Top 46 lanes through the R119-R134 column, Bottom 19).
    python -B cut.py"""
import json, os, collections
HERE = os.path.dirname(os.path.abspath(__file__))
M = json.load(open(os.path.join(HERE, '..', 'rev4_model.json')))
XC, Y0, Y1 = 30.3, 6.6, 16.3
by = collections.defaultdict(set)
for t in M['tracks']:
    if (t['x1'] - XC) * (t['x2'] - XC) < 0:
        y = t['y1'] + (XC - t['x1']) * (t['y2'] - t['y1']) / (t['x2'] - t['x1'])
        if Y0 < y < Y1: by[t['layer']].add(t['net'])
allnets = set().union(*by.values())
print('Rev 4 nets crossing x=30.3, y 6.6-16.3: %d distinct; per layer %s' % (len(allnets), {k: len(v) for k, v in sorted(by.items())}))
print('  of them GND/VCC3V3 (planes on A4):', sorted(n for n in allnets if n in ('GND', 'VCC3V3')))
