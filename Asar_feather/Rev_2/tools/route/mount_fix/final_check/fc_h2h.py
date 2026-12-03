"""Hole-to-hole census on the SAVED board (raw): pairs of drills closer than the 0.24 HoleToHoleClearance rule, split
by whether the two drills share a copper layer. The saved boards are DRC 0, so this shows how Altium's rule treats
disjoint-span blind/buried pairs on this board. Read-only."""
# 2026-12-02 privacy fix (public repository): the local absolute paths are computed at run time, not written.
import os as _os
_ASAR = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', '..')).replace(chr(92), '/') + '/'   # Asar_feather/
import collections
import math
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fc_raw  # noqa: E402

ROOT = _ASAR + '%s/Asar_feather.PrjPcb/asar_feather.PcbDoc'
for rev in sys.argv[1:] or ['Rev_2', 'Rev_1']:
    b = fc_raw.decode(ROOT % rev)
    D = []
    for v in b['vias']:
        i0, i1 = sorted((fc_raw.STACK.index(fc_raw.LID[v['lo']]), fc_raw.STACK.index(fc_raw.LID[v['hi']])))
        D.append((v['x'], v['y'], v['hole'] / 2, set(range(i0, i1 + 1)), (i0, i1), 'via %s' % v['net']))
    for p in b['pads']:
        if p['hole'] > 0:
            D.append((p['x'], p['y'], p['hole'] / 2, set(range(6)), (0, 5), 'pad %s-%s' % (p['ref'], p['pad'])))
    G = collections.defaultdict(list)
    for i, d in enumerate(D):
        G[(int(d[0]), int(d[1]))].append(i)
    cnt = collections.Counter()
    mins = {}
    for i, a in enumerate(D):
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for j in G.get((int(a[0]) + dx, int(a[1]) + dy), ()):
                    if j <= i:
                        continue
                    bb = D[j]
                    cd = math.hypot(a[0] - bb[0], a[1] - bb[1])
                    if cd < 1e-4:
                        continue
                    g = cd - a[2] - bb[2]
                    if g < 0.24:
                        share = bool(a[3] & bb[3])
                        adj = (not share) and (abs(a[4][1] - bb[4][0]) == 1 or abs(bb[4][1] - a[4][0]) == 1)
                        key = 'share a layer' if share else ('disjoint, adjacent dielectrics' if adj else 'disjoint')
                        cnt[key] += 1
                        if key not in mins or g < mins[key][0]:
                            mins[key] = (round(g, 4), a[5], a[4], bb[5], bb[4], round(a[0], 3), round(a[1], 3))
    print(rev, 'drill pairs closer than 0.24 on the saved board:', dict(cnt))
    for k, v in mins.items():
        print('   min %-32s %s' % (k, v))
