"""Independent review: pad-copper distance of every CPL part to the four straight board edges (< 1.6 mm listed),
0201 counts, side counts, C149/C168 gaps to X1-MH1, pad gaps."""
# 2026-12-02 privacy fix (public repository): the local absolute paths are computed at run time, not written.
import os as _os
_ASAR = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', '..')).replace(chr(92), '/') + '/'   # Asar_feather/
import json, csv, io, math
from collections import defaultdict
R = _ASAR + 'Rev_2/'
m = json.load(open(R + 'tools/route/mount_fix/release_review/model_review_saved.json'))
raw = {c['SOURCEDESIGNATOR']: c for c in json.load(open(R + 'tools/route/mount_fix/release_review/raw_comps_saved.json'))['comps']}
cpl = {r['Designator']: r for r in csv.DictReader(io.open(R + 'assembly/Asar_Feather_PCBWay_CPL.csv', encoding='utf-8-sig'))}
W, H = 50.8, 22.86
pads = defaultdict(list)
for p in m['pads']:
    pads[p['ref']].append(p)
rows = []
for ref in cpl:
    best = (99, '')
    for p in pads[ref]:
        if p['drill'] > 0: continue
        x0, x1, y0, y1 = p['x'] - p['w'] / 2, p['x'] + p['w'] / 2, p['y'] - p['h'] / 2, p['y'] + p['h'] / 2
        # straight edges only: left edge x=0 for y in [2.54, H-2.54] etc. (corner arcs excluded)
        for d, e in ((x0, 'left'), (W - x1, 'right'), (y0, 'bottom'), (H - y1, 'top')):
            if d < best[0]: best = (d, e)
    rows.append((round(best[0], 3), ref, best[1]))
rows.sort()
print('parts with pad copper < 1.6 mm from an edge:')
for d, ref, e in rows:
    if d < 1.6: print('  %-6s %.3f %s  (%s)' % (ref, d, e, cpl[ref]['Layer']))
n0201 = [r for r in cpl if raw[r]['PATTERN'] in ('R0201', 'C0201')]
print('0201 parts', len(n0201), 'top', sum(1 for r in n0201 if cpl[r]['Layer'] == 'Top'))
print('sides', {s: sum(1 for r in cpl if cpl[r]['Layer'] == s) for s in ('Top', 'Bottom')})
def boxgap(a, b):
    dx = max(a['x'] - a['w'] / 2 - (b['x'] + b['w'] / 2), b['x'] - b['w'] / 2 - (a['x'] + a['w'] / 2))
    dy = max(a['y'] - a['h'] / 2 - (b['y'] + b['h'] / 2), b['y'] - b['h'] / 2 - (a['y'] + a['h'] / 2))
    return math.hypot(max(dx, 0), max(dy, 0)) if (dx > 0 or dy > 0) else min(dx, dy)
mh1 = [p for p in pads['X1'] if p['pad'] == 'MH1'][0]
for ref in ('C149', 'C168'):
    g = min(boxgap(p, mh1) for p in pads[ref])
    pp = sorted(pads[ref], key=lambda p: p['x'])
    print(ref, 'gap to X1-MH1 land %.4f' % g, 'pad-to-pad gap %.4f' % (boxgap(pp[0], pp[1])), [(p['pad'], p['net']) for p in pp])
mp1 = [p for p in pads['X1'] if p['pad'] == 'MP1'][0]
print('U10 pads to X1-MP1 min %.4f' % min(boxgap(p, mp1) for p in pads['U10']))
for ref in ('C11', 'C168', 'C161', 'R136', 'U10'):
    xs = [p['x'] - p['w'] / 2 for p in pads[ref]] + [p['x'] + p['w'] / 2 for p in pads[ref]]
    print(ref, 'pad x-extent %.3f..%.3f  right gap %.3f' % (min(xs), max(xs), W - max(xs)))
