"""fix_round.py -- fix round 2026-12-11 (Fab B Rev 4 JTAG row, plan C): final_plan_v1.json (plan C as gated, md5 ae140a8b)
-> final_plan_v2.json with the three geometry fixes the two adversarial verifiers asked for.  Read-only on the project
except final_plan_v2.json (LF, indent 1).  (Octilinear round 2026-12-11: this output used to be final_plan.json; it is now
final_plan_v2.json, md5 6a7741f2, the input of final/octi_round.py, which writes final_plan.json.)

    python -B tools/route/rev4/jtag/final/fix_round.py

G1  TCK Top-L2 + L2-L3 stack (25.175, 12.30) projected 0.025 mm onto the SD-CLK L4-L5 + L5-Bot stack at (25.30, 12.30)
    (centres 0.125 apart, 0.15 holes).  The pair moves to (25.075, 12.30): centres 0.225 apart, projected hole gap 0.075.
    Its Top approach is re-drawn octilinear: (24.825, 11.425) -45-> (25.075, 11.675) -90-> (25.075, 12.30), replacing
    (24.825, 11.425)-(25.0, 11.6) and the off-45 (25.0, 11.6)-(25.175, 12.3); the L3 leg (26.05, 12.3)-(25.175, 12.3)
    becomes (26.05, 12.3)-(25.075, 12.3).
G2  C11-1 GND strap: the 0.30 x 0.68 diagonal (3.9999, 22.34)-(4.6499, 22.15) becomes a 0.50 horizontal
    (3.9999, 22.15)-(4.5749, 22.15).  Its east end sits 0.075 inside the GND through via land (r 0.175) so its round cap
    ends at x 4.8249, exactly the via land's own east edge: no GND copper comes nearer C11-2 (x 4.9499) than the via
    already does (0.125).  Its west end and both long edges stay inside the C11-1 pad (y 21.89..22.79).
G3  VU: the new 0.40 branch left the trunk end (9.325, 18.30) at 225 deg against the trunk's 263.2 deg: 38.2 deg.  The
    trunk (8.775, 13.7)-(9.325, 18.3) is released copper tilted 6.8 deg off vertical, so no octilinear branch can meet it
    at >= 90 deg and re-drawing it would put VU copper outside the row area (census criterion).  The branch now leaves
    the trunk body at Q = (9.2975, 18.07) (the trunk at t = 0.95) along the trunk's exact perpendicular
    Q -> R = Q + 0.05 * (-4.60, 0.55) = (9.0675, 18.0975): 90.0 deg to both trunk directions; then R -> (8.15, 18.0975)
    -> (7.95, 18.2975) -> (7.95, 19.10) into U7-1 (bends 173.2 / 135 / 135 deg).  The 0.0559 mm TMS L4 stub
    (10.8, 20.775)-(10.85, 20.8) is dropped: both its ends lie inside JP3-2's 1.524 L4 land (0.660 / 0.604 from the
    centre), so the 45 deg segment (10.25, 20.225)-(10.8, 20.775) still ends in the pad; topology unchanged.
"""
import copy
import hashlib
import json
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
V1 = os.path.join(HERE, 'final_plan_v1.json')
V1_MD5 = 'ae140a8b4ca6228a419a72fcbb9aba01'
OUT = os.path.join(HERE, 'final_plan_v2.json')
NW = 0.0762


def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()


def T(net, layer, w, x1, y1, x2, y2):
    return {'net': net, 'layer': layer, 'w': w, 'x1': x1, 'y1': y1, 'x2': x2, 'y2': y2}


def take(lst, want):
    """remove exactly one element equal to want (dict equality) from lst"""
    hits = [i for i, o in enumerate(lst) if o == want]
    assert len(hits) == 1, ('expected exactly one', want, len(hits))
    return lst.pop(hits[0])


def main():
    assert md5(V1) == V1_MD5, ('final_plan_v1.json changed', md5(V1))
    P = json.load(open(V1))
    Q = copy.deepcopy(P)
    tr, vi = Q['tracks'], Q['vias']
    # ---- G1: TCK stack (25.175, 12.30) -> (25.075, 12.30)
    XV = 25.075
    take(tr, T('TCK', 'Top Layer', NW, 24.825, 11.425, 25.0, 11.6))
    take(tr, T('TCK', 'Top Layer', NW, 25.0, 11.6, 25.175, 12.3))
    take(tr, T('TCK', 'L3-SIG', NW, 26.05, 12.3, 25.175, 12.3))
    for fr, to in (('Top Layer', 'L2-GND'), ('L2-GND', 'L3-SIG')):
        v = take(vi, {'net': 'TCK', 'x': 25.175, 'y': 12.3, 'size': 0.3, 'hole': 0.15, 'from': fr, 'to': to})
        vi.append(dict(v, x=XV))
    tr += [T('TCK', 'Top Layer', NW, 24.825, 11.425, XV, 11.675),
           T('TCK', 'Top Layer', NW, XV, 11.675, XV, 12.3),
           T('TCK', 'L3-SIG', NW, 26.05, 12.3, XV, 12.3)]
    # ---- G2: C11-1 GND strap 0.30 diagonal -> 0.50 horizontal ending 0.075 inside the via land
    take(tr, T('GND', 'Bottom Layer', 0.3, 3.9999, 22.34, 4.6499, 22.15))
    tr.append(T('GND', 'Bottom Layer', 0.5, 3.9999, 22.15, 4.5749, 22.15))
    # ---- G3: VU branch perpendicular to the trunk; TMS 0.0559 L4 stub dropped
    for t in ((9.325, 18.3, 9.125, 18.1), (9.125, 18.1, 8.15, 18.1), (8.15, 18.1, 7.95, 18.3), (7.95, 18.3, 7.95, 19.1)):
        take(tr, T('VU', 'Bottom Layer', 0.4, *t))
    qx, qy = 8.775 + 0.55 * 0.95, 13.7 + 4.6 * 0.95
    qx, qy = round(qx, 4), round(qy, 4)
    rx, ry = round(qx - 0.05 * 4.6, 4), round(qy + 0.05 * 0.55, 4)
    assert (qx, qy, rx, ry) == (9.2975, 18.07, 9.0675, 18.0975), (qx, qy, rx, ry)
    tr += [T('VU', 'Bottom Layer', 0.4, qx, qy, rx, ry),
           T('VU', 'Bottom Layer', 0.4, rx, ry, 8.15, ry),
           T('VU', 'Bottom Layer', 0.4, 8.15, ry, 7.95, round(ry + 0.2, 4)),
           T('VU', 'Bottom Layer', 0.4, 7.95, round(ry + 0.2, 4), 7.95, 19.1)]
    take(tr, T('TMS', 'L4-SIG', NW, 10.8, 20.775, 10.85, 20.8))
    # keep the v1 order for the untouched entries; new entries are appended (emit_delta groups by net)
    open(OUT, 'w', newline='\n').write(json.dumps(Q, indent=1) + '\n')
    print('final_plan_v2.json: remove %d tracks + %d vias, add %d tracks + %d vias (v1: %d + %d / %d + %d); md5 %s' % (
        len(Q['remove']), len(Q['remove_vias']), len(Q['tracks']), len(Q['vias']), len(P['remove']), len(P['remove_vias']),
        len(P['tracks']), len(P['vias']), md5(OUT)))


if __name__ == '__main__':
    main()
