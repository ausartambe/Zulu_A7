"""Rev 3 release gates on synthetic boards (2026-12-16): the Molex 503398-1892 at X3 must pass, and a turned, shifted or
wrong socket must stop the release. No KiCad, no PcbDoc, nothing written outside reltools_test/out.

    python -B test_gates.py > test_gates.txt          exit 0 = every expectation met
"""
import json
import sys

from synth import BG, MG, OUT, board, clean, run, state, x3

bad = []


def expect(ok, what):
    print('   %s  %s' % ('met   ' if ok else 'NOT MET', what))
    if not ok:
        bad.append(what)


def lines(text, *keys):
    for t in text.splitlines():
        if any(k in t for k in keys):
            print('   |', t[:330])


def case(name, M, D, keys=('X3', 'GATE: ')):
    print('== ' + name)
    res, mt, err, bt = run(M, D)
    lines(mt, *keys)
    lines(bt, 'FAIL', 'hole C Bottom', 'hole D Bottom', 'GATE: ')
    x3_fail = [t for t in mt.splitlines() if t.startswith('MATING GATE FAIL X3')]
    return res, x3_fail, err, bt


M0, D0 = state(aside=False)
res, xf, err, bt = case('T0 as it is (nothing moved yet: C3, C12, C146 and R80 still in the way)', M0, D0)
expect(res is None and err is not None, 'both gates refuse the board while parts sit in the socket')

M, D = state()
res, xf, err, bt = case('design position, the four parts set aside', M, D)
expect(res is not None and not xf and res['X3']['ok'], 'mating gate PASS, X3 ok')
expect(err is None, 'body gate PASS')
R = (res or {}).get('X3', {})
print('   X3:', {k: R.get(k) for k in ('side', 'angle', 'dir_compass', 'edge_word', 'edge_span', 'face_out', 'grip_out',
                                        'pad_edge', 'fit_residual', 'mirror_residual')})
expect(R.get('face_out') == [0.2, 0.2] and R.get('grip_out') == 6.4 and R.get('pad_edge', [0])[0] == 0.3,
       'front 0.20 past the edge, ejected card 6.40 past it, nearest pad 0.30 inside')
expect(R.get('mirror_residual', 0) > 1.0, 'the mirror image of the land pattern is far off (residual > 1 mm)')
expect(MG.opening_edge(res, 'X3')[0] == 'right', "opening_edge() gives 'right' for the notes")
H = BG.mounting_holes(OUT)
dia = {n + ' ' + s: H[n][s]['dia'] for n in H for s in H[n]}
print('   round hardware, mm:', dia, ' X3 at', {n: H[n]['Bottom']['x3'] for n in 'CD'})
expect(dia == {'A Top': 5.0, 'A Bottom': 4.7, 'B Top': 5.0, 'B Bottom': 5.0, 'C Top': 5.0, 'C Bottom': 3.7,
               'D Top': 5.0, 'D Bottom': 3.7}, 'fastener diameters: C and D Bottom 3.7 (3.8 at C alone), A 4.7, the rest 5.0')
print('   ' + BG.hardware_text(H))

res, xf, err, bt = case('X3 turned 180 degrees about its origin', *x3(M, D, turn=True))
expect(res is None and any('faces west, INTO the board' in t for t in xf), 'mating gate FAIL: opening faces into the board')
expect(err is not None, 'body gate FAIL (rotation is not the one body_mech.json was derived for)')

res, xf, err, bt = case('X3 moved 1 mm inboard', *x3(M, D, dx=-1.0))
expect(res is None and any('mating face -0.80' in t for t in xf), 'mating gate FAIL: housing front 0.80 mm inside the edge')

for dx, ok in ((0.0004, True), (0.0010, False), (0.0500, False)):
    res, xf, err, bt = case('X3 moved %.4f mm toward the edge (pads %.4f inside)' % (dx, 0.30 - dx), *x3(M, D, dx=dx))
    expect((res is not None) == ok and (ok or any('pad_edge_min' in t for t in xf)),
           'rounding passes' if ok else 'mating gate FAIL on pad_edge_min')
for dx, ok in ((-0.19, True), (-0.21, False)):
    res, xf, err, bt = case('X3 moved %.2f mm inboard (front %+.2f)' % (-dx, 0.2 + dx), *x3(M, D, dx=dx))
    expect(not any('mating face' in t for t in xf) == ok, 'face window %s' % ('holds' if ok else 'FAILs'))

print('== reversed card (drawing note 9): a part placed beside the housing on the hole D side')
M2, D2 = x3(M, D)
ps = [p for p in M2['pads'] if p['ref'] == 'C142']
cx, cy = sum(p['x'] for p in ps) / len(ps), sum(p['y'] for p in ps) / len(ps)
for p in ps:
    p['x'], p['y'] = round(p['x'] - cx + 45.8, 4), round(p['y'] - cy + 18.6, 4)
res, xf, err, bt = case('   C142 at (45.80, 18.60)', M2, D2)
expect(res is None and any('reversed card' in t and 'C142' in t for t in xf), 'mating gate FAIL: C142 in the reversed-card strip')

print('== the old socket: table and body model must not accept a Hirose on Rev 3')
M3, D3 = json.load(open(BG.os.path.join(BG.HERE, 'route', 'x3_molex', 'model_base.json'))), state(aside=False)[1]
for c in D3['comps']:
    if c['ref'] == 'X3':
        c['pattern'] = 'DM3D-SF'
res, xf, err, bt = case('   Rev 2 board (DM3D-SF) under the Rev 3 tables', M3, D3)
expect(err is not None and 'DM3D-SF' in bt, 'body gate FAIL: body_mech.json expects MOLEX-503398-1892')

print('== Level 1: the exception covers X3 at C and D Bottom only')
M4, D4 = x3(M, D)
M4['vias'].append({'net': 'TEST', 'x': 48.26, 'y': 4.75, 'size': 0.30, 'hole': 0.15, 'span': ['L5-VCC3V3', 'Bottom Layer']})
res, xf, err, bt = case('   a foreign via land 2.06 mm from hole C on the Bottom', M4, D4)
expect(err is not None and 'via TEST' in bt, 'body gate FAIL: foreign copper in the keepout')
res, xf, err, bt = case('   X3 0.10 mm toward hole D', *x3(M, D, dy=0.10))
expect(err is not None and 'closer than the 2.00 mm' in bt, 'body gate FAIL: X3 under the 2.00 mm floor')
M5, D5 = x3(M, D)
next(c for c in D5['comps'] if c['ref'] == 'X3')['pattern'] = 'SOMETHING-ELSE'
res, xf, err, bt = case('   another footprint at X3', M5, D5)
expect(err is not None and 'inside the 2.50 mm fastener keepout' in bt, 'no exception for another footprint')

print('\n%s' % ('ALL GATE TESTS PASS' if not bad else 'FAILED: ' + '; '.join(bad)))
clean()
sys.exit(1 if bad else 0)
