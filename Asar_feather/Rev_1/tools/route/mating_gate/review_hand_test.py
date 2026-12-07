"""Review of 2026-12-06 (finding: the mating gate took the side from the fit's handedness alone; Rev 2's test, ported
to Rev 1 unchanged apart from the board name): checks the
handedness guard of tools/mating_gate.py (hand_problems) on the board dump in this folder (board.json, written by the
last gate run on the saved PcbDoc), with no KiCad and no board access:
  * the dump as it is: 0 fail; prints each connector's fit and mirror-image residuals;
  * X4's land pattern mirrored about its own centre (pins 1/2 and MP1/MP2 swapped, layer still Top): X4 must FAIL
    with the mirror-image problem (before the fix it failed only because the wrong-side plug envelope hit parts);
  * the DM3D-SF anchors reduced to the collinear contacts 1, 4, 8: X3 must FAIL as handedness-ambiguous (before the
    fix it PASSED, the mating direction decided by a 2e-16 residual tie).

    python -B tools/route/mating_gate/review_hand_test.py > tools/route/mating_gate/review_hand_test.txt
"""
import contextlib
import copy
import io
import json
import os
import sys

tools = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, tools)
import mating_gate as mg
board = json.load(open(os.path.join(tools, 'route', 'mating_gate', 'board.json')))
table = mg.load_table()
heights = mg.heights_table()

def run(name, b, t):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        res, fails, warns = mg.judge(b, t, heights, name)
    print('==', name, '-> %d fail' % len(fails))
    for ref in ('X3', 'X4'):
        R = res[ref]
        print('  %s ok=%s side=%s board_side=%s fit=%s mirror=%s dir=%s' % (ref, R['ok'], R.get('side'), R.get('board_side'),
              R.get('fit_residual'), R.get('mirror_residual'), R.get('dir_compass')))
    for f in fails:
        print('  FAIL', f[:260])
    return res, fails

print('board', board['pcb'])
r, f = run('saved board 296763a9 dump', board, table)
assert not f

# (1) X4 land pattern mirrored about its own x centre (pin 1 <-> pin 2, MP1 <-> MP2), layer still Top
b1 = copy.deepcopy(board)
x4 = next(fp for fp in b1['fps'] if fp['ref'] == 'X4')
xs = [p['xy'][0] for p in x4['pads']]
cx = (min(xs) + max(xs)) / 2
for p in x4['pads']:
    p['xy'][0] = round(2 * cx - p['xy'][0], 4)
    x0, y0, x1, y1 = p['box']
    p['box'] = [round(2 * cx - x1, 4), y0, round(2 * cx - x0, 4), y1]
print('X4 pins after mirror:', {p['pad']: p['xy'] for p in x4['pads']})
r1, f1 = run('X4 mirror-image land pattern', b1, table)
assert f1 and any('X4' in x and 'mirror image' in x for x in f1)

# (2) DM3D-SF anchors reduced to the collinear contacts 1, 4, 8 (pad 4 local position from the fitted board)
x3 = next(fp for fp in board['fps'] if fp['ref'] == 'X3')
A, t, res, mirror, other = mg.placed(x3, table['footprints']['DM3D-SF'])
p4 = next(p['xy'] for p in x3['pads'] if p['pad'] == '4')
# invert board = A @ local + t (A orthogonal: inverse = transpose)
d = (p4[0] - t[0], p4[1] - t[1])
loc4 = [round(A[0][0] * d[0] + A[1][0] * d[1], 4), round(A[0][1] * d[0] + A[1][1] * d[1], 4)]
print('pad 4 local', loc4)
t2 = copy.deepcopy(table)
e = t2['footprints']['DM3D-SF']
e['anchors'] = {'1': e['anchors']['1'], '4': loc4, '8': e['anchors']['8']}
r2, f2 = run('DM3D-SF anchors {1, 4, 8}', board, t2)
assert f2 and any('X3' in x and 'mirror image alike' in x for x in f2)
print('ALL HAND TESTS PASS')
