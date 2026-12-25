"""ck_v1.py -- VCC1V0 (FPGA VCCINT + VCCBRAM) DC resistance on all six layers, regions included (the new Bottom V1_MID area), before
the pass and on the saved board.  Source = U7-4 (SC189A VOUT/FB: the regulator holds 1.0 V here, no remote sense) and L3-2; sink = the
eight U1 VCC1V0 balls tied together (the die).  Also: the current share of each layer change (vias) and where the voltage drops.

    python -B ck_v1.py          prints, and writes <scratch>/ck_v1.json
"""
import sys

import numpy as np

sys.dont_write_bytecode = True
import ck_common as K  # noqa: E402
from ck_mesh import Mesh  # noqa: E402

out = {}
for tag, mp, pp in (('before', K.BEFORE_MODEL, K.BEFORE_PCB), ('saved', K.SAVED_MODEL, K.SAVED_PCB)):
    M, R = K.load_model(mp), K.load_regions(pp)
    m = Mesh(M, R, 'VCC1V0', (0, 0, K.W, K.H), 0.025)
    balls = [p for p in M['pads'] if p['net'] == 'VCC1V0' and p['ref'] == 'U1']
    B = (np.concatenate([m.pad_cells(p)[0] for p in balls]), None)
    res = {}
    for ref, pn in (('U7', '4'), ('L3', '2'), ('C84', '2'), ('C85', '1'), ('C86', '1')):
        p = [q for q in M['pads'] if q['ref'] == ref and q['pad'] == pn][0]
        r, x, loc = m.resistance(m.pad_cells(p), B)
        res['%s-%s' % (ref, pn)] = round(r, 3)
        print('%-7s VCC1V0 %s-%s -> U1 balls (8, tied): %.2f mOhm  = %.1f mV at 0.4 A, %.1f mV at 1.0 A' % (tag, ref, pn, r, r * 0.4, r * 1.0))
        if (ref, pn) == ('U7', '4'):
            # potential profile: mean potential per layer (fraction of the drop), at 1 A
            for L in K.STACK:
                idx, cov = m.lay[L]
                k = idx[idx >= 0]
                kk = k[loc[k] >= 0]
                if len(kk):
                    v = x[loc[kk]] * 1000
                    print('        layer %-12s cells %6d   potential at 1 A: min %.2f  max %.2f mV' % (L, len(k), v.min(), v.max()))
    # what the FPGA really sees: the load current enters at L3-2 (inductor output); U7-4 is the SC189A FB/sense input (no current), so
    # its potential with the current injected at L3-2 is the potential of the point where the sense trace joins the power copper.
    l3 = [q for q in M['pads'] if q['ref'] == 'L3' and q['pad'] == '2'][0]
    u7 = [q for q in M['pads'] if q['ref'] == 'U7' and q['pad'] == '4'][0]
    r, x, loc = m.resistance(m.pad_cells(l3), B)
    ku, wu = m.pad_cells(u7)
    vs = float(np.dot(wu, x[loc[ku]])) * 1000
    res['sense_drop_mV_per_A'] = round(vs, 2)
    print('%-7s sensed drop (U7-4 potential, 1 A injected at L3-2, balls at 0): %.2f mV/A  -> %.1f mV at 0.40 A, %.1f mV at 1.04 A' % (tag, vs, vs * .4, vs * 1.04))
    nodes = m.n
    res['nodes'] = nodes
    out[tag] = res
K.dump('ck_v1.json', out)
