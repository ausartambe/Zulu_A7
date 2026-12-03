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
d = load(P); N = netnames(d); C = comps(d)
X0, Y0, X1_, Y1_ = -0.5, 11.5, 10.0, 23.5
def cn(i): return C[i]['SOURCEDESIGNATOR'] if i < len(C) else '-'
def inb(x, y): return X0 <= x <= X1_ and Y0 <= y <= Y1_
print('streams with data:', sorted(k for k in d if k.endswith('/Data') and len(d[k]) > 0))
from collections import Counter
cnt = Counter()
for r in records(d, 'Tracks6/Data'):
    s = r[1][0]; L = s[0]; cnt[L] += 1
    comp = struct.unpack_from('<H', s, 7)[0]
    x1, y1, x2, y2, w = [v*U for v in struct.unpack_from('<5i', s, 13)]
    if L not in STACK and (inb(x1, y1) or inb(x2, y2)):
        print('track L%d comp %s (%.4f,%.4f)-(%.4f,%.4f) w%.4f' % (L, cn(comp), x1, y1, x2, y2, w))
print('track layer counts', cnt)
cnt = Counter()
for r in records(d, 'Arcs6/Data'):
    s = r[1][0]; L = s[0]; cnt[L] += 1
    comp = struct.unpack_from('<H', s, 7)[0]
    x, y, rr = [v*U for v in struct.unpack_from('<3i', s, 13)]
    sa, ea, w = struct.unpack_from('<ddi', s, 25)
    if inb(x, y): print('arc L%d comp %s c(%.4f,%.4f) r%.4f %.1f-%.1f w%.4f' % (L, cn(comp), x, y, rr, sa, ea, w*U))
print('arc layer counts', cnt)
cnt = Counter()
for r in records(d, 'Fills6/Data'):
    s = r[1][0]; L = s[0]; cnt[L] += 1
    net, _, comp = struct.unpack_from('<HHH', s, 3)
    x1, y1, x2, y2 = [v*U for v in struct.unpack_from('<4i', s, 13)]
    rot = struct.unpack_from('<d', s, 29)[0]
    if inb(x1, y1) or inb(x2, y2): print('fill L%d net %s comp %s (%.4f,%.4f)-(%.4f,%.4f) rot %.1f' % (L, N[net] if net < len(N) else '-', cn(comp), x1, y1, x2, y2, rot))
print('fill layer counts', cnt)
for k in ('Regions6/Data', 'ShapeBasedRegions6/Data'):
    cnt = Counter()
    if k not in d: continue
    for r in records(d, k):
        s = r[1][0]
        try:
            g = region(s, k.startswith('Shape'))
        except Exception as e:
            print(k, 'parse fail', e); continue
        cnt[g['layer']] += 1
        xs = [p[0] for p in g['outline']]; ys = [p[1] for p in g['outline']]
        if g['layer'] in (4, 5): continue
        if min(xs) < X1_ and max(xs) > X0 and min(ys) < Y1_ and max(ys) > Y0:
            print(k, 'L%d comp %s kind %s bbox (%.3f,%.3f)-(%.3f,%.3f) n%d' % (g['layer'], cn(g['comp']), g['props'].get('KIND'), min(xs), min(ys), max(xs), max(ys), len(xs)), {kk: v for kk, v in g['props'].items() if kk in ('ISBOARDCUTOUT','KIND','ISSHAPEBASED','SUBPOLYINDEX')})
    print(k, 'layer counts', cnt)
