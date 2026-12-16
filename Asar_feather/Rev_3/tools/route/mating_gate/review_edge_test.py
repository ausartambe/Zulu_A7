"""Review of 2026-12-06 (finding: the face_out windows ended at 0.00, so the gate passed an edge connector whose own
pads reached or crossed the routed outline; Rev 1's test, ported to Rev 2 unchanged apart from the board name and
the release time): checks tools/mating_gate.py's pad_edge_min check and the closed X3 / X4
windows of tools/mating.json on the board dump in this folder (board.json, written by the last gate run on the saved
PcbDoc), with no KiCad and no board access. A shifted connector moves all its pads (centre and copper box):
  * the dump as it is: 0 fail; prints X3's and X4's face window and nearest pad to the outline;
  * the reviewer's cases with the OLD table (windows ending at 0.00, no pad_edge_min): X3 0.90 / 0.95 mm east and X4
    0.55 mm north all PASS, with pad copper past the edge (the defect);
  * the same cases with the NEW table: each FAILs, and with the old windows but pad_edge_min 0.30 each still FAILs
    on the pad check alone;
  * margins of the new table: X3 0.09 mm east (mouth 0.91, tails 0.41) and X4 0.05 mm north (face 0.51, tabs 0.31)
    PASS; X3 0.12 mm east and X4 0.08 mm north FAIL.

    python -B tools/route/mating_gate/review_edge_test.py > tools/route/mating_gate/review_edge_test.txt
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

old = copy.deepcopy(table)          # the table as released at 22:25 (windows to 0.00, no pad copper check)
old['pad_edge_min'] = -1e9
old['footprints']['DM3D-SF']['face_out'] = [-1.35, 0.00]
old['footprints']['JST-S2B-PH-SM4-TB']['face_out'] = [-1.00, 0.00]
pad_only = copy.deepcopy(old)       # old windows, the new pad check
pad_only['pad_edge_min'] = table['pad_edge_min']


def shifted(ref, dx, dy):
    b = copy.deepcopy(board)
    fp = next(f for f in b['fps'] if f['ref'] == ref)
    for p in fp['pads']:
        p['xy'] = [round(p['xy'][0] + dx, 4), round(p['xy'][1] + dy, 4)]
        x0, y0, x1, y1 = p['box']
        p['box'] = [round(x0 + dx, 4), round(y0 + dy, 4), round(x1 + dx, 4), round(y1 + dy, 4)]
    return b


def run(name, b, t):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        res, fails, warns = mg.judge(b, t, heights, name)
    print('==', name, '-> %d fail' % len(fails))
    for ref in ('X3', 'X4'):
        R = res[ref]
        print('  %s ok=%s face_out=%s pad_edge=%s' % (ref, R['ok'], R.get('face_out'), R.get('pad_edge')))
    for f in fails:
        print('  FAIL', f[:260])
    return res, fails


print('board', board['pcb'], 'pad_edge_min', table['pad_edge_min'], 'X3 window',
      table['footprints']['DM3D-SF']['face_out'], 'X4 window', table['footprints']['JST-S2B-PH-SM4-TB']['face_out'])
r, f = run('saved board e9c20db0 dump, new table', board, table)
assert not f
cases = [('X3', 0.90, 0.0), ('X3', 0.95, 0.0), ('X4', 0.0, 0.55)]
for ref, dx, dy in cases:
    b = shifted(ref, dx, dy)
    r, f = run('%s shifted (%.2f, %.2f), OLD table' % (ref, dx, dy), b, old)
    assert not f and r[ref]['pad_edge'][0] < 0, 'the old table should pass pads past the edge'
    r, f = run('%s shifted (%.2f, %.2f), NEW table' % (ref, dx, dy), b, table)
    assert f and any(x.startswith(ref) and 'pad_edge_min' in x for x in f) \
        and any(x.startswith(ref) and 'mating face' in x for x in f)
    r, f = run('%s shifted (%.2f, %.2f), old windows + pad_edge_min' % (ref, dx, dy), b, pad_only)
    assert f and all(x.startswith(ref) and 'pad_edge_min' in x for x in f)
for ref, dx, dy, ok in (('X3', 0.09, 0.0, True), ('X4', 0.0, 0.05, True), ('X3', 0.12, 0.0, False),
                        ('X4', 0.0, 0.08, False)):
    r, f = run('%s shifted (%.2f, %.2f), NEW table' % (ref, dx, dy), shifted(ref, dx, dy), table)
    assert (not f) == ok and r[ref]['ok'] == ok
print('ALL EDGE TESTS PASS')
