"""Read-only: is a point inside the saved L2/L5 pours, and how far from the pour edge."""
# 2026-12-02 privacy fix (public repository): the local absolute paths are computed at run time, not written.
import os as _os
_ASAR = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', '..', '..')).replace(chr(92), '/') + '/'   # Asar_feather/
_MOUNT_CHECKER = _os.environ.get('MOUNT_CHECKER', '')   # the mount checker's folder (geom.py ...): session scratch, not in git
if not _MOUNT_CHECKER:
    raise SystemExit('set MOUNT_CHECKER to the folder of the mount checker (geom.py); it is not in the repository')
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, _MOUNT_CHECKER)
from geom import board, Cap, dist, pip, LNAME
b = board(sys.argv[1])
pts = [tuple(float(v) for v in a.split(',')) for a in sys.argv[2:]]
for p in b['pours']:
    print('pour', p.desc, 'rings', len(p.rings), 'bbox %.2f %.2f %.2f %.2f' % p.bb)
for x, y in pts:
    for p in b['pours']:
        inside = pip((x, y), p.rings)
        H = Cap(x, y, x, y, 0)
        e = min(((__import__('geom').ps(x, y, *a, *c)) for a, c in p.edges((x - 2, y - 2, x + 2, y + 2))), default=9)
        print('(%.3f,%.3f) %s inside=%s edge_dist=%.4f' % (x, y, p.desc, inside, e))
