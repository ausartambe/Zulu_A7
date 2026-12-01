"""Last clean-up step (applied after finalize.py v6 and fix_angles.py v6): the SDRAM-D1 stub came out of the router as
one off-45 segment (32.55,14.775)-(31.875,16.075) squeezed between BS1 and D4; neither gloss_new.py nor
fix_angles.py found a 2-segment dogleg.  Replace it with vertical / 45 deg / vertical on the corridor centre line
y = 47.5 - x (checked with restore.ok_track at the router rules), then rewrite plan.json.   python fix_d1.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import finalize as Fz  # noqa: E402
import restore as Rs  # noqa: E402

M = json.load(open(os.path.join(HERE, 'model_placed.json')))
S = json.load(open(os.path.join(HERE, 'v6', 'model_parts.json')))
t = [t for t in M['tracks'] if t['net'] == 'SDRAM-D1' and abs(t['x1'] - 32.55) < 1e-3 and abs(t['y2'] - 16.075) < 1e-3][0]
rest = [u for u in M['tracks'] if u is not t]
poly = [(32.55, 14.775), (32.55, 14.95), (31.875, 15.625), (31.875, 16.075)]
segs = [dict(t, x1=p[0], y1=p[1], x2=q[0], y2=q[1]) for p, q in zip(poly, poly[1:])]
assert all(Rs.ok_track(dict(M, tracks=rest), s) for s in segs)
M = Fz.dedupe(dict(M, tracks=rest + segs))
json.dump(M, open(os.path.join(HERE, 'model_placed.json'), 'w'))
json.dump(Fz.diff(S, M), open(os.path.join(HERE, 'plan.json'), 'w'), indent=0)
print('SDRAM-D1 stub rebuilt as', poly)
