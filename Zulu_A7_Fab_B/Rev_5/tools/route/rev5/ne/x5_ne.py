"""x5_ne.py -- shared, gate-proven surroundings of X5 at NE_E_0.40.  Import; do not edit.
  parts()           spec "new_parts": R137 (SDA) and R138 (SCL) 4.7K, C169 100 nF, all Top, west of X5
  pullups(D)        R137-2 -> X5-3 and R138-1 -> X5-4 on Top; a lane may end on X5-3 / R137-2, X5-4 / R138-1 (END)
  power(D)          C169, X5-1 / X5-2, the two tabs and the pull-ups' 3V3 ends (3 GND + 2 3V3 through vias)
I2C then only has to arrive at X5-3 (63.405, 22.1) and X5-4 (63.405, 23.1); R137-2 (62.2, 22.1) lies on SDA's line y 22.1 and
R138-1 (61.9, 23.2) on SCL's line y 23.1.
A lane that comes up through a via: SCL at (61.9, 22.65), SDA at (61.4, 22.1)."""
from alib import T


def parts():
    return [{'ref': 'R137', 'pattern': 'R0201', 'x': 62.2, 'y': 21.8, 'rot': 90, 'layer': 'TOP', 'nets': {'1': 'VCC3V3', '2': 'I2C-SDA'}},
            {'ref': 'R138', 'pattern': 'R0201', 'x': 61.9, 'y': 23.5, 'rot': 90, 'layer': 'TOP', 'nets': {'1': 'I2C-SCL', '2': 'VCC3V3'}},
            {'ref': 'C169', 'pattern': 'C0201', 'x': 61.35, 'y': 20.8, 'rot': 90, 'layer': 'TOP', 'nets': {'1': 'GND', '2': 'VCC3V3'}}]


def power(D):
    D.line('VCC3V3', T, (61.35, 21.1), (63.405, 21.1), w=.25); D.line('VCC3V3', T, (62.2, 21.5), (62.2, 21.1), w=.2)
    D.line('VCC3V3', T, (61.8, 21.1), (61.8, 21.5), w=.2); D.via('VCC3V3', 'thru', 61.8, 21.5)
    D.line('VCC3V3', T, (61.9, 23.8), (61.9, 24.3), w=.2); D.via('VCC3V3', 'thru', 61.9, 24.3)
    D.line('GND', T, (61.35, 20.5), (61.55, 20.3), (63.0, 20.3), (63.2, 20.1), (63.405, 20.1), w=.2)
    D.line('GND', T, (62.5, 20.3), (62.5, 19.6), w=.2); D.via('GND', 'thru', 62.5, 19.6)
    for y in (18.8, 24.4):
        D.line('GND', T, (66.05, y), (67.28, y), w=.3); D.via('GND', 'thru', 66.05, y)


END = {'I2C-SDA': [('pad', 'X5', '3'), ('pad', 'R137', '2')], 'I2C-SCL': [('pad', 'X5', '4'), ('pad', 'R138', '1')]}


def pullups(D):
    D.line('I2C-SDA', T, (62.2, 22.1), (63.405, 22.1))
    D.line('I2C-SCL', T, (61.9, 23.2), (62.0, 23.1), (63.405, 23.1))
