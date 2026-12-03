"""Self-test of this folder's sweep / connectivity code: inject faults into the after-state and confirm each is caught.
    python selftest.py"""
import io
import contextlib
import sys
sys.argv = ['x']
from vgeo import *
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    import v7_sweep as S
    import v3_conn as K
st = S.st
ok = True
bad = Cap(42.0, 4.0, 43.5, 4.0, 0.0381, layer=32, net='N$LD0G', kind='track', new=True, desc='FAULT track')
v = S.sweep(st['after'] + [bad], 'FAULT1 (N$LD0G track across CHAN-CLK, Bottom)')
c1 = any('FAULT' in x[2] or 'FAULT' in x[3] for x in v)
print('fault 1 caught:', c1)
aft = [o for o in st['after'] if not (getattr(o, 'new', False) and o.kind == 'track' and o.layer == 32 and o.net == 'N$LD0G')]
with contextlib.redirect_stdout(buf):
    R = K.analyse(aft, st['b']['pours'], 'FAULT2')
c2 = R['split'].get('N$LD0G') == 2
print('fault 2 (Bottom N$LD0G link removed) caught as a split net:', c2, R['split'])
aft = [o for o in st['after'] if not (getattr(o, 'new', False) and o.kind == 'via' and abs(o.a[0] - 40.85) < 1e-6)]
with contextlib.redirect_stdout(buf):
    R = K.analyse(aft, st['b']['pours'], 'FAULT3')
c3 = R['split'].get('VCC3V3') == 2
print('fault 3 (R80-1 laser removed) caught as a split net:', c3, R['split'])
print('SELFTEST PASS' if (c1 and c2 and c3) else 'SELFTEST FAIL')
