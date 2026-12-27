"""Re-placement trial summary from runs/failmap.json (run failmap.py first).

Opens split by net class, so variants with different start sets compare on what they share:
the deleted/moved caps carry only power nets, so UB, MV and the baseline share one signal set (166 connections);
the U3 rotations (r90/r270) re-route 28 more signal connections (194). VCC1V0 fails 100% 'nopath' in every A4 run
(the router joins every island to one seed island, U7:4, which is trapped), so power is shown with and without it.

    python -B trial_table.py
"""
import json
import os
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
PWR = {'VCC1V0', 'VCC1V8', 'VU', 'VCCADC', 'FT-VCORE', 'FT-VPLL', 'USB5V0', 'VBATT', 'VCC3V3', 'GNDADC', 'GND', 'FT-VPHY'}
ORDER = ['CTRL6_3mil_norip', 'A4_3mil_norip', 'CTRL6_R_UB_3mil_norip', 'A4_R_UB_3mil_norip',
         'CTRL6_R_MV_3mil_norip', 'A4_R_MV_3mil_norip', 'A4_R_UB_r90_3mil_norip', 'A4_R_UB_r270_3mil_norip']
F = json.load(open(os.path.join(HERE, 'runs', 'failmap.json')))
print('%-26s %5s %7s %6s %7s  regions' % ('run', 'opens', 'signal', 'power', 'VCC1V0'))
for r in ORDER:
    if r not in F:
        continue
    n = Counter(l[0] for l in F[r]['lines'])
    sig = sum(v for k, v in n.items() if k not in PWR)
    v10 = n.get('VCC1V0', 0)
    pw = sum(v for k, v in n.items() if k in PWR) - v10
    reg = '  '.join('%s %d' % (k.split(' (')[0], v) for k, v in sorted(F[r]['by_region'].items()))
    print('%-26s %5d %7d %6d %7d  %s' % (r, F[r]['opens'], sig, pw, v10, reg))
