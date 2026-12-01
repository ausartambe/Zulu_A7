"""Model for routing LED1 / N$LD1A with R83 at a candidate: python mk_r83.py cx cy rot out.json
rot 0: pad1 (LED1) east, pad2 west; 180: pad1 west; 90: pad1 north; 270: pad1 south."""
import sys
from common import *
from design import model_parts, final
cx, cy, rot = float(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3])
d = {0: (0.65, 0), 180: (-0.65, 0), 90: (0, 0.65), 270: (0, -0.65)}[rot]
w, h = (0.7, 0.9) if rot in (0, 180) else (0.9, 0.7)
r83 = {'R83': {'1': (r3(cx + d[0]), r3(cy + d[1]), w, h), '2': (r3(cx - d[0]), r3(cy - d[1]), w, h)}}
M, parts = model_parts(r83)
F = final(extra_del=[('LED1', (29.8, 6.85), (30.975, 6.85))])
F['pads'] = M['pads']
save(F, sys.argv[4])
print([p for p in M['pads'] if p['ref'] == 'R83'])
