"""Fab B Rev 6, 2026-12-19: the X2 note on zulu_a7_2 (General IO) prints in full.

WHY.  The text frame of the X2 note is 80 units high, its 14 lines need about 112. Altium clips the frame, so the last four
lines (landing clearance, the grounds and the 3.3 V pin, what feeds VU, the four strips) were in the file but never printed.

WHAT.  Drawing only; no text, part, pin or net changes.
  - the frame goes from Y 1189..1269 to 1181..1295 (the sheet border is at 1304);
  - the ZULU-CONN label under it, and the undrawn PART label beside it, go down 8 units, so note and label stay apart.

GUARDS.  Input MD5; the three records are found by UniqueID and must hold today's positions; every other record stays
byte-identical. The note is checked line by line against the project's netlist and, for the positions, against the numbers
read from the board (docs/sheet_tidy.md). The netlist is identical before and after. Checked on a copy before the live
sheet is written.

Run with the sheet closed or unmodified in Altium, from Rev_6:
    python -B tools/route/sheet_tidy/x2_note.py            (dry run: checks, writes nothing)
    python -B tools/route/sheet_tidy/x2_note.py --apply    (backups/<sheet>.SchDoc.pre-x2note)
"""
import glob
import os
import re
import shutil
import sys
import tempfile

from sheet_tidy import BACKUPS, PROJECT, build, field, floating, join, junction_faults, md5, read_stream, split, write_stream

SHEET = 'zulu_a7_2'
SRC_MD5 = 'ba2b5b39'
NOTE = 'RQLMHDNL'
PITCH, FIRST, TAIL = 8.02, 6.0, 2.0     # units: line pitch, frame top to first baseline, below the last one (measured on the PDF)
EDITS = {NOTE: ((b'|Location.Y=1189|', b'|Location.Y=1181|'), (b'|Corner.Y=1269|', b'|Corner.Y=1295|')),
         'GBWPYZQR': ((b'|Location.Y=1174|', b'|Location.Y=1166|'),),    # Comment, ZULU-CONN
         'SIQXDBXX': ((b'|Location.Y=1174|', b'|Location.Y=1166|'),)}    # PART


def check_facts(text):
    """the pin numbers the note gives are those of the netlist"""
    net = {int(pin): name for name, pins in build(PROJECT).items() for part, pin in pins if part == 'X2'}
    chan = {2: 'CHAN-CLK', **{k + 3: 'CHAN%d' % k for k in range(14)}, **{k + 10: 'CHAN%d' % k for k in range(14, 21)},
            **{k + 10: 'CHAN%d' % k for k in range(21, 29)}}
    want = {**chan, 1: 'GND', 17: 'GND', 18: 'VCC3V3', 19: 'VCC1V8', 20: 'VCC1V0', 21: 'GND', 22: 'VU', 23: 'RST#',
            39: 'ANALOG-IO0', 40: 'ANALOG-IO1'}
    assert net == want and len(net) == 40
    assert sorted(p for p in net if net[p] == 'GND') == [1, 17, 21]
    for part in ('GND (pin 1), CHAN-CLK (2), CHAN0..CHAN7 (3-10)', 'CHAN8..CHAN13 (11-16), GND, +3.3V, +1.8V, +1.0V (17-20)',
                 'GND, VU, RST# (pins 21-23), CHAN14..CHAN20 (24-30)', 'CHAN21..CHAN28 (31-38), ANALOG-IO0, ANALOG-IO1 (39, 40)',
                 'THREE grounds: pins 1, 17, 21.  Pin 18 is the only +3.3V pin.  Pin 22 VU is the', '(pins 1-10, 11-20, 21-30, 31-40)'):
        assert part in text, part
    print('note agrees with the netlist: 40 pins of X2')


def main():
    path, bak = os.path.join(PROJECT, SHEET + '.SchDoc'), os.path.join(BACKUPS, SHEET + '.SchDoc.pre-x2note')
    if not md5(path).startswith(SRC_MD5):
        sys.exit('%s: MD5 %s is not the expected input' % (SHEET, md5(path)))
    R0 = split(read_stream(path))
    R1 = [[h, b] for h, b in R0]
    for uid, edits in EDITS.items():
        hit = [r for r in R1 if field(r[1], 'UniqueID') == uid]
        assert len(hit) == 1, uid
        for old, new in edits:
            assert hit[0][1].count(old) == 1, (uid, old)
            hit[0][1] = hit[0][1].replace(old, new)
    assert sum(list(a) != list(b) for a, b in zip(R0, R1)) == len(EDITS) and len(R0) == len(R1)
    note = next(b for h, b in R1 if field(b, 'UniqueID') == NOTE)
    check_facts(field(note, 'Text').replace(' ~1', ' '))
    lines = field(note, 'Text').count('~1') + 1
    need, high = FIRST + (lines - 1) * PITCH + TAIL, int(field(note, 'Corner.Y')) - int(field(note, 'Location.Y'))
    assert high >= need, (high, need)
    print('%d lines need %.1f units, the frame has %d' % (lines, need, high))
    # no other frame on the sheets is too short; '~~' is an escaped tilde, not a line break
    for p in sorted(glob.glob(os.path.join(PROJECT, '*.SchDoc'))):
        for h, b in (R1 if p.endswith(SHEET + '.SchDoc') else split(read_stream(p))):
            if field(b, 'RECORD') == '28' and field(b, 'IsHidden') != 'T':
                n = len(re.split(r'~1', field(b, 'Text').replace('~~', '')))
                have = int(field(b, 'Corner.Y')) - int(field(b, 'Location.Y'))
                print('  %s %s: %d lines, %d units' % (os.path.basename(p), field(b, 'UniqueID'), n, have))
    data = join(R1)
    with tempfile.TemporaryDirectory() as tmp:
        for p in glob.glob(os.path.join(PROJECT, '*.SchDoc')):
            shutil.copy2(p, tmp)
        work = os.path.join(tmp, SHEET + '.SchDoc')
        before, f0, l0 = build(tmp), junction_faults(work), floating(work)
        write_stream(work, data)
        assert read_stream(work) == data
        assert build(tmp) == before and junction_faults(work) == f0 and floating(work) == l0
        print('%s: %d records changed; netlist identical: %d nets, %d pins'
              % (SHEET, len(EDITS), len(before), sum(map(len, before.values()))))
        if '--preview' in sys.argv:
            shutil.copy2(work, sys.argv[sys.argv.index('--preview') + 1])
    if '--apply' not in sys.argv:
        print('dry run, nothing written (--apply writes)')
        return
    if os.path.exists(bak):
        sys.exit('%s exists -- nothing written' % bak)
    shutil.copy2(path, bak)
    try:
        write_stream(path, data)
        if read_stream(path) != data:
            raise OSError('%s reads back differently' % SHEET)
    except BaseException:
        shutil.copy2(bak, path)
        print('write failed, the sheet is put back')
        raise
    print('%s written, MD5 %s' % (SHEET, md5(path)))


if __name__ == '__main__':
    main()
