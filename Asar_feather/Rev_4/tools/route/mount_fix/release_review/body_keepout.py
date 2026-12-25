"""Independent review: nearest part body to each hole per side (boxes of datasheet size from body_check.BODY,
centred on each part's pad extent, turned by the raw Altium rotation and placed on the raw Altium layer).
Connectors with mech outlines (X1, X3, X4, X5) and X2 housings are skipped here (unchanged by the fix)."""
# 2026-12-02 privacy fix (public repository): the local absolute paths are computed at run time, not written.
import os as _os
_ASAR = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', '..')).replace(chr(92), '/') + '/'   # Asar_feather/
import json, math, sys
from collections import defaultdict
R = _ASAR + 'Rev_2/'
sys.path.insert(0, R + 'tools')
from body_check import BODY
m = json.load(open(R + 'tools/route/mount_fix/release_review/model_review_saved.json'))
raw = {c['SOURCEDESIGNATOR']: c for c in json.load(open(R + 'tools/route/mount_fix/release_review/raw_comps_saved.json'))['comps']}
HOLES = {'A': (2.54, 2.54), 'B': (2.54, 20.32), 'C': (48.26, 2.54), 'D': (48.26, 20.32)}
pads = defaultdict(list)
for p in m['pads']:
    pads[p['ref']].append(p)
best = {}
for ref, c in raw.items():
    if c['PATTERN'] not in BODY or not pads[ref]:
        continue
    L, W, Lm, Wm = BODY[c['PATTERN']]
    rot = round(float(c['ROTATION'])) % 180
    x0 = min(p['x'] - p['w'] / 2 for p in pads[ref]); x1 = max(p['x'] + p['w'] / 2 for p in pads[ref])
    y0 = min(p['y'] - p['h'] / 2 for p in pads[ref]); y1 = max(p['y'] + p['h'] / 2 for p in pads[ref])
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    side = c['LAYER']
    for tag, (a, b) in (('nom', (L, W)), ('max', (Lm, Wm))):
        bx, by = (a, b) if rot == 0 else (b, a)
        for h, (hx, hy) in HOLES.items():
            d = math.hypot(max(abs(hx - cx) - bx / 2, 0), max(abs(hy - cy) - by / 2, 0))
            k = (h, side, tag)
            if k not in best or d < best[k][0]:
                best[k] = (round(d, 4), ref)
for h in 'ABCD':
    for side in ('TOP', 'BOTTOM'):
        print(h, side, 'nom', best.get((h, side, 'nom')), 'max', best.get((h, side, 'max')))
