"""sensitive.py RESULT.json [--limit PCT] -- analog, feedback, clock and switch-node nets against the base board (model_base.json).

len    mm of track          sites  via positions
near   mm of the net's track with foreign switching copper (signals, clocks, switch nodes; not supplies or ground) closer than 0.20 mm edge to edge, same layer
over   mm of its L3 / L4 track with such copper right above / below it on the other signal layer (centre distance < 0.15 mm, runs within 20 degrees)
A row is marked * when near + over grew by more than 1.0 mm, or the length by more than 0.3 mm on a feedback / switch-node net.

Asar Feather Rev 4 port (2026-12-23) of Fab B Rev 7 sensitive.py.  Net lists (every name is asserted to exist in model_base.json):
  SW  the LTC3556 switch nodes PWR_SW (PowerPath, L8), PWR_SW1 (Buck1, L9), PWR_SW2 (Buck2, L2), PWR_SWAB3 / PWR_SWCD3 (buck-boost,
      L1), plus NetL3_1: on Asar the U7 SC189A VCC1V0 buck switch node (U7-5 -> L3-1), so it is an aggressor here, not a quiet net
  FB  PWR_FB1/2/3, PWR_FB3_FF, PWR_VC3, PWR_VC3_RC (buck-boost compensation), PWR_PROG, PWR_CLPROG (charger current programming)
  AN  XADC inputs ANALOG-IO0/1, NODE_P0/1, AIN15_P/N, AIN16_P/N, plus FT-REF (FT2232H REF pin, 12k to GND sets its USB PHY bias)
      and AREF (header reference pin X2-3)
  CK  SDRAM-CLK, SD-CLK, the 12 MHz clocks CLK-12M-FT / -FPGA / -SHARED, FPGA-CCLK, plus CHAN-CLK (the CLOCKS class of the PcbDoc)
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
SW = ('PWR_SW', 'PWR_SW1', 'PWR_SW2', 'PWR_SWAB3', 'PWR_SWCD3', 'NetL3_1')
FB = ('PWR_FB1', 'PWR_FB2', 'PWR_FB3', 'PWR_FB3_FF', 'PWR_VC3', 'PWR_VC3_RC', 'PWR_PROG', 'PWR_CLPROG')
AN = ('ANALOG-IO0', 'ANALOG-IO1', 'NODE_P0', 'NODE_P1', 'AIN15_P', 'AIN15_N', 'AIN16_P', 'AIN16_N', 'FT-REF', 'AREF')
CK = ('SDRAM-CLK', 'SD-CLK', 'CLK-12M-FT', 'CLK-12M-FPGA', 'CLK-12M-SHARED', 'FPGA-CCLK', 'CHAN-CLK')
QUIET = {'GND', 'GNDADC', 'VCC3V3', 'VU', 'USB5V0', 'VBATT', 'VCC1V0', 'VCC1V8', 'VCCADC', 'FT-VCORE', 'FT-VPHY', 'FT-VPLL'} | set(FB) | set(AN)
PARTNER = {'AIN15_P': 'AIN15_N', 'AIN15_N': 'AIN15_P', 'AIN16_P': 'AIN16_N', 'AIN16_N': 'AIN16_P'}


def dist(t, x, y):
    ax, ay, bx, by = t['x1'], t['y1'], t['x2'], t['y2']
    L = (bx - ax) ** 2 + (by - ay) ** 2
    u = 0 if L == 0 else max(0, min(1, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / L))
    return math.hypot(ax + u * (bx - ax) - x, ay + u * (by - ay) - y)


def measure(M, net):
    mine = [t for t in M['tracks'] if t['net'] == net]
    ag = [t for t in M['tracks'] if t['net'] != net and t['net'] not in QUIET and t['net'] != PARTNER.get(net)]
    length = near = over = 0.0
    who = {}
    for t in mine:
        L = math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1'])
        length += L
        if L < 1e-6:
            continue
        n = max(1, round(L / 0.05))
        d = L / n
        ux, uy = (t['x2'] - t['x1']) / L, (t['y2'] - t['y1']) / L
        box = (min(t['x1'], t['x2']) - 1.2, min(t['y1'], t['y2']) - 1.2, max(t['x1'], t['x2']) + 1.2, max(t['y1'], t['y2']) + 1.2)
        c = [q for q in ag if min(q['x1'], q['x2']) < box[2] and max(q['x1'], q['x2']) > box[0] and min(q['y1'], q['y2']) < box[3] and max(q['y1'], q['y2']) > box[1]]
        same = [q for q in c if q['layer'] == t['layer']]
        other = []
        if t['layer'] in ('L3-SIG', 'L4-SIG'):
            for q in c:
                l = math.hypot(q['x2'] - q['x1'], q['y2'] - q['y1'])
                if q['layer'] == ('L4-SIG' if t['layer'] == 'L3-SIG' else 'L3-SIG') and l > 0 and abs(((q['x2'] - q['x1']) * uy - (q['y2'] - q['y1']) * ux) / l) < 0.342:
                    other.append(q)
        for i in range(n):
            x, y = t['x1'] + ux * d * (i + .5), t['y1'] + uy * d * (i + .5)
            h = [q['net'] for q in same if dist(q, x, y) - q['w'] / 2 - t['w'] / 2 < 0.20]
            if h:
                near += d
                who[h[0]] = who.get(h[0], 0) + d
            h = [q['net'] for q in other if dist(q, x, y) < 0.15]
            if h:
                over += d
                who[h[0]] = who.get(h[0], 0) + d
    return length, near, over, len({(round(v['x'], 2), round(v['y'], 2)) for v in M['vias'] if v['net'] == net}), who


if __name__ == '__main__':
    B = json.load(open(os.path.join(HERE, 'model_base.json')))
    N = json.load(open(sys.argv[1]))
    nets = {p['net'] for p in B['pads']}
    missing = [n for n in SW + FB + AN + CK if n not in nets]
    assert not missing, 'not nets of this board: %s' % missing
    bad = 0
    print('%-15s %15s %13s %13s %9s' % ('net', 'len', 'near', 'over', 'sites'))
    for net in SW + FB + AN + CK:
        b, n = measure(B, net), measure(N, net)
        f = (n[1] + n[2]) - (b[1] + b[2]) > 1.0 or (net in SW + FB and n[0] - b[0] > 0.3)
        bad += f
        top = sorted(n[4].items(), key=lambda q: -q[1])[:3]
        print('%-15s %6.2f -> %6.2f %5.1f -> %5.1f %5.1f -> %5.1f %3d -> %2d %s %s' % (net, b[0], n[0], b[1], n[1], b[2], n[2], b[3], n[3], '*' if f else ' ',
                                                                                    ', '.join('%s %.1f' % q for q in top)))
    print('marked', bad)
