"""Read-only: distance from object centres to the nearest pour edge on L2/L5 (antipad radius as poured)."""
# 2026-12-02 privacy fix (public repository): the local absolute paths are computed at run time, not written.
import os as _os
_ASAR = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', '..', '..')).replace(chr(92), '/') + '/'   # Asar_feather/
_MOUNT_CHECKER = _os.environ.get('MOUNT_CHECKER', '')   # the mount checker's folder (geom.py ...): session scratch, not in git
if not _MOUNT_CHECKER:
    raise SystemExit('set MOUNT_CHECKER to the folder of the mount checker (geom.py); it is not in the repository')
import sys, json, math
sys.dont_write_bytecode = True
sys.path.insert(0, _MOUNT_CHECKER)
import geom
b = geom.board(sys.argv[1])
m = json.load(open('../../model_base.json'))
W = (36.5, 2.5, 50.6, 7.5)
P = {p.desc.split()[1]: p for p in b['pours']}
for L, net in (('L2-GND', 'GND'), ('L5-VCC3V3', 'VCC3V3')):
    p = P[L]
    print('==', L)
    for v in m['vias']:
        if L in v['span'] and W[0] <= v['x'] <= W[2] and W[1] <= v['y'] <= W[3]:
            e = min(geom.ps(v['x'], v['y'], *a, *c) for a, c in p.edges((v['x'] - 1, v['y'] - 1, v['x'] + 1, v['y'] + 1)))
            ins = geom.pip((v['x'], v['y']), p.rings)
            print(' via %-10s (%.3f,%.3f) %.2f/%.2f %s: centre->pour edge %.4f inside=%s clearance=%.4f' % (v['net'], v['x'], v['y'], v['size'], v['hole'], '>'.join(s[:3] for s in v['span']), e, ins, e - v['size'] / 2))
    for t in m['tracks']:
        if t['layer'] == L and W[0] <= t['x1'] <= W[2] and W[1] <= t['y1'] <= W[3]:
            print(' track', t)
