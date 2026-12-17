"""Pins of the routed signals and the base copper each one gives up."""
import geo as G
import route as RT
from power import T, L3, L4, B, near

QUIET = ('PWR_FB1', 'PWR_FB2', 'PWR_FB3', 'PWR_VC3', 'PWR_PROG', 'PWR_CLPROG')
ORDER = ['SD-CLK', 'SD-CMD', 'SD-DAT2', 'SD-DAT3', 'SD-DAT0', 'SD-DAT1', 'PWR_CHRG', 'LD4_A']


def rip(M):
    """base tracks and vias of the routed nets that are drawn anew"""
    xm = {'SD-CLK': 16.7, 'SD-CMD': 17.51, 'SD-DAT0': 16.13, 'SD-DAT1': 11.46, 'SD-DAT2': 17.06, 'SD-DAT3': 17.16, 'PWR_CHRG': 16.21,
          'LD4_A': 17.9}
    rt, rv = [], []
    # dead end of SD-DAT0 that the base already carries: Bottom (24.725, 16.85) to a laser at (23.85, 18.40) that reaches nothing
    stub = {((24.725, 16.85), (24.725, 18.3)), ((23.95, 18.3), (24.725, 18.3)), ((23.85, 18.4), (23.95, 18.3))}
    rt += [t for t in M['tracks'] if t['net'] == 'SD-DAT0' and t['layer'] == B and ((t['x1'], t['y1']), (t['x2'], t['y2'])) in stub]
    rv += [v for v in M['vias'] if v['net'] == 'SD-DAT0' and near(v['x'], v['y'], (23.85, 18.40))]
    for t in M['tracks']:
        n, hi = t['net'], max(t['x1'], t['x2'])
        if n not in xm or hi > xm[n] or (t['layer'] == B and n != 'SD-DAT2'):
            continue
        if n == 'SD-CMD' and min(t['y1'], t['y2']) < 9.9:
            continue
        rt.append(t)
    keep = {'SD-CLK': [], 'SD-CMD': [(10.1, 20.55)], 'SD-DAT0': [(11.05, 16.0)], 'SD-DAT1': [(11.45, 19.1)],
            'SD-DAT2': [], 'SD-DAT3': [], 'PWR_CHRG': [(7.925, 7.475)], 'LD4_A': [(3.7, 13.825)]}
    for v in M['vias']:
        n = v['net']
        if n in xm and v['x'] < xm[n] and not near(v['x'], v['y'], *keep[n]):
            rv.append(v)
        elif n == 'SD-DAT0' and near(v['x'], v['y'], (11.05, 16.0)) and v['span'][0] == L3:
            rv.append(v)
        elif n == 'PWR_CHRG' and near(v['x'], v['y'], (7.925, 7.475)) and v['span'][0] in (T, 'L2-GND', L3):
            rv.append(v)
    return rt, rv


def pins(M):
    """net -> (source nodes, target nodes, exact target or None, pull-up nodes or None)"""
    av, ip = RT.at_via, lambda r, p: RT.in_pad(M, r, p)
    con = lambda p: RT.in_pad(M, 'X3', p, 0.15)                       # the laser land stays inside the contact pad
    return {
        'SD-CLK': (con('5'), av(16.625, 10.45, 0.03, L4), (16.625, 10.45), None),
        'SD-CMD': (con('3'), av(17.5, 10.0, 0.01, L3), (17.5, 10.0), av(10.1, 20.55, 0.15, T, L3, L4, B)),
        'SD-DAT0': (con('7'), av(16.125, 10.525, 0.04, L4), (16.125, 10.525), av(11.05, 16.0, 0.14, L4, B)),
        'SD-DAT1': (con('8'), av(11.45, 19.1, 0.14, L4, B), None, None),
        'SD-DAT2': (con('1'), av(17.05, 16.7, 0.01, L4), (17.05, 16.7), ip('R34', '3')),
        'SD-DAT3': (con('2'), av(17.15, 17.05, 0.01, L4), (17.15, 17.05), ip('R34', '4')),
        'PWR_CHRG': (av(7.925, 7.475, 0.14, L4, B), av(16.2, 17.1, 0.01, L4), (16.2, 17.1), None),
        'LD4_A': (av(3.7, 13.825, 0.16, T, L3, L4, B), av(17.875, 17.25, 0.03, T), (17.875, 17.25), None),
    }


def layer_cost(net):
    """cost per mm on Top, L3, L4, Bottom"""
    if net == 'SD-CLK':
        return (1.3, 1.0, 1.1, 2.0)
    if net.startswith('SD'):
        return (1.3, 1.0, 1.05, 1.5)
    return (1.1, 1.05, 1.0, 1.2)
