"""Write the SYNTHETIC plan of this folder (design.json + plan.json). It tests the script emitters only. It is NOT a routed
board: the harness is expected to report opens and clearance failures on it.

    python -B make_testplan.py          then: python -B ../../harness.py .   (writes the models and gates.txt here)

Moves: C3 a quarter turn, C12 and C146 shifted, R80 0.10 mm south (default xf 51.00, yc 11.43).
Removed: every Bottom track and Bottom via land of model_base.json that lies within 0.09 of a Molex no-copper area, or that
  would sit on another net's new X3 pad. All are real objects of the base board.
Added: the in-pad lasers of the moved parts at their new places (one is a 0.30 VCC3V3 laser on L5-Bottom), a GND through
  via, a buried L3-L4 via, a Top-L2 laser, and short tracks on all six copper layers, two of them at 45 degrees.
"""
import json
import math
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(HERE), os.path.dirname(os.path.dirname(HERE))]
import pattern as P  # noqa: E402
from emit_keepout import gap_seg  # noqa: E402

XF, YC = 51.0, 11.43
MOVES = {'C3': {'pads': {'1': [35.20, 12.10], '2': [33.90, 12.10]}, 'turn': True, 'why': 'test: quarter turn'},
         'C12': {'pads': {'1': [34.83, 6.23], '2': [36.13, 6.23]}, 'turn': False, 'why': 'test: shift'},
         'C146': {'pads': {'1': [34.1001, 19.4], '2': [35.7999, 19.4]}, 'turn': False, 'why': 'test: shift'},
         'R80': {'pads': {'1': [40.85, 3.05], '2': [40.85, 4.35]}, 'turn': False, 'why': 'test: 0.10 south'}}


def main():
    M = json.load(open(os.path.join(HERE, '..', '..', 'model_base.json')))
    B = P.board(XF, YC)

    def in_way(o, net):
        if any(gap_seg(o, a)[0] < 0.09 for a in B['ko']):
            return True
        return any(gap_seg(o, b)[0] < 0.08 and P.NETS[n] != net for n, b in B['pads'].items())
    rem = [t for t in M['tracks'] if t['layer'] == 'Bottom Layer' and in_way(t, t['net'])]
    remv = [v for v in M['vias'] if v['span'][-1] == 'Bottom Layer' and
            in_way({'x1': v['x'], 'y1': v['y'], 'x2': v['x'], 'y2': v['y'], 'w': v['size']}, v['net'])]
    old = {(p['ref'], p['pad']): (p['x'], p['y']) for p in M['pads']}
    vias = []
    for ref, mv in MOVES.items():                                        # in-pad lasers travel with their pads
        for pn, to in mv['pads'].items():
            fr = old[(ref, pn)]
            for v in M['vias']:
                if v['span'][-1] == 'Bottom Layer' and v['span'][0] != 'Top Layer' and math.hypot(v['x'] - fr[0], v['y'] - fr[1]) < 0.45:
                    if v not in remv:
                        remv.append(v)
                    vias.append({'net': v['net'], 'x': to[0], 'y': to[1], 'size': v['size'], 'hole': v['hole'],
                                 'from': v['span'][0], 'to': v['span'][-1]})
    vias += [{'net': 'GND', 'x': 45.10, 'y': 4.10, 'size': 0.35, 'hole': 0.20, 'from': 'Top Layer', 'to': 'Bottom Layer'},
             {'net': 'A10', 'x': 38.075, 'y': 15.425, 'size': 0.27, 'hole': 0.15, 'from': 'L3-SIG', 'to': 'L4-SIG'},
             {'net': 'SD-CLK', 'x': 46.00, 'y': 10.00, 'size': 0.30, 'hole': 0.15, 'from': 'Top Layer', 'to': 'L2-GND'}]
    tr = [('GND', 'Top Layer', 45.10, 4.10, 45.40, 4.40), ('GND', 'L2-GND', 45.10, 4.10, 45.40, 4.10),
          ('SD-CLK', 'L3-SIG', 46.00, 10.00, 46.50, 10.50), ('A10', 'L4-SIG', 38.075, 15.425, 38.375, 15.425),
          ('VCC3V3', 'L5-VCC3V3', 40.85, 3.05, 41.15, 3.05), ('GND', 'Bottom Layer', 45.10, 4.10, 45.10, 4.30)]
    tracks = [{'net': n, 'layer': l, 'w': 0.0762, 'x1': a, 'y1': b, 'x2': c, 'y2': d} for n, l, a, b, c, d in tr]
    for name, o in (('design.json', {'xf': XF, 'yc': YC, 'note': 'SYNTHETIC: script emitter test, not a routed plan', 'moves': MOVES}),
                    ('plan.json', {'remove': rem, 'remove_vias': remv, 'tracks': tracks, 'vias': vias})):
        with open(os.path.join(HERE, name), 'w', newline='\n') as f:
            json.dump(o, f, indent=1)
    print('testplan: -%d tracks -%d vias +%d tracks +%d vias' % (len(rem), len(remv), len(tracks), len(vias)))


if __name__ == '__main__':
    main()
