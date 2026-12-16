"""Rev 3 fabrication packager on a synthetic board (2026-12-16). NOT a release: the notes go to reltools_test/out, no
zip is made, main() is only run to show that it stops on its PENDING pins.

Real: Rev 2's released board, its CAM files and its package (read only; the Rev 3 PcbDoc is still the same board).
Synthetic: X3's pads from pattern.py, C3/C12/C146/R80 nudged 0.5 mm, the REV3 silkscreen mark, one L5-Bottom laser in
X3-4, and both gates fed by synth.py. Counts and via lists in the text are therefore NOT the final ones.

    python -B test_fabnotes.py > test_fabnotes.txt      exit 0 = every expectation met
"""
import contextlib
import copy
import io
import os
import re
import sys

from synth import BG, MG, OUT, ROOT, P, XF, YC, clean, feed, state

import fab_facts as F  # noqa: E402
import package_fabrication_release as R  # noqa: E402

bad = []


def expect(ok, what):
    print('   %s  %s' % ('met   ' if ok else 'NOT MET', what))
    if not ok:
        bad.append(what)


def refused(what, f, *words):
    try:
        f()
    except (ValueError, RuntimeError) as e:
        expect(all(w in str(e) for w in words), '%s: refused (%s)' % (what, str(e)[:200]))
    else:
        expect(False, what + ': refused')


os.makedirs(OUT, exist_ok=True)
text = io.StringIO()
with contextlib.redirect_stdout(text):
    sys.argv = ['package_fabrication_release.py']
    refused_text = []
    try:
        R.main()
    except ValueError as e:
        refused_text.append(str(e))
expect(bool(refused_text) and ("still Rev 2's board" in refused_text[0] or 'PENDING' in refused_text[0]),
       'main() on the present board stops before writing: %s' % refused_text)

rev2_out = os.path.join(R.REV2, 'Asar_feather.PrjPcb', 'Project Outputs for asar_feather')
R.OUTPUTS = F.OUTPUTS = rev2_out
R.DRC = os.path.join(rev2_out, 'Design Rule Check - asar_feather.drc')
if R.md5(R.PCB) == R.REV2_PCB_MD5:
    keep, R.REV2_PCB_MD5 = R.REV2_PCB_MD5, '0'
    text = io.StringIO()
    with contextlib.redirect_stdout(text):
        refused_text = []
        try:
            R.check_pins()
        except ValueError as e:
            refused_text.append(str(e))
    R.REV2_PCB_MD5 = keep
    print(text.getvalue())
    expect('PENDING' in refused_text[0] and 'EXPECTED_MICROVIA_TOTAL = 1377' in text.getvalue() and
           '"RoundHoles-Plated.TX3": {"02": (0.15, 315)}' in text.getvalue(),
           "pending pins: the measured values are printed (here Rev 2's): %s" % refused_text)

changed, same = R.changed_since_rev2(R.packaged_bytes)
expect(not changed and len(same) == len(R.FILE_WORDS), "Rev 2's CAM files against Rev 2's package: no image changed")
refused("Rev 2's CAM files in a Rev 3 package", lambda: R.check_changed(changed), 'must')
refused('a changed outline', lambda: R.check_changed(['GBL', 'GBS', 'GBP', 'GTO', 'GM']), 'must not change')
changed = ['G1', 'G2', 'G3', 'G4', 'GBL', 'GBS', 'GTO', 'GBP', 'RoundHoles-Plated.TX9', 'RoundHoles-Plated.TX10']
R.check_changed(changed)
same = [k for k in R.FILE_WORDS if k not in changed]

M, D = state()
feed(M, D)
BG.OUT = OUT
BG.gate('synthetic.PcbDoc', out=OUT, quiet=True)
holes = BG.mounting_holes()
mating = MG.gate('synthetic.PcbDoc', out=OUT, quiet=True)

real, pads, box = F.read_board, {}, P.board(XF, YC)['pads']


def read_board(path=None):
    """Rev 2's board as it is; the Rev 3 path with the synthetic X3 and the four nudged parts"""
    B = real(R.REV2_PCB)
    if path is None or os.path.normpath(path) != os.path.normpath(R.PCB):
        return B
    B = copy.deepcopy(B)
    for p in B['pads']:
        dx, dy = {'C3': (-0.5, 0), 'C12': (0, -0.5), 'C146': (-0.5, 0), 'R80': (0, -0.5)}.get(p['ref'], (0, 0))
        p['x'], p['y'] = p['x'] + dx, p['y'] + dy
        if p['ref'] == 'X3':
            b = box[p['pad']]
            p['x'], p['y'] = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
            w, h = (b[2] - b[0], b[3] - b[1]) if round(p['rot']) % 180 == 0 else (b[3] - b[1], b[2] - b[0])
            p.update(sx=w, sy=h, size={k: (w, h, 2) for k in ('Top', 'Mid', 'Bottom')})
    return B


F.read_board = R.fab_facts.read_board = read_board
B = read_board(R.PCB)
facts = F.measure(R.PCB)
facts['via_in_pad'] = [e for e in facts['via_in_pad'] if e['ref'] != 'X3'] + [
    dict(next(e for e in facts['via_in_pad'] if e['span'] == 'L5-Bot'), ref='X3', pad=n) for n in ('1', '4')]
import olefile  # noqa: E402


class Ole:
    """the board's text stream with the silkscreen mark that the Rev 3 place script writes"""
    def __init__(self, path):
        self.f = olefile_real(path)

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.f.close()

    def __getattr__(self, name):
        return getattr(self.f, name)

    def openstream(self, name):
        data = self.f.openstream(name).read()
        return io.BytesIO(data.replace(b'REV2', MARK) if name == 'Texts6/Data' else data)


olefile_real = olefile.OleFileIO
drc = R.read_drc()


def notes():
    real_ole, olefile.OleFileIO = olefile.OleFileIO, Ole
    try:
        return R.build_notes(facts, drc, R.sha256(R.PCB), R.md5(R.PCB), os.path.basename(R.DEFAULT_CSV), mating, holes,
                             changed, same)
    finally:
        olefile.OleFileIO = real_ole


MARK = b'REV2'
refused('a board whose silkscreen still says REV2', notes, 'REV3')
MARK = b'REV3'
lines = notes()
B2 = real(R.REV2_PCB)
B3 = copy.deepcopy(B2)
B3['vias'].append(dict(net='TEST', x=29.33, y=6.85, size=0.30, hole=0.15, span=('L2-GND', 'L3-SIG')))
refused('a new via beside the U1 field (Q6)', lambda: R.q6_strips(B2, B3, facts, 'new board'), 'set Q6_STRIPS', '29.330')
R.Q6_STRIPS = ('new board', 0.0801)
expect(R.q6_strips(B2, B3, facts, 'new board') == "this data's L2 Gerber (G1)", 'Q6 re-measured on this board: accepted')
path = os.path.join(OUT, os.path.basename(R.DEFAULT_NOTE))
with open(path, 'wb') as f:
    f.write(('\r\n'.join(lines) + '\r\n').encode('ascii'))
R.validate_note(path, R.sha256(R.PCB))
flat = ' '.join(' '.join(lines).split())
for s in ('ASAR A7 FEATHER REV 3 - PCBWAY FABRICATION NOTES', 'silkscreen "ASAR A7" and "REV3"',
          'now stands 0.20 mm PAST that edge', 'front shell pads are 0.30 mm and its contact pads 0.65 mm inside it',
          'Moved for it: C3, C12, C146, R80 (assembly CPL)', '5.0 mm at B, 4.7 mm at A, 3.7 mm at C and D',
          'at least 0.810 mm from a non-plated hole wall', 'X3 has L5-Bottom lasers in pads 1, 4 (VIA-IN-PAD)',
          'overhangs it by 0.20 mm (up to 0.50 mm',
          'Same image: Top copper (GTL)', 'Asar_Feather_Rev3_VIA_IN_PAD.csv'):
    expect(s in flat, 'notes say: ' + s)
expect(not re.search(r'Rev2_|"REV2"|5 mm across', flat), 'no Rev 2 file name, mark or 5 mm fastener text left')
expect(all(len(s) <= 100 for s in lines), 'longest line %d' % max(len(s) for s in lines))
expect(not os.path.exists(os.path.join(ROOT, 'fabrication')) or not os.listdir(os.path.join(ROOT, 'fabrication')),
       'nothing written to Rev_3/fabrication')
print('\n%s' % ('ALL FABRICATION NOTE TESTS PASS' if not bad else 'FAILED: ' + '; '.join(bad)))
clean()
sys.exit(1 if bad else 0)
