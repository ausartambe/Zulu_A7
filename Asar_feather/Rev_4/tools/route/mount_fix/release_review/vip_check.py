"""Independent review: via-in-pad census from the saved-board model vs Asar_Feather_VIA_IN_PAD.csv, fab_facts.json, notes.
Contact = laser/through via land circle intersects the pad (round pads as circles, others as the model's bbox),
on the via's outer layer (Top for Top-L2/Top-Bot, Bottom for L5-Bot/Top-Bot). SMD pads only."""
# 2026-12-02 privacy fix (public repository): the local absolute paths are computed at run time, not written.
import os as _os
_ASAR = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', '..')).replace(chr(92), '/') + '/'   # Asar_feather/
import csv, json, sys, math
from collections import Counter, defaultdict
R = _ASAR + 'Rev_2/'
S = sys.argv[1]
m = json.load(open(R + 'tools/route/mount_fix/release_review/model_review_saved.json'))
def contacts(model):
    out = []
    for v in model['vias']:
        layers = []
        if v['span'][0] == 'Top Layer': layers.append('Top Layer')
        if v['span'][-1] == 'Bottom Layer': layers.append('Bottom Layer')
        r = v['size'] / 2
        for p in model['pads']:
            if p['drill'] > 0: continue
            L = [l for l in layers if l in p['layers']]
            if not L: continue
            if p['shape'] == 'circle':
                d = math.hypot(p['x'] - v['x'], p['y'] - v['y']) - p['w'] / 2
            else:
                dx = max(abs(v['x'] - p['x']) - p['w'] / 2, 0); dy = max(abs(v['y'] - p['y']) - p['h'] / 2, 0)
                d = math.hypot(dx, dy)
            if d < r - 1e-6:
                out.append((p['ref'], p['pad'], v['x'], v['y'], v['hole'], '-'.join([v['span'][0], v['span'][-1]])))
    return out
cn = contacts(m)
rows = list(csv.DictReader(open(R + 'fabrication/Asar_Feather_VIA_IN_PAD.csv')))
oldrows = list(csv.DictReader(open(S + '/old_fab/Asar_Feather_VIA_IN_PAD.csv')))
zrows = list(csv.DictReader(open(S + '/new_fab/Asar_Feather_VIA_IN_PAD.csv')))
print('csv rows', len(rows), 'zip csv rows', len(zrows), 'same', rows == zrows, 'old rows', len(oldrows))
key = lambda r: (r['ref'], r['pad'], round(float(r['via_x_mm']), 3), round(float(r['via_y_mm']), 3))
csvk = Counter(key(r) for r in rows)
mine = Counter((a, b, round(x, 3), round(y, 3)) for a, b, x, y, h, s in cn)
print('my contacts', sum(mine.values()), 'through-via contacts', sum(1 for c in cn if c[5] == 'Top Layer-Bottom Layer'))
print('in csv not mine', list(csvk - mine)[:10], 'in mine not csv', list(mine - csvk)[:10])
ff = json.load(open(R + 'tools/fab_facts.json'))
fk = Counter((e['ref'], e['pad'], round(e['via_x'], 3), round(e['via_y'], 3)) for e in ff['via_in_pad'])
print('fab_facts entries', sum(fk.values()), 'equal to csv', fk == csvk)
# per-part summary like notes
per = defaultdict(Counter)
for r in rows:
    t = 'l' if r['hole_mm'] == '0.10' else ('L' if r['via_span'] != 'Top-Bot' else 'T')
    per[r['ref']][t] += 1
print('parts with a via in a pad', len(per))
notes = open(R + 'fabrication/Asar_Feather_PCBWay_FAB_NOTES.txt').read().replace('\r', '')
import re
seg = notes.split('Pad contacts per part')[1].split('THROUGH VIAS IN SMD PADS')[0]
np_ = {}
for ref, spec in re.findall(r'([A-Z]+\d+|BTN|RESET)\s+([0-9lLT+]+);', seg):
    c = Counter()
    for n, t in re.findall(r'(\d+)([lLT])', spec):
        c[t] += int(n)
    np_[ref] = c
print('notes per-part entries', len(np_), 'sum', sum(sum(c.values()) for c in np_.values()), 'equal', np_ == dict(per))
for ref in set(np_) | set(per):
    if np_.get(ref) != per.get(ref):
        print('  per-part diff', ref, np_.get(ref), per.get(ref))
# diff old vs new
def ks(rs): return Counter((r['ref'], r['pad'], r['via_span'], r['hole_mm'], r['via_x_mm'], r['via_y_mm'], r['hole_vs_pad']) for r in rs)
o, n = ks(oldrows), ks(rows)
print('removed vs 12-01:')
for k in sorted(o - n): print('  -', k)
print('added vs 12-01:')
for k in sorted(n - o): print('  +', k)
print('U10 pads now', sorted({r['pad'] for r in rows if r['ref'] == 'U10'}), 'before', sorted({r['pad'] for r in oldrows if r['ref'] == 'U10'}))
print('position counts', Counter(r['hole_vs_pad'] for r in rows))
print('centred non-U1', sorted(r['ref'] + '-' + r['pad'] for r in rows if r['hole_vs_pad'] == 'centred' and r['ref'] != 'U1'))
print('by type', Counter(r['via_span'] + ' ' + r['hole_mm'] + '/' + r['land_mm'] for r in rows))
