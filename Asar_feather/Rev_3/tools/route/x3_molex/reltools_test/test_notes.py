"""Rev 3 assembly BOM / CPL / notes on a synthetic board (2026-12-16). NOT a release: everything goes to
reltools_test/out, no zip is made, and validate() is expected to stop at its last step, the missing fabrication zip.

Real: the Rev 3 PcbDoc and schematics (read only; on 2026-12-16 still identical to Rev 2) and fab_facts.json (Rev 2's
copper census). Synthetic: X3 with the Molex pads of pattern.py and the Molex part number; C3, C12, C146 and R80 each
nudged 0.5 mm so that they count as moved; both gates fed by synth.py. The four nudged places and the copper counts in the
text are therefore NOT the final ones.

    python -B test_notes.py > test_notes.txt          exit 0 = every expectation met
"""
import json
import os
import re
import sys

from synth import BG, MG, OUT, TOOLS, P, XF, YC, clean, feed, state

import generate_pcbway_assembly as G  # noqa: E402

bad = []


def expect(ok, what):
    print('   %s  %s' % ('met   ' if ok else 'NOT MET', what))
    if not ok:
        bad.append(what)


def refused(what, f, *words):
    try:
        f()
    except (ValueError, RuntimeError) as e:
        expect(all(w in str(e) for w in words), '%s: refused (%s)' % (what, str(e)[:160]))
    else:
        expect(False, what + ': refused')


os.makedirs(OUT, exist_ok=True)
M, D = state()
feed(M, D)
BG.OUT = OUT
BG.gate('synthetic.PcbDoc', out=OUT, quiet=True)
G.MATING.update(MG.gate('synthetic.PcbDoc', out=OUT, quiet=True))
G.ASSEMBLY = OUT

components, pads = G.read_board()
parts = G.schematic_parts()
for ref, (dx, dy) in {'C3': (-0.5, 0), 'C12': (0, -0.5), 'C146': (-0.5, 0), 'R80': (0, -0.5)}.items():
    for p in pads:
        if p['ref'] == ref:
            p['x'], p['y'] = p['x'] + dx, p['y'] + dy
box = P.board(XF, YC)['pads']
for p in pads:
    if p['ref'] == 'X3':
        b = box[p['pad']]
        p.update(x=(b[0] + b[2]) / 2, y=(b[1] + b[3]) / 2, sx=b[2] - b[0], sy=b[3] - b[1], round=False)
print('X3 in the schematic now: %s %s' % (parts['X3']['params'].get('MANF'), parts['X3']['params'].get('MANF#')))
old_parts = {k: (parts['X3']['params'].get('MANF'), parts['X3']['params'].get('MANF#')) for k in ('X3',)}
refused_geometry = G.component_geometry(components, pads)
if components['X3']['PATTERN'] != G.X3_PATTERN:
    refused('the board with the Hirose footprint', lambda: G.check_reflow_limits(G.make_bom(parts, refused_geometry),
                                                                                refused_geometry), 'footprint')
components['X3']['PATTERN'] = G.X3_PATTERN
parts['X3']['fp'] = G.X3_PATTERN
geometry = G.component_geometry(components, pads)
if old_parts['X3'][1] != G.X3_MPN:
    refused('the Molex footprint with the old part number', lambda: G.check_reflow_limits(G.make_bom(parts, geometry),
                                                                                         geometry), 'PROCESS_SPEC')
parts['X3']['params'].update({'MANF': 'Molex', 'MANF#': G.X3_MPN})
parts['X3']['params'].update({'Comment': G.X3_MPN, 'SPEC': 'microSD push-push, top mount, 0.5 A'})
bom = G.make_bom(parts, geometry)
G.check_exempt_words(geometry)
G.check_reflow_limits(bom, geometry)
if G.REV3_MOVED is None:
    refused('the pending list of moved parts', lambda: G.moved_parts(parts, geometry), 'PENDING', 'C146', 'X3')
G.REV3_MOVED = {'X3', 'C3', 'C12', 'C146', 'R80'}
facts = json.load(open(os.path.join(TOOLS, 'fab_facts.json'), encoding='utf-8'))
outputs = {'bom': G.write_bom(bom, parts, geometry), 'cpl': G.write_cpl(parts, geometry),
           'notes': G.write_notes(parts, geometry, bom, facts, {})}
refs = {}
for side in ('Top', 'Bottom'):
    outputs[side.lower()], refs[side] = G.write_drawing(side, parts, geometry)
G.check_against_rev2(G.read_csv(outputs['cpl']), G.read_csv(outputs['bom']))
refused('validate() without a fabrication package', lambda: G.validate(outputs, parts, geometry, bom, refs),
        'run the packager first')

keep = open(outputs['bom'], 'rb').read()
with open(outputs['bom'], 'wb') as f:
    f.write(keep.replace(b'microSD push-push, top mount', b'microSD push-pull, top mount'))
refused('a BOM that still describes a push-pull socket', lambda: G.validate(outputs, parts, geometry, bom, refs),
        'still describes')
with open(outputs['bom'], 'wb') as f:
    f.write(keep)
notes = open(outputs['notes'], encoding='utf-8').read()
flat = ' '.join(notes.split())
row = next(r for r in G.read_csv(outputs['bom']) if r['Designator'] == 'X3')
cpl = next(r for r in G.read_csv(outputs['cpl']) if r['Designator'] == 'X3')
print('BOM X3:', json.dumps(row))
print('CPL X3:', json.dumps(cpl))
for name, blob in (('notes', flat), ('BOM line', row['Your Instructions / Notes'])):
    expect('PS-503398-002-001' in blob, name + ': Molex specification named')
    expect('MEM2080-00-128-00-A' in blob, name + ': second source named')
    expect(re.search(r'250 C|230 C|Hirose precaution|2 reflow cycles', blob) is None, name + ': no Hirose rating left')
for text in ('card opening faces the right board edge', 'The housing front stands 0.20 mm PAST that edge',
             'front shell pads are 0.30 mm and its contact pads 0.65 mm inside it',
             '6.40 mm past the edge when ejected, 3.00 mm when locked and 2.10 mm when fully pushed in',
             'Contact 1 (SD-DAT2) is at the south end', '5.0 mm at B, 4.7 mm at A, 3.7 mm at C and D',
             'NOT approved yet', 'Route that edge free before assembly', 'X3 (503398-1892) must not be washed',
             'ASAR FEATHER REV 3 - PCBWAY ASSEMBLY NOTES', 'Asar_Feather_Rev3_PCBWay_Fabrication_'):
    expect(text in flat, 'notes say: ' + text)
expect(not re.search(r'Rev2_|REV2', flat), 'no Rev 2 file name left in the notes')
expect((cpl['Mid X'], cpl['Mid Y'], cpl['Layer'], cpl['Rotation']) == ('43.5850mm', '11.4300mm', 'Bottom', '270'),
       'CPL row of X3: 43.5850, 11.4300, Bottom, 270')


def moved(ref):
    rows = G.read_csv(outputs['cpl'])
    next(r for r in rows if r['Designator'] == ref)['Mid X'] = '1.0000mm'
    G.check_against_rev2(rows, G.read_csv(outputs['bom']))


refused('another part moved without being listed (C98)', lambda: moved('C98'), 'C98')
G.REV3_MOVED.add('C9')
refused('a listed part that did not move (C9)', lambda: G.moved_parts(parts, geometry), 'C9')
print('\n%s' % ('ALL NOTE TESTS PASS' if not bad else 'FAILED: ' + '; '.join(bad)))
clean()
sys.exit(1 if bad else 0)
