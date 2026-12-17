"""build.py <out_plan.json> -- approach D: as A, but the BUTTON STAYS on N19.  SDA = P19, SCL = M19, LED2 -> M18.
J1 (pmod.py), X5, SDA, power and the east half of SCL are plan A's copper; new are SCL's west half, BTN's L3 nudge and LED2."""
import json
import os
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'A'))
from alib import Design, T, L3, L4, B  # noqa: E402
from pmod import pmod  # noqa: E402
import build as A  # noqa: E402  (this file is run as __main__, so 'build' is A/build.py)
SPEC = json.loads(json.dumps(A.SPEC))
SPEC['pin_map'] = {'P19': 'I2C-SDA', 'M19': 'I2C-SCL', 'M18': 'LED2'}
SPEC['new_parts'].append({'ref': 'C169', 'pattern': 'C0201', 'x': 61.35, 'y': 2.3, 'rot': 90, 'layer': 'TOP', 'nets': {'1': 'GND', '2': 'VCC3V3'}})


def power(D):
    # as A, plus 100 nF C169 at X5-2 and the GND via moved south so that X5's pin-1 dot (62.105, 2.45) prints on clear mask
    D.line('VCC3V3', T, (62.25, 8.89), (63.86, 8.89), w=.2)
    D.line('VCC3V3', T, (62.2, 4.45), (62.2, 2.9), w=.2); D.line('VCC3V3', T, (62.2, 3.3), (63.405, 3.3), w=.3); D.via('VCC3V3', 'thru', 62.2, 2.9)
    D.line('VCC3V3', T, (62.2, 2.9), (61.65, 2.9), (61.35, 2.6), w=.2)
    D.line('GND', T, (63.405, 2.3), (63.1, 2.3), (62.4, 1.6), (61.75, 1.6), (61.35, 2.0), w=.2); D.via('GND', 'thru', 62.2, 1.6)
    for y in (1.0, 6.6):
        D.line('GND', T, (66.05, y), (67.28, y), w=.3); D.via('GND', 'thru', 66.05, y)


def west(D):
    # CHAN-CLK: same ends, jog taken east first (as in A)
    for a in (((51.95, 10.3), (52.5, 10.85)), ((52.5, 10.85), (53.1, 10.85))):
        D.cut('CHAN-CLK', L3, *a)
    D.line('CHAN-CLK', L3, (51.95, 10.3), (52.55, 10.3), (53.1, 10.85))
    # SDA from P19 (as in A)
    D.line('I2C-SDA', T, (50.9, 9.8999), (51.2001, 9.8999), (51.24, 9.86)); D.via('I2C-SDA', 'stop', 51.24, 9.86)
    D.line('I2C-SDA', L3, (51.24, 9.86), (51.24, 10.06), (51.79, 10.61), (52.12, 10.61), (52.95, 11.44), (52.95, 11.556), (53.449, 12.055),
           (56.605, 12.055), (57.05, 12.5), (57.05, 12.575)); D.via('I2C-SDA', 'bur', 57.05, 12.575)
    # BTN from N19: the middle lane (A's SCL), then onto its own old via at (54.6, 12.8)
    for a in (((50.9, 10.4), (51.65, 10.4)), ((51.65, 10.4), (52.0, 10.75))):
        D.cut('BTN', T, *a)
    for a in (((52.0, 10.75), (52.15, 10.75)), ((52.15, 10.75), (53.45, 12.05)), ((53.45, 12.05), (53.85, 12.05)), ((53.85, 12.05), (54.6, 12.8))):
        D.cut('BTN', L3, *a)
    D.cutvia('BTN', 52.0, 10.75)
    D.line('BTN', T, (50.9, 10.4), (51.22, 10.72), (51.42, 10.72)); D.via('BTN', 'stop', 51.42, 10.72)
    D.line('BTN', L3, (51.42, 10.72), (51.53, 10.83), (52.09, 10.83), (52.75, 11.49), (52.75, 11.6015), (53.3835, 12.235), (54.035, 12.235), (54.6, 12.8))
    # SCL from M19: LED2's old lane (nudged as in A), round BTN's via, then A's stack at (55.7, 13.3)
    D.line('I2C-SCL', T, (50.9, 10.8999), (51.0501, 11.05), (51.9, 11.05), (52.0, 11.15)); D.via('I2C-SCL', 'stop', 52.0, 11.15)
    D.line('I2C-SCL', L3, (52.0, 11.15), (52.6, 11.75), (52.653, 11.75), (53.323, 12.42), (53.82, 12.42), (54.7, 13.3), (55.7, 13.3))
    D.via('I2C-SCL', 'stop', 55.7, 13.3)


def make(log=print):
    D = Design(SPEC)
    pmod(D)
    for n in ('FT-PWREN#', 'UART_FT_DTR#', 'LED2'):
        D.drop(n)
    west(D); A.i2c_east(D); power(D)
    log('SCL east', D.search('I2C-SCL', [('pt', T, 55.7, 13.3)], [('pad', 'R138', '1')], (55, 8, 62.4, 15)) or D.why)
    pad = [p['pad'] for p in D.M['pads'] if p['ref'] == 'R84' and p['net'] == 'LED2']
    log('LED2', pad, D.search('LED2', [('pad', 'U1', 'M18')], [('pad', 'R84', pad[0])], (27, 4, 56, 24.8), pops=20000000) or D.why)
    return D


if __name__ == '__main__':
    D = make()
    json.dump(D.plan(), open(sys.argv[1], 'w', newline='\n'), indent=0)
    json.dump(SPEC, open(sys.argv[1].replace('plan', 'spec'), 'w', newline='\n'), indent=1)
