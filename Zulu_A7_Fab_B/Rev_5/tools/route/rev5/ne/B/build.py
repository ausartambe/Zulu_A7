"""B/build.py <out_dir> [--keep-r93] [--move-r26] -- approach B, best zero-cost pin map: SDA = M19, SCL = P19, LED2 = M18 (BTN stays on N19).
All by hand.  Both I2C nets run Top - L3 - Top side by side, 2 laser stacks each, no buried and no through via.
R94 moves beside G19 (its old branch sat in the exit lane), R93 beside U2 (saves 9 vias; not needed by the lanes: --keep-r93), R26 stays.
Nudged to open the lanes at 0.10 mm: BTN (ball-side stack and L3 run), CHAN-CLK (one L3 jog), LED0_R (one stack), CHAN22 (one through via)."""
import json
import os
import sys
sys.dont_write_bytecode = True
NE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, NE)
import pmod_ne as P  # noqa: E402
import x5_ne as X  # noqa: E402
from alib import B, Design, L3, L4, T  # noqa: E402
SDA, SCL = 'I2C-SDA', 'I2C-SCL'


def spec(cts=True, r26=False):
    parts = {k: v for k, v in P.PARTS.items() if k == 'R94' or (k == 'R93' and cts) or (k == 'R26' and r26)}
    return {'j1_d': -2.54, 'x5': 'NE_E_0.40', 'drop_nets': ['FT-PWREN#', 'UART_FT_DTR#'],
            'pin_map': {'M19': SDA, 'P19': SCL, 'M18': 'LED2'}, 'parts': parts, 'new_parts': X.parts()}


def nudge(D):
    # CHAN-CLK: same two vias, the jog taken east first
    D.cut('CHAN-CLK', L3, (51.95, 10.3), (52.5, 10.85)); D.cut('CHAN-CLK', L3, (52.5, 10.85), (53.1, 10.85))
    D.line('CHAN-CLK', L3, (51.95, 10.3), (52.55, 10.3), (53.1, 10.85))
    # BTN: stack 0.58 mm west, L3 run parallel to the I2C pair, buried via 0.1 mm south on its own L4 line
    D.drop('BTN', (50.8, 10.3, 54.61, 12.81)); D.cutvia('BTN', 54.6, 12.8) if any(v['net'] == 'BTN' and abs(v['x'] - 54.6) < .01 for v in D.vi) else None
    D.line('BTN', T, (50.9, 10.4), (51.22, 10.72), (51.42, 10.72)); D.via('BTN', 'stop', 51.42, 10.72)
    D.line('BTN', L3, (51.42, 10.72), (51.53, 10.83), (52.1, 10.83), (52.75, 11.48), (52.75, 11.611), (53.374, 12.235), (54.135, 12.235), (54.6, 12.7))
    D.via('BTN', 'bur', 54.6, 12.7); D.line('BTN', L4, (54.6, 12.7), (54.6, 12.8))
    # LED0_R: stack from (56.6, 19.9) to (56.75, 19.5), its Top hop becomes a clean 45
    for a in (((56.6, 19.9), (57.1, 19.9)), ((57.1, 19.9), (57.4, 19.6)), ((57.4, 19.6), (57.7, 18.6))):
        D.cut('LED0_R', T, *a)
    D.cut('LED0_R', L4, (56.4, 19.9), (56.6, 19.9)); D.cutvia('LED0_R', 56.6, 19.9)
    D.line('LED0_R', L4, (56.4, 19.9), (56.75, 19.55), (56.75, 19.5)); D.via('LED0_R', 'stop', 56.75, 19.5); D.via('LED0_R', 'bur', 56.75, 19.5)
    D.line('LED0_R', T, (56.75, 19.5), (56.8, 19.5), (57.7, 18.6))
    # CHAN22: through via 0.28 mm north-east, so that one lane passes between it and R4-9
    D.cut('CHAN22', T, (57.4, 22.8), (58.7, 21.5)); D.cutvia('CHAN22', 58.7, 21.5); D.cut('CHAN22', B, (58.7, 21.5), (60.5, 19.7))
    D.line('CHAN22', T, (57.4, 22.8), (58.5, 21.7), (58.9, 21.7)); D.via('CHAN22', 'thru', 58.9, 21.7)
    D.line('CHAN22', B, (58.9, 21.7), (60.5, 20.1), (60.5, 19.7))


def i2c(D):
    # SCL from P19 (east lane)
    D.line(SCL, T, (50.9, 9.8999), (51.2001, 9.8999), (51.24, 9.86)); D.via(SCL, 'stop', 51.24, 9.86)
    D.line(SCL, L3, (51.24, 9.86), (51.24, 10.06), (51.79, 10.61), (52.13, 10.61), (52.95, 11.43), (52.95, 11.56), (53.445, 12.055),
           (54.405, 12.055), (55.57, 13.22), (55.57, 14.83), (55.09, 15.31), (55.09, 17.0), (55.297, 17.207), (55.297, 19.123), (55.26, 19.16))
    D.via(SCL, 'stop', 55.26, 19.16)
    D.line(SCL, T, (55.26, 19.16), (55.67, 19.16), (57.855, 21.345), (59.0, 21.345), (60.755, 23.1), (63.405, 23.1)); D.line(SCL, T, (61.9, 23.2), (61.9, 23.1))
    # SDA from M19 (west lane)
    D.line(SDA, T, (50.9, 10.8999), (51.0501, 11.05), (51.908, 11.05), (52.0, 11.142)); D.via(SDA, 'stop', 52.0, 11.142)
    D.line(SDA, L3, (52.0, 11.142), (52.03, 11.142), (53.308, 12.42), (53.895, 12.42), (55.385, 13.91), (55.385, 14.715), (54.9, 15.2),
           (54.9, 17.085), (55.115, 17.3), (55.115, 18.535), (54.98, 18.67), (54.98, 18.87))
    D.via(SDA, 'stop', 54.98, 18.87)
    D.line(SDA, T, (54.98, 18.87), (55.64, 18.87), (56.57, 19.8), (58.95, 19.8), (59.075, 19.925), (59.075, 20.775), (60.4, 22.1), (63.405, 22.1))


def power(D):
    # as x5_ne.power, but the signal GND via sits at (62.72, 19.6), clear of JA1's old L4 lane x 62.4 (R26 stays where it is)
    D.line('VCC3V3', T, (61.35, 21.1), (63.405, 21.1), w=.25); D.line('VCC3V3', T, (62.2, 21.5), (62.2, 21.1), w=.2)
    D.line('VCC3V3', T, (61.8, 21.1), (61.8, 21.5), w=.2); D.via('VCC3V3', 'thru', 61.8, 21.5)
    D.line('VCC3V3', T, (61.9, 23.8), (61.9, 24.3), w=.2); D.via('VCC3V3', 'thru', 61.9, 24.3)
    D.line('GND', T, (61.35, 20.5), (61.55, 20.3), (63.0, 20.3), (63.2, 20.1), (63.405, 20.1), w=.2)
    D.line('GND', T, (62.72, 20.3), (62.72, 19.6), w=.2); D.via('GND', 'thru', 62.72, 19.6)
    for y in (18.8, 24.4):
        D.line('GND', T, (66.05, y), (67.28, y), w=.3); D.via('GND', 'thru', 66.05, y)


def led2(D):
    # from M18 west and north to R84: 9 via objects (19 before), 30 mm
    n = 'LED2'
    D.line(n, T, (50.4001, 10.8999), (50.15, 11.15), (49.15, 11.15), (49.075, 11.075)); D.via(n, 'stop', 49.075, 11.075)
    D.line(n, L3, (49.075, 11.075), (44.275, 11.075), (43.425, 11.925)); D.via(n, 'thru', 43.425, 11.925)
    D.line(n, B, (43.425, 11.925), (42.9, 12.45), (42.9, 12.85)); D.via(n, 'sbot', 42.9, 12.85)
    D.line(n, L4, (42.9, 12.85), (42.075, 13.675), (42.075, 14.675)); D.via(n, 'bur', 42.075, 14.675)
    D.line(n, L3, (42.075, 14.675), (42.125, 14.675), (42.725, 15.275), (42.725, 15.525), (41.525, 16.725), (41.15, 16.725), (40.975, 16.55), (39.525, 16.55), (39.425, 16.65))
    D.via(n, 'stop', 39.425, 16.65)
    D.line(n, T, (39.425, 16.65), (37.95, 18.125), (37.375, 18.125), (36.35, 19.15), (36.35, 19.65), (36.6, 19.9), (36.6, 20.9), (35.85, 21.65), (35.025, 21.65))
    D.via(n, 'thru', 35.025, 21.65)
    D.line(n, B, (35.025, 21.65), (34.025, 22.65), (31.1, 22.65), (30.7, 22.25), (30.7, 21.3499), (30.2, 20.8499))


def make(cts=True, r26=False):
    D = Design(spec(cts, r26))
    P.pmod(D, r26=r26)
    if cts:
        P.cts(D)
    P.rxd(D)
    for n in ('FT-PWREN#', 'UART_FT_DTR#', 'LED2'):
        D.drop(n)
    nudge(D); i2c(D); power(D); led2(D)
    return D


if __name__ == '__main__':
    o = sys.argv[1]
    a = dict(cts='--keep-r93' not in sys.argv, r26='--move-r26' in sys.argv)
    D = make(**a)
    json.dump(spec(**a), open(o + '/spec.json', 'w', newline='\n'), indent=1)
    json.dump(D.plan(), open(o + '/plan.json', 'w', newline='\n'), indent=0)
