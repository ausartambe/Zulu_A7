"""plan.py -- Asar Rev 4 finishing pass: the part files and the fill rules, built from the six-specialist review (owner approval
2026-12-24: the copper-only set, C38 beside Q1, six fiducials).  Every object is looked up in the saved board model first; a part
that does not find what it expects stops here.

    python -B plan.py            writes parts/a_copper.json, parts/b_supply.json, cfg1.json

a_copper  C38 off the Bottom (its pad tracks, the VCC3V3 laser and the GND laser stack at the old site) and onto the Top beside Q1
          (rotation 180: GND pad 1 east beside the GND via (16.94, 16.365), VCC3V3 pad 2 west over Q1-1); the L4 VCC1V0 jumper by U2
          widened to 0.60 (pi-4); six full GND columns in the U8 exposed pad (GND-6); a full GND column for C113-2 (pi-7 / GND-8).
b_supply  the Bottom VCC1V0 core areas (pi-1): V1_MID (V1_mid and V1_c85 of the review as one outline) and V1_U1.
cfg1      fill rules and keep-outs (GND-3, GND-4, dfm-02, dfm-03, dfm-08).
c_fid     six fiducials (fid.py measured the sites under the board's own rules): Top 1.0 mm dots in 1.6 mm openings FD1-FD3, Bottom
          1.0 mm dots in 2.0 mm openings FD4-FD6; the fill keeps R + 0.05 from each centre; the free Top text 'A7' moves 0.90 mm east (41.10 -> 42.00).
The stitching vias come from stitch.py (it reads these files).
"""
import json
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/')
M = json.load(open(HERE + '/../human_route/saved_model.json'))
T, B, L2, L3, L4, L5 = 'Top Layer', 'Bottom Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3'
near = lambda a, b: abs(a - b) < 0.0015


def on_seg(t, x, y, tol=1e-3):
    """(x, y) within tol of the centre line of track t"""
    dx, dy = t['x2'] - t['x1'], t['y2'] - t['y1']
    u = max(0.0, min(1.0, ((x - t['x1']) * dx + (y - t['y1']) * dy) / (dx * dx + dy * dy or 1e-12)))
    return ((t['x1'] + u * dx - x) ** 2 + (t['y1'] + u * dy - y) ** 2) ** .5 < tol


def track(net, layer, w, x1, y1, x2, y2):
    hit = [t for t in M['tracks'] if t['net'] == net and t['layer'] == layer and near(t['w'], w) and (
        (near(t['x1'], x1) and near(t['y1'], y1) and near(t['x2'], x2) and near(t['y2'], y2)) or
        (near(t['x1'], x2) and near(t['y1'], y2) and near(t['x2'], x1) and near(t['y2'], y1)))]
    assert len(hit) == 1, ('track', net, layer, x1, y1, x2, y2, len(hit))
    return dict(hit[0])


def via(net, x, y, a, b):
    hit = [v for v in M['vias'] if v['net'] == net and near(v['x'], x) and near(v['y'], y) and {v['span'][0], v['span'][-1]} == {a, b}]
    assert len(hit) == 1, ('via', net, x, y, a, b, len(hit))
    return dict(hit[0])


def pad(ref, name):
    hit = [p for p in M['pads'] if p['ref'] == ref and p['pad'] == name]
    assert len(hit) == 1, (ref, name)
    return hit[0]


nt = lambda net, layer, w, x1, y1, x2, y2: dict(net=net, layer=layer, w=w, x1=x1, y1=y1, x2=x2, y2=y2)
nv = lambda net, x, y, size, hole, a, b: {'net': net, 'x': x, 'y': y, 'size': size, 'hole': hole, 'from': a, 'to': b}


def column(x, y):
    """a full GND column from the Bottom to L2, the stack the board already uses in U8-29 at (10.575, 16.5)"""
    return [nv('GND', x, y, .30, .15, B, L5), nv('GND', x, y, .30, .15, L5, L4), nv('GND', x, y, .27, .15, L4, L3), nv('GND', x, y, .30, .15, L3, L2)]


def a_copper():
    # C38: where it is and what it carries today
    p1, p2 = pad('C38', '1'), pad('C38', '2')
    assert (p1['net'], p2['net'], p1['layers'], p1['x'], p2['x'], p1['y']) == ('GND', 'VCC3V3', [B], 25.47, 26.07, 2.795)
    rm = [track('VCC3V3', B, .40, 25.95, 2.55, 26.07, 2.67), track('VCC3V3', B, .40, 26.07, 2.67, 26.07, 2.795),
          track('GND', B, .25, 25.4, 2.3875, 25.4, 2.825), track('GND', B, .25, 25.4, 2.825, 25.42, 2.845),
          track('GND', L4, .25, 25.4, 2.3875, 25.4, 2.825), track('GND', L4, .25, 25.4, 2.825, 25.42, 2.845)]
    rmv = [via('VCC3V3', 25.95, 2.55, L5, B), via('GND', 25.42, 2.845, L4, L5), via('GND', 25.42, 2.845, L5, B)]
    # nothing else may hang on the copper that goes
    for x, y in ((25.95, 2.55), (25.42, 2.845), (25.4, 2.825)):
        users = [t for t in M['tracks'] if (near(t['x1'], x) and near(t['y1'], y)) or (near(t['x2'], x) and near(t['y2'], y))]
        assert all(any(t is not None and all(near(t[k], r[k]) for k in ('x1', 'y1', 'x2', 'y2')) and t['layer'] == r['layer'] for r in rm) for t in users), (x, y)
    q = dict(p1)
    new_pads = [dict(q, pad='1', net='GND', x=16.71, y=16.80, layers=[T]), dict(q, pad='2', net='VCC3V3', x=16.11, y=16.80, layers=[T])]
    g = pad('Q1', '1')
    assert g['net'] == 'VCC3V3' and g['x'] - g['w'] / 2 < 16.11 < g['x'] + g['w'] / 2 and g['y'] - g['h'] / 2 < 15.95 < g['y'] + g['h'] / 2
    via('GND', 16.94, 16.365, T, B)
    # C38 sits 0.05 east of the first plan: C38-2's mask opening then keeps 0.275 from Q1's pin-1 dot (rule 0.254; check c38-1)
    straps = [nt('GND', T, .30, 16.71, 16.80, 16.71, 16.595), nt('GND', T, .30, 16.71, 16.595, 16.94, 16.365),
              nt('VCC3V3', T, .30, 16.11, 16.80, 16.11, 15.95)]
    # pi-4: the L4 VCC1V0 jumper by U2 from 0.40 to 0.60 mm
    rm += [track('VCC1V0', L4, .40, 7.575, 8.700, 8.150, 8.125), track('VCC1V0', L4, .40, 8.150, 8.125, 9.925, 8.125)]
    via('VCC1V0', 7.575, 8.700, L4, L5), via('VCC1V0', 9.925, 8.125, L4, L5)
    jumper = [nt('VCC1V0', L4, .60, 7.575, 8.700, 8.250, 8.025), nt('VCC1V0', L4, .60, 8.250, 8.025, 9.925, 8.025),
              nt('VCC1V0', L4, .60, 9.925, 8.025, 9.925, 8.125)]
    # GND-6: six full GND columns in the U8 exposed pad (filled lasers in the pad; no through via)
    ep = pad('U8', '29')
    sites = [(9.425, 15.825), (11.575, 16.075), (10.95, 17.35), (9.425, 17.625), (10.375, 18.525), (11.625, 18.475)]
    for x, y in sites:
        assert abs(x - ep['x']) + .15 < ep['w'] / 2 and abs(y - ep['y']) + .15 < ep['h'] / 2, (x, y)
    cols = [v for s in sites for v in column(*s)]
    # pi-7 / GND-8: C113-2 gets its own column at (27.60, 15.08), on the existing 0.30 Bottom GND track to C113-2 (no new link: check V4)
    c = pad('C113', '2')
    assert (c['net'], c['x'], c['y']) == ('GND', 28.05, 15.68)
    cols += column(27.60, 15.08)
    t = [t for t in M['tracks'] if t['net'] == 'GND' and t['layer'] == B and abs(t['w'] - .30) < 1e-6 and on_seg(t, 27.60, 15.08, .10)]   # 0.085 off the centre line: no legal site on it (SDRAM D4, LDQM, RAS#)
    assert len(t) == 1, t
    link = []
    return {'name': 'a_copper', 'remove': rm, 'remove_vias': rmv, 'pads_remove': ['C38'], 'pads': new_pads,
            'tracks': straps + jumper + link, 'vias': cols,
            'moves': [{'ref': 'C38', 'layer': T, 'pads': {'1': [16.71, 16.80], '2': [16.11, 16.80]}}]}


V1_MID = [(9.55, 7.95), (15.20, 7.95), (16.10, 8.85), (21.60, 8.85), (21.60, 11.75), (19.40, 11.75), (19.40, 10.60), (15.10, 10.60),
          (15.10, 10.45), (13.75, 9.10), (9.55, 9.10)]


def b_supply():
    return {'name': 'b_supply', 'polys': [
        {'name': 'V1_MID', 'net': 'VCC1V0', 'layer': B, 'clr': .20, 'minw': .20, 'clr_nets': .30, 'outline': [list(p) for p in V1_MID]}]}
    # V1_U1 (under U1) is dropped: the BGA escape tracks cut it to 3.1 mm2 of connected copper in two pieces for 0.28 mOhm, and it took
    # the Bottom GND fill under U1 with 2 of its 3 ties (checks S1, S2, E1).  clr_nets: 0.30 to the cfg1 gap_nets (FT-REF, check S4).


SENS = ['USB_D_P', 'USB_D_N', 'PWR_SW', 'PWR_SW1', 'PWR_SW2', 'PWR_SWAB3', 'PWR_SWCD3', 'NetL3_1', 'ANALOG-IO0', 'ANALOG-IO1',
        'NODE_P0', 'NODE_P1', 'AIN15_P', 'AIN15_N', 'AIN16_P', 'AIN16_N', 'FT-REF', 'AREF', 'GNDADC', 'VCCADC']
TABS = [[2.6, 0, 5.2, 1.0, 'tab S-W'], [45.6, 0, 48.2, 1.0, 'tab S-E'], [2.6, 21.86, 6.0, 22.86, 'tab N-W'],
        [45.6, 21.86, 48.2, 22.86, 'tab N-E'], [0, 2.6, 1.0, 5.2, 'tab W']]
ROWS = [[5.40, 0, 45.40, 2.20, 'X2 south row'], [15.56, 20.66, 45.40, 22.86, 'X2 north row']]
CFG1 = {'gap': .20, 'gap_th': .25, 'gap_usb': .30, 'gap_nets': {n: .30 for n in SENS}, 'gap_refs': {'X2': .30}, 'edge': .40,
        'neck': .30, 'amin': 1.50, 'hole_keep': 2.50,
        'keepout': {T: ROWS + TABS + [[19.40, 6.43, 29.40, 16.43, 'U1 body'], [31.00, 7.43, 39.00, 15.43, 'U3 body']],
                    B: ROWS + TABS + [[9.38, 20.40, 11.88, 22.40, 'L1'], [13.72, 16.50, 16.22, 18.50, 'L2'], [3.55, 9.275, 5.55, 11.775, 'L3'],
                                      [12.05, 10.79, 14.05, 13.29, 'L8'], [5.875, 17.005, 7.875, 19.505, 'L9']]}}


# name, layer, x, y, mask opening radius, fill keep radius (checks fid-1, fid-2: FD1 takes a 2.0 mm opening; the fill stays 0.25 (Top) /
# 0.25 (Bottom) outside the opening, so mask registration cannot show fill copper in a window; other copper keeps opening + 0.05)
FIDS = [('FD1', T, 40.60, 8.30, 1.00), ('FD2', T, 16.56, 18.00, .80), ('FD3', T, 6.82, 9.54, .80),
        ('FD4', B, 3.15, 6.35, 1.00), ('FD5', B, 27.94, 3.88, 1.00), ('FD6', B, 43.18, 19.78, 1.00)]


def c_fid():
    pads = [{'ref': '', 'pad': n, 'net': '', 'x': x, 'y': y, 'shape': 'circle', 'w': 1.0, 'h': 1.0, 'layers': [L], 'drill': 0.0,
             'plated': False, 'mask': R} for n, L, x, y, R in FIDS]
    keep = {T: 1.05, B: 1.25}
    return {'name': 'c_fid', 'pads': pads,
            'fids': [{'name': n, 'layer': L, 'x': x, 'y': y, 'copper': R + .05, 'keep': max(keep[L], R + .05)} for n, L, x, y, R in FIDS],
            'texts': {'move': [{'text': 'A7', 'layer': 'Top Overlay', 'from': [41.10, 8.25, 0], 'to': [42.00, 8.25, 0]}]}}


if __name__ == '__main__':
    os.makedirs(HERE + '/parts', exist_ok=True)
    for name, d in (('a_copper', a_copper()), ('b_supply', b_supply()), ('c_fid', c_fid())):
        json.dump(d, open(HERE + '/parts/%s.json' % name, 'w'), indent=1)
        print(name, {k: len(v) for k, v in d.items() if isinstance(v, list)})
    json.dump(CFG1, open(HERE + '/cfg1.json', 'w'), indent=1)
    print('cfg1.json')
