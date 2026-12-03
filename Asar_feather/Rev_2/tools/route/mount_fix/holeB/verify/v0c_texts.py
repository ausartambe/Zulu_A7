# 2026-12-02 privacy fix (public repository): the local absolute paths are computed at run time, not written.
import os as _os
_ASAR = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', '..', '..')).replace(chr(92), '/') + '/'   # Asar_feather/
_MOUNT_CHECKER = _os.environ.get('MOUNT_CHECKER', '')   # the mount checker's folder (geom.py ...): session scratch, not in git
if not _MOUNT_CHECKER:
    raise SystemExit('set MOUNT_CHECKER to the folder of the mount checker (geom.py); it is not in the repository')
import sys, json, struct, math
sys.path.insert(0, _MOUNT_CHECKER)
from common import *
P = _ASAR + 'Rev_2/Asar_feather.PrjPcb/asar_feather.PcbDoc'
d = load(P); C = comps(d)
W = []
for r in records(d, 'Texts6/Data'):
    s = r[1][0]; t = r[1][1]
    L = s[0]; comp = struct.unpack_from('<H', s, 7)[0]
    x, y, h = [v*U for v in struct.unpack_from('<3i', s, 13)]
    rot = struct.unpack_from('<d', s, 27)[0]
    stroke = struct.unpack_from('<i', s, 35)[0]*U
    txt = t[1:].decode('latin1', errors='replace') if t else ''
    ref = C[comp]['SOURCEDESIGNATOR'] if comp < len(C) else None
    if L in (33, 34) and -1 < x < 12 and 10 < y < 24:
        print('L%d comp %s (%.4f,%.4f) h%.3f stroke %.4f rot %.1f %r flags %s' % (L, ref, x, y, h, stroke, rot, txt, s[40:50].hex()))
# component NameOn/CommentOn
for c in C:
    if c.get('SOURCEDESIGNATOR') in ('U10', 'C168', 'C161', 'X1'):
        print({k: c.get(k) for k in ('SOURCEDESIGNATOR', 'LAYER', 'X', 'Y', 'ROTATION', 'NAMEON', 'COMMENTON', 'PATTERN', 'SOURCEFOOTPRINTLIBRARY')})
