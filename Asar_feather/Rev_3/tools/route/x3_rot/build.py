"""X3 turn (Asar Feather Rev 2), step 1 of 3: parts, rip set and keep-outs from the board's own model.

    python -B build.py          (plain python, from anywhere; read-only on the board and on every input)

The accepted design (design_2026-12-04.json, owner decisions 2026-12-04): keep the Hirose DM3D-SF X3 on the Bottom
and turn it 180 degrees, rot 90 -> 270, by PAD TARGETS (pad 1 -> (49.425, 8.255), pad 8 -> (49.425, 15.955)), so the
card mouth faces the right (east) board edge; move R80 0.10 mm south with its in-pad VCC3V3 laser, which keeps a
0.165 mm mask web to the new X3-G3.

Inputs (md5 asserted):
  ../../../Asar_feather.PrjPcb/asar_feather.PcbDoc     the Rev 2 board, d341acbe (read through olefile only)
  model_base.json                                      route_model.py of a scratch copy of that board
  ../mount_fix/model_saved_d341acbe.json               the saved-board model of the mounting-hole fix: must be equal
  ../body_gate/comps.json                              comps_from_board.py of d341acbe
Writes (this folder):
  parts.json        X3 and R80: from/to side, rotation and every pad; R80's laser move; X3 body box expected
  rip.json          the minimal rip set: every object exactly once in model_base and under emit_copper's match
  keepouts.json     the two Hirose no-trace areas as Bottom keep-outs (tracks, arcs, vias, fills, regions; X3 pads exempt)
  model_parts.json  model_base with the two parts (and R80's laser) moved; copper otherwise untouched
  model_rip.json    model_parts minus the rip set (what route_x3.py routes on)
  comps_after.json  body_gate/comps.json with X3 at rot 270 and its body outline turned (body_check input)
  body_mech_x3.json tools/body_mech.json with X3 re-derived for rot 270 (post-apply comps_from_board.py input)
"""
import collections
import copy
import hashlib
import json
import math
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
REV = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'mount_fix'))
sys.path.insert(0, os.path.join(REV, 'tools'))
import route_conn as C  # noqa: E402
import silk_decode  # noqa: E402

BOARD = os.path.join(REV, 'Asar_feather.PrjPcb', 'asar_feather.PcbDoc')
BASE = os.path.join(HERE, 'model_base.json')
SAVED = os.path.normpath(os.path.join(HERE, '..', 'mount_fix', 'model_saved_d341acbe.json'))
COMPS = os.path.normpath(os.path.join(HERE, '..', 'body_gate', 'comps.json'))
MD5 = {BOARD: 'd341acbe4150a2edb4f8f946449a4aa2', BASE: 'c60431339daae88b414bae0e773fd88c',
       SAVED: 'c60431339daae88b414bae0e773fd88c', COMPS: '05e1901e709c5dce573cbece21d4f40e'}
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
E = 0.002                                            # emit_copper's match tolerance

# ---- the design ------------------------------------------------------------------------------------------------------
X3_FROM = {'layer': 'Bottom', 'rot': 90.0, 'origin': (43.800, 11.405)}
X3_TO = {'layer': 'Bottom', 'rot': 270.0, 'origin': (44.075, 11.455)}
X3_ANCHOR = ('1', (49.425, 8.255))                   # pad targets; pad 8 must land on (49.425, 15.955)
X3_CHECK = ('8', (49.425, 15.955))
X3_BODY = [38.35, 5.48, 49.80, 17.43]                # Mechanical-13 body box expected after the turn (design)
R80_DY = -0.10
KEEPOUTS = {'long': [42.50, 7.805, 44.60, 16.405], 'small': [38.30, 10.855, 40.40, 13.455]}
KEEPOUT_GROW = 0.05                                  # Hirose drawing tolerance: the gates judge the grown areas
HOLES = {'A': (2.54, 2.54), 'B': (2.54, 20.32), 'C': (48.26, 2.54), 'D': (48.26, 20.32)}

# ---- the rip set (base coordinates; each must be found exactly once) --------------------------------------------------
# tracks: (net, layer, x1, y1, x2, y2); vias: (net, x, y, from, to)
RIP_TRACKS = [
    # SD-CMD: only the old in-pad stub; the junction stack at (37.645, 12.62) and the R35 branch stay (owner 2026-12-04)
    ('SD-CMD', 'Bottom Layer', 37.645, 12.62, 37.75, 12.6),
    # SD-DAT2: from its L4 diagonal at (36.175, 16.3) to the old pad 1
    ('SD-DAT2', 'L4-SIG', 36.175, 16.3, 36.2, 16.3),
    ('SD-DAT2', 'L4-SIG', 36.2, 16.3, 36.95, 15.55),
    ('SD-DAT2', 'L4-SIG', 36.95, 15.55, 37.125, 15.55),
    ('SD-DAT2', 'L4-SIG', 37.125, 15.55, 37.275, 15.4),
    ('SD-DAT2', 'L4-SIG', 37.275, 15.4, 37.675, 14.95),
    ('SD-DAT2', 'Bottom Layer', 37.675, 14.95, 37.75, 14.875),
    # SD-DAT3: from its stack at (34.075, 18.9) to the old pad 2 (its L4 diagonal is re-laid along the north band)
    ('SD-DAT3', 'L4-SIG', 34.075, 18.9, 37.75, 15.225),
    ('SD-DAT3', 'L4-SIG', 37.75, 15.225, 37.8, 15.225),
    ('SD-DAT3', 'L4-SIG', 37.8, 15.225, 37.95, 15.075),
    ('SD-DAT3', 'L4-SIG', 37.95, 14.825, 37.95, 15.075),
    ('SD-DAT3', 'L4-SIG', 37.9, 14.775, 37.95, 14.825),
    ('SD-DAT3', 'L4-SIG', 37.9, 13.675, 37.9, 14.775),
    # GND: the old 0.2 mm dog-bone stubs of G1..G4 and pin 6
    ('GND', 'Bottom Layer', 39.2249, 5.875, 39.58, 5.875),
    ('GND', 'Bottom Layer', 39.2251, 8.855, 39.58, 8.85),
    ('GND', 'Bottom Layer', 39.2249, 16.45, 39.58, 16.415),
    ('GND', 'Bottom Layer', 45.575, 4.8, 45.575, 5.155),
    ('GND', 'Bottom Layer', 45.75, 16.72, 46.375, 17.345),
    # foreign copper: CHAN-CLK over the new G3, FLASH-D00 across the long no-trace area
    ('CHAN-CLK', 'Bottom Layer', 39.45, 7.3, 43.075, 3.425),
    ('CHAN-CLK', 'Bottom Layer', 43.075, 3.425, 44.2, 1.9),
    ('FLASH-D00', 'Bottom Layer', 40.15, 7.0, 45.7, 12.525),
]
RIP_VIAS = [
    ('SD-DAT0', 37.825, 7.8, 'L4-SIG', 'L5-VCC3V3'), ('SD-DAT0', 37.825, 7.8, 'L5-VCC3V3', 'Bottom Layer'),
    ('SD-DAT2', 37.675, 14.95, 'L4-SIG', 'L5-VCC3V3'), ('SD-DAT2', 37.675, 14.95, 'L5-VCC3V3', 'Bottom Layer'),
    ('SD-DAT3', 37.9, 13.675, 'L4-SIG', 'L5-VCC3V3'), ('SD-DAT3', 37.9, 13.675, 'L5-VCC3V3', 'Bottom Layer'),
    ('VCC3V3', 37.75, 11.025, 'L5-VCC3V3', 'Bottom Layer'),
    ('GND', 39.58, 5.875, 'Top Layer', 'Bottom Layer'), ('GND', 39.58, 8.85, 'Top Layer', 'Bottom Layer'),
    ('GND', 39.58, 16.415, 'Top Layer', 'Bottom Layer'), ('GND', 45.575, 4.8, 'Top Layer', 'Bottom Layer'),
    ('GND', 45.75, 16.72, 'Top Layer', 'Bottom Layer'),
    ('ANALOG-IO1', 39.575, 12.85, 'Top Layer', 'Bottom Layer'),
]


def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()


def span(v):
    return v['span'] if 'span' in v else STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]


def emit_track_hits(T, r):
    def near(a, b, c, d):
        return abs(a - c) < E and abs(b - d) < E
    return [t for t in T if t['net'] == r['net'] and t['layer'] == r['layer'] and abs(t['w'] - r['w']) < E and (
        (near(t['x1'], t['y1'], r['x1'], r['y1']) and near(t['x2'], t['y2'], r['x2'], r['y2'])) or
        (near(t['x1'], t['y1'], r['x2'], r['y2']) and near(t['x2'], t['y2'], r['x1'], r['y1'])))]


def emit_via_hits(V, r):
    sp = span(r)
    return [v for v in V if v['net'] == r['net'] and abs(v['hole'] - r['hole']) < E and abs(v['x'] - r['x']) < E and
            abs(v['y'] - r['y']) < E and span(v)[0] == sp[0] and span(v)[-1] == sp[-1]]


def rc_track_hits(T, r):
    """route_check's own removal match (rounded to 3 decimals, either way round)"""
    key = {(round(r['x1'], 3), round(r['y1'], 3)), (round(r['x2'], 3), round(r['y2'], 3))}
    return [t for t in T if t['net'] == r['net'] and t['layer'] == r['layer'] and
            {(round(t['x1'], 3), round(t['y1'], 3)), (round(t['x2'], 3), round(t['y2'], 3))} == key]


def rc_via_hits(V, r):
    """route_check's own via removal match (net, centre and hole within 0.002, ANY span)"""
    return [v for v in V if v['net'] == r['net'] and abs(v['x'] - r['x']) < 0.002 and abs(v['y'] - r['y']) < 0.002
            and abs(v['hole'] - r['hole']) < 0.002]


def x3_map(old, p1_old):
    """rot 90 -> 270 on the Bottom is a 180-degree turn: board = anchor target - (old - anchor old)"""
    tx, ty = X3_ANCHOR[1]
    return round(tx - (old[0] - p1_old[0]), 4), round(ty - (old[1] - p1_old[1]), 4)


def main():
    out = []

    def say(*a):
        out.append(' '.join(str(x) for x in a))
        print(*a)
    for p, h in MD5.items():
        got = md5(p)
        assert got == h, '%s md5 %s, expected %s' % (p, got, h)
    say('inputs: board d341acbe, model_base c6043133 (= mount_fix/model_saved_d341acbe), comps 05e1901e (asserted)')
    base = json.load(open(BASE))
    comps = silk_decode.decode(BOARD)['comps']

    # ---- parts ------------------------------------------------------------------------------------------------------
    M = copy.deepcopy(base)
    x3 = {p['pad']: p for p in M['pads'] if p['ref'] == 'X3'}
    r80 = {p['pad']: p for p in M['pads'] if p['ref'] == 'R80'}
    assert len(x3) == 14 and len(r80) == 2
    c3, c80 = comps['X3'], comps['R80']
    assert (c3['layer'], c3['rot'], round(c3['x'], 4), round(c3['y'], 4)) == ('BOTTOM', 90.0, 43.8, 11.405), c3
    assert (c80['layer'], c80['rot']) == ('BOTTOM', 90.0), c80
    assert all(p['layers'] == ['Bottom Layer'] for p in list(x3.values()) + list(r80.values()))
    p1_old = (x3['1']['x'], x3['1']['y'])
    frm = {n: [round(p['x'], 4), round(p['y'], 4)] for n, p in sorted(x3.items())}
    to = {n: list(x3_map((p['x'], p['y']), p1_old)) for n, p in sorted(x3.items())}
    assert to['1'] == list(X3_ANCHOR[1]) and max(abs(a - b) for a, b in zip(to['8'], X3_CHECK[1])) < 1e-4, to['8']
    # the turn is the rigid 180-degree map about the design origins (the board's pads sit on 0.0001 mm rounding)
    for n, p in x3.items():
        ex = (X3_TO['origin'][0] + X3_FROM['origin'][0] - p['x'], X3_TO['origin'][1] + X3_FROM['origin'][1] - p['y'])
        assert abs(to[n][0] - ex[0]) < 3e-4 and abs(to[n][1] - ex[1]) < 3e-4, (n, to[n], ex)
    for n, p in x3.items():
        p['x'], p['y'] = to[n]
    ext = [min(p['x'] - p['w'] / 2 for p in x3.values()), min(p['y'] - p['h'] / 2 for p in x3.values()),
           max(p['x'] + p['w'] / 2 for p in x3.values()), max(p['y'] + p['h'] / 2 for p in x3.values())]
    say('X3 pad extent after the turn: [%.4f, %.4f, %.4f, %.4f] (design 37.85, 5.055, 50.30, 17.805)' % tuple(ext))
    assert max(abs(a - b) for a, b in zip(ext, [37.85, 5.055, 50.30, 17.805])) < 2e-3
    rfrm = {n: [round(p['x'], 4), round(p['y'], 4)] for n, p in sorted(r80.items())}
    rto = {n: [round(p['x'], 4), round(p['y'] + R80_DY, 4)] for n, p in sorted(r80.items())}
    assert rto == {'1': [40.85, 3.15], '2': [40.85, 4.45]}, rto
    for n, p in r80.items():
        p['x'], p['y'] = rto[n]
    lv = [v for v in M['vias'] if v['net'] == 'VCC3V3' and abs(v['x'] - 40.85) < 1e-6 and abs(v['y'] - 3.25) < 1e-6]
    assert len(lv) == 1 and lv[0]['span'] == ['L5-VCC3V3', 'Bottom Layer'] and (lv[0]['size'], lv[0]['hole']) == (0.3, 0.15)
    r80_via = {'net': 'VCC3V3', 'from': [40.85, 3.25], 'to': [40.85, 3.15], 'size': 0.3, 'hole': 0.15,
               'span': ['L5-VCC3V3', 'Bottom Layer']}
    lv[0]['y'] = 3.15
    # nothing else of R80's net copper may be left behind: the N$LD0B track end (40.85, 4.55) stays inside R80-2
    t_ld = [t for t in M['tracks'] if t['net'] == 'N$LD0B' and t['layer'] == 'Bottom Layer' and
            C.pad_seg(r80['2'], (t['x1'], t['y1'], t['x2'], t['y2'])) <= t['w'] / 2 + 1e-6]
    assert len(t_ld) == 1, t_ld
    parts = [
        {'ref': 'X3', 'from': {'layer': 'Bottom', 'rot': 90.0, 'origin': list(X3_FROM['origin']), 'pads': frm},
         'to': {'layer': 'Bottom', 'rot': 270.0, 'origin': list(X3_TO['origin']), 'pads': to},
         'NameOn': c3['NameOn'], 'CommentOn': c3['CommentOn'], 'pattern': c3['pattern'],
         'nets': {n: x3[n]['net'] for n in sorted(x3)}, 'orient_pads': ['1', '8'], 'body_box': X3_BODY,
         'pad_extent': [round(v, 4) for v in ext]},
        {'ref': 'R80', 'from': {'layer': 'Bottom', 'rot': 90.0, 'pads': rfrm},
         'to': {'layer': 'Bottom', 'rot': 90.0, 'pads': rto},
         'NameOn': c80['NameOn'], 'CommentOn': c80['CommentOn'], 'pattern': c80['pattern'],
         'nets': {n: r80[n]['net'] for n in sorted(r80)}, 'orient_pads': ['1', '2'], 'vias_moved': [r80_via]},
    ]
    say('X3: Bottom rot 90 -> 270, pad 1 %s, pad 8 %s; R80 pads %s, laser (40.85, 3.25) -> (40.85, 3.15)' % (
        to['1'], to['8'], rto))

    # ---- rip set ----------------------------------------------------------------------------------------------------
    rip = {'remove': [], 'remove_vias': []}
    bt = collections.Counter(json.dumps(t, sort_keys=True) for t in base['tracks'])
    for net, layer, x1, y1, x2, y2 in RIP_TRACKS:
        r = {'net': net, 'layer': layer, 'x1': x1, 'y1': y1, 'x2': x2, 'y2': y2, 'w': 0}
        hits = [t for t in base['tracks'] if t['net'] == net and t['layer'] == layer and (
            (abs(t['x1'] - x1) < 1e-4 and abs(t['y1'] - y1) < 1e-4 and abs(t['x2'] - x2) < 1e-4 and abs(t['y2'] - y2) < 1e-4) or
            (abs(t['x1'] - x2) < 1e-4 and abs(t['y1'] - y2) < 1e-4 and abs(t['x2'] - x1) < 1e-4 and abs(t['y2'] - y1) < 1e-4))]
        assert len(hits) == 1, ('rip track', r, hits)
        t = copy.deepcopy(hits[0])
        assert bt[json.dumps(t, sort_keys=True)] == 1
        assert len(emit_track_hits(base['tracks'], t)) == 1, ('emit match', t)
        assert len(rc_track_hits(base['tracks'], t)) == 1, ('route_check match', t)
        rip['remove'].append(t)
    for net, x, y, fr, to_ in RIP_VIAS:
        hits = [v for v in base['vias'] if v['net'] == net and abs(v['x'] - x) < 1e-4 and abs(v['y'] - y) < 1e-4 and
                v['span'][0] == fr and v['span'][-1] == to_]
        assert len(hits) == 1, ('rip via', net, x, y, fr, to_, hits)
        v = copy.deepcopy(hits[0])
        assert len(emit_via_hits(base['vias'], v)) == 1, ('emit via match', v)
        rip['remove_vias'].append(v)
    # route_check removes vias by net/centre/hole whatever the span: every via it would catch must be in the rip set
    for v in rip['remove_vias']:
        for h in rc_via_hits(base['vias'], v):
            assert any(h == r for r in rip['remove_vias']), ('route_check would also remove', h)
    say('rip set: %d tracks, %d vias' % (len(rip['remove']), len(rip['remove_vias'])))

    # ---- keep-outs --------------------------------------------------------------------------------------------------
    ko = {'layer': 'Bottom Layer', 'grow_gate': KEEPOUT_GROW,
          'restrict': ['tracks', 'arcs', 'vias', 'fills', 'regions'], 'exempt': 'X3 own pads',
          'areas': {k: [round(v, 4) for v in b] for k, b in KEEPOUTS.items()},
          'source': 'Hirose DM3 catalogue p.9 no-trace areas from the drawing datums (#8, contact-pad inner edge), '
                    'board frame at origin (44.075, 11.455) rot 270; design_2026-12-04.json'}
    for k, b in KEEPOUTS.items():
        g = [b[0] - KEEPOUT_GROW, b[1] - KEEPOUT_GROW, b[2] + KEEPOUT_GROW, b[3] + KEEPOUT_GROW]
        inside = [p['pad'] for p in x3.values() if p['x'] + p['w'] / 2 > g[0] and p['x'] - p['w'] / 2 < g[2] and
                  p['y'] + p['h'] / 2 > g[1] and p['y'] - p['h'] / 2 < g[3]]
        say('keep-out %s %s: X3 pads touching it (exempt) %s' % (k, b, inside or 'none'))

    # ---- models -----------------------------------------------------------------------------------------------------
    R = copy.deepcopy(M)
    rk = collections.Counter(json.dumps(t, sort_keys=True) for t in rip['remove'])
    R['tracks'] = [t for t in R['tracks'] if not rk[json.dumps(t, sort_keys=True)]]
    rvk = {json.dumps(v, sort_keys=True) for v in rip['remove_vias']}
    R['vias'] = [v for v in R['vias'] if json.dumps(v, sort_keys=True) not in rvk]
    assert len(R['tracks']) == len(M['tracks']) - len(rip['remove'])
    assert len(R['vias']) == len(M['vias']) - len(rip['remove_vias'])
    CA = json.load(open(COMPS))
    n = 0
    for c in CA['comps']:
        if c['ref'] == 'X3':
            assert (c['layer'], c['rot']) == ('BOTTOM', 90.0)
            c['rot'] = 270.0
            n += 1
    assert n == 1
    # X3's body outline for body_check: the rot-90 entry turned with the part (the same 180-degree map), checked against
    # the design numbers; written as body_mech_x3.json (tools/body_mech.json with X3 re-derived, for the post-apply
    # comps_from_board.py run) and put into comps_after.json's 'mech'
    BM = json.load(open(os.path.join(REV, 'tools', 'body_mech.json')))
    m = BM['X3']
    assert (m['layer'], m['rot'], m['pattern']) == ('BOTTOM', 90, 'DM3D-SF') and m['pad_ext'] == CA['mech']['X3']['pad_ext']
    sx, sy = X3_TO['origin'][0] + X3_FROM['origin'][0], X3_TO['origin'][1] + X3_FROM['origin'][1]

    def turn(b):
        return [round(sx - b[2], 4), round(sy - b[3], 4), round(sx - b[0], 4), round(sy - b[1], 4)]
    pe, bodies = turn(m['pad_ext']), [turn(b) for b in m['bodies']]
    pe = [round(v, 4) for v in ext]                 # the turned model's own pad extent (0.0001 mm board rounding)
    offs = [[round(b[i] - pe[i], 4) for i in range(4)] for b in bodies]
    assert max(abs(a - b) for a, b in zip(bodies[0], X3_BODY)) < 1e-3, bodies
    assert max(abs(a - b) for a, b in zip(offs[0], [0.50, 0.425, -0.50, -0.375])) < 1e-3, offs
    m2 = dict(m, pad_ext=pe, bodies=bodies, offs=offs, off=offs[0], rot=270)
    BM['X3'] = m2
    BM['_note'] = BM['_note'] + ' | 2026-12-06 x3_rot: X3 re-derived for Bottom rot 270 (tools/route/x3_rot/build.py).'
    CA['mech']['X3'] = {kk: v for kk, v in m2.items()}
    say('X3 body (rot 270): %s, pad extent %s, offsets %s' % (bodies[0], pe, offs[0]))

    def dump(o, name, **kw):
        with open(os.path.join(HERE, name), 'w', newline='\n') as f:
            json.dump(o, f, **kw)
    dump(parts, 'parts.json', indent=1)
    dump(rip, 'rip.json', indent=1)
    dump(ko, 'keepouts.json', indent=1)
    dump(M, 'model_parts.json')
    dump(R, 'model_rip.json')
    dump(CA, 'comps_after.json', indent=0)
    dump(BM, 'body_mech_x3.json', indent=1)
    say('wrote parts.json, rip.json, keepouts.json, model_parts.json, model_rip.json, comps_after.json')
    say('BUILD PASS')


if __name__ == '__main__':
    main()
