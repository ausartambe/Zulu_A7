"""Read-only decode of overlay primitives, component flags and outer-copper arcs/fills/regions near hole C."""
# 2026-12-02 privacy fix (public repository): the local absolute paths are computed at run time, not written.
import os as _os
_ASAR = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', '..', '..')).replace(chr(92), '/') + '/'   # Asar_feather/
_MOUNT_CHECKER = _os.environ.get('MOUNT_CHECKER', '')   # the mount checker's folder (geom.py ...): session scratch, not in git
if not _MOUNT_CHECKER:
    raise SystemExit('set MOUNT_CHECKER to the folder of the mount checker (geom.py); it is not in the repository')
import sys, struct, math, json
sys.dont_write_bytecode = True
sys.path.insert(0, _MOUNT_CHECKER)
from common import load, records, split_ascii, kv, netnames, comps, U
P = sys.argv[1]
X0, Y0, X1, Y1 = [float(v) for v in sys.argv[2:6]]
d = load(P); N = netnames(d); C = comps(d)
LN = {1: 'Top', 32: 'Bottom', 33: 'TopOverlay', 34: 'BotOverlay', 37: 'TopSolder', 38: 'BotSolder', 35: 'TopPaste', 36: 'BotPaste'}
def ref(i): return C[i].get('SOURCEDESIGNATOR') if i < len(C) else None
def inb(x, y): return X0 <= x <= X1 and Y0 <= y <= Y1
print('== components')
for c in C:
    if c.get('SOURCEDESIGNATOR') in ('R80', 'R81', 'R82', 'LD0', 'BTN', 'X3', 'X5', 'X2', 'R84'):
        print({k: c.get(k) for k in ('SOURCEDESIGNATOR', 'LAYER', 'X', 'Y', 'ROTATION', 'NAMEON', 'COMMENTON', 'PATTERN', 'SOURCEFOOTPRINTLIBRARY')})
print('== tracks on overlay/mask/outer copper not in route model (component-owned or free) in window')
for r in records(d, 'Tracks6/Data'):
    s = r[1][0]; L = s[0]
    if L not in (33, 34, 37, 38): continue
    comp = struct.unpack_from('<H', s, 7)[0]
    x1, y1, x2, y2, w = [v * U for v in struct.unpack_from('<5i', s, 13)]
    if inb(x1, y1) or inb(x2, y2):
        print(' track %s owner %s (%.4f,%.4f)-(%.4f,%.4f) w%.4f' % (LN.get(L, L), ref(comp) if comp != 0xFFFF else '-', x1, y1, x2, y2, w))
print('== arcs (all layers) in window')
for r in records(d, 'Arcs6/Data'):
    s = r[1][0]; L = s[0]
    comp = struct.unpack_from('<H', s, 7)[0]
    cx, cy, rad = [v * U for v in struct.unpack_from('<3i', s, 13)]
    sa, ea = struct.unpack_from('<dd', s, 25); w = struct.unpack_from('<i', s, 41)[0] * U
    if inb(cx, cy):
        print(' arc %s owner %s c(%.4f,%.4f) r%.4f %.1f-%.1f w%.4f net %s' % (LN.get(L, L), ref(comp) if comp != 0xFFFF else '-', cx, cy, rad, sa, ea, w, N[struct.unpack_from('<H', s, 3)[0]] if struct.unpack_from('<H', s, 3)[0] < len(N) else '-'))
print('== fills in window')
for r in records(d, 'Fills6/Data'):
    s = r[1][0]; L = s[0]
    comp = struct.unpack_from('<H', s, 7)[0]
    x1, y1, x2, y2 = [v * U for v in struct.unpack_from('<4i', s, 13)]
    if inb(x1, y1) or inb(x2, y2):
        print(' fill %s owner %s (%.4f,%.4f)-(%.4f,%.4f)' % (LN.get(L, L), ref(comp) if comp != 0xFFFF else '-', x1, y1, x2, y2))
print('== texts in window (any layer)')
for r in records(d, 'Texts6/Data'):
    s = r[1][0]; t = r[1][1]; L = s[0]
    comp = struct.unpack_from('<H', s, 7)[0]
    x, y, h = [v * U for v in struct.unpack_from('<3i', s, 13)]
    rot = struct.unpack_from('<d', s, 27)[0]
    txt = t[1:].decode('latin1', errors='replace') if t else ''
    owner = ref(comp) if comp != 0xFFFF else '-'
    if inb(x, y) or owner in ('R80', 'R82', 'R81'):
        print(' text %s owner %s (%.4f,%.4f) h%.3f rot%.0f %r' % (LN.get(L, L), owner, x, y, h, rot, txt[:30]))
print('== regions on outer copper / overlay / mask in window')
for st in ('Regions6/Data', 'ShapeBasedRegions6/Data'):
    if st not in d or not d[st]: continue
    for r in records(d, st):
        s = r[1][0]; L = s[0]
        if L not in (1, 32, 33, 34, 37, 38): continue
        comp = struct.unpack_from('<H', s, 7)[0]
        # bounding by scanning ints is format specific; report owner and layer only, plus first vertex via regions.region
        try:
            from regions import region
            g = region(s, st.startswith('Shape'))
            xs = [p[0] for p in g['outline']]; ys = [p[1] for p in g['outline']]
            bb = (min(xs), min(ys), max(xs), max(ys))
        except Exception as e:
            bb = None
        if bb and not (bb[2] < X0 or bb[0] > X1 or bb[3] < Y0 or bb[1] > Y1):
            print(' region %s %s owner %s bbox (%.3f,%.3f)-(%.3f,%.3f)' % (st.split('/')[0], LN.get(L, L), ref(comp) if comp != 0xFFFF else '-', *bb))
