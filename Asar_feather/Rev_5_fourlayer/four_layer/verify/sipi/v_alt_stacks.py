"""Does any other 4-layer construction give three plane-referenced signal layers? (own solver v_fd.py)

Stack (z up from L2 plane surface): L2 GND | core c (Dk 4.6) | L3 SIG | 1080 0.071 | Bottom | mask.
Sweep the core: 0.075 (any-layer / ELIC, every dielectric lasered), 0.10, 0.20 (thin core + mechanical core via),
0.40, 0.60, 1.00 (S12). Board thickness = c + 2*0.071 + 2*0.035 + 2*0.018 (+ mask).
Top/SIG/GND/Bottom in a 1+2+1 is the mirror image of C4 (Top and L2 0.071 apart, GND across the core), so the same
table applies to Top in that stack, with U1's ball-escape layer and the USB pair as the unreferenced pair.
"""
import sys, os, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import v_fd
TIN, TOUT, PP, W = 0.018, 0.035, 0.071, 0.0762


def geo(core):
    zL3 = core; zB = core + TIN + PP
    d = [(-50, 50, 0, core, 4.6 if core > 0.09 else 4.1), (-50, 50, core, zB, 4.1), (-50, 50, zB, zB + TOUT + 0.020, 3.8)]
    return d, zL3, zB

rows = []
for core in (0.075, 0.10, 0.20, 0.40, 0.60, 1.00):
    d, zL3, zB = geo(core)
    L3 = {'x0': -W / 2, 'x1': W / 2, 'z0': zL3, 'z1': zL3 + TIN}
    zl3 = v_fd.line(d, [L3], X=8.0, H=zB + 6)['Z0']
    zb = v_fd.line(d, [{'x0': -W / 2, 'x1': W / 2, 'z0': zB, 'z1': zB + TOUT}], X=8.0, H=zB + 6)['Z0']
    br = v_fd.line(d, [L3, {'x0': -W / 2, 'x1': W / 2, 'z0': zB, 'z1': zB + TOUT}], X=8.0, H=zB + 6)
    pr = v_fd.line(d, [{'x0': -W - 0.045, 'x1': -0.045, 'z0': zL3, 'z1': zL3 + TIN}, {'x0': 0.045, 'x1': W + 0.045, 'z0': zL3, 'z1': zL3 + TIN}], X=8.0, H=zB + 6)
    t = core + 2 * PP + 2 * TOUT + 2 * TIN
    r = {'core': core, 'board_mm': round(t, 3), 'board_with_mask': round(t + 0.04, 3), 'Z_L3_nothing_above': round(zl3, 1),
         'Z_Bottom_nothing_below': round(zb, 1), 'broadside_Kb_g': round(float(br['Kb_g']), 3), 'L3_pair_0.09_Kb': round(float(pr['Kb']), 3)}
    rows.append(r); print(r)
json.dump(rows, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'v_alt_stacks.json'), 'w'), indent=1)
print('Reference: Top over L2 at 0.071 with mask: Z 54.5, pair Kb at 0.09 gap 0.109 (sipi) ')
