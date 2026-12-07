"""X3 turn + R80 nudge, Asar Feather Rev 1 (2026-12-06): parts.json, model_parts.json, comps_after.json, keepouts.json.
Read-only on the board; writes only this folder.

    python -B build_parts.py

Inputs (md5-asserted):
  Rev_1/Asar_feather.PrjPcb/asar_feather.PcbDoc   board 8a6e6844 (decoded with olefile, work/rawlib.py)
  model_base.json                                  route_model.py of a scratch copy of that board, 750dfde3
                                                   (= ../mount_fix/model_saved_8a6e6844.json)
  comps_base.json                                  comps_from_board.py of the same copy, bd2a09b4 (= ../body_gate/comps.json)
Design: design_2026-12-04.json (owner go-ahead 2026-12-04): X3 DM3D-SF stays on the Bottom, rotation 90 -> 270, placed
by PAD TARGETS pad 1 -> (49.425, 8.255), pad 8 -> (49.425, 15.955) (origin then (44.075, 11.455) to 0.0002 mm);
R80 (Bottom, rot 90) 0.10 mm south by pad target pad 1 -> (40.85, 3.15), its in-pad VCC3V3 L5-Bottom laser moved with
it (the Place script moves the via object, so its microvia drill-pair type is kept).
The new pad centres are computed from the RAW Altium pad coordinates (exact to 2.54 nm): rotation 270 on the Bottom
is the rotation-90 placement turned 180 degrees about the part origin, so new = target1 + R180(old - old1).
Keep-outs (board frame at the new origin, Hirose catalogue p.9 note 3 areas grown by the 0.05 mm drawing tolerance):
  HIROSE_LONG  42.50..44.60 x 7.805..16.405     HIROSE_SMALL 38.30..40.40 x 10.855..13.455
They bind Bottom copper and Bottom via lands. Level 1: no outer copper inside r 2.50 of holes A-D."""
import copy
import hashlib
import json
import math
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'work'))
import rawlib as RL  # noqa: E402

TOOLS = os.path.normpath(os.path.join(HERE, '..', '..'))
BOARD = RL.PCB
MD5 = {BOARD: '8a6e68443195326cb2e2740386b22199',
       os.path.join(HERE, 'model_base.json'): '750dfde3e786e441788f7f5e0c54b796',
       os.path.join(HERE, 'comps_base.json'): 'bd2a09b4d518e5e5a16167c5b05e7245',
       os.path.join(TOOLS, 'route', 'mount_fix', 'model_saved_8a6e6844.json'): '750dfde3e786e441788f7f5e0c54b796',
       os.path.join(TOOLS, 'route', 'body_gate', 'comps.json'): 'bd2a09b4d518e5e5a16167c5b05e7245',
       os.path.join(TOOLS, 'body_mech.json'): None}
X3_FROM = {'layer': 'Bottom', 'rot': 90.0, 'origin': (43.80, 11.405), 'pattern': 'DM3D-SF'}
X3_TO = {'layer': 'Bottom', 'rot': 270.0, 'anchor': ('1', (49.425, 8.255)), 'check': ('8', (49.425, 15.955))}
R80_FROM = {'layer': 'Bottom', 'rot': 90.0, 'pads': {'1': (40.85, 3.25), '2': (40.85, 4.55)}}
R80_TO = {'layer': 'Bottom', 'rot': 90.0, 'anchor': ('1', (40.85, 3.15)), 'check': ('2', (40.85, 4.45))}
R80_VIA = {'net': 'VCC3V3', 'x': 40.85, 'y': 3.25, 'size': 0.30, 'hole': 0.15, 'from': 'L5-VCC3V3', 'to': 'Bottom Layer',
           'dy': -0.10}
KEEPOUTS = [{'name': 'HIROSE_LONG', 'layer': 'Bottom Layer', 'box': [42.50, 7.805, 44.60, 16.405]},
            {'name': 'HIROSE_SMALL', 'layer': 'Bottom Layer', 'box': [38.30, 10.855, 40.40, 13.455]}]
HOLES = {'A': (2.54, 2.54), 'B': (2.54, 20.32), 'C': (48.26, 2.54), 'D': (48.26, 20.32)}
LEVEL1 = 2.50
BODY_270 = [38.35, 5.48, 49.80, 17.43]          # design key_numbers (re-derived below from the pad extent)


def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()


def main():
    for p, h in MD5.items():
        if h:
            assert md5(p) == h, '%s md5 %s, expected %s' % (p, md5(p), h)
    print('inputs: board 8a6e6844, model_base 750dfde3 (= mount_fix/model_saved_8a6e6844), comps_base bd2a09b4 '
          '(= body_gate/comps.json) (asserted)')
    B = RL.load()
    base = json.load(open(os.path.join(HERE, 'model_base.json')))
    comps = json.load(open(os.path.join(HERE, 'comps_base.json')))
    # ---- raw X3 / R80
    cr = {c['SOURCEDESIGNATOR']: c for c in B['comps'] if c.get('SOURCEDESIGNATOR') in ('X3', 'R80')}
    x3c = cr['X3']
    assert x3c['PATTERN'] == 'DM3D-SF' and x3c['LAYER'] == 'BOTTOM' and abs(float(x3c['ROTATION']) - 90) < 1e-6
    ox, oy = RL.mil(x3c['X']), RL.mil(x3c['Y'])
    assert abs(ox - X3_FROM['origin'][0]) < 0.002 and abs(oy - X3_FROM['origin'][1]) < 0.002, (ox, oy)
    r80c = cr['R80']
    assert r80c['PATTERN'] == 'R0402' and r80c['LAYER'] == 'BOTTOM' and abs(float(r80c['ROTATION']) - 90) < 1e-6
    raw = {}
    for p in B['pads']:
        if p['ref'] in ('X3', 'R80'):
            assert (p['ref'], p['name']) not in raw
            raw[(p['ref'], p['name'])] = p
    x3 = {n: p for (r, n), p in raw.items() if r == 'X3'}
    r80 = {n: p for (r, n), p in raw.items() if r == 'R80'}
    assert len(x3) == 14 and len(r80) == 2 and all(p['layer'] == 32 for p in raw.values())
    mp = {(p['ref'], p['pad']): p for p in base['pads'] if p['ref'] in ('X3', 'R80')}
    for (r, n), p in raw.items():
        q = mp[(r, n)]
        assert abs(q['x'] - p['x']) < 6e-5 and abs(q['y'] - p['y']) < 6e-5 and q['net'] == p['net'], (r, n, p, q)
    for n, (x, y) in R80_FROM['pads'].items():
        assert abs(r80[n]['x'] - x) < 0.002 and abs(r80[n]['y'] - y) < 0.002
    # ---- X3 turned 180 about its origin, anchored by pad 1
    a1 = x3[X3_TO['anchor'][0]]
    tx, ty = X3_TO['anchor'][1]
    x3_new = {n: (tx - (p['x'] - a1['x']), ty - (p['y'] - a1['y'])) for n, p in x3.items()}
    cn = x3_new[X3_TO['check'][0]]
    assert abs(cn[0] - X3_TO['check'][1][0]) < 0.0005 and abs(cn[1] - X3_TO['check'][1][1]) < 0.0005, cn
    origin_new = (tx + (a1['x'] - ox), ty + (a1['y'] - oy))     # new = origin_new - (old - origin_old)
    # ---- R80 translated by pad 1
    b1 = r80[R80_TO['anchor'][0]]
    ux, uy = R80_TO['anchor'][1]
    r80_new = {n: (ux + (p['x'] - b1['x']), uy + (p['y'] - b1['y'])) for n, p in r80.items()}
    cn = r80_new[R80_TO['check'][0]]
    assert abs(cn[0] - R80_TO['check'][1][0]) < 0.0005 and abs(cn[1] - R80_TO['check'][1][1]) < 0.0005, cn
    rv = [v for v in B['vias'] if v['net'] == R80_VIA['net'] and abs(v['x'] - R80_VIA['x']) < 0.002 and
          abs(v['y'] - R80_VIA['y']) < 0.002]
    assert len(rv) == 1 and (rv[0]['from'], rv[0]['to']) == (R80_VIA['from'], R80_VIA['to']), rv
    parts = []
    for ref, frm, to, old, new, nets, extra in (
            ('X3', X3_FROM, X3_TO, x3, x3_new, {n: p['net'] for n, p in x3.items()},
             {'origin_from': [round(ox, 6), round(oy, 6)], 'origin_to': [round(origin_new[0], 6), round(origin_new[1], 6)],
              'pattern': 'DM3D-SF'}),
            ('R80', R80_FROM, R80_TO, r80, r80_new, {n: p['net'] for n, p in r80.items()},
             {'pattern': 'R0402', 'via_move': dict(R80_VIA, to_y=round(R80_VIA['y'] + R80_VIA['dy'], 4))})):
        e = {'ref': ref, 'from': {'layer': frm['layer'], 'rot': frm['rot'],
                                  'pads': {n: [round(old[n]['x'], 6), round(old[n]['y'], 6)] for n in sorted(old)}},
             'to': {'layer': to['layer'], 'rot': to['rot'],
                    'pads': {n: [round(new[n][0], 6), round(new[n][1], 6)] for n in sorted(new)}},
             'anchor': to['anchor'][0], 'anchor_to': list(to['anchor'][1]), 'check_pad': to['check'][0],
             'check_to': list(to['check'][1]), 'nets': nets, 'NameOn': False, 'CommentOn': False}
        e.update(extra)
        parts.append(e)
    # ---- model_parts: base with the new pad centres (4 decimals, as route_model rounds) and the R80 laser moved
    M = copy.deepcopy(base)
    newp = {('X3', n): v for n, v in x3_new.items()}
    newp.update({('R80', n): v for n, v in r80_new.items()})
    for p in M['pads']:
        k = (p['ref'], p['pad'])
        if k in newp:
            p['x'], p['y'] = round(newp[k][0], 4), round(newp[k][1], 4)
    mv = [v for v in M['vias'] if v['net'] == 'VCC3V3' and abs(v['x'] - 40.85) < 0.002 and abs(v['y'] - 3.25) < 0.002]
    assert len(mv) == 1 and mv[0]['span'] == ['L5-VCC3V3', 'Bottom Layer']
    mv[0]['y'] = round(mv[0]['y'] + R80_VIA['dy'], 4)
    # pad extent / body (body_mech X3 re-derivation for rotation 270)
    xs = [(p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2) for p in M['pads'] if p['ref'] == 'X3']
    ext = [round(min(b[0] for b in xs), 4), round(min(b[1] for b in xs), 4), round(max(b[2] for b in xs), 4),
           round(max(b[3] for b in xs), 4)]
    mech = copy.deepcopy(comps['mech'])
    old = mech['X3']
    ob = old['bodies'][0]
    # the body is the same box turned 180 about the origin: x' = 2*cx - x etc. (cx, cy = new origin + old origin)
    sx, sy = origin_new[0] + ox, origin_new[1] + oy
    nb = [round(sx - ob[2], 4), round(sy - ob[3], 4), round(sx - ob[0], 4), round(sy - ob[1], 4)]
    off = [round(nb[0] - ext[0], 4), round(nb[1] - ext[1], 4), round(nb[2] - ext[2], 4), round(nb[3] - ext[3], 4)]
    mech['X3'] = dict(old, pad_ext=ext, bodies=[nb], offs=[off], off=off, rot=270)
    print('X3 rot 270: origin (%.6f, %.6f); pad extent %s; body %s (design %s); off %s' % (
        origin_new[0], origin_new[1], ext, nb, BODY_270, off))
    assert all(abs(a - b) < 0.006 for a, b in zip(nb, BODY_270)), 'body differs from the design box'
    C = copy.deepcopy(comps)
    C['mech'] = mech
    for c in C['comps']:
        if c['ref'] == 'X3':
            assert c['layer'] == 'BOTTOM' and round(c['rot']) % 360 == 90
            c['rot'] = 270.0
    # ---- Level 1 and keep-out sanity on the new pads
    for n, (x, y) in sorted(x3_new.items()):
        p = [q for q in M['pads'] if q['ref'] == 'X3' and q['pad'] == n][0]
        dmin = min((math.hypot(max(abs(hx - p['x']) - p['w'] / 2, 0), max(abs(hy - p['y']) - p['h'] / 2, 0)), h)
                   for h, (hx, hy) in HOLES.items())
        kmin = min((math.hypot(max(k['box'][0] - (p['x'] + p['w'] / 2), (p['x'] - p['w'] / 2) - k['box'][2], 0),
                               max(k['box'][1] - (p['y'] + p['h'] / 2), (p['y'] - p['h'] / 2) - k['box'][3], 0)), k['name'])
                   for k in KEEPOUTS)
        print('  X3-%-2s %-8s (%.6f, %.6f)  nearest hole %s %.4f  nearest keep-out %s %.4f' % (
            n, p['net'] or '(none)', x, y, dmin[1], dmin[0], kmin[1], kmin[0]))
        assert dmin[0] >= LEVEL1 and kmin[0] > 0.10
    for n, (x, y) in sorted(r80_new.items()):
        print('  R80-%s (%.6f, %.6f)' % (n, x, y))

    def dump(o, name, **kw):
        with open(os.path.join(HERE, name), 'w', newline='\n') as f:
            json.dump(o, f, **kw)
    dump(parts, 'parts.json', indent=1)
    dump({'keepouts': KEEPOUTS, 'holes': HOLES, 'level1': LEVEL1,
          'note': 'Hirose DM3D-SF no-conductive-trace areas (catalogue p.9 note 3), board frame at X3 origin (44.075, '
                  '11.455) rot 270, grown 0.05 mm; Bottom copper and Bottom via lands only'}, 'keepouts.json', indent=1)
    dump(C, 'comps_after.json', indent=0)
    dump(M, 'model_parts.json')
    dump({'X3': mech['X3']}, 'body_mech_x3_rot270.json', indent=1)
    print('wrote parts.json, keepouts.json, comps_after.json, model_parts.json, body_mech_x3_rot270.json')
    print('BUILD_PARTS PASS')


if __name__ == '__main__':
    main()
