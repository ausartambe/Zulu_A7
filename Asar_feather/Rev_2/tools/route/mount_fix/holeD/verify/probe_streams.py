# 2026-12-02 privacy fix (public repository): the local absolute paths are computed at run time, not written.
import os as _os
_ASAR = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', '..', '..')).replace(chr(92), '/') + '/'   # Asar_feather/
_MOUNT_CHECKER = _os.environ.get('MOUNT_CHECKER', '')   # the mount checker's folder (geom.py ...): session scratch, not in git
if not _MOUNT_CHECKER:
    raise SystemExit('set MOUNT_CHECKER to the folder of the mount checker (geom.py); it is not in the repository')
import sys, struct, collections
sys.path.insert(0, _MOUNT_CHECKER)
from common import *
P = _ASAR + 'Rev_2/Asar_feather.PrjPcb/asar_feather.PcbDoc'
d = load(P)
for k in sorted(d):
    if k.endswith('/Data'):
        print(k, len(d[k]))
for st in ('Fills6/Data', 'Arcs6/Data', 'Regions6/Data', 'ShapeBasedRegions6/Data', 'Tracks6/Data', 'Texts6/Data', 'ComponentBodies6/Data'):
    if st not in d: continue
    try:
        R = records(d, st)
    except Exception as e:
        print(st, 'fail', e); continue
    c = collections.Counter(r[1][0][0] for r in R)
    print(st, len(R), dict(sorted(c.items())))
