"""mating_rev4.py -- the release mating gate's judge() on the CURRENT board dump and on the same dump with the JTAG-row
movers (JP3, JP4, C11, C12, C13, R34, R35) moved to final/placement.json (read-only).  Copy of the Rev_3
ld6/final/mating/mating_ld6.py with the mover list and paths changed.  The dump comes from (read-only on the PcbDoc):
    "C:/Program Files/KiCad/10.0/bin/python.exe" -B tools/mating_gate.py --read "Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc" tools/route/rev4/jtag/final/mating/board_cur.json
    python -B tools/route/rev4/jtag/final/mating/mating_rev4.py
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

MOVERS = ('JP3', 'JP4', 'C11', 'C12', 'C13', 'R34', 'R35')
cur = json.load(open(os.path.join(HERE, 'board_cur.json')))
PL = json.load(open(os.path.join(HERE, '..', 'placement.json')))
newpos = PL.get('new') or PL.get('parts')
padpos = PL['pads']
new = copy.deepcopy(cur)
seen = set()
for fp in new['fps']:
    if fp['ref'] in MOVERS:
        n = newpos[fp['ref']]
        fp['pos'], fp['rot'] = [n['x'], n['y']], float(n['rot'])
        for p in fp['pads']:
            q = padpos['%s-%s' % (fp['ref'], p['pad'])]
            hw, hh = (p['box'][2] - p['box'][0]) / 2, (p['box'][3] - p['box'][1]) / 2
            if abs(2 * hw - q['w']) > 1e-3 or abs(2 * hh - q['h']) > 1e-3:     # a turned part: its box turns too
                hw, hh = hh, hw
            assert abs(2 * hw - q['w']) < 1e-3 and abs(2 * hh - q['h']) < 1e-3, (fp['ref'], p, q)
            p['xy'] = [q['x'], q['y']]
            p['box'] = [round(q['x'] - hw, 4), round(q['y'] - hh, 4), round(q['x'] + hw, 4), round(q['y'] + hh, 4)]
        seen.add(fp['ref'])
assert seen == set(MOVERS), seen
table, heights = MG.load_table(), MG.heights_table()
out = {}
for name, b in (('current', cur), ('rev4_jtag', new)):
    res, fails, warns = MG.judge(b, table, heights, name=name, quiet=True)
    out[name] = {'fails': fails, 'warns': warns, 'X3': res.get('X3'), 'X1': res.get('X1')}
    x3 = res.get('X3') or {}
    print('%-10s fails %d warns %d; X3 ok %s, hits %s, edge %s' % (name, len(fails), len(warns), x3.get('ok'), x3.get('hits'),
                                                                     x3.get('edge_word')))
    for f in fails:
        print('   FAIL', f)
    for w in warns:
        print('   warn', w)
json.dump(out, open(os.path.join(HERE, 'mating_rev4.json'), 'w', newline='\n'), indent=1, default=str)
print('MATING (model) %s' % ('PASS' if not out['rev4_jtag']['fails'] else 'FAIL'))
