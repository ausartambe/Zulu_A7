"""saved_outline.py -- judge stage 2026-12-11 (Fab B Rev 4 J1 step): the SAVED board's native outline == the plan.
    python -B tools/route/rev4/j1/final/saved_outline.py <PcbDoc> <scratch_dir>
Copies <PcbDoc> to <scratch_dir> and reads only the copy (olefile, read-only): Board6 outline vertices, the layer-stack
board region(s), the free Mechanical 1 edge tracks and the two plane polygons' vertices (j1lib.native_outline), and
compares them with final/placement.json "outline" (the planned 68.58 x 25.40 records, 0.002 mm).  CheckRev4J1 probes the
outline, Mechanical 1 and the planes through the API but cannot see the board region; this does.  Prints MATCH / DIFFER
per record; exit 0 only on MATCH.  Run it after save / close (APPLY.md section 4); on the pre-J1 board it prints DIFFER
on every record (the check discriminates).
"""
import hashlib
import json
import os
import shutil
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'harness'))
import j1lib as L  # noqa: E402

TOL = 0.002


def md5(p):
    with open(p, 'rb') as f:
        return hashlib.md5(f.read()).hexdigest()


def same_pts(a, b):
    a = [p for i, p in enumerate(a) if not (i == len(a) - 1 and len(a) > 1 and abs(p[0] - a[0][0]) < TOL and abs(p[1] - a[0][1]) < TOL)]
    b = [p for i, p in enumerate(b) if not (i == len(b) - 1 and len(b) > 1 and abs(p[0] - b[0][0]) < TOL and abs(p[1] - b[0][1]) < TOL)]
    if len(a) != len(b):
        return False
    n = len(a)
    for s in range(n):                       # same cyclic order from any start, either direction
        for seq in (a[s:] + a[:s], list(reversed(a[s:] + a[:s]))):
            if all(abs(p[0] - q[0]) <= TOL and abs(p[1] - q[1]) <= TOL for p, q in zip(seq, b)):
                return True
    return False


def norm_track(g):
    x1, y1, x2, y2, w = g
    if (x1, y1) > (x2, y2):
        x1, y1, x2, y2 = x2, y2, x1, y1
    return (round(x1, 3), round(y1, 3), round(x2, 3), round(y2, 3), round(w, 3))


def main():
    pcb, scratch = sys.argv[1], sys.argv[2]
    os.makedirs(scratch, exist_ok=True)
    copy = os.path.join(scratch, 'saved_outline.PcbDoc.copy')
    m0 = md5(pcb)
    shutil.copyfile(pcb, copy)
    if md5(copy) != m0:
        raise SystemExit('copy differs from the source')
    nat = L.native_outline(copy)
    want = json.load(open(os.path.join(HERE, 'placement.json')))['outline']
    rows = []
    rows.append(('Board6 outline', same_pts(nat['board6'], want['board6']), nat['board6']))
    nr = [r for r in nat['board_regions'] if r['name'] == want['board_regions'][0]['name']]
    rows.append(('board region %r' % want['board_regions'][0]['name'],
                 len(nat['board_regions']) == len(want['board_regions']) and len(nr) == 1 and
                 same_pts(nr[0]['points'], want['board_regions'][0]['points']), [r['points'] for r in nat['board_regions']]))
    got_t = sorted(norm_track(t['geom']) for t in nat['mech1_tracks'] if t['free'])
    want_t = sorted(norm_track(t['geom']) for t in want['mech1_tracks'])
    rows.append(('Mechanical 1 edge tracks', got_t == want_t and len(nat['mech1_tracks']) == len(want['mech1_tracks']), got_t))
    for name, p in want['polygons'].items():
        g = nat['polygons'].get(name)
        rows.append(('polygon %s' % name, g is not None and g['layer'] == p['layer'] and same_pts(g['vertices'], p['vertices']),
                     g and g['vertices']))
    rows.append(('polygon count', sorted(nat['polygons']) == sorted(want['polygons']), sorted(nat['polygons'])))
    ok = all(r[1] for r in rows)
    print('saved_outline: %s md5 %s (copy read; source not opened by olefile)' % (pcb, m0))
    for name, good, got in rows:
        print('  %-40s %s  %s' % (name, 'MATCH ' if good else 'DIFFER', '' if good else json.dumps(got)))
    print('saved_outline: %s' % ('MATCH' if ok else 'DIFFER'))
    os.remove(copy)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
