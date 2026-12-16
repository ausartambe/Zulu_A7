"""The accepted plan = judge/G3 (plan A + grafts from B and C, judge/graft.py) with one change: the ground via of shell
pad G2 moves from between the pads of C11 (Top) to (48.60, 16.30), clear of that capacitor's body.
    python -B final/make_final.py   then   python -B harness.py final"""
import json
import os
H = os.path.dirname(os.path.abspath(__file__))
J = lambda p: json.load(open(os.path.join(H, p)))
P, D = J('../judge/G3/plan.json'), J('../judge/G3/design.json')
v = [v for v in P['vias'] if v['net'] == 'GND' and (v['x'], v['y']) == (48.6, 17.1)]
t = [t for t in P['tracks'] if t['net'] == 'GND' and t['layer'] == 'Bottom Layer' and (t['x1'], t['y1']) == (48.6, 17.1)]
assert len(v) == 1 and len(t) == 1
v[0]['y'], t[0]['y1'] = 16.3, 16.3
D['note'] = 'final: judge graft G3 (A + C capacitor row + B C4-1, CHAN-CLK, X3-B, N$LD0B; R80 turned), G2 via clear of C11'
for n, o in (('plan.json', P), ('design.json', D)):
    with open(os.path.join(H, n), 'w', newline='\n') as f:
        json.dump(o, f, indent=1)
print('final: -%dt -%dv +%dt +%dv, moves %s' % (len(P['remove']), len(P['remove_vias']), len(P['tracks']), len(P['vias']), sorted(D['moves'])))
