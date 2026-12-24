"""Fab B Rev 6, 2026-12-19: capacitor notes on zulu_a7_6 (FPGA Power) say what is fitted.

WHY.  Five notes quoted the bulk parts of Xilinx UG483 v1.14 Table 2-2 for the XC7A35T in CPG236 (1x47uF, VCCINT 1x100uF),
but the board fits 22uF 0805 parts and spreads them over each rail, three groups of them (C141-C143, C144, C145-C146)
without any note. The small parts (0.47uF, 4.7uF) already follow the table.

WHAT.  Text only; no part, pin, value or net changes.
  - the notes of VCCINT, VCCBRAM, VCCAUX, BANK 0 and BANK 14 name the fitted parts; VCCAUX takes the 6 pt font of the others
    and VCCBRAM goes up 2 units, off the wire it nearly touched;
  - the three bulk groups get a title;
  - one text frame lists the 22uF parts of each rail beside what UG483 asks.

GUARDS.  Input MD5; the five notes are found by UniqueID and today's text; every other record stays byte-identical, five
records are added at the end (Weight follows). The numbers in the texts are checked against the project: each listed
capacitor has the listed value and sits between the listed rail and GND, and no other FPGA Power capacitor is on the rail.
The netlist is identical before and after. Checked on a copy before the live sheet is written.

Run with the sheet closed or unmodified in Altium, from Rev_6:
    python -B tools/route/sheet_tidy/power_notes.py            (dry run: checks, writes nothing)
    python -B tools/route/sheet_tidy/power_notes.py --apply    (backups/<sheet>.SchDoc.pre-notes)
"""
import glob
import os
import random
import re
import shutil
import string
import sys
import tempfile

from sheet_tidy import BACKUPS, PROJECT, build, field, floating, join, junction_faults, md5, owner, read_stream, split, write_stream

SHEET = 'zulu_a7_6'
SRC_MD5 = {'zulu_a7_6': 'cfab44cf30768e2d0e6fd7318e29359c'}

# UniqueID: (text today, new text, capacitors the new text counts, their rail)
NOTES = {
    'GGNQSFHG': ('VCCINT -- 3x0.47uF, 1x100uF, 2x4.7uF (UG483 T2-2)', 'VCCINT -- 3x0.47uF, 2x4.7uF, 2x22uF (see note)',
                 'C89 C90 C91 C87 C88 C85 C140', 'VCC1V0'),
    'ERLWPMIX': ('VCCBRAM -- 1x0.47uF, 1x47uF (UG483 T2-2)', 'VCCBRAM -- 1x0.47uF, 1x22uF (see note)', 'C92 C86', 'VCC1V0'),
    'VPLGOVLT': ('VCCAUX -- 1x47uF, 1x4.7uF, 2x0.47uF', 'VCCAUX -- 2x0.47uF, 1x4.7uF, 1x22uF (see note)',
                 'C95 C96 C94 C93', 'VCC1V8'),
    'WFXEJRJN': ('BANK 0 VCCO -- 1x47uF (UG483 T2-2)', 'BANK 0 VCCO -- 1x22uF (see note)', 'C97', 'VCC3V3'),
    'OOSTOLNT': ('BANK 14 VCCO -- 4x0.47uF, 2x4.7uF, 1x47uF (UG483 T2-2)', 'BANK 14 VCCO -- 4x0.47uF, 2x4.7uF, 1x22uF (see note)',
                 'C107 C108 C109 C110 C99 C100 C98', 'VCC3V3'),
}
UNCHANGED = {'BANK 16 VCCO -- 4x0.47uF, 2x4.7uF (UG483 T2-2)': 'C111 C112 C113 C114 C101 C102',       # already right, counted too
             'BANK 34 VCCO -- 4x0.47uF, 2x4.7uF (UG483 T2-2)': 'C115 C116 C117 C118 C103 C104',
             'BANK 35 VCCO -- 4x0.47uF, 2x4.7uF (UG483 T2-2)': 'C119 C120 C121 C122 C105 C106'}
TITLES = [(128, 863, 'VCC1V0 BULK -- 3x22uF', 'C141 C142 C143', 'VCC1V0'),
          (122, 747, 'VCC1V8 BULK -- 1x22uF', 'C144', 'VCC1V8'),
          (288, 793, 'VCC3V3 BULK -- 2x22uF', 'C145 C146', 'VCC3V3')]
# rail: (22uF parts on this sheet, output capacitor of its regulator on the power sheet, UG483 bulk in uF). UG483 p.13 takes the
# regulator's own output capacitor for granted, so it is named but not counted.
BULK = {'VCC1V0': ('C85 C86 C140 C141 C142 C143', 'C84', 100 + 47),
        'VCC1V8': ('C93 C144', 'C82', 47),
        'VCC3V3': ('C97 C98 C145 C146', 'C80', 47 + 47)}
FRAME = (315, 560, 815, 608)
LINES = ['NOTE -- BULK CAPACITORS: 22uF 0805 parts stand in for the 47uF and 100uF of UG483 Table 2-2 (XC7A35T-CPG236).',
         'VCC1V0: C85 C86 C140-C143, 6x22uF = 132uF. UG483: VCCINT 100uF + VCCBRAM 47uF.',
         'VCC1V8: C93 C144, 2x22uF = 44uF. UG483: VCCAUX 47uF.',
         'VCC3V3: C97 C98 C145 C146, 4x22uF = 88uF. UG483: bank 0 47uF + one 47uF for banks 14/16/34/35.',
         'Nominal values, without the 22uF at each regulator output (C84, C82 and C80 on sheet 2).',
         'The 0.47uF and 4.7uF counts are those of the table.']


def capacitors(project):
    """designator: (value, sheet) of every capacitor in the project"""
    out = {}
    for path in glob.glob(os.path.join(project, '*.SchDoc')):
        R = split(read_stream(path))
        name = {owner(b): field(b, 'Text') for h, b in R if field(b, 'RECORD') == '34'}
        for h, b in R:
            if field(b, 'RECORD') == '41' and field(b, 'Name') == 'Comment' and re.fullmatch(r'C\d+', name.get(owner(b)) or ''):
                out[name[owner(b)]] = (field(b, 'Text'), os.path.splitext(os.path.basename(path))[0])
    return out


def check_facts(project, sheet):
    caps, nets = capacitors(project), build(project)
    on = {}
    for net, pins in nets.items():
        for part, pin in pins:
            on.setdefault(part, set()).add(net)
    counted = []

    def check(text, parts, rail):
        want = {v: int(n) for n, v in re.findall(r'(\d+)x([\d.]+uF)', text)}
        have = {}
        for c in parts.split():
            assert on[c] == {rail, 'GND'}, (c, on[c], rail)
            assert caps[c][1] == sheet, (c, caps[c])
            have[caps[c][0]] = have.get(caps[c][0], 0) + 1
        assert want == have, (text, have)
        counted.extend(parts.split())
    for old, new, parts, rail in NOTES.values():
        check(new, parts, rail)
    for text, parts in UNCHANGED.items():
        check(text, parts, 'VCC3V3')
    for x, y, text, parts, rail in TITLES:
        check(text, parts, rail)
    assert len(counted) == len(set(counted)) and set(counted) == {c for c, v in caps.items() if v[1] == sheet}
    for (rail, (parts, out, ask)), line in zip(BULK.items(), LINES[1:4]):
        parts = parts.split()
        assert set(parts) == {c for c, v in caps.items() if v == ('22uF', sheet) and rail in on[c]}
        assert line.startswith(rail + ': ') and on[out] == {rail, 'GND'} and out in LINES[4]
        assert caps[out] == ('22uF', sheet[:-1] + '1')
        listed = re.sub(r'C(\d+)-C(\d+)', lambda m: ' '.join('C%d' % k for k in range(int(m[1]), int(m[2]) + 1)),
                        line[len(rail) + 2:].split(',')[0]).split()
        assert listed == parts and '%dx22uF = %duF' % (len(parts), 22 * len(parts)) in line
        assert sum(int(v) for v in re.findall(r'(\d+)uF', line.split('UG483:')[1])) == ask
    print('texts agree with the project: %d capacitors on %s, all counted once' % (len(counted), sheet))


def edit(R0):
    """R0 with the new notes; records are [header, body] pairs"""
    R = [[h, b] for h, b in R0]
    small = field(next(b for h, b in R if field(b, 'UniqueID') == 'GGNQSFHG'), 'FontID')
    for uid, (old, new, parts, rail) in NOTES.items():
        hit = [r for r in R if field(r[1], 'UniqueID') == uid]
        assert len(hit) == 1 and field(hit[0][1], 'RECORD') == '4' and field(hit[0][1], 'Text') == old, (uid, old)
        body = hit[0][1].replace(b'|||Text=' + old.encode(), b'')       # the VCCAUX note of Fab B holds its text twice
        assert body.count(b'Text=') == 1
        body = body.replace(b'|Text=' + old.encode() + b'|', b'|Text=' + new.encode() + b'|')
        hit[0][1] = re.sub(rb'\|FontID=\d+', b'|FontID=' + small.encode(), body)
        if uid == 'ERLWPMIX':
            assert b'|Location.Y=999|Location.Y_Frac=88200|' in body
            hit[0][1] = hit[0][1].replace(b'|Location.Y=999|Location.Y_Frac=88200|', b'|Location.Y=1002|')
        assert field(hit[0][1], 'Text') == new
    note = next(r for r in R if field(r[1], 'UniqueID') == 'GGNQSFHG')
    frame = next(r for r in R if field(r[1], 'RECORD') == '28')
    used, rng = {field(b, 'UniqueID') for h, b in R}, random.Random('notes' + SHEET)

    index = max(int(field(b, 'IndexInSheet') or 0) for h, b in R)

    def add(proto, kind, body):
        uid = next(u for u in iter(lambda: ''.join(rng.choice(string.ascii_uppercase) for _ in range(8)), None) if u not in used)
        used.add(uid)
        assert '~1' not in body.replace(' ~1', '') and body.isascii()
        n = index + 1 + len(R) - len(R0)
        R.append([proto[0], ('|RECORD=%d|IndexInSheet=%d|OwnerPartId=-1' % (kind, n) + body + '|UniqueID=' + uid).encode('latin-1') + b'\x00'])
    for x, y, text, parts, rail in TITLES:
        add(note, 4, '|Location.X=%d|Location.Y=%d|Color=8421504|FontID=%s|Text=%s' % (x, y, small, text))
    add(frame, 28, '|Location.X=%d|Location.Y=%d|Corner.X=%d|Corner.Y=%d|AreaColor=16777215'
               '|TextColor=8421504|FontID=%s|Alignment=1|WordWrap=T|ClipToRect=T|Text=%s|TextMargin_Frac=5'
               % (FRAME + (field(frame[1], 'FontID'), ' ~1'.join(LINES))))
    R[0][1] = re.sub(rb'\|Weight=\d+', b'|Weight=%d' % (len(R) - 1), R[0][1])
    return R


def main():
    path, bak = os.path.join(PROJECT, SHEET + '.SchDoc'), os.path.join(BACKUPS, SHEET + '.SchDoc.pre-notes')
    if md5(path) != SRC_MD5[SHEET]:
        sys.exit('%s: MD5 %s is not the expected input' % (SHEET, md5(path)))
    check_facts(PROJECT, SHEET)
    R0 = split(read_stream(path))
    assert field(R0[0][1], 'Weight') == str(len(R0) - 1)
    R1 = edit(R0)
    changed = [k for k, (a, b) in enumerate(zip(R0, R1)) if list(a) != list(b)]
    assert len(R1) == len(R0) + len(TITLES) + 1 and changed[0] == 0 and len(changed) == 1 + len(NOTES)
    data = join(R1)
    with tempfile.TemporaryDirectory() as tmp:
        for p in glob.glob(os.path.join(PROJECT, '*.SchDoc')):
            shutil.copy2(p, tmp)
        work = os.path.join(tmp, SHEET + '.SchDoc')
        before, f0, l0 = build(tmp), junction_faults(work), floating(work)
        write_stream(work, data)
        assert read_stream(work) == data
        assert build(tmp) == before and junction_faults(work) == f0 and floating(work) == l0
        print('%s: %d notes reworded, %d records added (%d -> %d); netlist identical: %d nets, %d pins'
              % (SHEET, len(NOTES), len(R1) - len(R0), len(R0), len(R1), len(before), sum(map(len, before.values()))))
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
