"""ck_c38.py -- Q1 (ECS-3225SMV 12 MHz XO) decoupling by C38 (10 nF 0201): the old Bottom site (board before the pass) against the new
Top site (saved board).  Geometry read from the two route models; inductances are first-order planar estimates, stated below:

  trace over a plane      L' = Z0_air / c, Hammerstad-Jensen Z0_air(w/h), h = 0.071 mm (Top over L2, Bottom over L5)
  via segment             L = 0.2 h (ln(4h/d) + 1) nH, h and d in mm
  L2-L5 plane cavity      two ports D apart: L = mu0 d / (2 pi) (ln(D/r1) + ln(D/r2)), d = L2 to L5 = 1.2375 mm (no board edges: low)
  common to both sites    Q1-1 -> Q1-4 0.60 mm track and the package (pin 4 -> die -> pin 2) are left out of both
  C38 ESL                 0.25 nH assumed (0201 class value, not in the repo)
"""
import math
import sys

sys.dont_write_bytecode = True
import ck_common as K  # noqa: E402

MU0 = 4e-7 * math.pi
C0 = 299792458.0
H_OUT = 0.071
D_CAV = 0.0714 + 0.015 + 1.065 + 0.015 + 0.0711        # L2 to L5


def zair(w, h):
    u = w / h
    return 60 * math.log(8 / u + u / 4) if u < 1 else 376.73 / (u + 1.393 + 0.667 * math.log(u + 1.444))


def l_trace(w, length, h=H_OUT):
    return zair(w, h) / C0 * length * 1e-3 * 1e9      # nH


def l_via(h, d):
    return 0.2 * h * (math.log(4 * h / d) + 1)


def l_cavity(D, r1, r2, d=D_CAV):
    return MU0 * d * 1e-3 / (2 * math.pi) * (math.log(D / r1) + math.log(D / r2)) * 1e9


tl = lambda t: math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1'])
b = K.load_model(K.BEFORE_MODEL)
s = K.load_model(K.SAVED_MODEL)
q1 = {p['pad']: p for p in s['pads'] if p['ref'] == 'Q1'}
vdd_via = [v for v in s['vias'] if v['net'] == 'VCC3V3' and abs(v['x'] - 15.375) < 1e-3 and abs(v['y'] - 14.85) < 1e-3]
gnd_via = [v for v in s['vias'] if v['net'] == 'GND' and abs(v['x'] - 15.15) < 1e-3 and abs(v['y'] - 12.65) < 1e-3]
assert vdd_via and gnd_via
print('Q1 pins: 1 %s (%.2f, %.2f)  2 %s  3 %s  4 %s (%.2f, %.2f); VDD via-in-pad Q1-1 (15.375, 14.85) reaches %s; GND via-in-pad Q1-2 (15.15, 12.65) %s' % (
    q1['1']['net'], q1['1']['x'], q1['1']['y'], q1['2']['net'], q1['3']['net'], q1['4']['net'], q1['4']['x'], q1['4']['y'],
    sorted({v['layers'][-1] for v in vdd_via}), [v['layers'] for v in gnd_via]))

# new site
c38n = {p['pad']: p for p in s['pads'] if p['ref'] == 'C38'}
vs = [t for t in s['tracks'] if t['net'] == 'VCC3V3' and t['layer'] == 'Top Layer' and abs(t['x1'] - 16.11) < 1e-3 and abs(t['x2'] - 16.11) < 1e-3]
gs = [t for t in s['tracks'] if t['net'] == 'GND' and t['layer'] == 'Top Layer' and min(t['x1'], t['x2']) >= 16.7 and max(t['x1'], t['x2']) <= 16.95 and min(t['y1'], t['y2']) >= 16.36]
Lv = sum(l_trace(t['w'], tl(t)) for t in vs)
Lg = sum(l_trace(t['w'], tl(t)) for t in gs)
Lgv = l_via(0.071 + 0.035 / 2 + 0.018 / 2, 0.20)
new = Lv + Lg + Lgv
print('NEW (Top, pads %s %s): VCC strap %.2f mm x %.2f -> %.3f nH; GND strap %.2f mm x %.2f -> %.3f nH; GND via Top-L2 %.3f nH; site-specific total %.3f nH' % (
    (c38n['1']['x'], c38n['1']['y']), (c38n['2']['x'], c38n['2']['y']), sum(map(tl, vs)), vs[0]['w'], Lv, sum(map(tl, gs)), gs[0]['w'], Lg, Lgv, new))
dq = math.hypot(c38n['2']['x'] - q1['4']['x'], c38n['2']['y'] - q1['4']['y'])
print('    C38-2 to Q1-4 (VDD) centre %.2f mm, to Q1-1 (tri-state, docs: component_validation.md "pin 1 tri-state") %.2f mm' % (
    dq, math.hypot(c38n['2']['x'] - q1['1']['x'], c38n['2']['y'] - q1['1']['y'])))
qq = [t for t in s['tracks'] if t['net'] == 'VCC3V3' and t['layer'] == 'Top Layer' and abs(t['y1'] - 15.4) < 1e-3 and abs(t['y2'] - 15.4) < 1e-3]
print('    Q1-1 -> Q1-4 link (common to both sites): %s, %.3f nH' % (['%.2f mm x %.2f' % (tl(t), t['w']) for t in qq], sum(l_trace(t['w'], tl(t)) for t in qq)))

# old site
c38o = {p['pad']: p for p in b['pads'] if p['ref'] == 'C38'}
ov = [t for t in b['tracks'] if t['net'] == 'VCC3V3' and t['layer'] == 'Bottom Layer' and min(t['x1'], t['x2']) >= 25.9 and max(t['x1'], t['x2']) <= 26.1 and max(t['y1'], t['y2']) <= 2.8]
og = [t for t in b['tracks'] if t['net'] == 'GND' and t['layer'] == 'Bottom Layer' and min(t['x1'], t['x2']) >= 25.39 and max(t['x1'], t['x2']) <= 25.43 and max(t['y1'], t['y2']) <= 2.85]
thru = [v for v in b['vias'] if v['net'] == 'GND' and abs(v['x'] - 25.4) < 1e-3 and abs(v['y'] - 2.3875) < 1e-3][0]
Lo_mount = sum(l_trace(t['w'], tl(t)) for t in ov + og) + l_via(0.071 + 0.0175 + 0.009, 0.15) + l_via(0.071 + 0.0175 + 0.009, 0.20)
D = math.hypot(thru['x'] - 15.375, thru['y'] - 14.85)
Lc = l_cavity(D, 0.075, 0.10)
old = Lo_mount + Lc
print('OLD (Bottom, pads %s %s): mounting (tracks %s, laser + through-via stubs to L5) %.3f nH; L2-L5 cavity %.2f mm from the Q1 VDD via to the C38 GND through via, d %.3f mm: %.2f nH; site-specific total %.2f nH' % (
    (c38o['1']['x'], c38o['1']['y']), (c38o['2']['x'], c38o['2']['y']), ['%.2f x %.2f' % (tl(t), t['w']) for t in ov + og], Lo_mount, D, D_CAV, Lc, old))
ESL, C = 0.25, 10e-9
for nm, L in (('old', old), ('new', new)):
    Lt = (L + ESL) * 1e-9
    f0 = 1 / (2 * math.pi * math.sqrt(Lt * C))
    z = lambda f: abs(2 * math.pi * f * Lt - 1 / (2 * math.pi * f * C))
    print('  %s: C38 loop (site part + ESL) %.2f nH, series resonance %.0f MHz, |Z| at 12 / 36 / 60 / 100 / 200 MHz = %.3f / %.3f / %.3f / %.3f / %.3f ohm' % (
        nm, L + ESL, f0 / 1e6, z(12e6), z(36e6), z(60e6), z(100e6), z(200e6)))
