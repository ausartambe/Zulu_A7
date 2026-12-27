"""SI/PI study of a four-layer Asar, step 2: stacks, impedance, crosstalk, IR drop, return paths, switch-node coupling.

Closed-form formulas (IPC-2141, Hammerstad-Jensen with Wheeler's thickness correction as given in Wadell,
"Transmission Line Design Handbook" 3.4, IPC-2141 asymmetric stripline) are printed next to a 2D field solve
(fs2d.py) of the same cross-section. Board facts come from measure.json (measure.py on rev4_model.json).

    python -B sipi_calc.py          -> prints the tables, writes sipi_calc.json
"""
import json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fs2d

OUT = {}
MU0 = 4e-7 * math.pi
ETA0 = 376.73
RHO20 = 1.72e-8          # ohm m, annealed copper 20 C (IPC-2152 uses 1.724e-8)
ALPHA = 0.00393          # 1/K

# ------------------------------------------------------------------ materials (cited)
# PCBWay laminated-structure page: 1080 RC68 % Dk 4.21, 2116 Dk 4.45, 7628 Dk 4.74, core Dk 4.6.
# Shengyi library quoted in hdi_fab_facts.md: 1080 RC69 % Dk 3.99, 106 RC72 % Dk 3.92 (1 GHz).
ER_PP, ER_PP_LO = 4.1, 3.99     # 1080, mid of the two published values / low
ER_106 = 3.92
ER_CORE = 4.6
ER_MASK, T_MASK = 3.8, 0.020    # LPI mask over copper, planar slab approximation (Rev 2 si used the same model)
T_OUT = 0.035                   # 0.5 oz base plated to about 1 oz (Rev 4 fab notes)
T_IN = 0.018                    # 0.5 oz inner (Rev 4 rule for 3/3 mil)
PP = 0.071                      # 1080 pressed (Rev 4 PCBWay stack; 0.080 max)

# ------------------------------------------------------------------ 1. stacks
print('=' * 100)
print('1. FOUR-LAYER 1+2+1 STACKS (thicknesses in mm)')


def stack(name, core, pp=PP, t_out=T_OUT, t_in=T_IN, mask=0.020):
    total = 2 * t_out + 2 * pp + 2 * t_in + core
    return {'name': name, 'core': core, 'pp': pp, 't_out': t_out, 't_in': t_in, 'pressed': round(total, 3), 'with_mask': round(total + 2 * mask, 3)}


STACKS = [stack('S16 (1.6 mm)', 1.30), stack('S16-alt (PCBWay std core 1.43)', 1.43), stack('S12 (1.2 mm)', 1.00),
          stack('S12-alt (PCBWay std core 0.93)', 0.93), stack('S13 (Rev 4 core 1.065)', 1.065)]
HOLE_TO_INNER_CU = 0.152    # PCBWay prototype tolerance: mechanical hole edge to inner copper, 6 mil
ROUTE_CLR = 0.0762          # 3 mil (PCBWay capability); Rev 4 rule 0.09
for s in STACKS:
    ar_max = 7.1
    dmin = s['core'] / ar_max
    drill = 0.15 if dmin <= 0.15 + 1e-9 else (0.20 if dmin <= 0.20 + 1e-9 else 0.25)
    land = {0.15: 0.27, 0.20: 0.35, 0.25: 0.40}[drill]
    s.update({'buried_drill_min': round(dmin, 3), 'buried_drill': drill, 'AR_dielectric': round(s['core'] / drill, 2),
              'AR_with_cu': round((s['core'] + 2 * s['t_in']) / drill, 2), 'land': land})
    # inside the 0.5 mm U1 field: L3 channel between two buried lands, L2 web between two antipads
    gap = 0.5 - land
    s['L3_gap_between_lands'] = round(gap, 3)
    s['L3_tracks_between_at_3mil'] = int(max(0, math.floor((gap - ROUTE_CLR) / (0.0762 + ROUTE_CLR) + 1e-9)))
    s['L3_tracks_between_at_0.09'] = int(max(0, math.floor((gap - 0.09) / (0.0762 + 0.09) + 1e-9)))
    ap_rule = drill + 2 * HOLE_TO_INNER_CU
    ap_land = land + 2 * ROUTE_CLR
    s['L2_antipad_holeedge_rule'] = round(ap_rule, 3); s['L2_web_holeedge_rule'] = round(0.5 - ap_rule, 3)
    s['L2_antipad_land+3mil'] = round(ap_land, 3); s['L2_web_land+3mil'] = round(0.5 - ap_land, 3)
    s['L2_web_diag'] = round(0.5 * math.sqrt(2) - max(ap_rule, ap_land), 3)
    print('  %-32s core %.3f  pressed %.3f (+mask %.3f)  buried drill >= %.3f -> %.2f / land %.2f  AR %.2f:1 (%.2f with Cu)'
          % (s['name'], s['core'], s['pressed'], s['with_mask'], dmin, drill, land, s['AR_dielectric'], s['AR_with_cu']))
    print('  %32s U1 0.5 mm field: L3 gap between lands %.3f -> %d track(s) at 3 mil, %d at 0.09; L2 antipad %.3f (hole+2x0.152) / %.3f (land+2x3 mil): web %.3f / %.3f mm, diagonal web %.3f'
          % ('', gap, s['L3_tracks_between_at_3mil'], s['L3_tracks_between_at_0.09'], ap_rule, ap_land, 0.5 - ap_rule, 0.5 - ap_land, s['L2_web_diag']))
OUT['stacks'] = STACKS
print('  Rev 4 reference: L3-L4 buried 0.15/0.27 through the 1.065 core (AR 7.1, PCBWay accepted 2026-11-30);'
      ' in Rev 4 the buried via never touches a plane (it lands on L3/L4), in 1+2+1 it passes through L2 (and L3 = the A4 VCC3V3 plane).')

# ------------------------------------------------------------------ 2. closed forms


def ipc_microstrip(w, h, t, er):
    """IPC-2141: Z0 = 87/sqrt(er+1.41) ln(5.98 h / (0.8 w + t)), valid 0.1 < w/h < 2.0"""
    return 87 / math.sqrt(er + 1.41) * math.log(5.98 * h / (0.8 * w + t))


def hj_microstrip(w, h, t, er):
    """Hammerstad-Jensen with Wheeler thickness correction (Wadell eqs 3.1.1.x): returns Z0, eeff"""
    u = w / h; tn = t / h
    def Z01(u):
        f = 6 + (2 * math.pi - 6) * math.exp(-(30.666 / u) ** 0.7528)
        return ETA0 / (2 * math.pi) * math.log(f / u + math.sqrt(1 + 4 / u ** 2))
    def ee(u, er):
        a = 1 + math.log((u ** 4 + (u / 52) ** 2) / (u ** 4 + 0.432)) / 49 + math.log(1 + (u / 18.1) ** 3) / 18.7
        b = 0.564 * ((er - 0.9) / (er + 3)) ** 0.053
        return (er + 1) / 2 + (er - 1) / 2 * (1 + 10 / u) ** (-a * b)
    if tn > 0:
        du1 = tn / math.pi * math.log(1 + 4 * math.e / (tn * (1 / math.tanh(math.sqrt(6.517 * u))) ** 2))
        dur = 0.5 * (1 + 1 / math.cosh(math.sqrt(er - 1))) * du1
    else:
        du1 = dur = 0.0
    u1, ur = u + du1, u + dur
    e = ee(ur, er) * (Z01(u1) / Z01(ur)) ** 2
    return Z01(ur) / math.sqrt(ee(ur, er)), e


def ipc_asym_stripline(w, h1, h2, t, er):
    """IPC-2141 asymmetric (offset) stripline, trace h1 from the near plane, h2 from the far one:
       Z0 = 80/sqrt(er) ln(1.9 (2 h1 + t) / (0.8 w + t)) (1 - h1 / (4 h2))"""
    return 80 / math.sqrt(er) * math.log(1.9 * (2 * h1 + t) / (0.8 * w + t)) * (1 - h1 / (4 * h2))


def ipc_edge_coupled_diff(z0, s, h):
    """IPC-2141 edge-coupled microstrip: Zdiff = 2 Z0 (1 - 0.48 exp(-0.96 s / h))"""
    return 2 * z0 * (1 - 0.48 * math.exp(-0.96 * s / h))


# ------------------------------------------------------------------ 3. field-solved cross-sections
def outer_ms(w, h=PP, er=ER_PP, t=T_OUT, mask=True, pair_gap=None):
    slabs = [(0, h, er)] + ([(h, h + t + T_MASK, ER_MASK)] if mask else [])
    cond = [{'x0': -w / 2, 'x1': w / 2, 'z0': h, 'z1': h + t}]
    if pair_gap is not None:
        cond = [{'x0': -w - pair_gap / 2, 'x1': -pair_gap / 2, 'z0': h, 'z1': h + t}, {'x0': pair_gap / 2, 'x1': w + pair_gap / 2, 'z0': h, 'z1': h + t}]
    return fs2d.lines(slabs, cond, X=3.0, Ztop=h + 4)


def c4_geom(core):
    """z from the L2 top surface: core | L3 copper (in resin) | 1080 | Bottom copper | mask"""
    zL3 = core; zB = core + T_IN + PP
    slabs = [(0, core, ER_CORE), (core, zB, ER_PP), (zB, zB + T_OUT + T_MASK, ER_MASK)]
    return slabs, zL3, zB


def c4_l3(w, core, overhead='none', gap=None, pair_gap=None, X=10.0):
    """L3 trace in C4. overhead: 'none' (no Bottom copper above), 'fill' (solid GND on Bottom above),
       'slot' (Bottom GND fill with a slot of half-width gap/2 + w/2 centred on the trace)"""
    slabs, zL3, zB = c4_geom(core)
    xs = [(-w / 2, w / 2)] if pair_gap is None else [(-w - pair_gap / 2, -pair_gap / 2), (pair_gap / 2, w + pair_gap / 2)]
    cond = [{'x0': a, 'x1': b, 'z0': zL3, 'z1': zL3 + T_IN} for a, b in xs]
    if overhead == 'fill':
        cond.append({'x0': -X, 'x1': X, 'z0': zB, 'z1': zB + T_OUT, 'gnd': True})
    elif overhead == 'slot':
        half = (xs[-1][1] - xs[0][0]) / 2 + gap
        cond += [{'x0': -X, 'x1': -half, 'z0': zB, 'z1': zB + T_OUT, 'gnd': True}, {'x0': half, 'x1': X, 'z0': zB, 'z1': zB + T_OUT, 'gnd': True}]
    return fs2d.lines(slabs, cond, X=X, Ztop=zB + 5)


def c4_bottom(w, core, under='none', pair_gap=None, X=10.0):
    """Bottom trace in C4; under: 'none' (no L3 copper below) or 'pour' (solid L3 pour, GND or VCC3V3)"""
    slabs, zL3, zB = c4_geom(core)
    xs = [(-w / 2, w / 2)] if pair_gap is None else [(-w - pair_gap / 2, -pair_gap / 2), (pair_gap / 2, w + pair_gap / 2)]
    cond = [{'x0': a, 'x1': b, 'z0': zB, 'z1': zB + T_OUT} for a, b in xs]
    if under == 'pour':
        cond.append({'x0': -X, 'x1': X, 'z0': zL3, 'z1': zL3 + T_IN, 'gnd': True})
    return fs2d.lines(slabs, cond, X=X, Ztop=zB + 5)


def c4_broadside(w, core, offset, X=10.0):
    """an L3 trace and a Bottom trace, one above the other with lateral offset (centre to centre)"""
    slabs, zL3, zB = c4_geom(core)
    cond = [{'x0': -w / 2, 'x1': w / 2, 'z0': zL3, 'z1': zL3 + T_IN}, {'x0': offset - w / 2, 'x1': offset + w / 2, 'z0': zB, 'z1': zB + T_OUT}]
    return fs2d.lines(slabs, cond, X=X, Ztop=zB + 5)


print('=' * 100)
print('2. IMPEDANCE. Formulas:')
print('   IPC-2141 microstrip   Z0 = 87/sqrt(er+1.41) * ln(5.98h/(0.8w+t))           (valid 0.1<w/h<2)')
print('   Hammerstad-Jensen     Z0 = Z01(ur)/sqrt(ee(ur)), Z01(u) = eta0/2pi ln(f(u)/u + sqrt(1+4/u^2)), Wheeler dw for t (Wadell 3.1)')
print('   IPC-2141 offset strip Z0 = 80/sqrt(er) * ln(1.9(2h1+t)/(0.8w+t)) * (1 - h1/(4h2))')
print('   IPC-2141 diff pair    Zdiff = 2 Z0 (1 - 0.48 exp(-0.96 s/h))')
print('   FD = 2D field solve (fs2d.py), solder mask 20 um Dk 3.8 as a planar slab, 1080 Dk %.2f, core Dk %.1f' % (ER_PP, ER_CORE))
imp = []
def row(case, ipc, hj, fd, note=''):
    imp.append({'case': case, 'IPC': None if ipc is None else round(ipc, 1), 'HJ': None if hj is None else round(hj, 1),
                'FD': round(fd['Z0'], 1), 'td_ps_mm': round(fd['td_ps_mm'], 2), 'note': note})
    print('   %-62s IPC %6s  HJ %6s  FD %6.1f ohm  %5.2f ps/mm  %s' % (case, '-' if ipc is None else '%.1f' % ipc, '-' if hj is None else '%.1f' % hj, fd['Z0'], fd['td_ps_mm'], note))

for h, er, lab in ((PP, ER_PP, '1080 0.071'), (0.080, ER_PP, '1080 0.080 max'), (0.050, ER_106, '106 0.050')):
    for w in (0.0762, 0.10):
        fd = outer_ms(w, h, er)
        fdn = outer_ms(w, h, er, mask=False)
        row('Top/Bottom w %.4f over adjacent plane, %s' % (w, lab), ipc_microstrip(w, h, T_OUT, er), hj_microstrip(w, h, T_OUT, er)[0], fd,
            '(no mask: FD %.1f)' % fdn['Z0'])
# 0.045 copper (heavy microvia-fill plating) sensitivity
fd = outer_ms(0.0762, PP, ER_PP, t=0.045)
row('Top/Bottom w 0.0762, 1080 0.071, copper 45 um (fill plating)', ipc_microstrip(0.0762, PP, 0.045, ER_PP), hj_microstrip(0.0762, PP, 0.045, ER_PP)[0], fd)
for s in (STACKS[0], STACKS[2]):
    core = s['core']
    for w in (0.0762, 0.10):
        fd = c4_l3(w, core, 'none')
        row('C4 L3 w %.4f, %s, NOTHING on Bottom above (ref L2 %.2f mm)' % (w, s['name'], core), None, hj_microstrip(w, core, T_IN, ER_CORE)[0], fd, 'HJ = bare microstrip on the core')
        fd = c4_l3(w, core, 'fill')
        row('C4 L3 w %.4f, %s, solid Bottom GND fill above' % (w, s['name']), ipc_asym_stripline(w, PP, core, T_IN, (ER_PP + ER_CORE) / 2), None, fd, 'IPC offset stripline')
        fd = c4_l3(w, core, 'slot', gap=0.20)
        row('C4 L3 w %.4f, %s, Bottom fill with 0.20 mm clearance slot' % (w, s['name']), None, None, fd, 'fill pulled back like Rev 4 GND fill')
    fd = c4_bottom(0.0762, core, 'none')
    row('C4 Bottom w 0.0762, %s, nothing on L3 below (ref L2)' % s['name'], None, None, fd)
    fd = c4_bottom(0.0762, core, 'pour')
    row('C4 Bottom w 0.0762, %s, over an L3 pour' % s['name'], ipc_microstrip(0.0762, PP, T_OUT, ER_PP), None, fd)
OUT['impedance'] = imp
# Rev 4 inner layer for comparison (L3 between L2 at 0.071 and L4/L5 at 1.065+): same as 'fill' case geometrically
print('   Rev 4 L3/L4 (the 2026-11-28 SI study, same field method): 43.4 ohm at the fab stack; L3 over L2 at 0.071 with L4 1.065 away.')

# USB pair
print('   USB HS pair (Rev 4: Top only, w 0.10, gap 0.20, 6.35 mm coupled, no vias; unchanged by A4/C4 because L1-L2 is unchanged)')
fdu = outer_ms(0.10, PP, ER_PP, pair_gap=0.20)
z0u = outer_ms(0.10, PP, ER_PP)['Z0']
usb = {'Zdiff_FD': round(fdu['Zdiff'], 1), 'Zodd_FD': round(fdu['Zodd'], 1), 'Zcm_FD': round(fdu['Zeven'] / 2, 1),
       'Zdiff_IPC': round(ipc_edge_coupled_diff(ipc_microstrip(0.10, PP, T_OUT, ER_PP), 0.20, PP), 1)}
for h, er, lab in ((0.080, ER_PP, '1080 0.080 max'), (0.050, ER_106, '106')):
    usb['Zdiff_FD_' + lab] = round(outer_ms(0.10, h, er, pair_gap=0.20)['Zdiff'], 1)
OUT['usb'] = usb
print('     Zdiff FD %.1f ohm (Zodd %.1f, Zcommon %.1f), IPC %.1f ohm; at 0.080 prepreg %.1f, on 106 %.1f. USB 2.0 HS: 90 ohm +-15 %% (76.5-103.5).'
      % (usb['Zdiff_FD'], usb['Zodd_FD'], usb['Zcm_FD'], usb['Zdiff_IPC'], usb['Zdiff_FD_1080 0.080 max'], usb['Zdiff_FD_106']))

# ------------------------------------------------------------------ 4. crosstalk
print('=' * 100)
print('4. CROSSTALK, two 0.0762 mm lines at 0.09 mm edge gap (Rev 4 routing clearance)')
VSW = 3.3
xt = []
cases = [('Top (A4/C4/Rev 4) over L2 at 0.071', outer_ms(0.0762, PP, ER_PP, pair_gap=0.09)),
         ('Top over L2 at 0.071, 3 mil gap', outer_ms(0.0762, PP, ER_PP, pair_gap=0.0762)),
         ('C4 L3, solid Bottom fill above (S16)', c4_l3(0.0762, 1.30, 'fill', pair_gap=0.09)),
         ('C4 L3, nothing above, L2 at 1.30 (S16)', c4_l3(0.0762, 1.30, 'none', pair_gap=0.09)),
         ('C4 L3, nothing above, L2 at 1.00 (S12)', c4_l3(0.0762, 1.00, 'none', pair_gap=0.09)),
         ('C4 Bottom, nothing on L3 below (S16)', c4_bottom(0.0762, 1.30, 'none', pair_gap=0.09)),
         ('C4 Bottom over an L3 pour (S16)', c4_bottom(0.0762, 1.30, 'pour', pair_gap=0.09))]
for g in (0.20, 0.30, 0.50, 1.00):
    cases.append(('C4 L3, nothing above, gap %.2f (S16)' % g, c4_l3(0.0762, 1.30, 'none', pair_gap=g)))
for off in (0.0, 0.10, 0.20, 0.40):
    cases.append(('C4 broadside L3 under Bottom, offset %.2f (S16)' % off, c4_broadside(0.0762, 1.30, off)))
print('   %-48s %6s %6s %6s %6s | NEXT and FEXT (mV, 3.3 V aggressor) for L mm, tr ns' % ('case', 'Z0', 'Kb', 'kL', 'kC'))
scen = [(10, 0.5), (10, 1.0), (20, 0.5), (5, 0.3)]
print('   %-48s %27s | ' % ('', '') + '  '.join('L%2d/tr%.1f' % s for s in scen))
for name, r in cases:
    td = r['td_ps_mm'] * 1e-3   # ns per mm
    vals = []
    for L, tr in scen:
        next_ = r['Kb'] * min(1.0, 2 * L * td / tr) * VSW
        fext = abs(r['kf']) * L * td / tr * VSW
        vals.append((next_, fext))
    xt.append({'case': name, 'Z0': round(r['Z0'], 1), 'Kb': round(r['Kb'], 4), 'kL': round(r['k_L'], 3), 'kC': round(r['k_C'], 3),
               'kf_per_tof': round(r['kf'], 4), 'td_ps_mm': round(r['td_ps_mm'], 2),
               'NEXT_FEXT_mV': {'L%d_tr%.1f' % s: (round(1e3 * a), round(1e3 * b)) for s, (a, b) in zip(scen, vals)}})
    print('   %-48s %6.1f %6.3f %6.3f %6.3f | ' % (name, r['Z0'], r['Kb'], r['k_L'], r['k_C']) + '  '.join('%4.0f/%4.0f' % (1e3 * a, 1e3 * b) for a, b in vals))
OUT['crosstalk'] = xt
print('   NEXT = Kb * min(1, 2*L*td/tr) * V; FEXT = |kf| * L*td/tr * V, kf = (kC - kL)/2 (lossless weak-coupling forms).')

# crossing capacitance (orthogonal crossing L3 under Bottom, C4): parallel-plate + fringe estimate from the broadside solve
r0 = cases[[c[0] for c in cases].index('C4 broadside L3 under Bottom, offset 0.00 (S16)')][1]
cm_per_mm = -r0['C'][0, 1] * 1e-3 * 1e15     # fF per mm of parallel overlap
pp_cross = 8.854e-12 * ER_PP * (0.0762e-3) ** 2 / (PP * 1e-3) * 1e15
OUT['crossing'] = {'broadside_Cm_fF_per_mm': round(cm_per_mm, 1), 'orthogonal_crossing_parallel_plate_fF': round(pp_cross, 2)}
print('   Broadside mutual C (L3 directly under Bottom, 0.0762 both): %.0f fF/mm of parallel run; an orthogonal crossing is'
      ' about %.1f fF parallel-plate (x2-3 with fringe).' % (cm_per_mm, pp_cross))

# ------------------------------------------------------------------ 5. VCC1V0 IR drop
print('=' * 100)
print('5. FPGA CORE VCC1V0 WITHOUT AN INNER PLANE')
MEAS = json.load(open(os.path.join(HERE, 'measure.json')))
Lpath = 20.0     # mm, Rev 4 routed C84 -> balls 19.2-20.5 mm (measure.py); straight 17.7, Manhattan 19.6
print('   path: C84 (U7 output cap) -> U1 VCC1V0 balls, Rev 4 routed %.1f-%.1f mm, straight %.1f, Manhattan %.1f (measure.py). Use %.0f mm.'
      % (min(r['path_mm'] for r in MEAS['vcc1v0_paths_from_C84']), max(r['path_mm'] for r in MEAS['vcc1v0_paths_from_C84']),
         MEAS['vcc1v0_straight_C84_to_ballcentroid_mm'], MEAS['vcc1v0_manhattan_C84_to_ballcentroid_mm'], Lpath))
ir = []
for t, tl in ((0.035, '1 oz finished (0.5 oz + plating), outer'), (0.018, '0.5 oz, C4 L3 inner'), (0.045, '45 um heavy plating, outer')):
    for w in (0.15, 0.25, 0.50, 1.00, 2.00):
        R = RHO20 * Lpath * 1e-3 / (w * 1e-3 * t * 1e-3)
        Rh = R * (1 + ALPHA * 50)   # copper at 70 C
        d = {I: (1e3 * R * I, 1e3 * Rh * I) for I in (0.2, 0.4, 0.6, 1.0)}
        ir.append({'t_mm': t, 'w_mm': w, 'R_mohm_20C': round(1e3 * R, 1), 'R_mohm_70C': round(1e3 * Rh, 1),
                   'drop_mV_20C_70C': {str(I): (round(a, 1), round(b, 1)) for I, (a, b) in d.items()}})
        print('   t %.3f %-40s w %.2f: R %5.1f mOhm (70 C %5.1f): drop at 0.2/0.4/0.6/1.0 A = %5.1f / %5.1f / %5.1f / %5.1f mV (70 C: %5.1f / %5.1f / %5.1f / %5.1f)'
              % (t, tl, w, 1e3 * R, 1e3 * Rh, d[0.2][0], d[0.4][0], d[0.6][0], d[1.0][0], d[0.2][1], d[0.4][1], d[0.6][1], d[1.0][1]))
OUT['vcc1v0_ir'] = ir
# vias per ball: laser 0.10 filled (0.071 deep) + buried 0.15-0.20 plated 20 um wall (1.0-1.3 mm) + laser
r_laser = RHO20 * 0.071e-3 / (math.pi * (0.05e-3) ** 2)
r_bur = {d: RHO20 * c * 1e-3 / (math.pi * d * 1e-3 * 20e-6) for d, c in ((0.15, 1.00), (0.20, 1.30))}
OUT['via_R'] = {'laser_0.10_filled_mohm': round(1e3 * r_laser, 3), 'buried_mohm': {str(k): round(1e3 * v, 2) for k, v in r_bur.items()}}
print('   via resistance: filled 0.10 laser %.2f mOhm; buried 0.15 x 1.00 mm %.2f mOhm, 0.20 x 1.30 mm %.2f mOhm (20 um wall).'
      ' 8 balls in parallel: a laser-buried-laser stack per ball adds about %.2f mOhm.'
      % (1e3 * r_laser, 1e3 * r_bur[0.15], 1e3 * r_bur[0.20], 1e3 * (2 * r_laser + r_bur[0.20]) / 8))
print('   Budget: DS181 VCCINT 0.95-1.05 V. Rev 4 finishing pass: SC189A worst setpoint 0.965 V -> 15 mV for copper; Rev 4 measured 17-19 mV/A'
      ' (U7 sense pin -> balls, with the 13.8 mm2 V1_MID Bottom area and a 0.6 mm L4 jumper). The task budget +-30 mV is also shown.')
# minimum width for 15 mV and 30 mV at 0.6 A, 70 C, 1 oz
for I in (0.4, 0.6, 1.0):
    for budget in (15, 30):
        Rmax = budget * 1e-3 / I
        wmin = RHO20 * (1 + ALPHA * 50) * Lpath * 1e-3 / (Rmax * 0.035e-3) * 1e3
        wmin18 = wmin * 0.035 / 0.018
        OUT.setdefault('vcc1v0_wmin', []).append({'I': I, 'budget_mV': budget, 'wmin_1oz_mm': round(wmin, 2), 'wmin_0.5oz_mm': round(wmin18, 2)})
        print('   %.1f A, %2d mV of copper (70 C, 20 mm): minimum equivalent width %.2f mm at 1 oz, %.2f mm at 0.5 oz' % (I, budget, wmin, wmin18))

# ------------------------------------------------------------------ 6. plane pair, return path at a reference change
print('=' * 100)
print('6. RETURN CURRENT AT A GND <-> VCC3V3 REFERENCE CHANGE (A4: Top refs L2 GND, Bottom refs L3 VCC3V3)')
area = 50.8 * 22.86 - 4 * (2.54 ** 2 - math.pi * 2.54 ** 2 / 4)
for name, d, er in (('A4 S16, L2-L3 core 1.30', 1.30, ER_CORE), ('A4 S12, L2-L3 core 1.00', 1.00, ER_CORE),
                    ('Rev 4, L2-L5 (1.065 core + 2x0.071 + inner Cu)', 1.065 + 2 * 0.071 + 2 * T_IN, 4.5)):
    Cpl = 8.854e-12 * er * area * 1e-6 / (d * 1e-3)
    f10 = 299792458 / (2 * 50.8e-3 * math.sqrt(er)); f01 = 299792458 / (2 * 22.86e-3 * math.sqrt(er))
    OUT.setdefault('cavity', []).append({'name': name, 'd_mm': round(d, 3), 'C_pF': round(Cpl * 1e12, 1), 'f10_GHz': round(f10 / 1e9, 2), 'f01_GHz': round(f01 / 1e9, 2)})
    print('   %-48s d %.3f mm: plane capacitance %.0f pF (%.2f pF/cm2); cavity TM10 %.2f GHz, TM01 %.2f GHz'
          % (name, d, Cpl * 1e12, Cpl * 1e12 / (area / 100), f10 / 1e9, f01 / 1e9))
print('   Return-path inductance through the cavity: L ~ (mu0 d / pi) ln(D / r) (via pair in a parallel-plate cavity), + capacitor ESL + mounting')
rp = []
for d in (1.30, 1.00, 1.24):
    for D in (0.5, 1.0, 1.57, 2.85, 5.0):
        Lc = MU0 * d * 1e-3 / math.pi * math.log(D / 0.10) * 1e9
        Ltot = Lc + 0.35 + 0.25
        rp.append({'d': d, 'D_mm': D, 'L_cavity_nH': round(Lc, 2), 'L_total_nH': round(Ltot, 2)})
OUT['return_path'] = rp
for r in rp:
    if r['d'] in (1.30, 1.00):
        print('   cavity d %.2f, signal via to stitching cap D %.2f mm: %.2f nH cavity, %.2f nH with a 0201/0402 cap (ESL 0.35 + mounting 0.25)' % (r['d'], r['D_mm'], r['L_cavity_nH'], r['L_total_nH']))
# SSN for the SDRAM DQ byte at a shared transition
for tr in (0.3, 0.55, 1.0):
    I = 3.3 / (50 + 22 + 18)     # U3 driver ~18 ohm + 22 ohm series into ~50 ohm
    for n in (1, 8):
        for L in (1.5, 2.3):
            V = n * L * 1e-9 * I / (tr * 1e-9)
            OUT.setdefault('ssn', []).append({'tr_ns': tr, 'n': n, 'L_nH': L, 'V': round(V, 3)})
print('   Ground-bounce across a transition, V = n L I/tr, I = 3.3/(50+22+18) = 37 mA per DQ:')
for s in OUT['ssn']:
    print('     tr %.2f ns, %d DQ sharing one return, %.1f nH: %.0f mV' % (s['tr_ns'], s['n'], s['L_nH'], 1e3 * s['V']))
# reflection from the transition inductance seen by one line
for L in (1.5, 2.3):
    for tr in (0.3, 0.55):
        k = L * 1e-9 / (2 * 50 * tr * 1e-9)
        OUT.setdefault('transition_refl', []).append({'L_nH': L, 'tr': tr, 'refl_frac': round(k, 3)})
print('   Reflection from a series return inductance L on a 50 ohm line ~ L/(2 Z0 tr): ' + ', '.join('%.1f nH/%.2f ns -> %.1f %%' % (r['L_nH'], r['tr'], 100 * r['refl_frac']) for r in OUT['transition_refl']))

# ------------------------------------------------------------------ 7. switch nodes
print('=' * 100)
print('7. LTC3556 / SC189A SWITCH NODES (all on Bottom) AND HOT LOOPS')
# capacitance per mm2 of SW copper to the layer below at 0.071 mm
cpa = 8.854e-12 * ER_PP / (PP * 1e-3) * 1e-6 * 1e12   # pF per mm2
sw = MEAS['switch_nodes']
for net, d in sw.items():
    C = d['area_mm2'] * cpa
    I = C * 1e-12 * 4.5 / 2e-9
    OUT.setdefault('sw', {})[net] = {'area': d['area_mm2'], 'C_to_L3_pF': round(C, 2), 'I_inj_mA_4V5_2ns': round(1e3 * I, 2)}
    print('   %-9s %.2f mm2 -> %.2f pF to the layer beneath (A4: VCC3V3 plane; C4: whatever is on L3); 4.5 V in 2 ns injects %.1f mA peaks'
          % (net, d['area_mm2'], C, 1e3 * I))
print('   parallel-plate %.2f pF/mm2 at 0.071 mm 1080. Rev 4 has the same SW copper over its L5 VCC3V3 plane at the same 0.071 mm.' % cpa)
# coupling into an L3 trace in C4 that runs under a SW node: per mm
cm = cm_per_mm  # fF/mm, a 0.0762 trace under a 0.0762 aggressor; a wide SW plate is at least the plate term + fringe
c_plate = 8.854e-12 * ER_PP * 0.0762e-3 / (PP * 1e-3) * 1e15 * 1e-3   # fF/mm, plate term only, trace 0.0762 under a wide plate
c_tr = c_plate * 2.0                                                  # with fringe; the broadside solve above gives the same order
OUT['sw_trace_fF_per_mm'] = round(c_tr, 1)
print('   a 0.0762 L3 trace under SW copper: %.0f fF/mm (plate %.0f + fringe; broadside solve %.0f fF/mm)' % (c_tr, c_plate, cm_per_mm))
for cfb, name in ((10e-12, 'PWR_FB2 (R113/R114 150k/120k, C163 10 pF)'), (1e-12, 'PWR_PROG (no capacitor, pad + track ~1 pF)')):
    for Lmm in (0.5, 2.0):
        q = c_tr * 1e-15 * Lmm * 4.5
        dv = q / (cfb + c_tr * 1e-15 * Lmm)
        OUT.setdefault('sw_into_sense', []).append({'node': name, 'overlap_mm': Lmm, 'C_fF': round(c_tr * Lmm, 1), 'dV_mV': round(1e3 * dv, 1)})
        print('   C4: %-45s under a SW node for %.1f mm: %.0f fF -> %.0f mV step per edge (vs 0.8 V / 1.0 V servo)' % (name, Lmm, c_tr * Lmm, 1e3 * dv))
# hot-loop: inductance per mm of a 0.5 mm power strip at 0.071 vs 1.39 mm over the nearest plane
hl = []
for w in (0.5, 1.0):
    for h, lab in ((PP, 'A4 (L3 plane at 0.071) / Rev 4 (L5)'), (1.30 + T_IN + PP, 'C4 S16, no L3 pour: L2 at 1.39'), (1.00 + T_IN + PP, 'C4 S12, no L3 pour: L2 at 1.09')):
        r = fs2d.lines([(0, h, ER_PP)], [{'x0': -w / 2, 'x1': w / 2, 'z0': h, 'z1': h + T_OUT}], X=12.0, Ztop=h + 5)
        Lpm = r['Z0'] * r['td_ps_mm'] * 1e-3   # nH per mm
        hl.append({'w': w, 'case': lab, 'L_nH_per_mm': round(Lpm, 3), 'loop_4mm_nH': round(4 * Lpm, 2)})
        print('   power strip w %.1f over %-38s: %.3f nH/mm -> 4 mm hot loop path %.2f nH' % (w, lab, Lpm, 4 * Lpm))
OUT['hot_loop'] = hl
for L in (0.3, 1.0, 3.0):
    for di in (1.0, 2.0):
        V = L * 1e-9 * di / 3e-9
        OUT.setdefault('sw_spike', []).append({'L_nH': L, 'dI_A': di, 'V': round(V, 2)})
print('   switch-edge spike V = L dI/dt (3 ns edges): ' + ', '.join('%.1f nH/%.0f A -> %.2f V' % (s['L_nH'], s['dI_A'], s['V']) for s in OUT['sw_spike']))

# ------------------------------------------------------------------ 8. EMI scaling
print('=' * 100)
print('8. EMI: differential-mode radiation scales with loop area (trace length x height over its return)')
for h in (1.30 + T_IN + PP, 1.00 + T_IN + PP):
    OUT.setdefault('emi', []).append({'h_mm': round(h, 3), 'dB_vs_0.071': round(20 * math.log10(h / PP), 1)})
    print('   signal referenced at %.2f mm instead of 0.071 mm: +%.1f dB radiated field for the same current' % (h, 20 * math.log10(h / PP)))

# ------------------------------------------------------------------ 9. DQ read ringing, lumped estimate (relative only)
print('=' * 100)
print('9. SDRAM DQ READ: what an unreferenced C4 L3 segment does to the 22 ohm fix (lumped 2nd-order estimate, RELATIVE only)')
# R = 22 ohm series + ~18 ohm U3 driver; U3 FBGA 1.5 nH (Rev 2 si assumption); U1 ball 3.2-6.9 nH (Vivado IBIS, sdram_si.md);
# U1 input C 4 pF and the driver as a step: ASSUMPTIONS. Overshoot of a series RLC step = exp(-zeta pi / sqrt(1 - zeta^2)).
def ring(Z0, td, Lmm, Lpkg=1.5 + 5.0, Cin=4.0, R=40.0):
    Ll = Z0 * td * Lmm * 1e-3            # nH
    Cl = td / Z0 * Lmm                   # pF
    L, C = Ll + Lpkg, Cl + Cin
    z = R / 2 / math.sqrt(L * 1e-9 / (C * 1e-12))
    ov = math.exp(-z * math.pi / math.sqrt(1 - z * z)) if z < 1 else 0.0
    return Ll, L, C, z, ov
dq = []
for lab, Z0, td in (('Rev 4 L3/L4 (43 ohm)', 43.4, 6.9), ('outer / C4 L3 under GND fill (52 ohm)', 52.2, 6.87), ('C4 L3, nothing above (142 ohm)', 142.0, 6.33)):
    for Lmm in (5, 10, 20):
        Ll, L, C, z, ov = ring(Z0, td, Lmm)
        dq.append({'case': lab, 'L_mm': Lmm, 'L_line_nH': round(Ll, 2), 'zeta': round(z, 2), 'overshoot_pct': round(100 * ov, 1)})
        print('   %-40s %2d mm: line L %4.1f nH, total %4.1f nH, C %.1f pF, zeta %.2f, ring %4.1f %% of the swing' % (lab, Lmm, Ll, L, C, z, 100 * ov))
OUT['dq_ring'] = dq
print('   (absolute values are not DS181 results; the Rev 2 ngspice engine must be re-run on any 4L DQ route)')

json.dump(OUT, open(os.path.join(HERE, 'sipi_calc.json'), 'w'), indent=1, default=float)
print('\nwrote sipi_calc.json')
