# Decode the saved Rev 2 PcbDoc (read-only) with the study's independent decoders; find the board-relative offset,
# list free primitives (fills, regions, arcs, texts, overlay tracks) near hole B and the moved parts.
# 2026-12-02 privacy fix (public repository): the local absolute paths are computed at run time, not written.
import os as _os
_ASAR = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', '..', '..')).replace(chr(92), '/') + '/'   # Asar_feather/
_MOUNT_CHECKER = _os.environ.get('MOUNT_CHECKER', '')   # the mount checker's folder (geom.py ...): session scratch, not in git
if not _MOUNT_CHECKER:
    raise SystemExit('set MOUNT_CHECKER to the folder of the mount checker (geom.py); it is not in the repository')
import sys, json, struct, math
sys.path.insert(0, _MOUNT_CHECKER)
from geom import *
P = _ASAR + 'Rev_2/Asar_feather.PrjPcb/asar_feather.PcbDoc'
b = board(P)
M = json.load(open('../../model_base.json'))
# offset from X1-MP1 and U10-1
pm = {(p['ref'], p['pad']): p for p in M['pads']}
offs = []
for q in b['pads']:
    k = (q['ref'], q['pad'])
    if k in pm and q['ref'] in ('X1', 'U10', 'C168', 'R115'):
        offs.append((round(q['x'] - pm[k]['x'], 4), round(q['y'] - pm[k]['y'], 4)))
print('offsets', set(offs))
