"""build.py <out_plan.json> -- approach A: J1 one pitch north (pmod.py), X5 in the SE corner, SDA = P19, SCL = N19, BTN -> M18"""
import json
import sys
from alib import Design, T, L3, L4, B, L
from pmod import pmod, R26
SPEC = {'j1_d': 2.54, 'x5': 'SE_E_0.40', 'parts': {'R26': R26}, 'drop_nets': ['FT-PWREN#', 'UART_FT_DTR#'],
        'pin_map': {'P19': 'I2C-SDA', 'N19': 'I2C-SCL', 'M18': 'BTN'},
        'new_parts': [{'ref': 'R137', 'pattern': 'R0201', 'x': 62.2, 'y': 4.75, 'rot': 90, 'layer': 'TOP', 'nets': {'1': 'VCC3V3', '2': 'I2C-SDA'}},
                      {'ref': 'R138', 'pattern': 'R0201', 'x': 61.95, 'y': 8.89, 'rot': 0, 'layer': 'TOP', 'nets': {'1': 'I2C-SCL', '2': 'VCC3V3'}}]}


def i2c_west(D):
    # LED2: L3 dog-leg moved 0.09-0.17 mm NW, two wires now fit between it and the VCC1V0 trunk
    for a in (((52.0, 11.15), (52.7, 11.85)), ((52.7, 11.85), (53.0, 11.85)), ((53.0, 11.85), (53.4, 12.25)), ((53.4, 12.25), (53.65, 12.25)), ((53.65, 12.25), (54.9, 13.5))):
        D.cut('LED2', L3, *a)
    D.line('LED2', L3, (52.0, 11.15), (52.6, 11.75), (52.653, 11.75), (53.323, 12.42), (53.82, 12.42), (54.9, 13.5))
    # CHAN-CLK: same ends, jog taken east first
    for a in (((51.95, 10.3), (52.5, 10.85)), ((52.5, 10.85), (53.1, 10.85))):
        D.cut('CHAN-CLK', L3, *a)
    D.line('CHAN-CLK', L3, (51.95, 10.3), (52.55, 10.3), (53.1, 10.85))
    # SDA from P19
    D.line('I2C-SDA', T, (50.9, 9.8999), (51.2001, 9.8999), (51.24, 9.86)); D.via('I2C-SDA', 'stop', 51.24, 9.86)
    D.line('I2C-SDA', L3, (51.24, 9.86), (51.24, 10.06), (51.79, 10.61), (52.12, 10.61), (52.95, 11.44), (52.95, 11.556), (53.449, 12.055),
           (56.605, 12.055), (57.05, 12.5), (57.05, 12.575)); D.via('I2C-SDA', 'bur', 57.05, 12.575)
    # SCL from N19
    D.line('I2C-SCL', T, (50.9, 10.4), (51.22, 10.72), (51.42, 10.72)); D.via('I2C-SCL', 'stop', 51.42, 10.72)
    D.line('I2C-SCL', L3, (51.42, 10.72), (51.53, 10.83), (52.09, 10.83), (52.75, 11.49), (52.75, 11.6015), (53.3835, 12.235), (54.615, 12.235),
           (55.68, 13.3), (55.7, 13.3)); D.via('I2C-SCL', 'stop', 55.7, 13.3)


def i2c_east(D):
    D.line('I2C-SDA', L4, (57.05, 12.575), (57.05, 12.975), (57.225, 13.15), (57.55, 13.15), (58.125, 12.575), (58.125, 11.15), (58.075, 11.1),
           (58.075, 10.725), (58.325, 10.475)); D.via('I2C-SDA', 'thru', 58.325, 10.475)
    D.line('I2C-SDA', T, (58.325, 10.475), (59.45, 10.475), (62.2, 7.725), (62.2, 5.05), (62.95, 4.3), (63.405, 4.3))
    D.line('I2C-SCL', T, (61.65, 8.89), (63.405, 7.135), (63.405, 5.3))


def power(D):
    D.line('VCC3V3', T, (62.25, 8.89), (63.86, 8.89), w=.2)
    D.line('VCC3V3', T, (62.2, 4.45), (62.2, 2.9), w=.2); D.line('VCC3V3', T, (62.2, 3.3), (63.405, 3.3), w=.3); D.via('VCC3V3', 'thru', 62.2, 2.9)
    D.line('GND', T, (62.2, 2.3), (63.405, 2.3), w=.3); D.via('GND', 'thru', 62.2, 2.3)
    for y in (1.0, 6.6):
        D.line('GND', T, (66.05, y), (67.28, y), w=.3); D.via('GND', 'thru', 66.05, y)


def make(log=print):
    D = Design(SPEC)
    pmod(D)
    for n in ('FT-PWREN#', 'UART_FT_DTR#', 'BTN'):
        D.drop(n)
    i2c_west(D); i2c_east(D); power(D)
    log('SCL east', D.search('I2C-SCL', [('pt', T, 55.7, 13.3)], [('pad', 'R138', '1')], (55, 8, 62.4, 15)) or D.why)
    log('BTN', D.search('BTN', [('pad', 'U1', 'M18')], [('pad', 'R85', '2')], (34, 6, 56, 24), pops=12000000) or D.why)
    return D


if __name__ == '__main__':
    D = make()
    json.dump(D.plan(), open(sys.argv[1], 'w', newline='\n'), indent=0)
    json.dump(SPEC, open(sys.argv[1].replace('plan', 'spec'), 'w', newline='\n'), indent=1)
