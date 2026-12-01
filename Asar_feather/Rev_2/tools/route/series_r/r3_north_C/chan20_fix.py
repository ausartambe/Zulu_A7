"""CHAN20 (XADC input) as ONE clean 3-mil L3 track, no vias, no staircase: replaces the router's CHAN20 copper between
the U1-field lane (y 15.736) and its re-laid diagonal (35.30, 18.00) with a hand polyline, every segment 0/45/90 and
>= the track width.  Measured clearances (route_check after): D5 L3 diagonal x+y=45.725 (0.18), D5 small vias
(30.225, 15.875) / (30.8, 15.45), D3 at y 16.20 (0.11), the C143 GND tie (32.4, 15.625) (0.19), D6 via (33.275,
16.425) (0.10), D5 via (33.925, 16.275) (0.11).
    python chan20_fix.py <plan_in.json> <plan_out.json>"""
import sys
from common import *

PTS = [(27.564, 15.736), (29.614, 15.736), (29.80, 15.55), (30.50, 15.55), (30.95, 16.00), (33.223, 16.00),
       (33.823, 16.60), (33.90, 16.60), (35.30, 18.00)]
plan = load(sys.argv[1])
old = [t for t in plan['tracks'] if t['net'] == 'CHAN20' and t['layer'] == L3 and max(t['x1'], t['x2']) <= 35.3001 and
       min(t['x1'], t['x2']) >= 27.56]
plan['tracks'] = [t for t in plan['tracks'] if t not in old] + path('CHAN20', PTS, L3, 0.0762)
assert not any(v['net'] == 'CHAN20' for v in plan['vias'])
save(plan, sys.argv[2], 0)
print('CHAN20: replaced %d tracks by %d' % (len(old), len(PTS) - 1))
