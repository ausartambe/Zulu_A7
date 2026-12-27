"""fs2d.py self-test against exact / closed-form cases.   python -B selftest_fs2d.py"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fs2d
from scipy.special import ellipk

# 1. symmetric stripline, Cohn's exact zero-thickness result Z0 = 30 pi / sqrt(er) K(k) / K(k'), k = sech(pi w / 2b)
b, w, er, t, X = 0.5, 0.2, 4.0, 0.002, 4.0
r = fs2d.lines([(0, b, er)], [{'x0': -w / 2, 'x1': w / 2, 'z0': b / 2 - t / 2, 'z1': b / 2 + t / 2},
                              {'x0': -X, 'x1': X, 'z0': b, 'z1': b + 0.01, 'gnd': True}], X=X, Ztop=b + 0.01)
k = 1 / math.cosh(math.pi * w / (2 * b)); kp = math.sqrt(1 - k * k)
zc = 30 * math.pi / math.sqrt(er) * ellipk(k ** 2) / ellipk(kp ** 2)
print('stripline w/b 0.4, er 4: FD %.2f ohm (t = 2 um), Cohn exact (t = 0) %.2f ohm' % (r['Z0'], zc))

# 2. microstrip w/h = 1, er 4, t ~ 0 against Hammerstad-Jensen (zero thickness)
ETA0 = 376.73
u = 1.0
f = 6 + (2 * math.pi - 6) * math.exp(-(30.666 / u) ** 0.7528)
z01 = ETA0 / (2 * math.pi) * math.log(f / u + math.sqrt(1 + 4 / u ** 2))
a = 1 + math.log((u ** 4 + (u / 52) ** 2) / (u ** 4 + 0.432)) / 49 + math.log(1 + (u / 18.1) ** 3) / 18.7
bb = 0.564 * ((er - 0.9) / (er + 3)) ** 0.053
ee = (er + 1) / 2 + (er - 1) / 2 * (1 + 10 / u) ** (-a * bb)
h = 0.1
r = fs2d.lines([(0, h, er)], [{'x0': -0.05, 'x1': 0.05, 'z0': h, 'z1': h + 0.001}], X=3.0, Ztop=h + 4)
print('microstrip w/h 1, er 4: FD %.2f ohm eeff %.3f (t = 1 um), Hammerstad-Jensen (t = 0) %.2f ohm eeff %.3f'
      % (r['Z0'], r['eeff'], z01 / math.sqrt(ee), ee))
