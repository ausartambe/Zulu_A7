"""Asar LED port (2026-11-27): the router model with LD5/R135 (DONE LED) and LD6/R136 (UART LED) added on the Top,
U2-54/55 netted FT-RXTX-LED.  python tools/route/led_port/add_parts.py <model_in.json> <model_out.json>

Placement (sites.py + pair search, 0 rips): LD5 in LD3/LD4's column (centre x 5.53), LD6 2.75 mm west in the same row,
both at y 6.76 (0.22 mm copper / 0.12 mask web to X1-MP2), rotation 0 (anode west, cathode east, like LD3/LD4); each
0201 at rotation 90 under its anode (pad 1 south at y 5.21, pad 2 north at y 5.81).
"""
import json
import sys

PARTS = {  # ref: [(pad, net, x, y, w, h)]
    'LD5': [('A', 'NetLD5_A', 4.73, 6.76, 0.9, 0.9), ('K', 'GND', 6.33, 6.76, 0.9, 0.9)],
    'R135': [('1', 'DONE', 4.73, 5.21, 0.3, 0.3), ('2', 'NetLD5_A', 4.73, 5.81, 0.3, 0.3)],
    'LD6': [('A', 'NetLD6_A', 1.98, 6.76, 0.9, 0.9), ('K', 'FT-RXTX-LED', 3.58, 6.76, 0.9, 0.9)],
    'R136': [('1', 'VCC3V3', 1.98, 5.21, 0.3, 0.3), ('2', 'NetLD6_A', 1.98, 5.81, 0.3, 0.3)],
}
ROT = {'LD5': 0, 'LD6': 0, 'R135': 90, 'R136': 90}
PATTERN = {'LD5': 'LED0603', 'LD6': 'LED0603', 'R135': 'R0201', 'R136': 'R0201'}


def main():
    M = json.load(open(sys.argv[1]))
    assert not any(p['ref'] in PARTS for p in M['pads']), 'parts already in the model'
    n = 0
    for p in M['pads']:
        if p['ref'] == 'U2' and p['pad'] in ('54', '55'):
            assert p['net'] == '', p
            p['net'] = 'FT-RXTX-LED'
            n += 1
    assert n == 2
    for ref, ps in PARTS.items():
        for pad, net, x, y, w, h in ps:
            M['pads'].append(dict(ref=ref, pad=pad, net=net, x=x, y=y, shape='rect', w=w, h=h, layers=['Top Layer'],
                                  drill=0.0, plated=False))
    json.dump(M, open(sys.argv[2], 'w'))


if __name__ == '__main__':
    main()
