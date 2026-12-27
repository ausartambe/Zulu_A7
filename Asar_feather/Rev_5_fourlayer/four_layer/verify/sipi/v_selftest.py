"""Self-test of v_fd.py against exact results: zero-thickness microstrip (HJ 1980, accurate to ~0.01 %) and
zero-thickness centred stripline (Cohn, exact elliptic)."""
import math, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import v_fd
from scipy.special import ellipk
ETA0 = 376.730313


def hj0(u, er):
    f = 6 + (2 * math.pi - 6) * math.exp(-(30.666 / u) ** 0.7528)
    z01 = ETA0 / (2 * math.pi) * math.log(f / u + math.sqrt(1 + 4 / u ** 2))
    a = 1 + math.log((u ** 4 + (u / 52) ** 2) / (u ** 4 + 0.432)) / 49 + math.log(1 + (u / 18.1) ** 3) / 18.7
    b = 0.564 * ((er - 0.9) / (er + 3)) ** 0.053
    ee = (er + 1) / 2 + (er - 1) / 2 * (1 + 10 / u) ** (-a * b)
    return z01 / math.sqrt(ee)

tz = 0.002  # thin conductor (FD needs >= 1 cell)
for u in (0.5, 1.0, 2.0):
    h = 0.1; w = u * h
    r = v_fd.line([(-50, 50, 0, h, 4.0)], [{'x0': -w / 2, 'x1': w / 2, 'z0': h, 'z1': h + tz}], X=4.0, H=h + 4.0)
    print('microstrip u %.1f er 4: FD %.2f  HJ(t=0) %.2f  (%.1f %%)' % (u, r['Z0'], hj0(u, 4.0), 100 * (r['Z0'] / hj0(u, 4.0) - 1)))
for wb in (0.4, 1.0):
    b = 0.4; w = wb * b
    k = 1 / math.cosh(math.pi * w / (2 * b)); kp = math.tanh(math.pi * w / (2 * b))
    zc = ETA0 / (4 * math.sqrt(4.0)) * ellipk(k ** 2) / ellipk(kp ** 2)
    r = v_fd.line([(-50, 50, 0, b, 4.0)], [{'x0': -w / 2, 'x1': w / 2, 'z0': b / 2 - tz / 2, 'z1': b / 2 + tz / 2},
                                            {'x0': -10, 'x1': 10, 'z0': b, 'z1': b + 0.01, 'gnd': True}], X=3.0, H=b + 1)
    print('stripline w/b %.1f er 4: FD %.2f  Cohn %.2f  (%.1f %%)' % (wb, r['Z0'], zc, 100 * (r['Z0'] / zc - 1)))
