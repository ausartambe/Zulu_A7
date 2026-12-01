"""controls.py -- the two control sets in results_all.json must reproduce the earlier runs exactly:
base (model_base, R = 0) vs ../results_all.json (fab, bga_L1.5, read) and pin (ideal 22 ohm at U3's ball) vs
../results_series.json (rser22_bga_L1.5, r_end U3), plus both against ../placed16/results_all.json. Writes controls.txt."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.dirname(HERE)
F = json.load(open(os.path.join(HERE, 'results_all.json')))
P16 = json.load(open(os.path.join(R, 'placed16', 'results_all.json')))
B = {(r['net'], r['corner']): r for r in json.load(open(os.path.join(R, 'results_all.json')))
     if r['stack'] == 'fab' and r['pkg'] == 'bga_L1.5' and r['scenario'] == 'read' and 'error' not in r}
S = {(r['net'], r['corner']): r for r in json.load(open(os.path.join(R, 'results_series.json')))
     if r['pkg'] == 'rser22_bga_L1.5' and r['scenario'] == 'read' and str(r.get('r_end', 'u3')).lower() == 'u3' and 'error' not in r}
KEYS = ('die_vmin', 'die_vmax', 'ball_vmin', 'ball_vmax', 'die_budget', 'ball_budget', 'len_mm', 'vias')
lines, worst = [], 0.0
for mode, ref, lab in (('base', B, 'results_all.json'), ('pin', S, 'results_series.json rser22 U3')):
    n = 0
    for r in F:
        if r.get('mode') != mode:
            continue
        o = ref.get((r['net'], r['corner']))
        p = [q for q in P16 if q.get('mode') == mode and q['net'] == r['net'] and q['corner'] == r['corner']][0]
        if o is None:
            lines.append('%s %s %s: no reference row' % (mode, r['net'], r['corner']))
            continue
        d1 = max(abs(float(r[k]) - float(o[k])) for k in KEYS if k != 'len_mm')
        dl = abs(float(r['len_mm']) - float(o['len_mm']))   # the earlier runs round len_mm to 0.01 mm
        assert dl <= 0.005 + 1e-9, (mode, r['net'], dl)
        d2 = max(abs(float(r[k]) - float(p[k])) for k in KEYS)
        worst = max(worst, d1, d2)
        n += 1
        if d1 > 1e-9 or d2 > 1e-9:
            lines.append('%s %s %s: max |diff| vs %s %.3g, vs placed16 %.3g' % (mode, r['net'], r['corner'], lab, d1, d2))
    lines.append('%s: %d cases compared against %s and placed16' % (mode, n, lab))
lines.append('controls: worst |difference| over %s (len_mm vs the earlier runs: within their 0.01 mm rounding) = %.3g -> %s' % (', '.join(KEYS), worst,
                                                                     'EXACT' if worst < 1e-9 else 'NOT EXACT'))
open(os.path.join(HERE, 'controls.txt'), 'w', newline='\n').write('\n'.join(lines) + '\n')
print('\n'.join(lines))
