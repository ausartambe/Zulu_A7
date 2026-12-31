"""build.py -- FINAL north-east plan: X5 (STEMMA QT) in the NE corner, J1 one pin pitch south, I2C on Top ONLY (no via).
  SDA = U1-P19 and SCL = U1-M19 (the pin map already applied on the live board), LED2 = M18 with the live board's own LED2 copper (plan D).
  From ../C: the two Top lanes under U1's decoupling capacitors (old JA7 and JA4 lanes), JA7 on LED2's old L3 lane, R29 beside the FPGA.
  New here: the pair passes J1's north end and comes up WEST of X5, so the lines reach X5-3 and X5-4 in their natural order.  No line runs
  between X5's pads, and C169, R137 and R138 stand right beside X5-1 / -2, -3 and -4.
  usage: build.py          -> spec.json, plan.json
         build.py addon    -> addon_spec.json, addon_plan.json: the same plus R93 / R94 moved to their own nets (owner option)"""
import importlib.util
import json
import os
import sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
NE = os.path.dirname(HERE)
sys.path.insert(0, NE)
_s = importlib.util.spec_from_file_location('cbuild', os.path.join(NE, 'C', 'build.py'))
C = importlib.util.module_from_spec(_s)
_s.loader.exec_module(C)
from alib import Design, T, L3, L4, B  # noqa: E402
import pmod_ne as P  # noqa: E402
SDA, SCL, V3 = 'I2C-SDA', 'I2C-SCL', 'VCC3V3'
W = .1016                         # I2C width from J1 on; 0.0762 in the FPGA area


def part(ref, pat, x, y, n1, n2):
    return {'ref': ref, 'pattern': pat, 'x': x, 'y': y, 'rot': 90, 'layer': 'TOP', 'nets': {'1': n1, '2': n2}}


SPEC = {'j1_d': -2.54, 'x5': 'NE_E_0.40', 'drop_nets': ['FT-PWREN#', 'UART_FT_DTR#'], 'pin_map': {'P19': SDA, 'M19': SCL, 'M18': 'LED2'},
        'parts': {'R29': {'x': 54.45, 'y': 9.55, 'rot': 0}, 'R33': {'x': 56.05, 'y': 9.8, 'rot': 180}},
        'new_parts': [part('R137', 'R0201', 61.6, 21.8, V3, SDA), part('R138', 'R0201', 62.25, 23.4, SCL, V3), part('C169', 'C0201', 62.25, 21.25, 'GND', V3)]}


def i2c(D):
    """no via.  PMOD-10 has left Top, so the pair turns north right after the TCK / LED0_R stacks and runs west of J1 up to X5"""
    D.line(SCL, T, (50.9, 10.9), (51.4, 10.9), (52.15, 11.65), (57.48, 11.65), (58.33, 10.8), (59.38, 10.8), (60.27, 9.91), (60.53, 9.91), (60.8, 10.18))
    D.line(SDA, T, (50.9, 9.9), (50.97, 9.97), (53.78, 9.97), (53.9, 9.85), (53.9, 8.45), (54.0, 8.35), (57.8, 8.35), (59.15, 9.7), (60.66, 9.7), (60.8, 9.84))
    # pitch 0.24.  The jog at y 19.5 passes between the TCK stack (60.9, 19.3) and R99's 3V3 via (61.82, 19.84)
    D.line(SCL, T, (60.8, 10.18), (61.44, 10.82), (61.44, 19.2), (60.96, 19.68), (60.96, 22.9), (61.16, 23.1), (63.405, 23.1), w=W)
    D.line(SDA, T, (60.8, 9.84), (61.68, 10.72), (61.68, 19.3), (61.2, 19.78), (61.2, 21.9), (61.4, 22.1), (63.405, 22.1), w=W)


def power(D):
    D.cutvia('GND', 57.65, 11.05); D.via('GND', 'thru', 57.625, 11.05)                  # 0.025 west: SCL has > 0.10 to both vias it passes between
    D.line(V3, T, (61.6, 21.5), (62.5, 21.5), (62.9, 21.1), (64.65, 21.1), w=.2); D.via(V3, 'thru', 64.65, 21.1)
    D.line('GND', T, (62.25, 20.95), (62.25, 20.5), (62.65, 20.1), (64.65, 20.1), w=.2); D.via('GND', 'thru', 64.65, 20.1)
    D.line(V3, T, (62.25, 23.7), (62.25, 24.3), w=.2); D.via(V3, 'thru', 62.25, 24.3)
    D.cutvia(V3, 61.82, 17.0); D.drop(V3, (61.3, 16.9, 61.9, 17.1))                      # R92's 3V3 via 0.2 mm east, out of SDA's way
    D.line(V3, B, (61.4, 17.01), (62.02, 17.01), w=.2); D.via(V3, 'thru', 62.02, 17.01)
    for y in (18.8, 24.4):
        D.line('GND', T, (66.05, y), (67.28, y), w=.3); D.via('GND', 'thru', 66.05, y)


def ja7(D):
    n = 'JA7'                     # ball R19 -> R30: LED2's old L3 lane, then one straight L4 diagonal where JA10's hop was
    D.drop(n)
    D.line(n, T, (50.9, 9.4), (51.16, 9.66), (51.3, 9.66)); D.via(n, 'stop', 51.3, 9.66)
    D.line(n, L3, (51.3, 9.66), (51.3, 10.475), (51.875, 11.05), (52.1, 11.05), (53.625, 12.575), (53.975, 12.575), (54.475, 13.075), (54.725, 13.075),
           (54.95, 12.85), (54.95, 12.35), (55.125, 12.175), (57.2, 12.175)); D.via(n, 'bur', 57.2, 12.175)
    D.line(n, L4, (57.2, 12.175), (58.025, 11.35)); D.via(n, 'sbot', 58.025, 11.35)
    D.line(n, B, (58.025, 11.35), (58.35, 11.025), (59.045, 11.025), (59.35, 11.33))


def ja4(D):
    n = 'JA4'                     # U1-C17 .. (49.95, 14.75) stays; R29 beside the FPGA; PMOD-4 on L4 straight into J1-4
    D.drop(n, (49.9, 9.0, 63.0, 14.745)); D.cut(n, L4, (49.95, 14.75), (50.05, 14.65))
    D.line(n, L4, (49.95, 14.75), (49.95, 12.6), (49.55, 12.2), (49.55, 11.8), (49.875, 11.475), (49.875, 11.25), (50.3, 10.825), (50.7, 10.825),
           (51.25, 10.275)); D.via(n, 'sbot', 51.25, 10.275)
    D.line(n, B, (51.25, 10.275), (51.7, 9.825), (52.15, 9.825), (52.6, 9.375), (53.975, 9.375), (54.15, 9.55))
    n = 'PMOD-4'
    D.nt = [t for t in D.nt if t['net'] != n]; D.drop(n)
    D.line(n, B, (54.75, 9.55), (54.75, 10.08), (54.95, 10.28), (57.9, 10.28), (58.02, 10.4), (58.65, 10.4)); D.via(n, 'sbot', 58.65, 10.4)
    D.line(n, L4, (58.65, 10.4), (58.65, 9.125), (57.3, 7.775), (57.3, 6.35), (57.775, 5.875), (61.275, 5.875), (63.86, 8.46), (63.86, 8.89))


def ja10(D):
    """R33 beside the FPGA as well; PMOD-10 on L4 next to PMOD-4, then between J1-5 and J1-6 into J1-10: no Top copper, 7 via objects fewer"""
    n = 'JA10'
    D.drop(n, (54.5, 10.2, 59.4, 14.2)); D.cut(n, L4, (52.075, 7.775), (54.6, 10.3))
    D.line(n, L4, (52.075, 7.775), (54.1, 9.8), (55.25, 9.8)); D.via(n, 'sbot', 55.25, 9.8); D.line(n, B, (55.25, 9.8), (55.75, 9.8))
    n = 'PMOD-10'
    D.nt = [t for t in D.nt if t['net'] != n]; D.drop(n)
    D.line(n, B, (56.35, 9.8), (56.4, 9.8), (56.7, 9.5)); D.via(n, 'sbot', 56.7, 9.5)
    D.line(n, L4, (56.7, 9.5), (56.7, 6.2), (57.3, 5.6), (61.9, 5.6), (62.42, 5.08), (64.93, 5.08), (65.13, 5.28), (65.13, 7.62), (66.4, 8.89))
    D.cut('JA9', B, (55.2, 9.2), (57.5, 9.5)); D.line('JA9', B, (55.2, 9.2), (57.2, 9.2), (57.5, 9.5))          # room for PMOD-10's via


def led2(D):
    """the live board's LED2 copper, unchanged (plan D): nothing to do there when this plan is applied"""
    D4 = json.load(open(os.path.join(os.path.dirname(NE), 'stemma', 'D', 'plan.json')))
    D.nt += [t for t in D4['tracks'] if t['net'] == 'LED2']
    D.nv += [v for v in D4['vias'] if v['net'] == 'LED2']


def make(addon=False):
    spec = json.loads(json.dumps(SPEC))
    if addon:
        spec['parts'].update({k: P.PARTS[k] for k in ('R93', 'R94')})
    D = Design(spec)
    P.pmod(D, r26=False)
    if addon:
        P.cts(D); P.rxd(D)
    for n in SPEC['drop_nets'] + ['LED2']:
        D.drop(n)
    ja7(D); ja4(D); ja10(D); i2c(D); power(D); led2(D)
    return spec, D


if __name__ == '__main__':
    pre = 'addon_' if sys.argv[1:] == ['addon'] else ''
    S, D = make(bool(pre))
    json.dump(S, open(HERE + '/%sspec.json' % pre, 'w', newline='\n'), indent=1)
    json.dump(D.plan(), open(HERE + '/%splan.json' % pre, 'w', newline='\n'), indent=0)
