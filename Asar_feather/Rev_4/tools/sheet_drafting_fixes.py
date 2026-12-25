"""Asar Feather Rev 2, 2026-12-01: four drafting fixes on sheets asar_a7_1 (PDF page 2) and asar_a7_4 (page 5).

WHY.  The 2026-12-01 Smart PDF review found text over text and text over wire on these two sheets (none of it from
the R119-R134 redraw). Owner, 2026-12-01: "fix those drafting issues on pages 2 and 5 too".

WHAT (drawing only; main() proves each sheet's nets are identical before and after, else writes nothing).
asar_a7_1 (Power Supplies):
- U7's designator sat at (630, 1144), between the last two lines of the X1 note (x 380..700, y 1140..1170), and the
  note printed over it. It moves to (700, 1144): still above U7's box, right of where the note's 1140/1150 lines end
  (~684 / 688) and below its 1160 line.
- The LTC3556 power note (4 lines at x 60, y 310..286, 8-unit pitch) had a 142-character last line that ran past
  the frame (x 890: "charging." printed across it), and its 8-unit pitch let the 11 pt lines touch. The same words
  are rewrapped at 131 characters (longest 131, ending ~x 836) into 4 lines at a 12-unit pitch, y 310..274; 131 is
  the width that breaks only between phrases (130 split "400 | mA").
asar_a7_4 (FT2232HQ, JTAG, CLOCK):
- R136's designator (857, 670) and the VCC3V3 net label on its pin-1 stub (855, 675) overprinted each other. The
  stub grows from 10 to 20 units and the label moves up with it to (855, 685), clear of the designator.
- LD6's cathode wire ran straight down into the right end of its right-justified FT-RXTX-LED label (875, 595),
  through the "D". The wire now turns left for 10 units and the label sits at the end of that stub, (865, 595).

Inputs: the sheets as they stood (MD5s below), kept as backups/<sheet>.SchDoc.pre-drafting; reruns read the backups.

    python tools/sheet_drafting_fixes.py
"""
import hashlib
import os
import shutil
import sys
import textwrap

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from schdoc import field, join, owner, read_stream, set_field, split, write_stream  # noqa: E402
from dq_series_r_inline import fval, net_map, num  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRJ = os.path.join(ROOT, 'Asar_feather.PrjPcb')
BAK = os.path.join(ROOT, 'backups')
SRC_MD5 = {'asar_a7_1': 'a97773d47bc808990199a89c0b8b03d3', 'asar_a7_4': 'bbd9d9e44a92bfbaafb048e337a209ee'}
NOTE_X, NOTE_Y0, NOTE_PITCH, NOTE_WRAP = 60, 310, 12, 131
NOTE_OLD_Y = (310, 302, 294, 286)
NOTE_FIRST = '2026-11-10: U8 bq24232'


def md5(path):
    return hashlib.md5(open(path, 'rb').read()).hexdigest()


def one(R, pred, what):
    hits = [i for i, (h, b) in enumerate(R) if pred(b)]
    if len(hits) != 1:
        sys.exit('%s: expected 1 record, found %d' % (what, len(hits)))
    return hits[0]


def pts(b):
    n = num(b, 'LocationCount')
    return [(fval(b, 'X%d' % j), fval(b, 'Y%d' % j)) for j in range(1, n + 1)]


def fix_sheet1(R):
    # U7 designator
    u7 = one(R, lambda b: field(b, 'RECORD') == '34' and field(b, 'Text') == 'U7', 'U7 designator')
    b = R[u7][1]
    assert (num(b, 'Location.X'), num(b, 'Location.Y')) == (630, 1144), 'U7 designator not where expected'
    assert field(R[owner(b)][1], 'LibReference') == 'SC189-SOT23-5'
    R[u7][1] = set_field(b, 'Location.X', '700')

    # power note: the four free texts at x 60, y 310/302/294/286 -> rewrapped at a 12-unit pitch
    note = sorted((i for i, (h, b) in enumerate(R)
                   if field(b, 'RECORD') == '4' and owner(b) is None and num(b, 'Location.X') == NOTE_X
                   and num(b, 'Location.Y') in NOTE_OLD_Y), key=lambda i: -num(R[i][1], 'Location.Y'))
    assert [num(R[i][1], 'Location.Y') for i in note] == list(NOTE_OLD_Y), 'power note lines not as expected'
    assert field(R[note[0]][1], 'Text').startswith(NOTE_FIRST)
    words = ' '.join(field(R[i][1], 'Text') for i in note)
    lines = textwrap.wrap(words, NOTE_WRAP, break_long_words=False, break_on_hyphens=False)
    assert len(lines) == len(note) and ' '.join(lines) == words, 'rewrap must keep 4 lines and every word'
    for k, (i, text) in enumerate(zip(note, lines)):
        assert '|' not in text
        b = set_field(R[i][1], 'Text', text)
        R[i][1] = set_field(b, 'Location.Y', str(NOTE_Y0 - k * NOTE_PITCH))
    return ['U7 designator (630,1144) -> (700,1144)',
            'power note rewrapped at %d chars, %d-unit pitch: line lengths %s, y %s'
            % (NOTE_WRAP, NOTE_PITCH, [len(x) for x in lines], [NOTE_Y0 - k * NOTE_PITCH for k in range(len(lines))])]


def fix_sheet4(R):
    wire = lambda p: one(R, lambda b: field(b, 'RECORD') == '27' and num(b, 'LocationCount') and pts(b) == p,
                         'wire %s' % (p,))
    label = lambda t, p: one(R, lambda b: field(b, 'RECORD') == '25' and field(b, 'Text') == t
                             and (fval(b, 'Location.X'), fval(b, 'Location.Y')) == p, 'label %s at %s' % (t, p))
    # R136 pin 1 -> VCC3V3: stub 10 -> 20 units, label up with it
    w = wire([(855, 665), (855, 675)])
    lb = label('VCC3V3', (855, 675))
    R[w][1] = set_field(R[w][1], 'Y2', '685')
    R[lb][1] = set_field(R[lb][1], 'Location.Y', '685')
    # LD6 cathode -> FT-RXTX-LED: add a 10-unit leftward leg; the right-justified label moves to its end
    w = wire([(875, 605), (875, 595)])
    lb = label('FT-RXTX-LED', (875, 595))
    assert field(R[lb][1], 'Justification') == '2'
    b = set_field(R[w][1], 'LocationCount', '3')
    R[w][1] = b.rstrip(b'\x00') + b'|X3=865|Y3=595\x00'
    R[lb][1] = set_field(R[lb][1], 'Location.X', '865')
    return ['R136 pin-1 stub (855,665)-(855,675) -> (855,685); VCC3V3 label (855,675) -> (855,685)',
            'LD6 cathode wire (875,605)-(875,595) -> +(865,595); FT-RXTX-LED label (875,595) -> (865,595)']


def main():
    for sheet, fix in (('asar_a7_1', fix_sheet1), ('asar_a7_4', fix_sheet4)):
        path = os.path.join(PRJ, sheet + '.SchDoc')
        bak = os.path.join(BAK, sheet + '.SchDoc.pre-drafting')
        if not os.path.exists(bak):
            if md5(path) != SRC_MD5[sheet]:
                sys.exit('%s: MD5 %s is not the expected input %s' % (sheet, md5(path), SRC_MD5[sheet]))
            shutil.copy2(path, bak)
        if md5(bak) != SRC_MD5[sheet]:
            sys.exit('%s: backup MD5 mismatch' % sheet)
        R = split(read_stream(bak))
        before = net_map(R)
        n0 = len(R)
        notes = fix(R)
        after = net_map(R)
        if before != after or len(R) != n0:
            for k in sorted(set(before) | set(after)):
                if before.get(k) != after.get(k):
                    print('  NET DIFF', k, sorted(before.get(k, ())), '->', sorted(after.get(k, ())))
            sys.exit('%s: nets changed -- nothing written' % sheet)
        data = join(R)
        shutil.copy2(bak, path)
        write_stream(path, data)
        assert read_stream(path) == data
        print('%s: %s; %d records unchanged in count; sheet nets identical (%d nets); MD5 %s'
              % (sheet, '; '.join(notes), n0, len(after), md5(path)))


if __name__ == '__main__':
    main()
