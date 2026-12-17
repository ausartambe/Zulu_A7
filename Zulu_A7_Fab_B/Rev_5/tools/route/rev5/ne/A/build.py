"""build.py [out_dir [swap]] -- NE study, approach A: the applied pin map stays (SDA = P19, SCL = M19, LED2 = M18, BTN = N19).
J1 -2.54, R26 / R93 / R94 as in pmod_ne.py; X5 at NE_E_0.40.  All copper below is hand-drawn 0 / 45 / 90.
  SDA  takes JA7's old Top lane between the decoupling capacitors to the Pmod side, one through via, L4 north beside JA1, one through via.
  SCL  ball M19 -> L3 -> L4 -> Top through the gap of R4: no kept net in the way.
  JA7  leaves ball R19 on L3 and runs to R30 on the Bottom (same 5 via objects as before); JA2 slides 0.2 mm south for it, no via changed.
  JA1  its L4 run slides 0.25 mm west; its upper end was re-laid with R26 anyway.
Writes spec.json and plan.json (default: next to this file).  swap: the same two lanes with SDA = M19, SCL = P19, for comparison only."""
import json
import os
import sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from alib import Design, T, L3, L4, B  # noqa: E402
import pmod_ne as P  # noqa: E402
import x5_ne as X  # noqa: E402


def parts():
    n = json.loads(json.dumps(X.parts()))
    for p in n:
        if p['ref'] == 'R138':                           # in line with R137; pad 1 on SCL's straight line y 23.1
            p.update(x=62.2, y=23.4)
    return n


SPEC = {'j1_d': -2.54, 'x5': 'NE_E_0.40', 'drop_nets': ['FT-PWREN#', 'UART_FT_DTR#'], 'pin_map': {'P19': 'I2C-SDA', 'M19': 'I2C-SCL', 'M18': 'LED2'},
        'parts': P.PARTS, 'new_parts': parts()}


def power(D):
    D.line('VCC3V3', T, (61.35, 21.1), (63.405, 21.1), w=.25); D.line('VCC3V3', T, (62.2, 21.5), (62.2, 21.1), w=.2)
    D.line('VCC3V3', T, (61.8, 21.1), (61.8, 21.5), w=.2); D.via('VCC3V3', 'thru', 61.8, 21.5)
    D.line('VCC3V3', T, (62.2, 23.7), (62.2, 24.3), w=.2); D.via('VCC3V3', 'thru', 62.2, 24.3)
    D.line('GND', T, (61.35, 20.5), (61.55, 20.3), (62.2, 20.3), (63.0, 20.3), (63.2, 20.1), (63.405, 20.1), w=.2)
    D.via('GND', 'thru', 62.2, 20.3)
    for y in (18.8, 24.4):
        D.line('GND', T, (66.05, y), (67.28, y), w=.3); D.via('GND', 'thru', 66.05, y)


def ja(D):
    # JA7: Top lane given to SDA; new way L3 over the ball field's edge, under C143, then Bottom between JA2 and JA9 / JA10
    D.drop('JA7')
    D.line('JA7', T, (50.9, 9.4), (51.15, 9.65), (51.42, 9.65)); D.via('JA7', 'stop', 51.42, 9.65)
    D.line('JA7', L3, (51.42, 9.65), (51.72, 9.95), (53.1, 9.95)); D.via('JA7', 'bur', 53.1, 9.95)
    D.line('JA7', L4, (53.1, 9.95), (53.45, 9.6)); D.via('JA7', 'sbot', 53.45, 9.6)
    D.line('JA7', B, (53.45, 9.6), (54.19, 8.86), (54.6, 8.86), (54.85, 9.11), (54.85, 9.45), (55.4, 10.0), (57.8, 10.0), (58.8, 11.0), (59.0199, 11.0), (59.3499, 11.33))
    # JA2: same layer, 0.2 mm south
    D.cut('JA2', B, (52.8, 8.9), (58.2, 8.8)); D.cut('JA2', B, (58.2, 8.8), (58.75, 8.49))
    D.line('JA2', B, (52.8, 8.9), (53.03, 8.67), (58.5701, 8.67), (58.7501, 8.49))
    # JA1: L4 run x 61.75 -> 61.5, upper end to R26 (replaces pmod_ne.ja1)
    for a in (((61.35, 6.2), (61.75, 6.6)), ((61.75, 6.6), (61.75, 16.1)), ((61.75, 16.1), (62.4, 16.75))):
        D.cut('JA1', L4, *a)
    D.line('JA1', L4, (61.35, 6.2), (61.5, 6.35), (61.5, 15.9), (62.15, 16.55), (62.15, 18.8)); D.via('JA1', 'sbot', 62.15, 18.8)
    D.line('JA1', B, (62.15, 18.8), (62.92, 19.57), (63.86, 19.57))


def i2c(D, swap=False):
    n = 'I2C-SCL' if swap else 'I2C-SDA'                 # lane of ball P19
    D.line(n, T, (50.9, 9.8999), (50.97, 9.9699), (53.8001, 9.9699), (53.9, 9.87), (53.9, 8.45), (54.0, 8.35), (57.925, 8.35), (59.275, 9.7), (60.25, 9.7),
           (61.55, 8.4), (62.45, 8.4)); D.via(n, 'thru', 62.45, 8.4)
    y = 23.1 if swap else 22.1                           # X5-4 / X5-3
    D.line(n, L4, (62.45, 8.4), (61.95, 8.4), (61.8, 8.55), (61.8, 15.8), (62.55, 16.55), (62.55, y - .7), (61.85, y)); D.via(n, 'thru', 61.85, y)
    D.line(n, T, (61.85, y), (63.405, y))
    n, y = ('I2C-SDA', 22.1) if swap else ('I2C-SCL', 23.1)      # lane of ball M19
    D.line(n, T, (50.9, 10.8999), (51.0499, 10.75), (51.575, 10.75)); D.via(n, 'stop', 51.575, 10.75)
    D.line(n, L3, (51.575, 10.75), (51.875, 11.05), (52.1, 11.05), (53.625, 12.575), (53.975, 12.575), (55.15, 13.75), (55.2, 13.75), (55.375, 13.925),
           (55.375, 14.225), (55.125, 14.475), (55.125, 17.375), (55.35, 17.6)); D.via(n, 'bur', 55.35, 17.6)
    D.line(n, L4, (55.35, 17.6), (55.35, 18.5), (55.9, 19.05)); D.via(n, 'thru', 55.9, 19.05)
    D.line(n, T, (55.9, 19.05), (56.3, 19.45), (56.3, 20.025), (56.475, 20.2), (57.2, 20.2), (57.6, 19.8), (58.95, 19.8), (59.1, 19.95), (59.1, 20.8), (y + 38.3, y), (63.405, y))


def led2(D):
    n = 'LED2'                                           # ball M18 -> R84: 9 via objects, 19 before
    D.line(n, T, (50.4, 10.8999), (50.15, 11.1499), (48.7751, 11.1499)); D.via(n, 'stop', 48.775, 11.15)
    D.line(n, L3, (48.775, 11.15), (48.7, 11.075), (44.275, 11.075), (43.425, 11.925)); D.via(n, 'thru', 43.425, 11.925)
    D.line(n, B, (43.425, 11.925), (42.95, 12.4), (42.95, 12.85), (42.3, 13.5)); D.via(n, 'sbot', 42.3, 13.5)
    D.line(n, L4, (42.3, 13.5), (42.075, 13.725), (42.075, 14.675)); D.via(n, 'bur', 42.075, 14.675)
    D.line(n, L3, (42.075, 14.675), (42.125, 14.675), (42.725, 15.275), (42.725, 15.525), (41.525, 16.725), (41.15, 16.725), (40.975, 16.55), (39.525, 16.55), (39.25, 16.825))
    D.via(n, 'stop', 39.25, 16.825)
    D.line(n, T, (39.25, 16.825), (38.25, 17.825), (36.425, 17.825), (35.025, 19.225), (35.025, 21.65)); D.via(n, 'thru', 35.025, 21.65)
    D.line(n, B, (35.025, 21.65), (34.025, 22.65), (31.1, 22.65), (30.7, 22.25), (30.7, 21.35), (30.2, 20.85))


def make(swap=False):
    if swap:
        SPEC['pin_map'].update(M19='I2C-SDA', P19='I2C-SCL')
    D = Design(SPEC)
    ja1, P.ja1 = P.ja1, lambda D: None
    P.pmod(D); P.cts(D); P.rxd(D)
    P.ja1 = ja1
    for n in ('FT-PWREN#', 'UART_FT_DTR#', 'LED2'):
        D.drop(n)
    power(D); ja(D); i2c(D, swap); led2(D)
    return D


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else HERE
    D = make(swap=len(sys.argv) > 2)
    json.dump(SPEC, open(out + '/spec.json', 'w', newline='\n'), indent=1)
    json.dump(D.plan(), open(out + '/plan.json', 'w', newline='\n'), indent=0)
