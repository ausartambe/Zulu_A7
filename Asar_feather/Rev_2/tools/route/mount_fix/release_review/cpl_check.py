"""Independent review 2026-12-02: CPL vs raw Altium Components6 + pad extents of the saved board; vs 2026-12-01 CPL."""
# 2026-12-02 privacy fix (public repository): the local absolute paths are computed at run time, not written.
import os as _os
_ASAR = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', '..')).replace(chr(92), '/') + '/'   # Asar_feather/
import csv, io, json, sys, math
from collections import defaultdict
R = _ASAR + 'Rev_2/'
S = sys.argv[1]
def cpl(path):
    rows = {}
    for r in csv.DictReader(io.open(path, encoding='utf-8-sig')):
        rows[r['Designator']] = (float(r['Mid X'].replace('mm', '')), float(r['Mid Y'].replace('mm', '')), r['Layer'], r['Rotation'])
    return rows
new = cpl(R + 'assembly/Asar_Feather_PCBWay_CPL.csv')
old = cpl(S + '/old_asm/Asar_Feather_PCBWay_CPL.csv')
znew = cpl(S + '/new_asm/Asar_Feather_PCBWay_CPL.csv')
assert znew == new, 'zip CPL differs from loose CPL'
model = json.load(open(R + 'tools/route/mount_fix/release_review/model_review_saved.json'))
raw = {c['SOURCEDESIGNATOR']: c for c in json.load(open(R + 'tools/route/mount_fix/release_review/raw_comps_saved.json'))['comps']}
rawpre = {c['SOURCEDESIGNATOR']: c for c in json.load(open(S + '/raw_comps_pre.json'))['comps']}
kc = {c['ref']: c for c in json.load(open(R + 'tools/route/mount_fix/release_review/comps_review_saved.json'))['comps']}
pads = defaultdict(list)
for p in model['pads']:
    pads[p['ref']].append(p)
print('CPL rows', len(new), 'old', len(old))
print('in new not old', sorted(set(new) - set(old)), 'in old not new', sorted(set(old) - set(new)))
bad = 0
maxd = 0
for ref, (x, y, side, rot) in sorted(new.items()):
    pp = [p for p in pads[ref] if p['drill'] == 0 or True]
    smd = [p for p in pads[ref]]
    x0 = min(p['x'] - p['w'] / 2 for p in smd); x1 = max(p['x'] + p['w'] / 2 for p in smd)
    y0 = min(p['y'] - p['h'] / 2 for p in smd); y1 = max(p['y'] + p['h'] / 2 for p in smd)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    d = math.hypot(cx - x, cy - y)
    maxd = max(maxd, d)
    rc = raw[ref]
    rside = 'Top' if rc['LAYER'] == 'TOP' else 'Bottom'
    rrot = float(rc['ROTATION'])
    ok = d < 0.003 and rside == side and abs(((rrot - float(rot)) + 180) % 360 - 180) < 1e-6
    if not ok:
        bad += 1
        print('MISMATCH', ref, (x, y, side, rot), 'padctr', round(cx, 4), round(cy, 4), 'raw', rside, rrot, 'kicad', kc[ref]['layer'], kc[ref]['rot'])
print('CPL vs board: mismatches', bad, 'max pad-centre dev %.4f' % maxd)
# KiCad rotation vs Altium rotation for bottom parts (does the KiCad-based comps agree with Altium?)
diffrot = [(r, raw[r]['ROTATION'].strip(), kc[r]['rot']) for r in kc if raw[r]['LAYER'] == 'BOTTOM' and abs(((float(raw[r]['ROTATION']) - kc[r]['rot']) + 180) % 360 - 180) > 1e-6]
print('bottom parts where KiCad rot != Altium ROTATION:', len(diffrot), diffrot[:8])
# changes vs old
ch = []
for ref in sorted(new):
    if new[ref] != old.get(ref):
        ch.append(ref)
        print('CHANGED', ref, old.get(ref), '->', new[ref])
print('changed rows', len(ch))
# compare raw Altium old vs new for unchanged parts: did anything else move?
moved = [r for r in raw if (raw[r]['X'], raw[r]['Y'], raw[r]['LAYER'], raw[r]['ROTATION']) != (rawpre[r]['X'], rawpre[r]['Y'], rawpre[r]['LAYER'], rawpre[r]['ROTATION'])]
print('raw Components6 moved parts (pre->saved):', sorted(moved))
# bottom rotation convention: compare with other bottom parts of same footprint
for ref in ('R80', 'R82', 'C168', 'C161'):
    print(ref, 'raw', raw[ref]['LAYER'], raw[ref]['ROTATION'].strip(), raw[ref]['PATTERN'], 'NAMEON', raw[ref]['NAMEON'], 'COMMENTON', raw[ref]['COMMENTON'], 'cpl', new[ref])
    for p in pads[ref]:
        print('    pad', p['pad'], p['net'], p['x'], p['y'], p['w'], p['h'], p['layers'])
# all CPL refs that are in the bottom: does CPL rot == raw rot for all bottom parts (convention 'stored values')
nb = sum(1 for r in new if new[r][2] == 'Bottom'); nt = sum(1 for r in new if new[r][2] == 'Top')
print('top', nt, 'bottom', nb)
