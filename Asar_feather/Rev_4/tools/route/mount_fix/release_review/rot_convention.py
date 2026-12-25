"""Independent review: for each (pattern, side), the mapping stored rotation -> direction of pad1->pad2 vector.
A moved part is consistent if its mapping matches the other parts of the same pattern and side."""
# 2026-12-02 privacy fix (public repository): the local absolute paths are computed at run time, not written.
import os as _os
_ASAR = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', '..')).replace(chr(92), '/') + '/'   # Asar_feather/
import json, math
from collections import defaultdict
R = _ASAR + 'Rev_2/tools/route/mount_fix/release_review/'
model = json.load(open(R + 'model_review_saved.json'))
raw = {c['SOURCEDESIGNATOR']: c for c in json.load(open(R + 'raw_comps_saved.json'))['comps']}
pads = defaultdict(dict)
for p in model['pads']:
    pads[p['ref']][p['pad']] = p
table = defaultdict(lambda: defaultdict(list))
for ref, pp in pads.items():
    if '1' not in pp or '2' not in pp or ref not in raw:
        continue
    c = raw[ref]
    vx, vy = pp['2']['x'] - pp['1']['x'], pp['2']['y'] - pp['1']['y']
    ang = round(math.degrees(math.atan2(vy, vx))) % 360
    # offset of mapping: vector angle minus stored rotation
    off = (ang - round(float(c['ROTATION']))) % 360
    table[(c['PATTERN'], c['LAYER'])][off].append(ref)
for (pat, side), offs in sorted(table.items()):
    if pat in ('R0402', 'C0402', 'C0603', 'R0201', 'C0201', 'LED0603', 'TDFN-8-2X3-P0.5', 'WSON-8-6X5-P1.27'):
        print(pat, side, {o: (len(v), sorted(v)[:12]) for o, v in offs.items()})
