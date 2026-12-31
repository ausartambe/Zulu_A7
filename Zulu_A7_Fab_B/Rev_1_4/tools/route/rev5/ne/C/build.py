"""build.py -- approach C (wire first): SDA and SCL run on Top ONLY, side by side, no via.  Writes spec.json and plan.json next to this file.
  SDA = M19 takes JA4's old Top lane between the capacitor rows (y 11.65), SCL = P19 takes JA7's old one (y 9.97 / 8.35).  Both pass between J1
  pins 4 / 5 and 10 / 11, go up the east side of J1 and reach X5-3 / X5-4 from inside the connector outline.  LED2 = M18, BTN stays on N19.
  JA7 gets the L3 lane that LED2 left (same 5 via objects as before).  JA4's series resistor R29 sits beside the FPGA and PMOD-4 runs on L4
  straight into pin J1-4: JA4 + PMOD-4 keep 6 via objects.  R26, R93, R94, JA1, CTS#, RXD, BTN and CHAN-CLK are not touched.
  build.py addon   the same plus the two UART pull-ups R93 / R94 moved to their own nets (23 vias fewer) -> addon_spec.json, addon_plan.json"""
import json
import os
import sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from alib import Design, T, L3, L4, B  # noqa: E402
import pmod_ne as P  # noqa: E402
import x5_ne as X  # noqa: E402
SDA, SCL = 'I2C-SDA', 'I2C-SCL'
SPEC = {'j1_d': -2.54, 'x5': 'NE_E_0.40', 'drop_nets': ['FT-PWREN#', 'UART_FT_DTR#'], 'pin_map': {'M19': SDA, 'P19': SCL, 'M18': 'LED2'},
        'parts': {'R29': {'x': 54.45, 'y': 9.55, 'rot': 0}}, 'new_parts': X.parts()}
WIDE = .1016                      # I2C width on the open run round J1 (0.15 to the J1 lands and between the two lines)


def i2c(D):
    D.line(SDA, T, (50.9, 10.9), (51.4, 10.9), (52.15, 11.65), (57.4925, 11.65), (58.3425, 10.8), (59.38, 10.8), (62.435, 7.745), (62.7, 7.745))
    D.line(SDA, T, (62.7, 7.745), (67.445, 7.745), (67.6, 7.9), (67.6, 17.55), (67.45, 17.7), (65.3, 17.7), (65.1, 17.9), (65.1, 21.8), (64.8, 22.1),
           (63.405, 22.1), w=WIDE)
    # the pair is 0.10 apart only between the TCK and LED0_R stacks at (60.1, 9.4) / (60.4, 10.2), then it opens up
    D.line(SCL, T, (50.9, 9.9), (50.97, 9.97), (53.78, 9.97), (53.9, 9.85), (53.9, 8.45), (54.0, 8.35), (57.8, 8.35), (59.15, 9.7), (60.23, 9.7),
           (60.83, 9.1), (60.83, 8.98), (62.315, 7.495), (62.7, 7.495))
    D.line(SCL, T, (62.7, 7.495), (67.565, 7.495), (67.86, 7.79), (67.86, 17.65), (67.56, 17.95), (65.55, 17.95), (65.35, 18.15), (65.35, 22.8),
           (65.05, 23.1), (63.405, 23.1), w=WIDE)
    X.pullups(D)


def ja7(D):
    n = 'JA7'
    D.drop(n)
    D.line(n, T, (50.9, 9.4), (51.16, 9.66), (51.3, 9.66)); D.via(n, 'stop', 51.3, 9.66)
    D.line(n, L3, (51.3, 9.66), (51.3, 10.475), (51.875, 11.05), (52.1, 11.05), (53.625, 12.575), (53.975, 12.575), (54.475, 13.075), (54.725, 13.075),
           (54.95, 12.85), (54.95, 12.35), (55.125, 12.175), (56.725, 12.175), (56.95, 12.4), (56.95, 12.875)); D.via(n, 'bur', 56.95, 12.875)
    D.line(n, L4, (56.95, 12.875), (57.225, 13.15), (57.55, 13.15), (58.125, 12.575), (58.125, 11.45), (58.025, 11.35)); D.via(n, 'sbot', 58.025, 11.35)
    D.line(n, B, (58.025, 11.35), (58.35, 11.025), (59.045, 11.025), (59.35, 11.33))


def ja4(D):
    n = 'JA4'                     # U1-C17 .. (49.95, 14.75) stays
    D.drop(n, (49.9, 9.0, 63.0, 14.745)); D.cut(n, L4, (49.95, 14.75), (50.05, 14.65))
    D.line(n, L4, (49.95, 14.75), (49.95, 12.6), (49.55, 12.2), (49.55, 11.8), (49.875, 11.475), (49.875, 11.25), (50.3, 10.825), (50.7, 10.825),
           (51.25, 10.275)); D.via(n, 'sbot', 51.25, 10.275)
    D.line(n, B, (51.25, 10.275), (51.7, 9.825), (52.15, 9.825), (52.6, 9.375), (53.975, 9.375), (54.15, 9.55))
    n = 'PMOD-4'
    D.nt = [t for t in D.nt if t['net'] != n]; D.drop(n)
    D.line(n, B, (54.75, 9.55), (56.3, 9.55), (56.8, 10.05), (57.9, 10.05), (58.175, 10.325), (58.65, 10.325)); D.via(n, 'sbot', 58.65, 10.325)
    D.line(n, L4, (58.65, 10.325), (58.65, 9.125), (57.3, 7.775), (57.3, 6.35), (57.775, 5.875), (61.275, 5.875), (63.86, 8.46), (63.86, 8.89))


def power(D):
    D.line('VCC3V3', T, (61.35, 21.1), (63.405, 21.1), w=.25); D.line('VCC3V3', T, (62.2, 21.5), (62.2, 21.1), w=.2)
    D.line('VCC3V3', T, (61.8, 21.1), (61.8, 21.5), w=.2); D.via('VCC3V3', 'thru', 61.8, 21.5)
    D.line('VCC3V3', T, (61.9, 23.8), (61.9, 24.3), w=.2); D.via('VCC3V3', 'thru', 61.9, 24.3)
    D.line('GND', T, (61.35, 20.5), (61.55, 20.3), (63.0, 20.3), (63.2, 20.1), (64.65, 20.1), w=.2); D.via('GND', 'thru', 64.65, 20.1)
    for y in (18.8, 24.4):
        D.line('GND', T, (66.05, y), (67.28, y), w=.3); D.via('GND', 'thru', 66.05, y)


def led2(D):
    n = 'LED2'
    D.line(n, T, (50.4, 10.9), (50.15, 11.15), (48.775, 11.15)); D.via(n, 'stop', 48.775, 11.15)
    D.line(n, L3, (48.775, 11.15), (48.7, 11.075), (44.275, 11.075), (43.425, 11.925)); D.via(n, 'thru', 43.425, 11.925)
    D.line(n, B, (43.425, 11.925), (42.675, 12.675), (42.675, 13.125), (42.3, 13.5)); D.via(n, 'sbot', 42.3, 13.5)
    D.line(n, L4, (42.3, 13.5), (42.075, 13.725), (42.075, 14.675)); D.via(n, 'bur', 42.075, 14.675)
    D.line(n, L3, (42.075, 14.675), (42.125, 14.675), (42.725, 15.275), (42.725, 15.525), (41.525, 16.725), (41.15, 16.725), (40.975, 16.55), (39.525, 16.55), (39.25, 16.825))
    D.via(n, 'stop', 39.25, 16.825)
    D.line(n, T, (39.25, 16.825), (37.95, 18.125), (37.375, 18.125), (36.35, 19.15), (36.35, 19.65), (36.6, 19.9), (36.6, 20.9), (35.85, 21.65),
           (35.025, 21.65)); D.via(n, 'thru', 35.025, 21.65)
    D.line(n, B, (35.025, 21.65), (34.025, 22.65), (31.1, 22.65), (30.7, 22.25), (30.7, 21.35), (30.2, 20.85))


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
    ja7(D); ja4(D); i2c(D); power(D); led2(D)
    return spec, D


if __name__ == '__main__':
    pre = 'addon_' if sys.argv[1:] == ['addon'] else ''
    SP, DD = make(bool(pre))
    json.dump(SP, open(HERE + '/%sspec.json' % pre, 'w', newline='\n'), indent=1)
    json.dump(DD.plan(), open(HERE + '/%splan.json' % pre, 'w', newline='\n'), indent=0)
