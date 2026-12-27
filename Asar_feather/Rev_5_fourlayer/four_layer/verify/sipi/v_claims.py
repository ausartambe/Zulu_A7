"""Re-derivation of SI/PI claims 1-4 (closed forms + own FD solver v_fd.py). Run: python -B v_claims.py"""
import math, sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import v_fd
ETA0 = 376.730313
OUT = {}


def ipc_ms(w, h, t, er):
    return 87 / math.sqrt(er + 1.41) * math.log(5.98 * h / (0.8 * w + t))


def hj(w, h, t, er):
    """Hammerstad & Jensen 1980 (IEEE MTT-S Digest) incl. their thickness correction"""
    u = w / h; T = t / h
    def z01(u):
        f = 6 + (2 * math.pi - 6) * math.exp(-(30.666 / u) ** 0.7528)
        return ETA0 / (2 * math.pi) * math.log(f / u + math.sqrt(1 + 4 / u ** 2))
    def ee(u, er):
        a = 1 + math.log((u ** 4 + (u / 52) ** 2) / (u ** 4 + 0.432)) / 49 + math.log(1 + (u / 18.1) ** 3) / 18.7
        b = 0.564 * ((er - 0.9) / (er + 3)) ** 0.053
        return (er + 1) / 2 + (er - 1) / 2 * (1 + 10 / u) ** (-a * b)
    du1 = T / math.pi * math.log(1 + 4 * math.e / (T * (1 / math.tanh(math.sqrt(6.517 * u))) ** 2))
    dur = 0.5 * (1 + 1 / math.cosh(math.sqrt(er - 1))) * du1
    u1, ur = u + du1, u + dur
    # HJ 1980: eps_eff(t) = eps_eff(ur) (Z01(u1)/Z01(ur))^2 and Z0 = Z01(u1)/sqrt(eps_eff(t)) = Z01(ur)/sqrt(eps_eff(ur))
    return z01(ur) / math.sqrt(ee(ur, er))


def ms(w, h=0.071, er=4.1, t=0.035, mask=None, mer=3.8):
    """mask: None | ('slab', c) planar slab to t+c | ('conf', c1, c2) conformal: c1 on laminate, c2 on trace top/sides"""
    d = [(-50, 50, 0, h, er)]
    if mask and mask[0] == 'slab':
        d.append((-50, 50, h, h + t + mask[1], mer))
    elif mask and mask[0] == 'conf':
        d.append((-50, 50, h, h + mask[1], mer)); d.append((-w / 2 - mask[2], w / 2 + mask[2], h, h + t + mask[2], mer))
    return v_fd.line(d, [{'x0': -w / 2, 'x1': w / 2, 'z0': h, 'z1': h + t}], X=3.0, H=h + 3.0)['Z0']

print('=' * 90); print('CLAIM 1: outer microstrip on 1080 0.071 mm, t 0.035')
c1 = {}
for w in (0.0762, 0.10):
    row = {'IPC': ipc_ms(w, 0.071, 0.035, 4.1), 'HJ_nomask': hj(w, 0.071, 0.035, 4.1), 'FD_nomask': ms(w),
           'FD_slab20_3.8': ms(w, mask=('slab', 0.020)), 'FD_conf20/13_3.5': ms(w, mask=('conf', 0.020, 0.013), mer=3.5),
           'FD_conf25/15_3.8': ms(w, mask=('conf', 0.025, 0.015), mer=3.8),
           'FD_slab20_er3.99': ms(w, er=3.99, mask=('slab', 0.020)), 'FD_slab20_er4.21': ms(w, er=4.21, mask=('slab', 0.020)),
           'FD_slab20_h0.080': ms(w, h=0.080, mask=('slab', 0.020)), 'FD_slab20_h0.065': ms(w, h=0.065, mask=('slab', 0.020)),
           'FD_slab20_t0.030': ms(w, t=0.030, mask=('slab', 0.020)), 'FD_slab20_t0.045': ms(w, t=0.045, mask=('slab', 0.020))}
    c1[w] = row
    print('  w %.4f: ' % w + '  '.join('%s %.1f' % (k, v) for k, v in row.items()))
OUT['claim1'] = {str(k): {a: round(b, 2) for a, b in v.items()} for k, v in c1.items()}

# PCBWay calibration point quoted in Rev_4/docs/outer_prepreg.md: w 5.78 mil, s 6.032 mil, h 4 mil, er 4.32 coated -> 90.15 ohm (PCBWay)
mil = 0.0254
w, s, h = 5.78 * mil, 6.032 * mil, 4 * mil
def pair(w, s, h, er, t=0.035, mask=None, mer=3.8):
    d = [(-50, 50, 0, h, er)]
    if mask == 'slab': d.append((-50, 50, h, h + t + 0.020, mer))
    if mask == 'conf':
        d.append((-50, 50, h, h + 0.020, mer))
        d.append((-w - s / 2 - 0.013, w + s / 2 + 0.013, h, h + t + 0.013, mer))
    c = [{'x0': -w - s / 2, 'x1': -s / 2, 'z0': h, 'z1': h + t}, {'x0': s / 2, 'x1': w + s / 2, 'z0': h, 'z1': h + t}]
    r = v_fd.line(d, c, X=3.0, H=h + 3.0)
    import numpy as np
    L, C = r['L'], r['C']
    zodd = math.sqrt((L[0, 0] - L[0, 1]) / (C[0, 0] - C[0, 1]))
    return 2 * zodd
cal = {'FD_nomask': pair(w, s, h, 4.32), 'FD_slab': pair(w, s, h, 4.32, mask='slab'), 'FD_conf3.5': pair(w, s, h, 4.32, mask='conf', mer=3.5)}
print('  PCBWay calibration pair (90.15 ohm by PCBWay, coated): ' + '  '.join('%s %.1f' % kv for kv in cal.items()))
OUT['pcbway_cal_pair'] = {k: round(v, 2) for k, v in cal.items()}
# the Asar USB pair w 0.10 s 0.20 h 0.071
usb = {'FD_slab': pair(0.10, 0.20, 0.071, 4.1, mask='slab'), 'FD_conf3.5': pair(0.10, 0.20, 0.071, 4.1, mask='conf', mer=3.5), 'FD_nomask': pair(0.10, 0.20, 0.071, 4.1)}
print('  Asar USB pair 0.10/0.20 on 1080: ' + '  '.join('%s %.1f' % kv for kv in usb.items()))
OUT['usb'] = {k: round(v, 2) for k, v in usb.items()}

print('=' * 90); print('CLAIM 2: C4 geometry (z from L2 surface): core | L3 (0.018) | 1080 0.071 | Bottom (0.035) | mask')
TIN, TOUT, PP = 0.018, 0.035, 0.071


def c4(core, what, w=0.0762, off=0.0, gap=None, er_core=4.6, er_pp=4.1):
    zL3 = core; zB = core + TIN + PP
    d = [(-50, 50, 0, core, er_core), (-50, 50, core, zB, er_pp), (-50, 50, zB, zB + TOUT + 0.020, 3.8)]
    L3 = {'x0': -w / 2, 'x1': w / 2, 'z0': zL3, 'z1': zL3 + TIN}
    B = {'x0': off - w / 2, 'x1': off + w / 2, 'z0': zB, 'z1': zB + TOUT}
    if what == 'L3_none': c = [L3]
    elif what == 'L3_fill': c = [L3, {'x0': -8, 'x1': 8, 'z0': zB, 'z1': zB + TOUT, 'gnd': True}]
    elif what == 'B_none': c = [B]
    elif what == 'B_pour': c = [B, {'x0': -8, 'x1': 8, 'z0': zL3, 'z1': zL3 + TIN, 'gnd': True}]
    elif what == 'broad': c = [L3, B]
    elif what == 'L3_pair':
        c = [{'x0': -w - gap / 2, 'x1': -gap / 2, 'z0': zL3, 'z1': zL3 + TIN}, {'x0': gap / 2, 'x1': w + gap / 2, 'z0': zL3, 'z1': zL3 + TIN}]
    return v_fd.line(d, c, X=8.0, H=zB + 6.0)

c2 = {}
for core in (1.30, 1.00, 1.065):
    r = {'L3_none': c4(core, 'L3_none')['Z0'], 'L3_none_w0.10': c4(core, 'L3_none', w=0.10)['Z0'],
         'L3_fill': c4(core, 'L3_fill')['Z0'], 'B_none': c4(core, 'B_none')['Z0'], 'B_pour': c4(core, 'B_pour')['Z0']}
    b0 = c4(core, 'broad')
    r['broad_off0_Kb'] = b0['Kb']; r['broad_off0_Kb_g'] = b0['Kb_g']; r['broad_kL_g'] = b0['kL_g']; r['broad_kC_g'] = b0['kC_g']
    r['broad_Z_L3'] = b0['Z1']; r['broad_Z_B'] = b0['Z2']
    b2 = c4(core, 'broad', off=0.2); r['broad_off0.2_Kb_g'] = b2['Kb_g']
    p = c4(core, 'L3_pair', gap=0.09); r['L3_pair_gap0.09_Kb'] = p['Kb']
    c2[core] = r
    print('  core %.3f: ' % core + '  '.join('%s %.3g' % (k, v) for k, v in r.items()))
# exact (strong-coupling) saturated NEXT for a symmetric homogeneous-equivalent pair, k = (kL+kC)/2
for core in (1.30, 1.00):
    k = 0.5 * (c2[core]['broad_kL_g'] + c2[core]['broad_kC_g'])
    exact = (1 - math.sqrt(1 - k * k)) / k
    print('  core %.2f broadside: weak-coupling Kb = k/2 = %.3f; exact matched-coupler plateau (1-sqrt(1-k^2))/k = %.3f' % (core, k / 2, exact))
    c2[core]['broad_exact_plateau'] = exact
OUT['claim2'] = {str(k): {a: round(float(b), 4) for a, b in v.items()} for k, v in c2.items()}

print('=' * 90); print('CLAIM 3: stack arithmetic')
c3 = []
for target, mask in ((1.60, 0.0), (1.60, 0.04), (1.44, 0.04), (1.20, 0.0), (1.20, 0.04)):
    core = target - mask - 2 * 0.035 - 2 * 0.071 - 2 * 0.018
    row = {'finished': target, 'mask_in_measure': mask, 'core': round(core, 3)}
    for d in (0.15, 0.20, 0.25):
        row['AR_%.2f' % d] = round(core / d, 2); row['ARcu_%.2f' % d] = round((core + 2 * 0.018) / d, 2)
    c3.append(row); print('  ', row)
for land in (0.27, 0.30, 0.32, 0.35):
    gap = 0.5 - land
    print('  U1 0.5 mm pitch, land %.2f: gap %.3f mm; one 0.0762 track needs 0.2286 at 3 mil -> clearance each side %.4f mm (%s)'
          % (land, gap, (gap - 0.0762) / 2, 'fits' if (gap - 0.0762) / 2 >= 0.0762 - 1e-6 else 'NO'))
OUT['claim3'] = c3

print('=' * 90); print('CLAIM 4: VCC1V0 IR drop, R = rho L / (w t)')
rho20 = 1.724e-8; a = 0.00393
c4r = {}
for t in (0.030, 0.035, 0.045):
    for T in (20, 70):
        rho = rho20 * (1 + a * (T - 20))
        R = rho * 20e-3 / (0.15e-3 * t * 1e-3)
        wmin = rho * 20e-3 / ((15e-3 / 0.6) * t * 1e-3) * 1e3
        c4r['t%.3f_T%d' % (t, T)] = {'R_mohm': round(R * 1e3, 1), 'drop_0.6A_mV': round(R * 0.6e3, 1), 'wmin_15mV_mm': round(wmin, 3)}
        print('  t %.3f mm, %2d C: 20 mm x 0.15 mm R %.1f mOhm, drop @0.6 A %.1f mV; width for 15 mV @0.6 A: %.3f mm'
              % (t, T, R * 1e3, R * 600, wmin))
OUT['claim4'] = c4r
json.dump(OUT, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'v_claims.json'), 'w'), indent=1)
