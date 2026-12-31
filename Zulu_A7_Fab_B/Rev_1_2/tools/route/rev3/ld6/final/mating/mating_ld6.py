"""mating_ld6.py -- the release mating gate's judge() on the CURRENT board dump and on the same dump with LD6 / R136
moved to final/placement.json (read-only; the dump comes from: KiCad python -B tools/mating_gate.py --read <PcbDoc> board_cur.json).
    python -B tools/route/rev3/ld6/final/mating/mating_ld6.py
"""
import copy
import json
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', '..'))
sys.path.insert(0, TOOLS)
import mating_gate as MG  # noqa: E402

cur = json.load(open(os.path.join(HERE, 'board_cur.json')))
PL = json.load(open(os.path.join(HERE, '..', 'placement.json')))
new = copy.deepcopy(cur)
for fp in new['fps']:
    if fp['ref'] in ('LD6', 'R136'):
        n = PL['new'][fp['ref']]
        fp['pos'], fp['rot'] = [n['x'], n['y']], float(n['rot'])
        for p in fp['pads']:
            q = PL['pads']['%s-%s' % (fp['ref'], p['pad'])]
            hw, hh = (p['box'][2] - p['box'][0]) / 2, (p['box'][3] - p['box'][1]) / 2
            p['xy'] = [q['x'], q['y']]
            p['box'] = [round(q['x'] - hw, 4), round(q['y'] - hh, 4), round(q['x'] + hw, 4), round(q['y'] + hh, 4)]
            assert abs(2 * hw - q['w']) < 1e-3 and abs(2 * hh - q['h']) < 1e-3, (fp['ref'], p)
table, heights = MG.load_table(), MG.heights_table()
out = {}
for name, b in (('current', cur), ('ld6', new)):
    res, fails, warns = MG.judge(b, table, heights, name=name, quiet=True)
    out[name] = {'fails': fails, 'warns': warns, 'X1': res.get('X1')}
    print('%-8s fails %d warns %d' % (name, len(fails), len(warns)))
    for f in fails:
        print('   FAIL', f)
    for w in warns:
        print('   warn', w)
json.dump(out, open(os.path.join(HERE, 'mating_ld6.json'), 'w'), indent=1, default=str)
print('MATING (model) %s' % ('PASS' if not out['ld6']['fails'] else 'FAIL'))
